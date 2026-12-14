# changelog-forge

CLI en Python que genera un `CHANGELOG.md` a partir del historial de git,
usando [Conventional Commits](https://www.conventionalcommits.org/). Sin dependencias externas.

> **Estado:** en desarrollo. La generación ya funciona (fase 2); los tests llegan en la fase 3.

## Instalación

```bash
git clone <url-del-repo> changelog-forge
cd changelog-forge
pip install -e .
```

Requiere Python 3.9+ y `git` disponible en el PATH.

## Uso

```bash
# Genera CHANGELOG.md en el repo actual
changelog-forge

# Otro repo y otro archivo de salida
changelog-forge --repo ../mi-proyecto --output docs/CHANGES.md

# Solo los commits posteriores a un tag
changelog-forge --from-tag v1.2.0
```

`--output` es relativo al directorio donde ejecutas el comando, no al repositorio.

| Opción | Descripción |
|---|---|
| `-r, --repo` | Ruta del repositorio (por defecto `.`) |
| `-o, --output` | Archivo de salida (por defecto `CHANGELOG.md`) |
| `--from-tag` | Solo commits posteriores a este tag |
| `-V, --version` | Muestra la versión |

## Formato de commits reconocido

```
<tipo>(<ámbito opcional>)<!>: <descripción>
```

Tipos: `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`.
Un `!` tras el tipo, o un pie `BREAKING CHANGE:`, marca un cambio incompatible.
Los commits que no siguen el formato se ignoran.

## Ejemplo de salida

```markdown
# Changelog

## Sin publicar

### Correcciones

- arregla el orden (41bb9d3)

## v1.1.0 - 2026-12-01

### Cambios incompatibles

- **api**: cambia el formato de salida (a1051c0)

### Características

- **api**: cambia el formato de salida (a1051c0)

### Documentación

- actualiza README (046d38a)
```

- Los commits posteriores al último tag van en **Sin publicar**.
- Cada tag crea una sección con su fecha; los tags sin commits convencionales se omiten.
- Los cambios incompatibles se listan aparte y también en su tipo.

## Estructura

```
changelog_forge/
  cli.py     # argumentos y punto de entrada
  core.py    # lectura, parseo, agrupación y renderizado
tests/       # llegan en la fase 3
```

## Desarrollo

```bash
pip install -e ".[dev]"
pytest
```
