#!/usr/bin/env node
/**
 * SKILL Installer — Install one or all skills from this repository into local AI clients.
 *
 * Usage:
 *   node scripts/install.mjs --list
 *   node scripts/install.mjs mem skill-catalog --target antigravity,claude,codex,agents
 *   node scripts/install.mjs --all --target agents
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SKILLS_ROOT = path.resolve(__dirname, "..", "skills");
const HOME = os.homedir();

const TARGETS = {
  antigravity: path.join(HOME, ".gemini", "config", "skills"),
  "agy-cli": path.join(HOME, ".gemini", "antigravity-cli", "skills"),
  claude: path.join(HOME, ".claude", "skills"),
  codex: path.join(HOME, ".codex", "skills"),
  agents: path.join(HOME, ".agents", "skills"),
};

function discoverSkills() {
  const found = [];
  for (const catEnt of fs.readdirSync(SKILLS_ROOT, { withFileTypes: true })) {
    if (!catEnt.isDirectory()) continue;
    const catDir = path.join(SKILLS_ROOT, catEnt.name);
    for (const skillEnt of fs.readdirSync(catDir, { withFileTypes: true })) {
      if (!skillEnt.isDirectory()) continue;
      const skillDir = path.join(catDir, skillEnt.name);
      if (fs.existsSync(path.join(skillDir, "SKILL.md"))) {
        found.push({
          name: skillEnt.name,
          category: catEnt.name,
          dir: skillDir,
        });
      }
    }
  }
  return found.sort((a, b) => a.category.localeCompare(b.category) || a.name.localeCompare(b.name));
}

function copyDir(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const ent of fs.readdirSync(src, { withFileTypes: true })) {
    const sp = path.join(src, ent.name);
    const dp = path.join(dst, ent.name);
    if (ent.isDirectory()) copyDir(sp, dp);
    else if (ent.isFile()) fs.copyFileSync(sp, dp);
  }
}

function printHelp() {
  console.log(`
SKILL Installer (StarsofDeduce/SKILL)

Usage:
  node scripts/install.mjs --list
  node scripts/install.mjs <skill1> [skill2...] [--target antigravity,claude,codex,agents,agy-cli]
  node scripts/install.mjs --all [--target agents]

Targets (default: agents):
  antigravity  ~/.gemini/config/skills
  agy-cli      ~/.gemini/antigravity-cli/skills
  claude       ~/.claude/skills
  codex        ~/.codex/skills
  agents       ~/.agents/skills
`);
}

const args = process.argv.slice(2);
if (args.length === 0 || args.includes("-h") || args.includes("--help")) {
  printHelp();
  process.exit(0);
}

const allSkills = discoverSkills();

if (args.includes("--list")) {
  let currentCat = "";
  for (const s of allSkills) {
    if (s.category !== currentCat) {
      currentCat = s.category;
      console.log(`\n[${currentCat}]`);
    }
    console.log(`  - ${s.name}`);
  }
  console.log(`\nTotal: ${allSkills.length} skills`);
  process.exit(0);
}

let targetNames = ["agents"];
const requestedNames = [];
let installAll = false;

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "--all") {
    installAll = true;
  } else if (a === "--target" && args[i + 1]) {
    targetNames = args[++i].split(",").map((s) => s.trim()).filter(Boolean);
  } else if (!a.startsWith("-")) {
    requestedNames.push(a);
  }
}

const invalidTargets = targetNames.filter((t) => !TARGETS[t]);
if (invalidTargets.length > 0) {
  console.error(`Unknown target(s): ${invalidTargets.join(", ")}`);
  console.error(`Available targets: ${Object.keys(TARGETS).join(", ")}`);
  process.exit(1);
}

const selected = installAll
  ? allSkills
  : allSkills.filter((s) => requestedNames.includes(s.name));

if (!installAll) {
  const missing = requestedNames.filter((n) => !allSkills.some((s) => s.name === n));
  if (missing.length > 0) {
    console.error(`Unknown skill(s): ${missing.join(", ")}`);
    process.exit(1);
  }
}

if (selected.length === 0) {
  console.error("No skills selected. Use --list to see available skills.");
  process.exit(1);
}

for (const target of targetNames) {
  const baseDir = TARGETS[target];
  fs.mkdirSync(baseDir, { recursive: true });
  for (const skill of selected) {
    const dest = path.join(baseDir, skill.name);
    fs.rmSync(dest, { recursive: true, force: true });
    copyDir(skill.dir, dest);
    console.log(`[${target}] Installed ${skill.category}/${skill.name} -> ${dest}`);
  }
}

console.log(`\nDone! Installed ${selected.length} skill(s) to ${targetNames.length} target(s).`);
