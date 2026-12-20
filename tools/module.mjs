import { spawnSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
const [name, cmd, ...args] = process.argv.slice(2);
if (!/^[a-z]+$/.test(name) || !cmd)
  throw Error("npm run module -- legend build");
const cwd = ["apps", "packages", "domains"]
  .map((p) => p + "/rocksoul-" + name)
  .find((p) => existsSync(p + "/package.json"));
if (!cwd) throw Error("Unknown module");
const meta = JSON.parse(readFileSync(cwd + "/package.json", "utf8"));
const manager = meta.packageManager || "npm";
const argv = cmd === "install" ? ["install", ...args] : ["run", cmd, ...args];
const result = spawnSync(
  manager.includes("@") ? "corepack" : "npm",
  manager.includes("@") ? [manager, ...argv] : argv,
  { cwd, stdio: "inherit", env: process.env },
);
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
