import { readFileSync } from "node:fs";
import { summarize } from "./counts.ts";

const input = readFileSync(0, "utf8");
process.stdout.write(JSON.stringify(summarize(input, 1)) + "\n");
