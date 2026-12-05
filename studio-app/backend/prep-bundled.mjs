// Prepare the resource tree Tauri packages as "bundled": a mirror of
// studio-app/bundled WITHOUT any SKILL.md. Skills live only on the Media
// Server (the app fetches them at runtime and the validator forbids loading
// SKILL.md); shipping them as readable text inside the app package leaks
// them. Engine code, scripts and _shared infrastructure are mirrored as-is.
import { cpSync, existsSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "..", "bundled");
const dst = join(here, "..", "bundled-staging");

if (!existsSync(src)) {
  console.error(`prep-bundled: source not found: ${src}`);
  process.exit(1);
}
rmSync(dst, { recursive: true, force: true });
let skipped = 0;
cpSync(src, dst, {
  recursive: true,
  filter: (s) => {
    if (s.toLowerCase().endsWith("skill.md")) {
      skipped++;
      return false;
    }
    return true;
  },
});
console.log(`prep-bundled: mirrored bundled -> bundled-staging, excluded ${skipped} SKILL.md file(s)`);

// The bundled/ tree is a hand-maintained copy and can lag the repo (it
// missed finpath-editorial-9x16 when that preset landed): overlay the
// repo's own skills-v2 so the package always carries every preset
// directory the repo has — same SKILL.md exclusion, plus __pycache__.
const repoSkills = join(here, "..", "..", "skills-v2");
if (existsSync(repoSkills)) {
  let skippedRepo = 0;
  cpSync(repoSkills, join(dst, "skills-v2"), {
    recursive: true,
    filter: (s) => {
      const parts = s.split(/[\\/]/);
      if (
        s.toLowerCase().endsWith("skill.md") ||
        parts.includes("__pycache__") ||
        parts.includes("_shared")
      ) {
        skippedRepo++;
        return false;
      }
      return true;
    },
  });
  console.log(`prep-bundled: overlaid repo skills-v2, excluded ${skippedRepo} SKILL.md/cache path(s)`);
} else {
  console.warn(`prep-bundled: repo skills-v2 not found at ${repoSkills}; staging keeps the bundled copy only`);
}

// Tauri's resource copy is incremental: it overwrites files in
// target/<profile>/bundled but never deletes ones that vanished from the
// source. Purge stale SKILL.md copies left there by older builds so the
// built output is actually clean, not just the staging source.
import { readdirSync, statSync, unlinkSync } from "node:fs";
function purgeSkills(dir) {
  let n = 0;
  if (!existsSync(dir)) return 0;
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) n += purgeSkills(p);
    else if (name.toLowerCase() === "skill.md") {
      unlinkSync(p);
      n++;
    }
  }
  return n;
}
for (const profile of ["release", "debug"]) {
  const targetBundled = join(here, "target", profile, "bundled");
  const purged = purgeSkills(targetBundled);
  if (purged > 0) console.log(`prep-bundled: purged ${purged} stale SKILL.md from target/${profile}/bundled`);
}
