"""Lógica principal de changelog-forge.

Flujo: leer commits (git) -> interpretarlos (Conventional Commits) ->
agruparlos por tag de versión -> renderizar Markdown -> escribir el archivo.
"""
from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

# Orden y título de cada tipo en el changelog generado.
TYPE_TITLES = {
    "feat": "Características",
    "fix": "Correcciones",
    "perf": "Rendimiento",
    "refactor": "Refactorización",
    "docs": "Documentación",
    "test": "Tests",
    "build": "Build",
    "ci": "CI",
    "chore": "Tareas",
}

BREAKING_TITLE = "Cambios incompatibles"
UNRELEASED = "Unreleased"
UNRELEASED_TITLE = "Sin publicar"

_FIELD_SEP = "\x1f"
_RECORD_SEP = "\x1e"

_SUBJECT_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)"
    r"(?:\((?P<scope>[^)\r\n]+)\))?"
    r"(?P<bang>!)?"
    r": (?P<desc>\S.*)$"
)
_BREAKING_FOOTER_RE = re.compile(r"^BREAKING[ -]CHANGE:\s*\S", re.MULTILINE)


class ChangelogError(Exception):
    """Error esperable (git ausente, repo inválido, etc.) con mensaje legible."""


@dataclass(frozen=True)
class Commit:
    """Un commit ya interpretado según Conventional Commits."""

    sha: str
    type: str
    scope: Optional[str]
    description: str
    breaking: bool = False
    body: str = ""


@dataclass
class Release:
    """Un bloque del changelog: 'Unreleased' o una versión con tag."""

    version: str
    date: Optional[str] = None
    commits: list[Commit] = field(default_factory=list)


def _git(repo: Path, *args: str) -> str:
    """Ejecuta git en `repo` y devuelve stdout; lanza ChangelogError si falla."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "LC_ALL": "C"},  # mensajes de git estables
        )
    except FileNotFoundError as exc:
        raise ChangelogError("no se encontró 'git' en el PATH") from exc
    if proc.returncode != 0:
        msg = proc.stderr.strip() or f"git {' '.join(args)} falló"
        if msg.startswith("fatal: "):
            msg = msg[len("fatal: "):]
        raise ChangelogError(msg)
    return proc.stdout


def _check_repo(repo: Path) -> None:
    """Comprueba que `repo` es un directorio dentro de un repositorio git."""
    if not repo.is_dir():
        raise ChangelogError(f"el directorio '{repo}' no existe")
    try:
        _git(repo, "rev-parse", "--git-dir")
    except ChangelogError as exc:
        if "not a git repository" in str(exc):
            raise ChangelogError(f"'{repo}' no es un repositorio git") from exc
        raise


def _ref_exists(repo: Path, ref: str) -> bool:
    """True si `ref` (HEAD, refs/tags/x...) apunta a un commit."""
    try:
        _git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    except ChangelogError:
        return False
    return True


def read_commits(repo: Path, from_tag: Optional[str] = None) -> list[tuple[str, str, str]]:
    """Lee el historial de git y devuelve tuplas (sha, asunto, cuerpo).

    El orden es el de git log con --topo-order: del más reciente al más antiguo.
    Si `from_tag` existe, solo se incluyen los commits posteriores a ese tag.
    Un repositorio sin commits devuelve una lista vacía.
    """
    _check_repo(repo)
    if not _ref_exists(repo, "HEAD"):
        return []
    args = ["log", "--topo-order", f"--format=%H{_FIELD_SEP}%s{_FIELD_SEP}%b{_RECORD_SEP}"]
    if from_tag:
        if not _ref_exists(repo, f"refs/tags/{from_tag}"):
            raise ChangelogError(f"el tag '{from_tag}' no existe en el repositorio")
        args.append(f"refs/tags/{from_tag}..HEAD")
    out = _git(repo, *args)

    commits: list[tuple[str, str, str]] = []
    for record in out.split(_RECORD_SEP):
        record = record.strip("\n")
        if not record:
            continue
        sha, subject, body = (record.split(_FIELD_SEP) + ["", ""])[:3]
        commits.append((sha.strip(), subject.strip(), body.strip()))
    return commits


def read_tags(repo: Path) -> dict[str, tuple[str, str]]:
    """Devuelve {sha_del_commit: (tag, fecha YYYY-MM-DD)} para todos los tags.

    Si varios tags apuntan al mismo commit, gana el más reciente.
    """
    fmt = _FIELD_SEP.join(
        ["%(refname:short)", "%(objectname)", "%(*objectname)", "%(creatordate:short)"]
    )
    out = _git(repo, "for-each-ref", "--sort=-creatordate", f"--format={fmt}", "refs/tags")
    tags: dict[str, tuple[str, str]] = {}
    for line in out.splitlines():
        parts = line.split(_FIELD_SEP)
        if len(parts) != 4:
            continue
        name, obj, target, date = parts
        sha = target or obj  # tag anotado -> *objectname; ligero -> objectname
        tags.setdefault(sha, (name, date))
    return tags


def parse_commit(sha: str, subject: str, body: str = "") -> Optional[Commit]:
    """Interpreta un commit convencional. Devuelve None si no sigue el formato."""
    match = _SUBJECT_RE.match(subject.strip())
    if not match:
        return None
    ctype = match.group("type").lower()
    if ctype not in TYPE_TITLES:
        return None
    breaking = bool(match.group("bang")) or bool(_BREAKING_FOOTER_RE.search(body))
    return Commit(
        sha=sha,
        type=ctype,
        scope=match.group("scope"),
        description=match.group("desc").strip(),
        breaking=breaking,
        body=body,
    )


def group_by_release(
    entries: Iterable[tuple[str, Optional[Commit]]],
    tags: dict[str, tuple[str, str]],
) -> list[Release]:
    """Agrupa los commits por tag de versión (más reciente primero).

    `entries` son pares (sha, Commit | None) en orden de git log (nuevo -> viejo);
    el Commit es None si el commit no es convencional, pero su sha sigue marcando
    la frontera de un tag. Los commits posteriores al último tag van en 'Unreleased'.
    Los bloques sin commits se omiten.
    """
    releases = [Release(version=UNRELEASED)]
    for sha, commit in entries:
        if sha in tags:
            name, date = tags[sha]
            releases.append(Release(version=name, date=date))
        if commit is not None:
            releases[-1].commits.append(commit)
    return [r for r in releases if r.commits]


def _format_entry(commit: Commit) -> str:
    scope = f"**{commit.scope}**: " if commit.scope else ""
    return f"- {scope}{commit.description} ({commit.sha[:7]})"


def render_markdown(releases: list[Release]) -> str:
    """Genera el texto Markdown del changelog."""
    lines = ["# Changelog", ""]
    if not releases:
        lines += ["_No hay cambios registrados._", ""]
        return "\n".join(lines)

    for release in releases:
        if release.version == UNRELEASED:
            heading = UNRELEASED_TITLE
        elif release.date:
            heading = f"{release.version} - {release.date}"
        else:
            heading = release.version
        lines += [f"## {heading}", ""]

        breaking = [c for c in release.commits if c.breaking]
        if breaking:
            lines += [f"### {BREAKING_TITLE}", ""]
            lines += [_format_entry(c) for c in breaking]
            lines.append("")

        for ctype, title in TYPE_TITLES.items():
            group = [c for c in release.commits if c.type == ctype]
            if not group:
                continue
            lines += [f"### {title}", ""]
            lines += [_format_entry(c) for c in group]
            lines.append("")
    return "\n".join(lines)


def generate(repo: Path, output: Path, from_tag: Optional[str] = None) -> Path:
    """Flujo completo: leer, parsear, agrupar, renderizar y escribir el archivo.

    `output` se interpreta respecto al directorio actual, no al repositorio.
    """
    raw = read_commits(repo, from_tag)
    entries = [(sha, parse_commit(sha, subject, body)) for sha, subject, body in raw]
    releases = group_by_release(entries, read_tags(repo))
    text = render_markdown(releases)

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    except OSError as exc:
        raise ChangelogError(f"no se pudo escribir '{output}': {exc.strerror or exc}") from exc
    return output
