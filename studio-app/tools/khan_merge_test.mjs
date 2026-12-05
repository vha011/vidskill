import { build } from "esbuild";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

await build({
  entryPoints: ["src/data/catalog.ts"],
  bundle: true,
  format: "esm",
  outfile: "tools/.khan-catalog.bundle.mjs",
  logLevel: "silent",
});
const cat = await import(pathToFileURL("tools/.khan-catalog.bundle.mjs").href);
const v9 = JSON.parse(
  readFileSync("../../vidskill-deploy/showreel-github-20261204/showreels-payload-v9.json", "utf8"),
);
const base = "https://example.invalid";
let fails = 0;
const chk = (cond, msg) => {
  console.log((cond ? "PASS " : "FAIL ") + msg);
  if (!cond) fails++;
};

const merged = cat.mergeServerPresets(v9.presets, base);
chk(merged.length === 20, `merged count = ${merged.length} (expect 20)`);
const v9ById = new Map(v9.presets.map((p) => [p.id, p]));
const withdrawn = ["explained-fdi-timeline", "explained-data-finance", "explained-investigative", "explained-gym-business"];
for (const w of withdrawn) chk(!merged.some((p) => p.id === w), `withdrawn absent: ${w}`);
for (const p of merged) {
  const g = v9ById.get(p.id);
  if (!g) { chk(false, `merged has unknown preset ${p.id}`); continue; }
  const thOk = (p.themes?.length ?? 0) === (g.themes?.length ?? 0) &&
    (p.themes ?? []).every((t, i) => t.id === g.themes[i].id && t.name === g.themes[i].name && t.bg === g.themes[i].bg && t.accent === g.themes[i].accent);
  const fcOk = (p.fixedColors?.length ?? 0) === (g.fixedColors?.length ?? 0) &&
    (p.fixedColors ?? []).every((c, i) => c.hex === g.fixedColors[i].hex && c.label === g.fixedColors[i].label);
  const imgOk = p.img.endsWith(g.img) && (!g.img2 || (p.img2 ?? "").endsWith(g.img2));
  chk(
    p.name === g.title && p.ratio === g.ratio && p.badge === g.badge && p.desc === g.desc &&
      p.bestFor === g.bestFor && JSON.stringify(p.category) === JSON.stringify(g.category) && thOk && fcOk && imgOk,
    `fields+img match v9: ${p.id}`,
  );
}
// Order: merged order must equal payload (HTML) order exactly.
chk(
  JSON.stringify(merged.map((p) => p.id)) === JSON.stringify(v9.presets.map((p) => p.id)),
  "merged order == payload v9 (HTML) order",
);
// Order follows the payload, not the local array: reversed payload -> reversed cards.
const rev = cat.mergeServerPresets([...v9.presets].reverse(), base);
chk(
  JSON.stringify(rev.map((p) => p.id)) === JSON.stringify(v9.presets.map((p) => p.id).reverse()),
  "reversed payload -> reversed card order",
);
// Local fallback purity: every local img/img2 is exactly the v9 (HTML) value.
for (const lp of cat.PRESETS) {
  const g = v9ById.get(lp.id);
  chk(!!g && lp.img === g.img && (lp.img2 ?? "") === (g.img2 ?? ""), `local img pure v9: ${lp.id}`);
}
chk(
  JSON.stringify(cat.PRESETS.map((p) => p.id)) === JSON.stringify(v9.presets.map((p) => p.id)),
  "local PRESETS order == v9 order",
);
const fin = merged.find((p) => p.id === "finpath-editorial-9x16");
chk(fin?.themes?.length === 8 && fin.badge === "DỌC 9:16 · 14 CẢNH · 6 STYLE", "finpath: 8 themes + badge v9");
const del = cat.mergeServerPresets(v9.presets.filter((p) => p.id !== "talking-head-edit"), base);
chk(del.length === 19 && !del.some((p) => p.id === "talking-head-edit"), "server deletion removes card (19 left)");
const fb = cat.mergeServerPresets(null);
chk(fb.length === 20 && fb.every((p) => v9ById.has(p.id)), `fallback local set = ${fb.length} presets, all in v9 set`);
// Search filter (panel PRESET): partial, case-insensitive, order-preserving.
const f1 = cat.filterPresetsByName(merged, "finpath");
chk(f1.length === 1 && f1[0].id === "finpath-editorial-9x16", `filter "finpath" -> ${f1.length} card`);
chk(cat.filterPresetsByName(merged, "FINPATH").length === 1, "filter is case-insensitive");
const fs = cat.filterPresetsByName(merged, "stickman");
chk(
  JSON.stringify(fs.map((p) => p.id)) ===
    JSON.stringify(["explained-cartoon-story-hyd", "explained-oversimplified-chibi", "stickman-split-comedy", "stickman-stage-pan"]),
  `filter "stickman" -> ${fs.length} cards in original order`,
);
chk(cat.filterPresetsByName(merged, "").length === 20, "empty filter -> all 20");
chk(cat.filterPresetsByName(merged, "   ").length === 20, "blank filter -> all 20");
chk(cat.filterPresetsByName(merged, "zzz-khong-co").length === 0, "no-match filter -> 0");
console.log(fails === 0 ? "ALL PASS" : `${fails} FAILURES`);
process.exit(fails ? 1 : 0);
