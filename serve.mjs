// Tiny static server for local play: node serve.mjs [port]
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL(".", import.meta.url));
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
export function serve(port = 8080) {
  return new Promise((ok) => {
    const s = createServer(async (q, r) => {
      const path = normalize(decodeURIComponent(new URL(q.url, "http://x").pathname)).replace(/\/$/, "/index.html");
      try { const b = await readFile(join(root, path)); r.writeHead(200, { "content-type": types[extname(path)] ?? "application/octet-stream", "cache-control": "no-store" }); r.end(b); }
      catch { r.writeHead(404); r.end("Not found"); }
    }).listen(port, "127.0.0.1", () => ok(s));
  });
}
if (process.argv[1] === fileURLToPath(import.meta.url)) { const p = +(process.argv[2] ?? 8080); await serve(p); console.log(`http://localhost:${p}`); }
