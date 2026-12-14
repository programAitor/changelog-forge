"""Tests de changelog-forge.

Los tests de integración crean repositorios git temporales (requieren git en el PATH).
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from changelog_forge import __version__, cli
from changelog_forge.core import (
    ChangelogError,
    Commit,
    Release,
    generate,
    group_by_release,
    parse_commit,
    read_commits,
    read_tags,
    render_markdown,
)

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git no disponible")

D1 = "2026-01-01T12:00:00+0000"
D2 = "2026-01-10T12:00:00+0000"
D3 = "2026-01-20T12:00:00+0000"
D4 = "2026-02-01T12:00:00+0000"
D5 = "2026-02-10T12:00:00+0000"


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def git(repo: Path, *args: str, date: str = D1) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_DATE": date,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    proc = subprocess.run(
        ["git", "-C", str(repo), "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
        check=True, capture_output=True, text=True, encoding="utf-8", env=env,
    )
    return proc.stdout.strip()


def commit(repo: Path, subject: str, body: str | None = None, date: str = D1) -> None:
    args = ["commit", "--allow-empty", "-q", "-m", subject]
    if body:
        args += ["-m", body]
    git(repo, *args, date=date)


def section(text: str, heading: str) -> str:
    """Devuelve el bloque '## heading' hasta el siguiente '## '."""
    start = text.index(f"## {heading}")
    end = text.find("\n## ", start + 1)
    return text[start:] if end == -1 else text[start:end]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q")
    return path


@pytest.fixture
def history(repo: Path) -> Path:
    """Historial con un tag anotado, un tag ligero y commits sin publicar."""
    commit(repo, "feat: primera versión", date=D1)
    commit(repo, "fix(cli): corrige argumentos", date=D1)
    commit(repo, "Release v1.0.0", date=D2)  # no convencional, pero lleva tag
    git(repo, "tag", "-a", "v1.0.0", "-m", "v1.0.0", date=D2)
    commit(repo, "feat(api)!: cambia el formato de salida", date=D3)
    commit(repo, "refactor: limpia módulos", "BREAKING CHANGE: se elimina la función vieja", date=D3)
    commit(repo, "WIP cosas", date=D3)
    commit(repo, "docs: actualiza README", date=D4)
    git(repo, "tag", "v1.1.0", date=D4)  # tag ligero
    commit(repo, "fix: arregla el orden", date=D5)
    commit(repo, "feat(cli): añade --from-tag", date=D5)
    return repo


# --------------------------------------------------------------------------- #
# parse_commit
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "subject, ctype, scope, desc, breaking",
    [
        ("feat: algo nuevo", "feat", None, "algo nuevo", False),
        ("fix(core): arregla un bug", "fix", "core", "arregla un bug", False),
        ("feat!: rompe la API", "feat", None, "rompe la API", True),
        ("feat(api)!: rompe la API", "feat", "api", "rompe la API", True),
        ("FEAT: tipo en mayúsculas", "feat", None, "tipo en mayúsculas", False),
    ],
)
def test_parse_commit_valid(subject, ctype, scope, desc, breaking):
    commit_ = parse_commit("abc1234", subject)
    assert commit_ == Commit("abc1234", ctype, scope, desc, breaking, "")


@pytest.mark.parametrize(
    "subject",
    ["Merge branch 'x'", "WIP", "feat:sin espacio", "feat: ", "unknown: algo", "feat(): vacío", ""],
)
def test_parse_commit_invalid(subject):
    assert parse_commit("abc1234", subject) is None


def test_parse_commit_breaking_footer():
    assert parse_commit("a", "feat: x", "Detalle\n\nBREAKING CHANGE: cambia").breaking
    assert parse_commit("a", "feat: x", "BREAKING-CHANGE: cambia").breaking
    assert not parse_commit("a", "feat: x", "texto BREAKING CHANGE: no cuenta").breaking


# --------------------------------------------------------------------------- #
# group_by_release y render_markdown (sin git)
# --------------------------------------------------------------------------- #
def test_group_by_release_boundaries_and_empty_blocks():
    c = lambda sha, t="feat": Commit(sha, t, None, f"desc {sha}")  # noqa: E731
    entries = [("n1", c("n1")), ("t2", None), ("n3", c("n3")), ("t1", c("t1")), ("n5", c("n5"))]
    tags = {"t2": ("v2", "2026-02-01"), "t1": ("v1", "2026-01-01")}
    releases = group_by_release(entries, tags)
    assert [r.version for r in releases] == ["Unreleased", "v2", "v1"]
    assert [x.sha for x in releases[0].commits] == ["n1"]
    assert [x.sha for x in releases[1].commits] == ["n3"]  # t2 no convencional: solo marca límite
    assert [x.sha for x in releases[2].commits] == ["t1", "n5"]


def test_group_by_release_drops_empty():
    assert group_by_release([("a", None)], {"a": ("v1", "2026-01-01")}) == []


def test_render_markdown_exact():
    releases = [
        Release("Unreleased", None, [Commit("1234567890", "fix", None, "arregla")]),
        Release("v1.0.0", "2026-01-10", [Commit("abcdefabcd", "feat", "cli", "añade", True)]),
    ]
    assert render_markdown(releases) == (
        "# Changelog\n\n"
        "## Sin publicar\n\n### Correcciones\n\n- arregla (1234567)\n\n"
        "## v1.0.0 - 2026-01-10\n\n"
        "### Cambios incompatibles\n\n- **cli**: añade (abcdefa)\n\n"
        "### Características\n\n- **cli**: añade (abcdefa)\n"
    )


def test_render_markdown_empty():
    assert render_markdown([]) == "# Changelog\n\n_No hay cambios registrados._\n"


# --------------------------------------------------------------------------- #
# Integración con git
# --------------------------------------------------------------------------- #
@needs_git
def test_read_commits_order_and_body(history):
    raw = read_commits(history)
    assert len(raw) == 9
    assert raw[0][1] == "feat(cli): añade --from-tag"  # el más reciente primero
    assert raw[-1][1] == "feat: primera versión"
    bodies = {subject: body for _, subject, body in raw}
    assert "BREAKING CHANGE" in bodies["refactor: limpia módulos"]


@needs_git
def test_read_commits_from_tag(history):
    subjects = [s for _, s, _ in read_commits(history, from_tag="v1.0.0")]
    assert len(subjects) == 6
    assert "feat: primera versión" not in subjects
    assert "Release v1.0.0" not in subjects


@needs_git
def test_read_tags_annotated_and_lightweight(history):
    tags = read_tags(history)
    v1 = git(history, "rev-parse", "v1.0.0^{commit}")
    v11 = git(history, "rev-parse", "v1.1.0")
    assert tags[v1] == ("v1.0.0", "2026-01-10")
    assert tags[v11] == ("v1.1.0", "2026-02-01")
    assert len(tags) == 2


@needs_git
def test_generate_full_changelog(history, tmp_path):
    out = generate(history, tmp_path / "CHANGELOG.md")
    text = out.read_text(encoding="utf-8")

    assert text.index("## Sin publicar") < text.index("## v1.1.0 - 2026-02-01") < text.index("## v1.0.0 - 2026-01-10")
    assert "**cli**: añade --from-tag" in section(text, "Sin publicar")
    v11 = section(text, "v1.1.0 - 2026-02-01")
    assert "### Cambios incompatibles" in v11
    assert "limpia módulos" in v11 and "cambia el formato de salida" in v11
    assert "actualiza README" in v11
    v10 = section(text, "v1.0.0 - 2026-01-10")
    assert "primera versión" in v10 and "**cli**: corrige argumentos" in v10
    assert "WIP" not in text
    assert "Release v1.0.0" not in text
    assert text.endswith("\n")


@needs_git
def test_generate_from_tag(history, tmp_path):
    text = generate(history, tmp_path / "c.md", from_tag="v1.0.0").read_text(encoding="utf-8")
    assert "primera versión" not in text
    assert "## v1.0.0" not in text
    assert "## v1.1.0 - 2026-02-01" in text


@needs_git
def test_generate_without_tags(repo, tmp_path):
    commit(repo, "feat: uno")
    commit(repo, "fix: dos")
    text = generate(repo, tmp_path / "c.md").read_text(encoding="utf-8")
    assert text.count("## ") == 1 + 2  # una versión + dos secciones de tipo
    assert "## Sin publicar" in text


@needs_git
def test_generate_empty_repo(repo, tmp_path):
    text = generate(repo, tmp_path / "c.md").read_text(encoding="utf-8")
    assert "No hay cambios" in text


@needs_git
def test_generate_creates_parent_dirs(history, tmp_path):
    out = generate(history, tmp_path / "docs" / "sub" / "CHANGES.md")
    assert out.is_file()


@needs_git
def test_unicode_subject(repo, tmp_path):
    commit(repo, "feat: añade soporte para ñ y emojis 🚀")
    text = generate(repo, tmp_path / "c.md").read_text(encoding="utf-8")
    assert "añade soporte para ñ y emojis 🚀" in text


@needs_git
def test_merge_commits(repo, tmp_path):
    commit(repo, "feat: base", date=D1)
    git(repo, "tag", "v1.0.0", date=D1)
    main_branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    git(repo, "checkout", "-q", "-b", "feature")
    commit(repo, "feat: en la rama", date=D2)
    git(repo, "checkout", "-q", main_branch)
    commit(repo, "fix: en main", date=D2)
    git(repo, "merge", "--no-ff", "--no-edit", "-q", "feature", date=D3)
    git(repo, "tag", "v1.1.0", date=D3)

    text = generate(repo, tmp_path / "c.md").read_text(encoding="utf-8")
    v11 = section(text, "v1.1.0 - 2026-01-20")
    assert "en la rama" in v11 and "en main" in v11
    assert "Merge" not in text
    assert "base" in section(text, "v1.0.0 - 2026-01-01")
    assert "## Sin publicar" not in text


# --------------------------------------------------------------------------- #
# Errores y CLI
# --------------------------------------------------------------------------- #
@needs_git
def test_unknown_tag_error(history):
    with pytest.raises(ChangelogError, match="el tag 'nope' no existe"):
        read_commits(history, from_tag="nope")


@needs_git
def test_not_a_repo_error(tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(ChangelogError, match="no es un repositorio git"):
        read_commits(plain)


def test_missing_directory_error(tmp_path):
    with pytest.raises(ChangelogError, match="no existe"):
        read_commits(tmp_path / "nada")


@needs_git
def test_cli_success(history, tmp_path, capsys):
    out = tmp_path / "out.md"
    assert cli.main(["--repo", str(history), "--output", str(out)]) == 0
    assert out.is_file()
    assert "Changelog escrito en" in capsys.readouterr().out


@needs_git
def test_cli_output_is_relative_to_cwd(history, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["-r", str(history), "-o", "rel.md"]) == 0
    assert (tmp_path / "rel.md").is_file()


@needs_git
def test_cli_error_exit_code(history, tmp_path, capsys):
    code = cli.main(["-r", str(history), "-o", str(tmp_path / "x.md"), "--from-tag", "nope"])
    assert code == 1
    assert "el tag 'nope' no existe" in capsys.readouterr().err


def test_cli_version(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out
