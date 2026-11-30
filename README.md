# tortolero-commander

Servidor MCP local que da a Claude acceso a archivos, busqueda y terminal de tu computadora. Corre por stdio en tu propia maquina: no usa creditos, cuentas ni servicios externos.

## Herramientas

| Herramienta | Que hace |
|---|---|
| `read_file` | Lee texto (con `offset` y `length` en lineas; `offset` negativo lee desde el final), imagenes (png, jpg, gif, webp) y URL http(s) |
| `read_multiple_files` | Lee varios archivos en una llamada |
| `write_file` | Escribe o agrega a un archivo |
| `edit_block` | Reemplaza texto exacto; falla si las coincidencias no son las esperadas |
| `list_directory` | Lista una carpeta, con profundidad opcional |
| `create_directory` | Crea carpetas |
| `move_file` | Mueve o renombra, sin sobrescribir |
| `get_file_info` | Tamano, fechas y permisos |
| `start_search` | Inicia una busqueda en segundo plano, por nombre o por contenido |
| `get_more_search_results` | Lee mas resultados de una busqueda |
| `stop_search` | Detiene una busqueda |
| `list_searches` | Lista las busquedas y su estado |
| `search_files` | Busca por nombre (simple, espera al resultado) |
| `search_content` | Busca texto con regex dentro de archivos (simple) |
| `start_process` | Ejecuta un comando de shell |
| `read_process_output` | Lee la salida nueva de un proceso, o relee la anterior por lineas |
| `interact_with_process` | Envia entrada a un proceso en ejecucion |
| `force_terminate` | Termina un proceso iniciado con `start_process` |
| `list_sessions` | Lista los procesos de la sesion |
| `list_processes` | Lista los procesos del sistema |
| `kill_process` | Termina cualquier proceso del sistema por pid |
| `get_config` | Muestra la configuracion actual |
| `set_config_value` | Cambia `blockedCommands`, `defaultShell` o `fileReadLineLimit` hasta reiniciar |
| `get_recent_tool_calls` | Historial de llamadas de esta ejecucion |

### Comparado con Desktop Commander

Cubre sus herramientas de archivos, busqueda, terminal, procesos, configuracion e historial, con los mismos nombres. Diferencias:

- No incluye `write_pdf`, `get_usage_stats` ni `give_feedback_to_desktop_commander`.
- `read_file` no extrae texto de PDF, Word ni Excel.
- `set_config_value` no cambia las carpetas permitidas: eso solo se hace con `TORTOLERO_ALLOWED_DIRS`, para que un cliente remoto no pueda ampliar su propio acceso.
- La configuracion cambiada con `set_config_value` se pierde al reiniciar el servidor.

## Instalacion

Requiere Node.js 20 o superior.

```bash
git clone https://github.com/rento27/Tortolero.git
cd Tortolero
npm install
npm run build
```

### Claude Desktop

Agrega esto a `~/Library/Application Support/Claude/claude_desktop_config.json` (en macOS), cambiando las rutas por las tuyas, y reinicia Claude Desktop con `Cmd+Q`:

```json
{
  "mcpServers": {
    "tortolero-commander": {
      "command": "node",
      "args": ["/RUTA/A/Tortolero/dist/index.js"],
      "env": {
        "TORTOLERO_ALLOWED_DIRS": "/Users/TU_USUARIO/Documents:/Users/TU_USUARIO/Desktop"
      }
    }
  }
}
```

## Modo remoto (usarlo desde claude.ai o sesiones en la nube)

Abre un tunel gratuito de Cloudflare (Quick Tunnel, sin cuenta ni creditos) hacia un servidor HTTP que escucha solo en `127.0.0.1`.

```bash
brew install cloudflared   # una sola vez
cd ~/Tortolero && npm run remote
```

Imprime una URL como `https://algo.trycloudflare.com/mcp/<token>`. Agregala en Claude como conector personalizado (Configuracion > Conectores > Agregar conector personalizado). Mientras la terminal siga abierta, Claude llega a tu computadora; con `Ctrl+C` se cierra todo.

- La URL **cambia cada vez** que arrancas el tunel. El token (256 bits, guardado en `~/.tortolero/token` con permisos 600) se mantiene.
- `npm run remote -- --rotate` genera un token nuevo e invalida la URL anterior.
- `npm run remote -- --no-tunnel` solo levanta el servidor local, por si usas tu propio tunel.
- **No se inicia solo** al encender la computadora, a proposito.

### Seguridad del modo remoto

- Sin token valido, cualquier peticion recibe `404` (no revela que hay un servidor). El token se compara en tiempo constante y se acepta en la ruta o como `Authorization: Bearer`.
- Quien tenga la URL completa controla archivos **y terminal** de tu computadora. Tratala como una contrasena: no la pegues en chats compartidos ni capturas. Si se filtra, usa `--rotate`.
- Para exponer solo archivos, arranca con `TORTOLERO_DISABLE_PROCESS=1 npm run remote`.
- Las carpetas permitidas siguen aplicando (`TORTOLERO_ALLOWED_DIRS`), pero la terminal no esta limitada por ellas.
- Los Quick Tunnels de Cloudflare no tienen garantia de disponibilidad; para una URL fija hace falta un tunel con nombre (cuenta gratuita de Cloudflare).

## Configuracion (variables de entorno)

| Variable | Efecto |
|---|---|
| `TORTOLERO_ALLOWED_DIRS` | Carpetas accesibles, separadas por `:`. Por defecto, tu carpeta personal |
| `TORTOLERO_DENIED_PATHS` | Rutas extra bloqueadas, separadas por `:` |
| `TORTOLERO_DISABLE_PROCESS` | Con `1`, desactiva las herramientas de terminal |
| `TORTOLERO_PORT` | Puerto local del modo remoto (por defecto 8765) |
| `TORTOLERO_TOKEN` | Token fijo para el modo remoto (minimo 32 caracteres). Si no, se genera uno |

Siempre estan bloqueadas `~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.config/gcloud` y `~/.kube`.

## Seguridad: lo que si y lo que no protege

- Las herramientas de **archivos** solo operan dentro de `TORTOLERO_ALLOWED_DIRS`. Se resuelven enlaces simbolicos y `..` antes de comprobar, y hay pruebas para eso.
- Las herramientas de **terminal no estan restringidas** por esas carpetas: un comando puede leer o borrar cualquier cosa que tu usuario pueda. Si no las necesitas, usa `TORTOLERO_DISABLE_PROCESS=1`.
- `blockedCommands` (por defecto `sudo`, `dd`, `mkfs`, `shutdown` y similares; ver `get_config`) es una barrera contra errores, no una medida de seguridad: solo mira el nombre de cada comando y quien tenga la terminal puede cambiar la lista.
- Leer URL con `read_file` solo esta disponible cuando la terminal esta habilitada; con `TORTOLERO_DISABLE_PROCESS=1` se desactiva para que el servidor no pueda alcanzar servicios de tu red.
- Por stdio (Claude Desktop) es solo local: no abre puertos. El modo remoto es opcional y solo existe mientras ejecutes `npm run remote`.

## Limitaciones

- Los procesos corren sin TTY: algunos REPL interactivos (por ejemplo `python` sin `-i`) no muestran prompt.
- `read_file` rechaza binarios que no sean imagenes, e imagenes de mas de 5 MB. Sin `length` devuelve como maximo 1000 lineas (`fileReadLineLimit`).
- El historial de `get_recent_tool_calls` y la salida releible de cada proceso (ultimos 200 000 caracteres) viven en memoria.

## Desarrollo

```bash
npm test
```

Las pruebas arrancan el servidor real y lo usan por MCP.
