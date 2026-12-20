import {
  loadCases,
  summarizeCase,
} from "../../domains/rocksoul-correlation/src/runtime.mjs";
import { snapshotFor } from "../../domains/rocksoul-jizz/src/analytics.mjs";
import { readFile, readdir, writeFile } from "node:fs/promises";
const result = {};
for (const item of await loadCases()) {
  result["RELATIONSHIP:" + item.case_id] = summarizeCase(item);
}
const root = new URL("../../domains/rocksoul-jizz/data/live/", import.meta.url);
for (const file of await readdir(root)) {
  if (!file.endsWith(".json")) continue;
  const data = JSON.parse(await readFile(new URL(file, root), "utf8"));
  result["PERSPECTIVE:" + data.phenomenon.id] = snapshotFor(
    data,
    new Date().toISOString(),
  );
}
await writeFile(
  new URL("analysis.json", import.meta.url),
  JSON.stringify(result),
);
