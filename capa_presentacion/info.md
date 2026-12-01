# Portal EduNet (capa de presentación)

Interfaz web en HTML, CSS y JavaScript puro, sin dependencias ni compilación.
Consume la API de `api/` y separa estructura (`index.html`), estilos (`css/`) y
lógica (`js/`).

## Arranque

1. Activar las VM de datos y de aplicación
2. Generar `js/config.js` con la URL de la API (ese archivo no se versiona):

```bash
cd capa_presentacion
EDUNET_API_URL="http://IP-DE-LA-VM" sh build.sh
```

`build.sh` escribe esa URL en `js/config.js` (`window.EDUNET_API_URL`), que está
en `.gitignore` para que la IP real no llegue a GitHub. La API incluye CORS
abierto para que el portal se sirva desde otro origen.

## Despliegue en Vercel

Vercel ejecuta `build.sh`, que escribe `js/config.js` con la base `/api` (mismo
dominio), y `vercel.json` proxya `/api/*` hacia `EDUNET_API_URL`. Así el navegador
solo habla con `https://…vercel.app` (sin contenido mixto) y el backend sigue
siendo `http://…`: la llamada por HTTP la hace Vercel, no el navegador. La URL
real nunca queda en el repositorio.

1. Importar el repositorio y poner **Root Directory** = `capa_presentacion`.
2. Framework preset: **Other** (lo demás lo toma de `vercel.json`).
3. En *Settings → Environment Variables* crear `EDUNET_API_URL` con la URL del
   backend, sin barra final (por ejemplo `http://IP-DE-LA-VM`), y redesplegar.

Para cambiar de backend basta editar esa variable y redesplegar; no se toca el
código.

> [!NOTE]
> El proxy de Vercel reenvía cuerpos de petición de hasta ~4,5 MB, así que una
> entrega mayor a ese tamaño falla aunque la API acepte hasta 10 MB. Si hace falta,
> subir el backend a HTTPS (Cloudflare Tunnel o un proxy con certificado) y poner
> esa URL en `EDUNET_API_URL`; nada más cambia. También conviene revisar que los
> filtros de auditoría (parámetros en la URL) sigan funcionando a través del proxy.

## Estructura

| Ruta                 | Responsabilidad                                         |
| -------------------- | ------------------------------------------------------- |
| `index.html`         | Punto de entrada y carga de hojas y scripts.            |
| `css/tokens.css`     | Variables de color y tipografía, reset y utilidades.    |
| `css/layout.css`     | Acceso, shell, barra lateral, cabecera y responsive.    |
| `css/components.css` | Botones, formularios, listas, tablas, avisos y modales. |
| `js/config.js`       | URL base de la API (generado, no versionado).           |
| `js/api.js`          | Sesión, peticiones HTTP, manejo de errores y descargas. |
| `js/ui.js`           | Formato de fechas y tamaños, avisos, estados y modales. |
| `js/auth.js`         | Inicio de sesión, registro y estado de la API.          |
| `js/estudiante.js`   | Actividades, entregas y carga de archivos.              |
| `js/docente.js`      | Actividades, entregas, material y auditoría.            |
| `js/app.js`          | Arranque, ruteo por hash y acciones globales.           |
| `build.sh`           | Escribe `js/config.js` desde `EDUNET_API_URL` en Vercel.|
| `vercel.json`        | Ejecuta `build.sh` y sirve la carpeta tal cual.         |

## Funciones por rol

- **Estudiante**: lista todas las actividades con su estado (pendiente,
  entregada, vencida), sube o reemplaza una entrega y descarga sus archivos.
- **Docente**: crea actividades, revisa y descarga las entregas de cada una,
  publica material y consulta la auditoría con filtros.
- **Acceso**: login, registro con perfil de estudiante o docente, cierre de
  sesión y comprobación de `/health`.
- **Descargas**: se piden con el token Bearer y se guardan con el nombre
  original del archivo.

## Límites conocidos

- La API no expone una lista de material para estudiantes (`GET
/docente/material` es solo del docente). Por eso el portal no muestra esa
  sección al estudiante; haría falta un endpoint de material visible para ese
  rol.
- La fecha límite es informativa: la API no bloquea entregas fuera de plazo.
- Tema claro fijo, sin selector de tema oscuro.

## Comprobación

Las vistas se probaron con un Chrome headless y una API simulada: login,
registro, subida de entrega, creación de actividad, descargas, expiración de
sesión y vistas de escritorio y móvil.
