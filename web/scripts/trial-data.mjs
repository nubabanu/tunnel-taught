// Writes src/data/trial.json from the run logs of the trial: for every designer the best run that counted.
// The referee's scores of the same shapes come from scripts/score_trial.py.
// usage: node scripts/trial-data.mjs <folder with the .jsonl run logs> <trial_official.json>
import fs from "node:fs";
import path from "node:path";

const DESIGNERS = [
  ["designer-fable", "Claude Fable"],
  ["designer-opus", "Claude Opus"],
  ["designer-sonnet", "Claude Sonnet"],
  ["designer-haiku", "Claude Haiku"],
  ["random-search", "Random search"],
];

// Drag of the cargo alone, from the referee. tests/slow checks that the page's solver agrees.
const BARE_CARGO_DRAG = 1.558;

const note = judge => "Trial of 5 December 2026. One attempt per designer, eight tunnel runs each, the best run counts. Random search draws eight noses and tails by chance. Reynolds number 100. \"Here\" is the quick tunnel of this page: 12 cells per cargo diameter and one position of the body on the grid. \"Official\" is the referee: " + judge.cells + " cells per diameter, curved walls, the mean of " + judge.positions.length + " positions on the grid, and after the ± sign half the spread between them. With one attempt each this compares six shapes, not six designers.";

const [runsDir, officialFile] = process.argv.slice(2);
if (!runsDir || !officialFile) {
  console.error("usage: node scripts/trial-data.mjs <folder with the .jsonl run logs> <trial_official.json>");
  process.exit(1);
}

function bestRun(id) {
  const file = path.join(runsDir, id + ".jsonl");
  if (!fs.existsSync(file)) return null;
  const counted = fs.readFileSync(file, "utf8").trim().split("\n")
    .map(line => JSON.parse(line))
    .filter(run => run.ok && run.counted);
  return counted.length ? counted.reduce((best, run) => (run.drag < best.drag ? run : best)) : null;
}

const referee = JSON.parse(fs.readFileSync(officialFile, "utf8"));

function official(id) {
  const score = referee.entries[id];
  if (!score) throw new Error("the referee has no score for " + id);
  return { drag: score.drag, spread: score.spread };
}

const entries = [{ id: "cargo", name: "Bare cargo", drag: BARE_CARGO_DRAG, official: official("cargo"), points: null }];
for (const [id, name] of DESIGNERS) {
  const best = bestRun(id);
  if (best) entries.push({ id, name, drag: best.drag, official: official(id), points: best.points });
}

// One entry per line keeps the file readable and its diffs small.
const json = [
  "{",
  '  "note": ' + JSON.stringify(note(referee.judge)) + ",",
  '  "entries": [',
  entries.map(entry => "    " + JSON.stringify(entry)).join(",\n"),
  "  ]",
  "}",
  "",
].join("\n");

const target = path.join(import.meta.dirname, "..", "src", "data", "trial.json");
fs.mkdirSync(path.dirname(target), { recursive: true });
fs.writeFileSync(target, json);
console.log(entries.map(entry => entry.name + " " + entry.drag).join(" | "));
