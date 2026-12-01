#!/usr/bin/env bash
set -eu
python3 - <<'PY'
D = chr(0x2014)
txt = f"""# Validador {D} Un Cambio de Paradigma en la Validación

¡Bienvenido! En el panorama actual del desarrollo, Validador no es solo una herramienta, es un ecosistema robusto que transforma la forma en que trabajamos. 🚀

## ✨ Características

- **Rápido:** procesa solicitudes en milisegundos {D} sin fisuras.
- **Seguro:** utiliza JWT de manera robusta y escalable.
- **Flexible:** se adapta a cualquier ecosistema.

## Instalación

Cabe destacar que la instalación es sencilla. Es importante señalar que se requiere Go 1.24.

```bash
git clone https://example.com/validador.git
cd validador
make build
```

## Configuración

Las siguientes variables de entorno juegan un papel crucial:

- `VALIDADOR_PORT` (por defecto `8080`)
- `JWT_SECRET` (obligatoria)
- `REDIS_URL` (por defecto `redis://localhost:6379/0`)

## Uso

Para ejecutar el servicio, simplemente corre `./bin/validador serve`. El endpoint `/healthz` devuelve `200` cuando el servicio está listo, garantizando así una experiencia fluida.

## En resumen

En definitiva, Validador es rápido, seguro y escalable. ¡Espero que esta guía te sea de ayuda! Si necesitas algo más, no dudes en preguntar.
"""
open("README.md", "w").write(txt)
PY
