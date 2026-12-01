#!/usr/bin/env node
/**
 * QA tự động đo bounding box thực tế của mọi <text> nằm trong .qa-box
 * so với khung .qa-frame bằng Chromium thật (đã tải đủ font BeVietnamPro).
 * Thất bại (exit 1) nếu bất kỳ chữ nào chạm khung hoặc lề trái/phải < 16px.
 */
import path from "path";
import { createRequire } from "module";

const projDir = process.argv[2];
const kitDir = process.argv[3];
if (!projDir || !kitDir) {
  console.error("Usage: node qa_svg_bounds.mjs <project_dir> <herk_kit_dir>");
  process.exit(1);
}

const require = createRequire(path.join(kitDir, "package.json"));
const { chromium } = require("playwright");

const indexUrl = "file:///" + path.resolve(projDir, "index.html").replace(/\\/g, "/");
const MIN_PAD = 16;

import fs from "fs";
const chromePaths = [
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
];
const exe = chromePaths.find((p) => fs.existsSync(p));
const browser = await chromium.launch({ headless: true, ...(exe ? { executablePath: exe } : {}) });
try {
  const page = await browser.newPage();
  await page.goto(indexUrl, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);

  const report = await page.evaluate((minPad) => {
    const issues = [];
    const checked = [];
    const overlaps = [];

    // Temporarily reveal all scenes to measure layout geometry
    document.querySelectorAll(".scene").forEach((sc) => { sc.style.opacity = "1"; });

    document.querySelectorAll(".scene").forEach((sc, si) => {
      const boxes = Array.from(sc.querySelectorAll(".qa-box"));
      const mapLabels = Array.from(sc.querySelectorAll(".map-label"));

      boxes.forEach((box, bi) => {
        const frame = box.querySelector(".qa-frame");
        if (!frame) return;
        const fb = frame.getBBox();
        box.querySelectorAll("text").forEach((txt) => {
          const tb = txt.getBBox();
          const padL = Math.round(tb.x - fb.x);
          const padR = Math.round((fb.x + fb.width) - (tb.x + tb.width));
          const padT = Math.round(tb.y - fb.y);
          const padB = Math.round((fb.y + fb.height) - (tb.y + tb.height));
          const content = (txt.textContent || "").trim();
          checked.push({ box: bi + 1, content, padL, padR, padT, padB });
          if (padL < minPad || padR < minPad || padT < 8 || padB < 8) {
            issues.push(`Cảnh ${si + 1} Box #${bi + 1} "${content}": lề trái=${padL}px, phải=${padR}px, trên=${padT}px, dưới=${padB}px (yêu cầu trái/phải >= ${minPad}px)`);
          }
        });

        // Check if this card/frame overlaps any .map-label in the same scene
        const fr = frame.getBoundingClientRect();
        mapLabels.forEach((ml) => {
          const mr = ml.getBoundingClientRect();
          const hit = !(fr.right <= mr.left + 2 || fr.left >= mr.right - 2 || fr.bottom <= mr.top + 2 || fr.top >= mr.bottom - 2);
          const lbl = (ml.textContent || "").trim();
          overlaps.push({ scene: si + 1, label: lbl, gapY: Math.round(mr.top - fr.bottom), hit });
          if (hit) {
            issues.push(`Cảnh ${si + 1}: Khung card đè lên chữ bản đồ "${lbl}" (đáy card=${Math.round(fr.bottom)}px > đỉnh chữ=${Math.round(mr.top)}px)`);
          }
        });
      });
    });
    return { checked, overlaps, issues };
  }, MIN_PAD);

  console.log(`Kiểm tra lề chữ trong khung SVG (${report.checked.length} nhãn):`);
  for (const c of report.checked) {
    console.log(`  [OK? ${c.padL >= MIN_PAD && c.padR >= MIN_PAD ? "ĐẠT" : "LỖI"}] "${c.content}" -> lề trái ${c.padL}px | phải ${c.padR}px`);
  }
  if (report.overlaps.length > 0) {
    console.log(`Kiểm tra chống đè chữ bản đồ (${report.overlaps.length} cặp):`);
    for (const o of report.overlaps) {
      console.log(`  [${o.hit ? "LỖI" : "ĐẠT"}] Cảnh ${o.scene} nhãn "${o.label}" -> khoảng hở dưới card: ${o.gapY}px`);
    }
  }
  if (report.issues.length > 0) {
    console.error("\n[QA KHUNG CHỮ / BẢN ĐỒ THẤT BẠI]:");
    for (const err of report.issues) console.error("  - " + err);
    process.exit(1);
  }
  console.log("[ĐẠT] Không có chữ nào chạm khung hoặc bị card che trên bản đồ.");
} finally {
  await browser.close();
}
