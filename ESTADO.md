# ESTADO: changelog-forge

**Proyecto completo (versión 0.1.0).** Las tres fases están terminadas.

## Fase 1: estructura y README (completada)
- Paquete `changelog_forge`, `pyproject.toml` con el comando `changelog-forge`, README y firmas.

## Fase 2: código principal (completada)
- `core.py`: lectura de commits, tags, parseo convencional, agrupación por versión y renderizado.
- CLI funcional con `--repo`, `--output`, `--from-tag` y `--version`.

## Fase 3: tests y pulido (completada)

### Hecho
- `tests/test_core.py`: 34 tests (parseo, agrupación, render exacto y repos git temporales).
- Casos cubiertos: tags anotados y ligeros, commit no convencional con tag, `--from-tag`, sin tags, repo vacío, merges, Unicode, directorios de salida nuevos y códigos de salida del CLI.
- Comprobado que los tests detectan fallos: dos cambios deliberados al código rompieron tests.
- Errores claros: ruta inexistente, "no es un repositorio git" y tag inexistente (antes mostraba el texto largo de git).
- git se ejecuta con `LC_ALL=C` para que los mensajes no dependan del idioma del sistema.
- **Corrección:** la escritura del archivo usaba `Path.write_text(newline=...)`, que falla en Python 3.9. Ahora usa `open(..., newline="\n")`, coherente con `requires-python >=3.9`.
- README con códigos de salida, limitaciones y desarrollo; `pyproject.toml` con `pythonpath` para `pytest`.

### Pendiente (opcional, fuera del plan)
- Probar en Python 3.9 real (aquí solo se pudo con 3.12).
- Plantillas de formato configurables o salida para GitHub Releases.
- Publicar en PyPI y añadir CI.

### Git (commit de la fase 3)
```bash
printf '__pycache__/\n*.egg-info/\n.pytest_cache/\n' > .gitignore
git add .gitignore changelog_forge/ tests/ README.md pyproject.toml ESTADO.md
git commit -m "test: suite de tests, errores claros y pulido del README (fase 3)"
git tag v0.1.0
```
