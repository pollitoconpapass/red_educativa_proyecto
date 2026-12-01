#!/bin/sh
# En Vercel, la URL de la API llega por la variable de entorno EDUNET_API_URL.
# Localmente no se ejecuta: js/config.js mantiene su valor por defecto.
set -e

if [ -z "$EDUNET_API_URL" ]; then
  echo "Falta EDUNET_API_URL en las variables de entorno de Vercel" >&2
  exit 1
fi

printf 'window.EDUNET_API_URL = "%s";\n' "$EDUNET_API_URL" > js/config.js
