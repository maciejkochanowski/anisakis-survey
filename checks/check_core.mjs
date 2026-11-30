/* Runs the statistics of the page (the <script id="core"> block of index.html) on the inputs of
   checks/reference.json and compares them with the scipy and statsmodels values stored there.
   Also checks that the survey data inside the page equal data/market_survey_2020.csv.

   Run from the repository root:  node checks/check_core.mjs
   Writes checks/results.md and exits with code 1 if any check fails. */
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const block = (id) => {
  const m = html.match(new RegExp(`<script id="${id}">([\\s\\S]*?)</script>`));
  if (!m) throw new Error(`index.html has no <script id="${id}">`);
  return m[1];
};
const ctx = vm.createContext({});
vm.runInContext(block("core") + "\nthis.AS = AS;", ctx);
vm.runInContext(block("data") + "\nthis.SURVEY = SURVEY;", ctx);
const { AS, SURVEY } = ctx;
const ref = JSON.parse(fs.readFileSync(path.join(root, "checks", "reference.json"), "utf8"));

const out = [];
let failed = 0;
function check(name, cases, tol, diffs, source) {
  const worst = diffs.length ? Math.max(...diffs) : 0;
  const ok = diffs.every((d) => d <= tol) && diffs.length === cases;
  if (!ok) failed++;
  out.push({ name, cases, worst, tol, ok, source });
}
const d = (a, b) => (a === null || a === Infinity) && (b === null || b === Infinity) ? 0 : Math.abs(a - b);

/* survey data inside the page against the CSV file */
{
  const lines = fs.readFileSync(path.join(root, "data", "market_survey_2020.csv"), "utf8").trim().split(/\r?\n/);
  const parse = (line) => { const o = []; let cur = "", q = false; for (const ch of line) { if (ch === '"') q = !q; else if (ch === "," && !q) { o.push(cur); cur = ""; } else cur += ch; } o.push(cur); return o; };
  const head = parse(lines[0]);
  const csv = lines.slice(1).map((l) => Object.fromEntries(parse(l).map((v, i) => [head[i], v])));
  const same = csv.length === SURVEY.length && csv.every((r, i) => {
    const s = SURVEY[i];
    return +r.id === s.id && r.product === s.product && r.fish === s.fish && r.processing === s.proc && r.form === s.form &&
      r.fishing_area === s.area && r.processing_place === s.place && +r.tested === s.n && +r.positive === s.x;
  });
  check("Survey data in the page equal data/market_survey_2020.csv", csv.length, 0, same ? csv.map(() => 0) : [1], "file comparison");
  const tot = SURVEY.reduce((a, s) => [a[0] + s.n, a[1] + s.x], [0, 0]);
  check("Totals: 29 products, 259 tested, 72 positive (Table 3 of the paper)", 3, 0,
    [Math.abs(SURVEY.length - 29), Math.abs(tot[0] - 259), Math.abs(tot[1] - 72)], "Table 3");
  const gd = [];
  for (const [key, field] of [["processing", "proc"], ["fish", "fish"]]) {
    for (const [g, v] of Object.entries(ref.groups[key])) {
      const mine = SURVEY.filter((s) => s[field] === g).reduce((a, s) => [a[0] + s.x, a[1] + s.n], [0, 0]);
      gd.push(Math.abs(mine[0] - v[0]) + Math.abs(mine[1] - v[1]));
    }
  }
  check("Group totals by processing and by fish", gd.length, 0, gd, "sum in Python");
}

check("Exact (Clopper-Pearson) 95% interval", ref.cp.length * 2, 1e-9,
  ref.cp.flatMap((c) => { const ci = AS.cp(c.x, c.n); return [d(ci[0], c.ci[0]), d(ci[1], c.ci[1])]; }), "scipy.stats.binomtest().proportion_ci(method='exact')");
check("Exact interval at 90%", ref.cp90.length * 2, 1e-9,
  ref.cp90.flatMap((c) => { const ci = AS.cp(c.x, c.n, 0.90); return [d(ci[0], c.ci[0]), d(ci[1], c.ci[1])]; }), "scipy");
check("Wilson score interval", ref.wilson.length * 2, 1e-9,
  ref.wilson.flatMap((c) => { const ci = AS.wilson(c.x, c.n); return [d(ci[0], c.ci[0]), d(ci[1], c.ci[1])]; }), "statsmodels proportion_confint(method='wilson')");
check("Newcombe interval for a difference of two shares", ref.newcombe.length * 2, 1e-9,
  ref.newcombe.flatMap((c) => { const ci = AS.newcombe(...c.t); return [d(ci[0], c.ci[0]), d(ci[1], c.ci[1])]; }), "statsmodels confint_proportions_2indep(method='newcomb')");
check("Fisher's exact test, two-sided", ref.fisher.length, 1e-9,
  ref.fisher.map((c) => d(AS.fisher(...c.t), c.p)), "scipy.stats.fisher_exact");
check("Exact binomial test, two-sided", ref.binomtest.length, 1e-9,
  ref.binomtest.map((c) => d(AS.binomTest(c.x, c.n, c.p0), c.p)), "scipy.stats.binomtest");
check("Binomial upper tail P(X >= x)", ref.tail.length, 1e-10,
  ref.tail.map((c) => d(AS.binomTailGE(c.x, c.n, c.p), c.v)), "scipy.stats.binom.sf");
check("Holm adjustment", ref.holm.reduce((a, c) => a + c.p.length, 0), 1e-12,
  ref.holm.flatMap((c) => AS.holm(c.p).map((v, i) => d(v, c.adj[i]))), "statsmodels multipletests(method='holm')");
check("Larvae per kg (most probable number) with limits", ref.mpn.length * 3, 1e-7,
  ref.mpn.flatMap((c) => { const m = AS.mpn(c.x, c.n, c.m); return [d(m.est, c.v.est), d(m.lo, c.v.lo), d(m.hi, c.v.hi)]; }), "scipy beta quantiles, log transform");
check("Units needed to find at least one positive", ref.ndetect.length, 0,
  ref.ndetect.map((c) => d(AS.nDetect(c.p, c.se, c.conf), c.n)), "direct search in Python");
check("Upper limit of the share when every unit is negative", ref.upper_all_negative.length, 1e-10,
  ref.upper_all_negative.map((c) => d(AS.shareUpperAllNegative(c.n, c.conf, c.se), c.v)), "scipy.stats.beta.ppf");
check("Expected half-width of the exact interval", ref.ehw.length, 1e-9,
  ref.ehw.map((c) => d(AS.expHalfWidth(c.n, c.p), c.v)), "full sum over all outcomes, scipy");
check("Units needed for a given precision", ref.nestimate.length, 0,
  ref.nestimate.map((c) => d(AS.nEstimate(c.p, c.d), c.n)), "search over every n to 800, scipy");
check("Power against a fixed earlier result", ref.power.length, 1e-9,
  ref.power.map((c) => d(AS.powerVsFixed(c.x0, c.n0, c.n1, c.p1, 0.05), c.v)), "enumeration of every outcome, scipy.stats.fisher_exact");
check("Units needed to show a difference from an earlier result", ref.ncompare.length, 0,
  ref.ncompare.map((c) => d(AS.nCompare(c.x0, c.n0, c.p1, 0.05, c.target, c.nmax).n, c.n)), "enumeration for every n to 250, scipy");

const fmt = (v) => (v === 0 ? "0" : v.toExponential(1));
const md = ["# Checks of the statistics", "",
  "Every function of the page was run on the inputs of `checks/reference.json` and compared with values computed",
  "independently in Python (`checks/reference.py`: scipy " + "and statsmodels). Largest absolute difference per check:", "",
  "| Check | Compared values | Largest difference | Allowed | Result | Reference |", "| --- | ---: | ---: | ---: | --- | --- |",
  ...out.map((o) => `| ${o.name} | ${o.cases} | ${fmt(o.worst)} | ${fmt(o.tol)} | ${o.ok ? "pass" : "FAIL"} | ${o.source} |`), "",
  `${out.length - failed} of ${out.length} checks passed.`, ""].join("\n");
fs.writeFileSync(path.join(root, "checks", "results.md"), md);
console.log(md);
process.exit(failed ? 1 : 0);
