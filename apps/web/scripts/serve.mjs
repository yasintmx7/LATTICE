import { createServer } from "node:http";
import { readFile, stat } from "node:fs/promises";
import { resolve, extname, sep } from "node:path";

// Local review server for the exported frontend. No APIs, uploads, proxying or credentials.
const root = resolve("out");
const port = Number(process.env.PORT || 3000);
const mime = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".txt": "text/plain", ".woff2": "font/woff2", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".ico": "image/x-icon" };
const server = createServer(async (request, response) => {
  if (request.method !== "GET" && request.method !== "HEAD") { response.writeHead(405); response.end(); return; }
  try {
    const pathname = decodeURIComponent(new URL(request.url || "/", "http://127.0.0.1").pathname);
    const route = pathname === "/" ? "/index.html" : extname(pathname) ? pathname : `${pathname.replace(/\/$/, "")}.html`;
    const target = resolve(root, `.${route}`);
    if (!target.startsWith(`${root}${sep}`)) { response.writeHead(403); response.end(); return; }
    const info = await stat(target);
    if (!info.isFile()) throw new Error("Not a file");
    response.writeHead(200, { "Content-Type": mime[extname(target)] || "application/octet-stream", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-cache" });
    response.end(request.method === "HEAD" ? undefined : await readFile(target));
  } catch { response.writeHead(404, { "Content-Type": "text/plain" }); response.end("Not found"); }
});
server.listen(port, "127.0.0.1", () => console.log(`Lattice static preview: http://127.0.0.1:${port}`));
