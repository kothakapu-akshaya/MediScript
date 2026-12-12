#!/usr/bin/env node
/**
 * Tesseract 5 (WASM via tesseract.js) baseline for synthetic line fixtures.
 * Usage: node tesseract_worker.js <fixtures-dir> <output.json>
 */
const fs = require("fs");
const path = require("path");
const { createWorker } = require("tesseract.js");

function editDistance(a, b) {
  if (a.length < b.length) [a, b] = [b, a];
  let previous = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i += 1) {
    const current = [i];
    for (let j = 1; j <= b.length; j += 1) {
      current.push(Math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)));
    }
    previous = current;
  }
  return previous[b.length];
}

const normalize = (text) => text.toLowerCase().trim().split(/\s+/).filter(Boolean).join(" ");

function cer(reference, hypothesis) {
  const ref = normalize(reference);
  const hyp = normalize(hypothesis);
  if (!ref) return hyp ? 1 : 0;
  return editDistance(ref, hyp) / ref.length;
}

function wer(reference, hypothesis) {
  const ref = normalize(reference).split(" ").filter(Boolean);
  const hyp = normalize(hypothesis).split(" ").filter(Boolean);
  if (!ref.length) return hyp.length ? 1 : 0;
  return editDistance(ref, hyp) / ref.length;
}

(async () => {
  const fixtures = process.argv[2];
  const out = process.argv[3];
  if (!fixtures || !out) throw new Error("usage: node tesseract_worker.js <fixtures-dir> <output.json>");

  const records = JSON.parse(fs.readFileSync(path.join(fixtures, "ground_truth.json"), "utf8"));
  const worker = await createWorker("eng");
  await worker.setParameters({ tessedit_pageseg_mode: "7", preserve_interword_spaces: "1" });

  const rows = [];
  for (const record of records) {
    const start = process.hrtime.bigint();
    const { data } = await worker.recognize(path.join(fixtures, record.image));
    const seconds = Number(process.hrtime.bigint() - start) / 1e9;
    const hypothesis = data.text.trim();
    rows.push({
      image: record.image,
      reference: record.text,
      hypothesis,
      cer: Number(cer(record.text, hypothesis).toFixed(4)),
      wer: Number(wer(record.text, hypothesis).toFixed(4)),
      seconds: Number(seconds.toFixed(4)),
    });
    console.log(`${record.image}: ${JSON.stringify(hypothesis)} (${seconds.toFixed(2)}s)`);
  }
  await worker.terminate();

  const count = rows.length;
  const summary = {
    backend: "tesseract5-wasm",
    samples: count,
    mean_cer: Number((rows.reduce((s, r) => s + r.cer, 0) / count).toFixed(4)),
    mean_wer: Number((rows.reduce((s, r) => s + r.wer, 0) / count).toFixed(4)),
    mean_seconds: Number((rows.reduce((s, r) => s + r.seconds, 0) / count).toFixed(4)),
    total_seconds: Number(rows.reduce((s, r) => s + r.seconds, 0).toFixed(4)),
    peak_rss_mb: Number((process.resourceUsage().maxRSS / 1024).toFixed(1)),
    rows,
  };
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, JSON.stringify(summary, null, 2) + "\n");
  console.log(JSON.stringify({ ...summary, rows: undefined }, null, 2));
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
