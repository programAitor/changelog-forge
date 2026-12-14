# ESTADO: changelog-forge

## Fase 1: estructura y README (completada)
- Paquete `changelog_forge`, `pyproject.toml` con el comando `changelog-forge`, README y firmas.

## Fase 2: código principal (completada)

### Hecho
- `core.py` implementado: `read_commits`, `read_tags`, `parse_commit`, `group_by_release`, `render_markdown` y `generate`.
- Commits convencionales con ámbito opcional, `!` y pie `BREAKING CHANGE:`; el resto se ignora.
- Agrupación por tag (anotado o ligero) con fecha; los commits posteriores al último tag van en "Sin publicar".
- Un commit no convencional que lleva tag sigue marcando el límite de la versión.
- `ChangelogError` para fallos de git; el CLI los muestra y devuelve código 1.
- Verificado a mano con un repo temporal: salida completa, `--from-tag`, repo vacío y repo inválido.

### Decisiones y cambios respecto a la fase 1
- `group_by_release` ahora recibe `(entries, tags)` en vez de solo commits, para no perder límites de tag.
- Se añadió `read_tags`. `--output` es relativo al directorio actual, no al repo.
- El README se actualizó con la salida real.

### Pendiente
- **Fase 3:** `tests/test_core.py` con repos git temporales (el escenario verificado a mano sirve de base).
- Mensaje de error más limpio para `--from-tag` con un tag inexistente (hoy muestra el texto largo de git).
- Revisar historiales con merges y casos límite (sin tags, tags solo ligeros, caracteres Unicode).
- Pulido final del README.

### Git (commit de la fase 2)
```bash
git add changelog_forge/core.py changelog_forge/cli.py README.md ESTADO.md
git commit -m "feat: genera el changelog desde commits convencionales (fase 2)"
```
