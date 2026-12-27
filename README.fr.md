<div align="center">

# SKILL — Collection Personnelle d'AI Agent Skills

**26 compétences d'agents IA prêtes à l'emploi, classées en 8 domaines fonctionnels**

<sub>Antigravity / T3 Code · AGY CLI · Claude Code · Codex CLI · `.agents` · Installateur Node.js sans dépendance</sub>

<p>
  <a href="./README.md">简体中文</a>
  &nbsp;·&nbsp;
  <a href="./README.en.md">English</a>
  &nbsp;·&nbsp;
  <a href="./README.ja.md">日本語</a>
  &nbsp;·&nbsp;
  <strong>Français</strong>
</p>

<p>
  <a href="#vue-par-catégorie">Catégories</a>
  &nbsp;·&nbsp;
  <a href="#catalogue-complet">Catalogue</a>
  &nbsp;·&nbsp;
  <a href="#installation-rapide">Installation</a>
  &nbsp;·&nbsp;
  <a href="#arborescence">Arborescence</a>
  &nbsp;·&nbsp;
  <a href="#crédits--licences">Licences</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Skills-26-1267b5?style=flat-square" alt="Skills: 26">
  <img src="https://img.shields.io/badge/Categories-8-10b981?style=flat-square" alt="Categories: 8">
  <img src="https://img.shields.io/badge/Clients-Antigravity%20%7C%20Claude%20%7C%20Codex-8b5cf6?style=flat-square" alt="Clients">
  <img src="https://img.shields.io/badge/Installer-Zero--Dep%20Node.js-2782d5?style=flat-square" alt="Zero-Dep Installer">
</p>

</div>

---

## Présentation

**SKILL** regroupe **26 compétences globales d'agents IA** utilisées au quotidien dans **Antigravity / T3 Code, AGY CLI, Claude Code, Codex CLI et `.agents`**, organisées en **8 domaines** dans `skills/<category>/<skill-name>/`.

> [!NOTE]
> Seules les compétences personnelles et tierces réellement utilisées sont conservées ; les compétences intégrées des hôtes, dépôts `.git` imbriqués et vidéos volumineuses ont été retirés.

---

## Vue par catégorie

| Catégorie | Dossier | Nb | Objectif principal |
| :--- | :--- | :---: | :--- |
| **Réflexion & Planification** | [`skills/thinking-planning/`](./skills/thinking-planning/) | 5 | Alignement des besoins, revue critique, distillation de modèles mentaux |
| **Recherche, Notes & Mémoire** | [`skills/research-memory/`](./skills/research-memory/) | 5 | Recherche multi-agents, mémoire mono/inter-projets, fiches d'étude |
| **Frontend & UI/UX** | [`skills/frontend-design/`](./skills/frontend-design/) | 3 | Design web soigné, prototypage rapide, base de design UI/UX locale |
| **Ingénierie & Qualité** | [`skills/engineering-quality/`](./skills/engineering-quality/) | 6 | Contrat de complétude, portes PR/release/portée/sécurité, CLI Orca |
| **Sécurité & Audit** | [`skills/security-audit/`](./skills/security-audit/) | 1 | Chasse aux vulnérabilités SRC et audit de code boîte blanche 0day |
| **Automatisation Bureau** | [`skills/automation/`](./skills/automation/) | 1 | Automatisation GUI Windows sans blocage via Enhanced Windows-MCP v3.1 |
| **Système & Contexte** | [`skills/system-workflow/`](./skills/system-workflow/) | 4 | Ancres anti-compression, passation inter-sessions, catalogue 0-Token, nettoyage d'artefacts |
| **3D & Création** | [`skills/3d-creative/`](./skills/3d-creative/) | 1 | Décors 3D Blender/UE5 pour photographie cosplay, revue 16 zones, livrables 300 PPI |

---

## Catalogue complet

### Réflexion & Planification · `thinking-planning`

| Skill | Entrée | Rôle et cas d'usage |
| :--- | :---: | :--- |
| **align-first** | [`SKILL.md`](./skills/thinking-planning/align-first/SKILL.md) | Alignement structuré avant codage, validation stricte du plan, diagnostic d'écart et préférences évolutives |
| **grilling** | [`SKILL.md`](./skills/thinking-planning/grilling/SKILL.md) | Entretien par arbre de décision sur plusieurs tours pour éprouver une architecture ou une décision |
| **grill-me** | [`SKILL.md`](./skills/thinking-planning/grill-me/SKILL.md) | Point d'entrée manuel explicite (`/grill-me`) déclenchant `grilling` |
| **huashu-nuwa** (`nuwa-skill`) | [`SKILL.md`](./skills/thinking-planning/nuwa-skill/SKILL.md) | Recherche approfondie distillant modèles mentaux et heuristiques d'un penseur en Skill exécutable |
| **nietzsche-perspective** | [`SKILL.md`](./skills/thinking-planning/nietzsche-perspective/SKILL.md) | Cadre analytique inspiré de Nietzsche (5 modèles mentaux, 6 heuristiques de décision) |

### Recherche, Notes & Mémoire · `research-memory`

| Skill | Entrée | Rôle et cas d'usage |
| :--- | :---: | :--- |
| **deep-research** | [`SKILL.md`](./skills/research-memory/deep-research/SKILL.md) | Orchestration de sous-agents parallèles pour recherche multi-angles, vérification croisée et synthèse |
| **mem** | [`SKILL.md`](./skills/research-memory/mem/SKILL.md) | Fichier `MEMORY.md` léger à la racine du projet : lecture à la demande, écriture uniquement sur `/mem` |
| **memory-distill** | [`SKILL.md`](./skills/research-memory/memory-distill/SKILL.md) | Patchs JSON incrémentaux (`memory_commit`) économes en tokens pour `Project_Memory` |
| **memory-cross-project** | [`SKILL.md`](./skills/research-memory/memory-cross-project/SKILL.md) | Découpage ciblé (`memory_link`) de sections de dépôts liés sans relire tout un `MEMORY.md` |
| **note** | [`SKILL.md`](./skills/research-memory/note/SKILL.md) | Conversion de sous-titres de cours, notes manuscrites et supports en fiches Markdown claires |

### Frontend & UI/UX · `frontend-design`

| Skill | Entrée | Rôle et cas d'usage |
| :--- | :---: | :--- |
| **gemini-frontend-design** | [`SKILL.md`](./skills/frontend-design/gemini-frontend-design/SKILL.md) | Création complète de sites et apps web : direction artistique, typographie, couleurs, visuels et animations |
| **prototype** | [`SKILL.md`](./skills/frontend-design/prototype/SKILL.md) | Prototypage jetable rapide pour valider un modèle d'état ou une piste d'interface |
| **ui-ux-pro-max** | [`SKILL.md`](./skills/frontend-design/ui-ux-pro-max/SKILL.md) | Base locale UI/UX : 79 styles, 192 palettes, 74 paires de polices, 119 règles UX, 25 graphiques et 22 stacks |

### Ingénierie & Qualité · `engineering-quality`

| Skill | Entrée | Rôle et cas d'usage |
| :--- | :---: | :--- |
| **broken** | [`SKILL.md`](./skills/engineering-quality/broken/SKILL.md) | Contrat de livraison complète éliminant réponses tronquées, squelettes incomplets et précautions superflues |
| **criterion-pr-craft** | [`SKILL.md`](./skills/engineering-quality/criterion-pr-craft/SKILL.md) | Rédaction de descriptions PR/Push fondées sur les diffs réels et preuves de tests |
| **criterion-release-gate** | [`SKILL.md`](./skills/engineering-quality/criterion-release-gate/SKILL.md) | Contrôle pré-release : synchronisation distante, builds/tests, migrations et plan de retour arrière |
| **criterion-scope-review** | [`SKILL.md`](./skills/engineering-quality/criterion-scope-review/SKILL.md) | Tri du rayon d'impact lorsqu'un diff dépasse le seuil de dérive de portée |
| **criterion-security-audit** | [`SKILL.md`](./skills/engineering-quality/criterion-security-audit/SKILL.md) | Revue sécurité ciblée et sobre en tokens sur chemins critiques (auth, SQL, crypto, paiements, CI) |
| **orca-cli** | [`SKILL.md`](./skills/engineering-quality/orca-cli/SKILL.md) | Pilotage des worktrees, terminaux, automatisations, messagerie inter-agents et navigateur Orca via `orca` CLI |

### Sécurité, Automatisation, Flux Système & Création 3D

| Domaine | Skill | Entrée | Rôle et cas d'usage |
| :--- | :--- | :---: | :--- |
| `security-audit` | **clown-src** | [`SKILL.md`](./skills/security-audit/clown-src/SKILL.md) | Audit SRC et 0day boîte blanche (rétro-ingénierie JS, IDOR/SQLi/logique, contournement WAF, rapports) |
| `automation` | **windows-computer-use** | [`SKILL.md`](./skills/automation/windows-computer-use/SKILL.md) | Manuel d'automatisation bureau Windows sans verrouillage pour Enhanced Windows-MCP v3.1 (UIA, OCR, lots) |
| `system-workflow` | **context-anchor** | [`SKILL.md`](./skills/system-workflow/context-anchor/SKILL.md) | Sélection et maintien d'ancres critiques afin de préserver décisions et contraintes après compression |
| `system-workflow` | **handoff** | [`SKILL.md`](./skills/system-workflow/handoff/SKILL.md) | Synthèse horodatée de la session en fichier de relais temporaire pour reprise fluide par un autre agent |
| `system-workflow` | **mark** | [`SKILL.md`](./skills/system-workflow/mark/SKILL.md) | Suivi et nettoyage ultra-léger des fichiers générés via `MARK.md` (`/mark`, `/mark clear`) |
| `system-workflow` | **skill-catalog** | [`SKILL.md`](./skills/system-workflow/skill-catalog/SKILL.md) | Scanner local 0-Token avec recherche CLI (`sk`) et tableau de bord web local (`127.0.0.1:47891`) |
| `3d-creative` | **cos-backplate-lab** | [`SKILL.md`](./skills/3d-creative/cos-backplate-lab/SKILL.md) | Création de décors 3D Blender/UE5 pour photographie cosplay avec contrôle 16 zones et livraison 300 PPI |

---

## Installation rapide

### Option 1 : Script intégré sans dépendance (recommandé)

```bash
git clone https://github.com/StarsofDeduce/SKILL.git
cd SKILL

# Lister tous les skills disponibles
node scripts/install.mjs --list

# Installer des skills précis sur plusieurs clients
node scripts/install.mjs mem skill-catalog handoff --target antigravity,claude,codex,agents

# Installer les 26 skills dans ~/.agents/skills
node scripts/install.mjs --all --target agents
```

| Target | Chemin d'installation |
| :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` |
| `agy-cli` | `~/.gemini/antigravity-cli/skills` |
| `claude` | `~/.claude/skills` |
| `codex` | `~/.codex/skills` |
| `agents` | `~/.agents/skills` |

### Option 2 : Copie manuelle

```bash
cp -r skills/research-memory/mem ~/.claude/skills/mem
```

---

## Arborescence

<details>
<summary><strong>Déplier l'arborescence</strong></summary>

```text
SKILL/
├── README.md                              # Chinois simplifié (principal)
├── README.en.md                           # English
├── README.ja.md                           # 日本語
├── README.fr.md                           # Français
├── scripts/
│   └── install.mjs                        # Installateur multi-clients sans dépendance
└── skills/
    ├── thinking-planning/                 # (5)
    ├── research-memory/                   # (5)
    ├── frontend-design/                   # (3)
    ├── engineering-quality/               # (6)
    ├── security-audit/                    # (1)
    ├── automation/                        # (1)
    ├── system-workflow/                   # (4)
    └── 3d-creative/                       # (1)
```

</details>

---

## Crédits & Licences

Ce dépôt rassemble des compétences personnelles ainsi que des compétences open source ou officielles (Google Gemini, `nuwa-skill`, `ui-ux-pro-max`, `cosplay-BLender-UE5-Skill`, etc.). Chaque compétence tierce conserve ses mentions d'auteur et sa licence d'origine.
