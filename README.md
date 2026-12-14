# changelog-forge

CLI en Python que genera un `CHANGELOG.md` a partir del historial de git,
usando [Conventional Commits](https://www.conventionalcommits.org/). Sin dependencias externas.

> **Estado:** versión 0.1.0 completa, con tests.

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
tests/
  test_core.py  # unitarios y de integración con repos git temporales
```

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Changelog generado |
| 1 | Error esperable: git ausente, ruta que no es un repo, tag inexistente, fallo al escribir |
| 2 | Argumentos inválidos (lo devuelve argparse) |

## Limitaciones

- Los commits se asignan a una versión según su posición en el historial (`git log --topo-order`)
  respecto a los tags. En historiales con ramas fusionadas, un commit de una rama que
  nació antes de un tag puede aparecer en una versión anterior a la de su fusión.
- `--from-tag` solo acepta tags, no ramas ni SHAs.
- Un repositorio sin commits genera un changelog vacío.

## Desarrollo

```bash
pip install -e ".[dev]"
pytest
```

Los tests de integración crean repositorios temporales y necesitan `git` en el PATH
(se omiten si no está disponible). `pytest` funciona también sin instalar el paquete.
