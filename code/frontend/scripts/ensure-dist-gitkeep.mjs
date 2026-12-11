import { writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const distDir = path.resolve(scriptDir, "../../web/static/dist");

await writeFile(path.join(distDir, ".gitkeep"), "\n", "utf8");
