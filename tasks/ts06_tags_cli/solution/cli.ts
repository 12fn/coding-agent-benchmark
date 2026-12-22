import { readFileSync } from "node:fs";
import { summarize } from "./counts.ts";

const args = process.argv.slice(2);
const usage = "Usage: node cli.ts [--min N]";

if (args.length === 1 && args[0] === "--help") {
  process.stdout.write(usage + "\n");
} else {
  let minimum = 1;
  if (args.length > 0) {
    const value = args[1];
    if (args.length !== 2 || args[0] !== "--min" || !/^[0-9]+$/.test(value) ||
        !Number.isSafeInteger(Number(value)) || Number(value) < 1) {
      process.stderr.write(usage + "\n");
      process.exit(2);
    }
    minimum = Number(value);
  }
  const input = readFileSync(0, "utf8");
  process.stdout.write(JSON.stringify(summarize(input, minimum)) + "\n");
}
