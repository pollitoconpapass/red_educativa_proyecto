#!/bin/sh
# Escribe js/config.js (archivo no versionado) a partir de EDUNET_API_URL.
# En Vercel el navegador llama a /api, que vercel.json proxya al backend por HTTP
# (así el HTTPS de Vercel evita el bloqueo por contenido mixto).
set -e

if [ -z "$EDUNET_API_URL" ]; then
  echo "Falta EDUNET_API_URL en las variables de entorno" >&2
  exit 1
fi

if [ -n "$VERCEL" ]; then
  base="/api"
else
  base="$EDUNET_API_URL"
fi

printf 'window.EDUNET_API_URL = "%s";\n' "$base" > js/config.js
