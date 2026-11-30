import { execFile } from "node:child_process";
import { promises as fs } from "node:fs";
import path from "node:path";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const SKIP_DIRS = new Set(["node_modules", ".git", "dist", ".next", "__pycache__"]);
const MAX_SEARCH_FILE_BYTES = 2 * 1024 * 1024;

// ---------- configuracion en memoria (compartida por todas las sesiones) ----------

export interface RuntimeConfig {
  blockedCommands: string[];
  defaultShell: string | null;
  fileReadLineLimit: number;
}

export const config: RuntimeConfig = {
  blockedCommands: [
    "mkfs", "fdisk", "dd", "mount", "umount", "sudo", "su", "passwd", "adduser", "useradd",
    "usermod", "groupadd", "chsh", "visudo", "shutdown", "reboot", "halt", "poweroff", "init",
    "iptables", "diskutil",
  ],
  defaultShell: null,
  fileReadLineLimit: 1000,
};

/** Nombres de comando que aparecen al inicio de cada tramo de una linea de shell. */
function commandNames(commandLine: string): string[] {
  return commandLine
    .split(/&&|\|\||[;|\n&]|\$\(|`/)
    .map((part) => {
      const tokens = part.trim().split(/\s+/).filter((t) => !/^[A-Za-z_][A-Za-z0-9_]*=/.test(t));
      return path.basename(tokens[0] ?? "");
    })
    .filter(Boolean);
}

export function assertCommandAllowed(commandLine: string): void {
  const blocked = commandNames(commandLine).find((name) => config.blockedCommands.includes(name));
  if (blocked) {
    throw new Error(
      `Comando bloqueado por configuracion: ${blocked}. Revisa blockedCommands con get_config o cambialo con set_config_value.`,
    );
  }
}

// ---------- historial de llamadas ----------

interface ToolCall {
  timestamp: string;
  tool: string;
  args: unknown;
  isError: boolean;
  duration_ms: number;
}

const MAX_CALLS = 1000;
const calls: ToolCall[] = [];

function shorten(value: unknown): unknown {
  if (typeof value === "string") return value.length > 200 ? `${value.slice(0, 200)}... (${value.length} caracteres)` : value;
  if (Array.isArray(value)) return value.slice(0, 20).map(shorten);
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, shorten(v)]));
  }
  return value;
}

export function recordCall(tool: string, args: unknown, isError: boolean, durationMs: number): void {
  calls.push({ timestamp: new Date().toISOString(), tool, args: shorten(args), isError, duration_ms: durationMs });
  if (calls.length > MAX_CALLS) calls.splice(0, calls.length - MAX_CALLS);
}

export function recentCalls(maxResults: number, tool?: string): ToolCall[] {
  const filtered = tool ? calls.filter((c) => c.tool === tool) : calls;
  return filtered.slice(-maxResults);
}

// ---------- busquedas por sesion ----------

export interface SearchOptions {
  root: string;
  pattern: string;
  searchType: "files" | "content";
  filePattern?: string;
  ignoreCase: boolean;
  literalSearch: boolean;
  includeHidden: boolean;
  maxResults: number;
}

interface SearchSession {
  id: string;
  options: SearchOptions;
  results: string[];
  done: boolean;
  cancelled: boolean;
  error: string | null;
  startedAt: number;
  finishedAt: number | null;
}

const searches = new Map<string, SearchSession>();
let searchCounter = 0;
const MAX_KEPT_SEARCHES = 50;

const escapeRegex = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Convierte un patron tipo "*.ts|*.md" en una funcion que filtra nombres de archivo. */
function nameFilter(filePattern: string | undefined): (name: string) => boolean {
  if (!filePattern) return () => true;
  const regexes = filePattern
    .split("|")
    .map((p) => p.trim())
    .filter(Boolean)
    .map((p) => new RegExp(`^${escapeRegex(p).replace(/\\\*/g, ".*").replace(/\\\?/g, ".")}$`, "i"));
  return (name) => regexes.some((r) => r.test(name));
}

async function isBinary(file: string): Promise<boolean> {
  const handle = await fs.open(file, "r");
  try {
    const buf = Buffer.alloc(4096);
    const { bytesRead } = await handle.read(buf, 0, buf.length, 0);
    return buf.subarray(0, bytesRead).includes(0);
  } finally {
    await handle.close();
  }
}

async function runSearch(session: SearchSession): Promise<void> {
  const { options } = session;
  const flags = options.ignoreCase ? "i" : "";
  const contentRegex =
    options.searchType === "content"
      ? new RegExp(options.literalSearch ? escapeRegex(options.pattern) : options.pattern, flags)
      : null;
  const needle = options.ignoreCase ? options.pattern.toLowerCase() : options.pattern;
  const matchesFile = nameFilter(options.filePattern);
  const full = () => session.results.length >= options.maxResults;
  let visited = 0;

  async function walk(dir: string): Promise<void> {
    if (session.cancelled || full()) return;
    let entries;
    try {
      entries = await fs.readdir(dir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (session.cancelled || full()) return;
      if (!options.includeHidden && entry.name.startsWith(".")) continue;
      if (++visited % 200 === 0) await new Promise((r) => setImmediate(r));
      const fullPath = path.join(dir, entry.name);
      if (options.searchType === "files") {
        const name = options.ignoreCase ? entry.name.toLowerCase() : entry.name;
        if (name.includes(needle) && (entry.isDirectory() || matchesFile(entry.name))) session.results.push(fullPath);
      } else if (entry.isFile() && matchesFile(entry.name) && contentRegex) {
        try {
          const stat = await fs.stat(fullPath);
          if (stat.size <= MAX_SEARCH_FILE_BYTES && !(await isBinary(fullPath))) {
            const lines = (await fs.readFile(fullPath, "utf8")).split("\n");
            for (let i = 0; i < lines.length && !full(); i++) {
              const line = lines[i] ?? "";
              if (contentRegex.test(line)) session.results.push(`${fullPath}:${i + 1}: ${line.trim().slice(0, 200)}`);
            }
          }
        } catch {
          // archivo ilegible: se omite
        }
      }
      if (entry.isDirectory() && !SKIP_DIRS.has(entry.name)) await walk(fullPath);
    }
  }

  try {
    await walk(options.root);
  } catch (err) {
    session.error = err instanceof Error ? err.message : String(err);
  } finally {
    session.done = true;
    session.finishedAt = Date.now();
  }
}

function getSearch(id: string): SearchSession {
  const s = searches.get(id);
  if (!s) throw new Error(`No hay busqueda con id ${id}. Usa list_searches.`);
  return s;
}

function describe(session: SearchSession) {
  return {
    sessionId: session.id,
    searchType: session.options.searchType,
    pattern: session.options.pattern,
    path: session.options.root,
    status: session.cancelled ? "cancelada" : session.done ? "terminada" : "en curso",
    totalResults: session.results.length,
    runtime_ms: (session.finishedAt ?? Date.now()) - session.startedAt,
    ...(session.error ? { error: session.error } : {}),
  };
}

export async function startSearch(options: SearchOptions, waitMs: number) {
  if (options.searchType === "content" && !options.literalSearch) {
    try {
      new RegExp(options.pattern);
    } catch {
      throw new Error(`Expresion regular invalida: ${options.pattern}. Usa literalSearch=true para texto exacto.`);
    }
  }
  const session: SearchSession = {
    id: `busqueda_${++searchCounter}_${Date.now()}`,
    options,
    results: [],
    done: false,
    cancelled: false,
    error: null,
    startedAt: Date.now(),
    finishedAt: null,
  };
  searches.set(session.id, session);
  if (searches.size > MAX_KEPT_SEARCHES) {
    for (const [id, s] of searches) {
      if (searches.size <= MAX_KEPT_SEARCHES) break;
      if (s.done) searches.delete(id);
    }
  }
  void runSearch(session);
  const deadline = Date.now() + waitMs;
  while (!session.done && Date.now() < deadline) await new Promise((r) => setTimeout(r, 25));
  return { ...describe(session), results: session.results.slice(0, 100) };
}

export function moreSearchResults(id: string, offset: number, length: number) {
  const session = getSearch(id);
  const total = session.results.length;
  const start = offset < 0 ? Math.max(0, total + offset) : Math.min(offset, total);
  const results = session.results.slice(start, start + length);
  return { ...describe(session), offset: start, returned: results.length, results };
}

export function stopSearch(id: string) {
  const session = getSearch(id);
  session.cancelled = true;
  return describe(session);
}

export function listSearches() {
  return [...searches.values()].map(describe);
}

// ---------- procesos del sistema ----------

export async function listSystemProcesses(): Promise<string> {
  if (process.platform === "win32") {
    const { stdout } = await execFileAsync("tasklist", [], { maxBuffer: 8 * 1024 * 1024 });
    return stdout;
  }
  const { stdout } = await execFileAsync("ps", ["-axo", "pid,pcpu,pmem,comm"], { maxBuffer: 8 * 1024 * 1024 });
  return stdout;
}

export function killSystemProcess(pid: number): string {
  if (pid === process.pid) throw new Error("No se puede terminar el propio servidor.");
  process.kill(pid, "SIGTERM");
  return `Senal SIGTERM enviada al pid ${pid}.`;
}
