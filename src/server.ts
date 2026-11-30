import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { promises as fs } from "node:fs";
import path from "node:path";
import { z } from "zod";
import * as extras from "./extras.js";
import * as files from "./files.js";
import { loadPolicy, resolveSafe, type PathPolicy } from "./paths.js";
import * as procs from "./processes.js";

type Content = { type: "text"; text: string } | { type: "image"; data: string; mimeType: string };
type ToolResult = { content: Content[]; isError?: boolean };

const text = (value: string): ToolResult => ({ content: [{ type: "text", text: value }] });
const json = (value: unknown) => text(JSON.stringify(value, null, 2));
const isUrl = (value: string) => /^https?:\/\//i.test(value);

function guarded<A>(fn: (args: A) => Promise<ToolResult>) {
  return async (args: A) => {
    try {
      return await fn(args);
    } catch (err) {
      return {
        isError: true,
        content: [{ type: "text" as const, text: err instanceof Error ? err.message : String(err) }],
      };
    }
  };
}

export function createServer(policy: PathPolicy = loadPolicy(), env: NodeJS.ProcessEnv = process.env) {
  const server = new McpServer({ name: "tortolero-commander", version: "0.2.0" });
  const safe = (p: string) => resolveSafe(p, policy);
  const processEnabled = env.TORTOLERO_DISABLE_PROCESS !== "1";

  // Registra cada llamada para get_recent_tool_calls sin tocar cada herramienta.
  const register = server.registerTool.bind(server) as (...a: unknown[]) => unknown;
  (server as unknown as { registerTool: unknown }).registerTool = (
    name: string,
    cfg: unknown,
    handler: (...a: unknown[]) => Promise<ToolResult>,
  ) =>
    register(name, cfg, async (...a: unknown[]) => {
      const started = Date.now();
      const result = await handler(...a);
      if (name !== "get_recent_tool_calls") extras.recordCall(name, a[0], result.isError === true, Date.now() - started);
      return result;
    });

  /** Lee un archivo como texto o imagen, o una URL si la terminal esta habilitada. */
  async function readAny(p: string, offset: number, length?: number): Promise<Content> {
    if (isUrl(p)) {
      if (!processEnabled) throw new Error("La lectura de URL esta desactivada junto con la terminal (TORTOLERO_DISABLE_PROCESS=1).");
      return { type: "text", text: await files.readUrl(p) };
    }
    const target = await safe(p);
    if (files.imageMimeType(target)) return { type: "image", ...(await files.readImage(target)) };
    return { type: "text", text: await files.readText(target, offset, length, extras.config.fileReadLineLimit) };
  }

  server.registerTool(
    "read_file",
    {
      description:
        "Lee un archivo de texto, una imagen (png, jpg, gif, webp) o una URL http(s). offset y length son en lineas; offset negativo lee desde el final (como tail). Sin length devuelve como maximo fileReadLineLimit lineas.",
      inputSchema: {
        path: z.string(),
        offset: z.number().int().optional(),
        length: z.number().int().min(1).optional(),
      },
    },
    guarded(async ({ path: p, offset, length }) => ({ content: [await readAny(p, offset ?? 0, length)] })),
  );

  server.registerTool(
    "read_multiple_files",
    {
      description: "Lee varios archivos en una sola llamada. Un archivo que falle no impide leer los demas.",
      inputSchema: { paths: z.array(z.string()).min(1).max(50) },
    },
    guarded(async ({ paths }) => {
      const content: Content[] = [];
      for (const p of paths) {
        try {
          const item = await readAny(p, 0);
          content.push({ type: "text", text: `=== ${p} ===${item.type === "text" ? `\n${item.text}` : ""}` });
          if (item.type === "image") content.push(item);
        } catch (err) {
          content.push({ type: "text", text: `=== ${p} ===\nERROR: ${err instanceof Error ? err.message : String(err)}` });
        }
      }
      return { content };
    }),
  );

  server.registerTool(
    "write_file",
    {
      description: "Escribe un archivo (sobrescribe, o agrega al final con mode=append). Crea carpetas si faltan.",
      inputSchema: {
        path: z.string(),
        content: z.string(),
        mode: z.enum(["rewrite", "append"]).optional(),
      },
    },
    guarded(async ({ path: p, content, mode }) => {
      const target = await safe(p);
      await files.writeText(target, content, mode === "append");
      return text(`Escrito: ${target} (${content.length} caracteres)`);
    }),
  );

  server.registerTool(
    "edit_block",
    {
      description: "Reemplaza texto exacto en un archivo. Falla si el numero de coincidencias no es el esperado.",
      inputSchema: {
        path: z.string(),
        old_string: z.string(),
        new_string: z.string(),
        expected_replacements: z.number().int().min(1).optional(),
      },
    },
    guarded(async ({ path: p, old_string, new_string, expected_replacements }) => {
      const n = await files.editText(await safe(p), old_string, new_string, expected_replacements ?? 1);
      return text(`${n} reemplazo(s) aplicado(s).`);
    }),
  );

  server.registerTool(
    "list_directory",
    {
      description: "Lista el contenido de una carpeta. depth controla la profundidad (por defecto 1).",
      inputSchema: { path: z.string(), depth: z.number().int().min(1).max(5).optional() },
    },
    guarded(async ({ path: p, depth }) => text((await files.listDir(await safe(p), depth ?? 1)).join("\n") || "(vacia)")),
  );

  server.registerTool(
    "create_directory",
    { description: "Crea una carpeta (y las intermedias).", inputSchema: { path: z.string() } },
    guarded(async ({ path: p }) => {
      const target = await safe(p);
      await fs.mkdir(target, { recursive: true });
      return text(`Carpeta creada: ${target}`);
    }),
  );

  server.registerTool(
    "move_file",
    {
      description: "Mueve o renombra un archivo o carpeta. No sobrescribe destinos existentes.",
      inputSchema: { source: z.string(), destination: z.string() },
    },
    guarded(async ({ source, destination }) => {
      const from = await safe(source);
      const to = await safe(destination);
      try {
        await fs.access(to);
        throw new Error(`El destino ya existe: ${to}`);
      } catch (err) {
        if ((err as NodeJS.ErrnoException).code !== "ENOENT") throw err;
      }
      await fs.mkdir(path.dirname(to), { recursive: true });
      await fs.rename(from, to);
      return text(`Movido: ${from} -> ${to}`);
    }),
  );

  server.registerTool(
    "get_file_info",
    { description: "Metadatos de un archivo o carpeta.", inputSchema: { path: z.string() } },
    guarded(async ({ path: p }) => json(await files.fileInfo(await safe(p)))),
  );

  server.registerTool(
    "search_files",
    {
      description: "Busca archivos o carpetas por nombre (coincidencia parcial, sin distinguir mayusculas).",
      inputSchema: { path: z.string(), pattern: z.string().min(1), max_results: z.number().int().min(1).max(500).optional() },
    },
    guarded(async ({ path: p, pattern, max_results }) => {
      const found = await files.searchNames(await safe(p), pattern, max_results ?? 100);
      return text(found.join("\n") || "Sin resultados.");
    }),
  );

  server.registerTool(
    "search_content",
    {
      description: "Busca texto dentro de archivos con una expresion regular. Omite binarios, node_modules y .git.",
      inputSchema: { path: z.string(), regex: z.string().min(1), max_results: z.number().int().min(1).max(500).optional() },
    },
    guarded(async ({ path: p, regex, max_results }) => {
      let re: RegExp;
      try {
        re = new RegExp(regex);
      } catch {
        throw new Error(`Expresion regular invalida: ${regex}`);
      }
      const found = await files.searchContent(await safe(p), re, max_results ?? 100);
      return text(found.join("\n") || "Sin resultados.");
    }),
  );

  server.registerTool(
    "start_search",
    {
      description:
        "Inicia una busqueda en segundo plano y devuelve los primeros resultados y un sessionId. searchType=files busca por nombre; content busca dentro de los archivos (regex, o texto exacto con literalSearch). Sigue con get_more_search_results.",
      inputSchema: {
        path: z.string(),
        pattern: z.string().min(1),
        searchType: z.enum(["files", "content"]).optional(),
        filePattern: z.string().optional().describe('Filtra por nombre de archivo, p. ej. "*.ts|*.md"'),
        ignoreCase: z.boolean().optional(),
        literalSearch: z.boolean().optional(),
        includeHidden: z.boolean().optional(),
        maxResults: z.number().int().min(1).max(10000).optional(),
        timeout_ms: z.number().int().min(0).max(30000).optional(),
      },
    },
    guarded(async (a) =>
      json(
        await extras.startSearch(
          {
            root: await safe(a.path),
            pattern: a.pattern,
            searchType: a.searchType ?? "files",
            filePattern: a.filePattern,
            ignoreCase: a.ignoreCase ?? true,
            literalSearch: a.literalSearch ?? false,
            includeHidden: a.includeHidden ?? false,
            maxResults: a.maxResults ?? 1000,
          },
          a.timeout_ms ?? 3000,
        ),
      ),
    ),
  );

  server.registerTool(
    "get_more_search_results",
    {
      description: "Lee resultados de una busqueda iniciada con start_search. offset negativo lee desde el final.",
      inputSchema: {
        sessionId: z.string(),
        offset: z.number().int().optional(),
        length: z.number().int().min(1).max(1000).optional(),
      },
    },
    guarded(async ({ sessionId, offset, length }) => json(extras.moreSearchResults(sessionId, offset ?? 0, length ?? 100))),
  );

  server.registerTool(
    "stop_search",
    { description: "Detiene una busqueda en curso. Sus resultados siguen disponibles.", inputSchema: { sessionId: z.string() } },
    guarded(async ({ sessionId }) => json(extras.stopSearch(sessionId))),
  );

  server.registerTool(
    "list_searches",
    { description: "Lista las busquedas de esta ejecucion del servidor y su estado.", inputSchema: {} },
    guarded(async () => json(extras.listSearches())),
  );

  server.registerTool(
    "get_config",
    { description: "Muestra la configuracion actual del servidor.", inputSchema: {} },
    guarded(async () =>
      json({
        allowedDirectories: policy.allowed,
        deniedPaths: policy.denied,
        processToolsEnabled: processEnabled,
        ...extras.config,
        platform: process.platform,
        version: "0.2.0",
      }),
    ),
  );

  server.registerTool(
    "set_config_value",
    {
      description:
        "Cambia un valor de configuracion hasta que el servidor se reinicie: blockedCommands (lista de comandos), defaultShell (ruta de un shell, o null) o fileReadLineLimit (numero). Las carpetas permitidas solo se cambian con TORTOLERO_ALLOWED_DIRS.",
      inputSchema: {
        key: z.enum(["blockedCommands", "defaultShell", "fileReadLineLimit"]),
        value: z.union([z.string(), z.number().int(), z.array(z.string()), z.null()]),
      },
    },
    guarded(async ({ key, value }) => {
      if (key === "blockedCommands") {
        if (!Array.isArray(value)) throw new Error("blockedCommands debe ser una lista de nombres de comando.");
        extras.config.blockedCommands = value;
      } else if (key === "defaultShell") {
        if (value !== null && typeof value !== "string") throw new Error("defaultShell debe ser una ruta o null.");
        extras.config.defaultShell = value;
      } else {
        if (typeof value !== "number" || value < 1) throw new Error("fileReadLineLimit debe ser un entero positivo.");
        extras.config.fileReadLineLimit = value;
      }
      return json({ [key]: extras.config[key] });
    }),
  );

  server.registerTool(
    "get_recent_tool_calls",
    {
      description: "Historial de llamadas a herramientas de esta ejecucion del servidor (hasta 1000), con argumentos resumidos.",
      inputSchema: { maxResults: z.number().int().min(1).max(1000).optional(), toolName: z.string().optional() },
    },
    guarded(async ({ maxResults, toolName }) => json(extras.recentCalls(maxResults ?? 50, toolName))),
  );

  if (processEnabled) {
    server.registerTool(
      "start_process",
      {
        description:
          "Ejecuta un comando de shell. Devuelve el pid y la salida inicial. Si sigue corriendo, usa read_process_output o interact_with_process. ATENCION: el comando no esta restringido a los directorios permitidos.",
        inputSchema: {
          command: z.string().min(1),
          cwd: z.string().optional(),
          timeout_ms: z.number().int().min(100).max(120000).optional(),
          shell: z.string().optional().describe("Shell a usar, p. ej. /bin/zsh. Por defecto, defaultShell o el del sistema"),
        },
      },
      guarded(async ({ command, cwd, timeout_ms, shell }) => {
        extras.assertCommandAllowed(command);
        const dir = cwd ? await safe(cwd) : policy.allowed[0] ?? process.cwd();
        return json(await procs.run(command, dir, timeout_ms ?? 5000, shell ?? extras.config.defaultShell ?? undefined));
      }),
    );

    server.registerTool(
      "read_process_output",
      {
        description:
          "Lee la salida nueva de un proceso. Con offset o length relee la salida ya producida por lineas, sin consumirla (offset negativo lee desde el final).",
        inputSchema: {
          pid: z.number().int(),
          timeout_ms: z.number().int().min(100).max(120000).optional(),
          offset: z.number().int().optional(),
          length: z.number().int().min(1).optional(),
        },
      },
      guarded(async ({ pid, timeout_ms, offset, length }) =>
        offset !== undefined || length !== undefined
          ? text(procs.readHistory(pid, offset ?? 0, length ?? extras.config.fileReadLineLimit))
          : text((await procs.readOutput(pid, timeout_ms ?? 5000)) || "(sin salida nueva)"),
      ),
    );

    server.registerTool(
      "interact_with_process",
      {
        description: "Envia texto a la entrada estandar de un proceso y devuelve su respuesta. Sin TTY: algunos REPL no muestran prompt.",
        inputSchema: { pid: z.number().int(), input: z.string(), timeout_ms: z.number().int().min(100).max(120000).optional() },
      },
      guarded(async ({ pid, input, timeout_ms }) => text((await procs.sendInput(pid, input, timeout_ms ?? 5000)) || "(sin salida)")),
    );

    server.registerTool(
      "list_processes",
      { description: "Lista los procesos del sistema con pid, CPU, memoria y comando.", inputSchema: {} },
      guarded(async () => text(await extras.listSystemProcesses())),
    );

    server.registerTool(
      "kill_process",
      {
        description: "Termina cualquier proceso del sistema por pid (SIGTERM). Para los iniciados con start_process usa force_terminate.",
        inputSchema: { pid: z.number().int().min(2) },
      },
      guarded(async ({ pid }) => text(extras.killSystemProcess(pid))),
    );

    server.registerTool(
      "force_terminate",
      { description: "Termina un proceso iniciado con start_process.", inputSchema: { pid: z.number().int() } },
      guarded(async ({ pid }) => text(procs.terminate(pid))),
    );

    server.registerTool(
      "list_sessions",
      { description: "Lista los procesos iniciados en esta sesion.", inputSchema: {} },
      guarded(async () => json(procs.listSessions())),
    );
  }

  return server;
}
