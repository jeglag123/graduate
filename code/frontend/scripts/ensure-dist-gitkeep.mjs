import { execFile } from "node:child_process";
import { writeFile } from "node:fs/promises";
import path from "node:path";
import { promisify } from "node:util";
import { fileURLToPath } from "node:url";

const execFileAsync = promisify(execFile);
const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const distDir = path.resolve(scriptDir, "../../web/static/dist");
const repoRoot = path.resolve(scriptDir, "../../..");
const gitkeepRelativePath = "code/web/static/dist/.gitkeep";

let trackedContent = Buffer.from("\n");
try {
  const { stdout } = await execFileAsync(
    "git",
    ["show", `HEAD:${gitkeepRelativePath}`],
    {
      cwd: repoRoot,
      encoding: null,
    },
  );
  trackedContent = Buffer.from(stdout);
} catch {
  // Source archives without Git still need the directory placeholder.
}

await writeFile(path.join(distDir, ".gitkeep"), trackedContent);
