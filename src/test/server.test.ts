import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, symlinkSync, writeFileSync } from "node:fs";
import { createServer as createHttpServer } from "node:http";
import type { AddressInfo } from "node:net";
import os from "node:os";
import path from "node:path";
import { after, before, describe, it } from "node:test";
import { fileURLToPath } from "node:url";

const entry = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "index.js");
const root = mkdtempSync(path.join(os.tmpdir(), "tortolero-test-"));
const outside = mkdtempSync(path.join(os.tmpdir(), "tortolero-outside-"));
let client: Client;

async function call(name: string, args: Record<string, unknown>) {
  const res = (await client.callTool({ name, arguments: args })) as {
    isError?: boolean;
    content: { type: string; text: string }[];
  };
  return { isError: res.isError === true, text: res.content[0]?.text ?? "" };
}

before(async () => {
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [entry],
    env: { ...process.env, TORTOLERO_ALLOWED_DIRS: root } as Record<string, string>,
  });
  client = new Client({ name: "test", version: "0.0.0" });
  await client.connect(transport);
});

after(async () => {
  await client.close();
});

describe("archivos", () => {
  it("escribe, lee y edita", async () => {
    const file = path.join(root, "a", "nota.txt");
    assert.equal((await call("write_file", { path: file, content: "uno\ndos\ntres" })).isError, false);
    assert.equal((await call("read_file", { path: file })).text, "uno\ndos\ntres");
    assert.match((await call("read_file", { path: file, offset: 1, length: 1 })).text, /dos$/);
    assert.equal((await call("edit_block", { path: file, old_string: "dos", new_string: "DOS" })).isError, false);
    assert.equal((await call("read_file", { path: file })).text, "uno\nDOS\ntres");
  });

  it("edit_block falla si hay coincidencias ambiguas", async () => {
    const file = path.join(root, "dup.txt");
    writeFileSync(file, "x x");
    const res = await call("edit_block", { path: file, old_string: "x", new_string: "y" });
    assert.equal(res.isError, true);
    assert.match(res.text, /2 coincidencias|hay 2/);
  });

  it("busca por nombre y por contenido", async () => {
    mkdirSync(path.join(root, "src"));
    writeFileSync(path.join(root, "src", "hola.ts"), "const saludo = 'hola mundo';\n");
    assert.match((await call("search_files", { path: root, pattern: "HOLA" })).text, /hola\.ts/);
    assert.match((await call("search_content", { path: root, regex: "saludo\\s*=" })).text, /hola\.ts:1:/);
  });

  it("move_file no sobrescribe", async () => {
    writeFileSync(path.join(root, "m1.txt"), "1");
    writeFileSync(path.join(root, "m2.txt"), "2");
    const res = await call("move_file", { source: path.join(root, "m1.txt"), destination: path.join(root, "m2.txt") });
    assert.equal(res.isError, true);
  });
});

describe("seguridad de rutas", () => {
  it("rechaza rutas fuera de los directorios permitidos", async () => {
    const res = await call("read_file", { path: path.join(outside, "x.txt") });
    assert.equal(res.isError, true);
    assert.match(res.text, /fuera de los directorios permitidos/);
  });

  it("rechaza escapar con ..", async () => {
    const res = await call("read_file", { path: path.join(root, "..", path.basename(outside), "x.txt") });
    assert.equal(res.isError, true);
  });

  it("rechaza symlinks que apuntan fuera", async () => {
    writeFileSync(path.join(outside, "secreto.txt"), "secreto");
    symlinkSync(outside, path.join(root, "enlace"));
    const res = await call("read_file", { path: path.join(root, "enlace", "secreto.txt") });
    assert.equal(res.isError, true);
  });

  it("no escribe fuera de los directorios permitidos", async () => {
    const res = await call("write_file", { path: path.join(outside, "nuevo.txt"), content: "x" });
    assert.equal(res.isError, true);
  });
});

describe("procesos", () => {
  it("ejecuta un comando y devuelve su salida", async () => {
    const res = await call("start_process", { command: "echo hola-proceso", cwd: root });
    assert.match(res.text, /hola-proceso/);
    assert.match(res.text, /proceso terminado: codigo=0/);
  });

  it("interactua con un proceso en ejecucion y lo termina", async () => {
    const started = JSON.parse((await call("start_process", { command: "cat", cwd: root, timeout_ms: 300 })).text) as { pid: number };
    const echo = await call("interact_with_process", { pid: started.pid, input: "ping" });
    assert.match(echo.text, /ping/);
    assert.equal((await call("force_terminate", { pid: started.pid })).isError, false);
    const out = await call("read_process_output", { pid: started.pid, timeout_ms: 2000 });
    assert.match(out.text, /proceso terminado/);
  });

  it("falla con un pid inexistente", async () => {
    assert.equal((await call("read_process_output", { pid: 999999 })).isError, true);
  });
});

describe("paridad con Desktop Commander", () => {
  const raw = async (name: string, args: Record<string, unknown>) =>
    (await client.callTool({ name, arguments: args })) as {
      isError?: boolean;
      content: { type: string; text?: string; data?: string; mimeType?: string }[];
    };

  it("read_file lee desde el final con offset negativo", async () => {
    const file = path.join(root, "cola.txt");
    writeFileSync(file, "a\nb\nc\nd");
    assert.equal((await call("read_file", { path: file, offset: -2 })).text, "[lineas 3-4 de 4]\nc\nd");
  });

  it("read_file lee archivos de mas de 2 MB por tramos", async () => {
    const file = path.join(root, "grande.txt");
    writeFileSync(file, Array.from({ length: 300000 }, (_, i) => `linea ${i + 1}`).join("\n"));
    assert.equal((await call("read_file", { path: file, offset: 10, length: 2 })).text, "[lineas 11-12 de 300000]\nlinea 11\nlinea 12");
    assert.match((await call("read_file", { path: file, offset: -1 })).text, /linea 300000$/);
  });

  it("read_file devuelve imagenes como imagen", async () => {
    const file = path.join(root, "pixel.png");
    const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==", "base64");
    writeFileSync(file, png);
    const res = await raw("read_file", { path: file });
    assert.equal(res.content[0]?.type, "image");
    assert.equal(res.content[0]?.mimeType, "image/png");
    assert.equal(res.content[0]?.data, png.toString("base64"));
  });

  it("read_file lee una URL", async () => {
    const http = createHttpServer((_req, res) => res.end("hola desde url"));
    await new Promise<void>((r) => http.listen(0, "127.0.0.1", r));
    try {
      const { port } = http.address() as AddressInfo;
      assert.equal((await call("read_file", { path: `http://127.0.0.1:${port}/x` })).text, "hola desde url");
    } finally {
      http.close();
    }
  });

  it("read_multiple_files sigue aunque un archivo falle", async () => {
    writeFileSync(path.join(root, "m-ok.txt"), "contenido ok");
    const res = await raw("read_multiple_files", { paths: [path.join(root, "m-ok.txt"), path.join(outside, "no.txt")] });
    assert.notEqual(res.isError, true);
    assert.match(res.content[0]?.text ?? "", /m-ok\.txt ===\ncontenido ok/);
    assert.match(res.content[1]?.text ?? "", /ERROR: .*fuera de los directorios permitidos/);
  });

  it("busca por sesion: nombres, contenido, paginacion y parada", async () => {
    mkdirSync(path.join(root, "busq"));
    for (let i = 0; i < 5; i++) writeFileSync(path.join(root, "busq", `aguja-${i}.md`), `texto (especial) ${i}\n`);
    writeFileSync(path.join(root, "busq", "aguja.log"), "texto (especial) log\n");

    const byName = JSON.parse((await call("start_search", { path: path.join(root, "busq"), pattern: "AGUJA", filePattern: "*.md" })).text);
    assert.equal(byName.status, "terminada");
    assert.equal(byName.totalResults, 5);

    const byContent = JSON.parse(
      (await call("start_search", { path: path.join(root, "busq"), pattern: "(especial)", searchType: "content", literalSearch: true })).text,
    );
    assert.equal(byContent.totalResults, 6);
    assert.match(byContent.results[0], /:1: texto \(especial\)/);

    const page = JSON.parse((await call("get_more_search_results", { sessionId: byName.sessionId, offset: 3, length: 10 })).text);
    assert.equal(page.returned, 2);
    assert.equal(JSON.parse((await call("stop_search", { sessionId: byName.sessionId })).text).sessionId, byName.sessionId);
    assert.match((await call("list_searches", {})).text, new RegExp(byContent.sessionId));
    assert.equal((await call("get_more_search_results", { sessionId: "no-existe" })).isError, true);
    assert.equal((await call("start_search", { path: outside, pattern: "x" })).isError, true);
    assert.equal((await call("start_search", { path: root, pattern: "(", searchType: "content" })).isError, true);
  });

  it("get_config y set_config_value cambian el limite de lectura", async () => {
    const cfg = JSON.parse((await call("get_config", {})).text);
    assert.equal(cfg.fileReadLineLimit, 1000);
    assert.ok(cfg.blockedCommands.includes("sudo"));
    const file = path.join(root, "limite.txt");
    writeFileSync(file, "1\n2\n3\n4");
    assert.equal((await call("set_config_value", { key: "fileReadLineLimit", value: 2 })).isError, false);
    assert.equal((await call("read_file", { path: file })).text, "[lineas 1-2 de 4]\n1\n2");
    assert.equal((await call("set_config_value", { key: "fileReadLineLimit", value: 1000 })).isError, false);
    assert.equal((await call("set_config_value", { key: "fileReadLineLimit", value: "muchas" })).isError, true);
  });

  it("start_process rechaza comandos bloqueados hasta que se desbloquean", async () => {
    const blocked = await call("start_process", { command: "echo antes && sudo -n true", cwd: root });
    assert.equal(blocked.isError, true);
    assert.match(blocked.text, /bloqueado por configuracion: sudo/);
    assert.equal((await call("start_process", { command: "echo sudoku", cwd: root })).isError, false);
    const cfg = JSON.parse((await call("get_config", {})).text);
    await call("set_config_value", { key: "blockedCommands", value: ["echo"] });
    assert.equal((await call("start_process", { command: "echo hola", cwd: root })).isError, true);
    await call("set_config_value", { key: "blockedCommands", value: cfg.blockedCommands });
    assert.equal((await call("start_process", { command: "echo hola", cwd: root })).isError, false);
  });

  it("read_process_output relee la salida por lineas", async () => {
    const started = JSON.parse((await call("start_process", { command: "printf 'uno\\ndos\\ntres\\n'", cwd: root })).text) as { pid: number };
    const again = await call("read_process_output", { pid: started.pid, offset: 1, length: 1 });
    assert.match(again.text, /^\[lineas 2-2 de 4; proceso terminado: codigo=0[^\]]*\]\ndos$/);
  });

  it("list_processes y kill_process actuan sobre procesos del sistema", async () => {
    const started = JSON.parse((await call("start_process", { command: "exec sleep 30", cwd: root, timeout_ms: 300 })).text) as { pid: number };
    assert.match((await call("list_processes", {})).text, new RegExp(`\\b${started.pid}\\b`));
    assert.equal((await call("kill_process", { pid: started.pid })).isError, false);
    assert.match((await call("read_process_output", { pid: started.pid, timeout_ms: 3000 })).text, /proceso terminado/);
    assert.equal((await call("kill_process", { pid: 99999999 })).isError, true);
  });

  it("get_recent_tool_calls registra llamadas y errores", async () => {
    await call("read_file", { path: path.join(outside, "x.txt") });
    const calls = JSON.parse((await call("get_recent_tool_calls", { toolName: "read_file", maxResults: 1 })).text);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].tool, "read_file");
    assert.equal(calls[0].isError, true);
  });
});
