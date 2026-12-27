<div align="center">

# SKILL — 個人 AI Agent スキルコレクション

**8 分野・26 個の実用 AI Agent スキルを厳選整理したクロスクライアント対応ライブラリ**

<sub>Antigravity / T3 Code · AGY CLI · Claude Code · Codex CLI · `.agents` 対応 · ゼロ依存一括導入</sub>

<p>
  <a href="./README.md">简体中文</a>
  &nbsp;·&nbsp;
  <a href="./README.en.md">English</a>
  &nbsp;·&nbsp;
  <strong>日本語</strong>
  &nbsp;·&nbsp;
  <a href="./README.fr.md">Français</a>
</p>

<p>
  <a href="#カテゴリ一覧">カテゴリ一覧</a>
  &nbsp;·&nbsp;
  <a href="#収録スキル一覧">収録スキル</a>
  &nbsp;·&nbsp;
  <a href="#クイックインストール">インストール</a>
  &nbsp;·&nbsp;
  <a href="#ディレクトリ構成">構成</a>
  &nbsp;·&nbsp;
  <a href="#謝辞とライセンス">ライセンス</a>
</p>

<p>
  <img src="https://img.shields.io/badge/Skills-26-1267b5?style=flat-square" alt="Skills: 26">
  <img src="https://img.shields.io/badge/Categories-8-10b981?style=flat-square" alt="Categories: 8">
  <img src="https://img.shields.io/badge/Clients-Antigravity%20%7C%20Claude%20%7C%20Codex-8b5cf6?style=flat-square" alt="Clients">
  <img src="https://img.shields.io/badge/Installer-Zero--Dep%20Node.js-2782d5?style=flat-square" alt="Zero-Dep Installer">
</p>

</div>

---

## 概要

本リポジトリは **Antigravity / T3 Code、AGY CLI、Claude Code、Codex CLI、`.agents`** で日常的に活用している **26 個のグローバル Skill** を **8 つの機能ドメイン** に整理したスキル集です。各スキルは `skills/<category>/<skill-name>/` 配下で独立完結しています。

> [!NOTE]
> ホスト付属の組み込みスキル・ネストされた `.git`・大容量紹介動画は除外し、軽量に保っています。

---

## カテゴリ一覧

| カテゴリ | ディレクトリ | 件数 | 主な用途 |
| :--- | :--- | :---: | :--- |
| **思考と計画** | [`skills/thinking-planning/`](./skills/thinking-planning/) | 5 | 要件アライメント、設計深掘り、思考フレームワーク抽出 |
| **調査・ノート・記憶** | [`skills/research-memory/`](./skills/research-memory/) | 5 | マルチ Agent 深層調査、単一／プロジェクト横断メモリ、学習ノート整理 |
| **フロントエンド＆UI/UX** | [`skills/frontend-design/`](./skills/frontend-design/) | 3 | 高品質 Web 構築、使い捨てプロトタイプ、UI/UX 設計知識ベース |
| **開発規約と品質ガバナンス** | [`skills/engineering-quality/`](./skills/engineering-quality/) | 6 | 完全納品契約、PR／リリース／影響範囲／セキュリティゲート、Orca Worktree 操作 |
| **セキュリティ研究・監査** | [`skills/security-audit/`](./skills/security-audit/) | 1 | SRC 脆弱性診断および大規模 OSS ホワイトボックス 0day コード監査 |
| **デスクトップ自動化** | [`skills/automation/`](./skills/automation/) | 1 | Enhanced Windows-MCP v3.1 によるゼロロックアウト Windows GUI 自動化 |
| **システム管理・文脈連携** | [`skills/system-workflow/`](./skills/system-workflow/) | 4 | 圧縮アンカー保護、セッション引き継ぎ、0-Token ローカル Skill 管理、生成物追跡削除 |
| **3D 制作・クリエイティブ** | [`skills/3d-creative/`](./skills/3d-creative/) | 1 | Blender/UE5 コスプレ撮影用 3D 背景制作、16 区画検証、300 PPI レイヤー納品 |

---

## 収録スキル一覧

### 思考と計画 · `thinking-planning`

| Skill | 入口 | 主な用途 |
| :--- | :---: | :--- |
| **align-first** | [`SKILL.md`](./skills/thinking-planning/align-first/SKILL.md) | 実装前の要件アライメント、計画承認ゲート、乖離診断と個人嗜好の継続学習 |
| **grilling** | [`SKILL.md`](./skills/thinking-planning/grilling/SKILL.md) | 決定木形式で複数ラウンドの深掘り質問を行い、設計や意思決定を徹底検証 |
| **grill-me** | [`SKILL.md`](./skills/thinking-planning/grill-me/SKILL.md) | `grilling` を手動起動するための明示ショートカット（`/grill-me`） |
| **huashu-nuwa** (`nuwa-skill`) | [`SKILL.md`](./skills/thinking-planning/nuwa-skill/SKILL.md) | 人物やテーマを自動深掘りし、メンタルモデルと意思決定則を実行可能な人物 Skill へ蒸留 |
| **nietzsche-perspective** | [`SKILL.md`](./skills/thinking-planning/nietzsche-perspective/SKILL.md) | ニーチェの 5 つの核心モデルと 6 つの判断ヒューリスティックによる思考顧問 |

### 調査・ノート・記憶 · `research-memory`

| Skill | 入口 | 主な用途 |
| :--- | :---: | :--- |
| **deep-research** | [`SKILL.md`](./skills/research-memory/deep-research/SKILL.md) | 複数のサブ Agent を並列起動し、多角的な調査・相互検証・総合レポートを作成 |
| **mem** | [`SKILL.md`](./skills/research-memory/mem/SKILL.md) | リポジトリ直下の軽量 `MEMORY.md` 管理（必要時読込、明示 `/mem` 時のみ書込） |
| **memory-distill** | [`SKILL.md`](./skills/research-memory/memory-distill/SKILL.md) | `Project_Memory` 向け省トークン増分 JSON Patch（`memory_commit`）記憶蒸留 |
| **memory-cross-project** | [`SKILL.md`](./skills/research-memory/memory-cross-project/SKILL.md) | `Project_Memory` の `memory_link` で関連リポジトリの必要セクションのみ取得 |
| **note** | [`SKILL.md`](./skills/research-memory/note/SKILL.md) | 講義字幕・手書きメモ・スライドを明快な Markdown 学習ノートへ再構成 |

### フロントエンド＆UI/UX · `frontend-design`

| Skill | 入口 | 主な用途 |
| :--- | :---: | :--- |
| **gemini-frontend-design** | [`SKILL.md`](./skills/frontend-design/gemini-frontend-design/SKILL.md) | ビジュアル設計・タイポグラフィ・配色・モーションまで一貫した高品質 Web 制作 |
| **prototype** | [`SKILL.md`](./skills/frontend-design/prototype/SKILL.md) | 状態モデルや UI 方向性を素早く検証する使い捨てプロトタイプ制作 |
| **ui-ux-pro-max** | [`SKILL.md`](./skills/frontend-design/ui-ux-pro-max/SKILL.md) | 79 スタイル・192 配色・74 フォント組・119 UX 規約をローカル検索できるデザイン知能 DB |

### 開発規約と品質ガバナンス · `engineering-quality`

| Skill | 入口 | 主な用途 |
| :--- | :---: | :--- |
| **broken** | [`SKILL.md`](./skills/engineering-quality/broken/SKILL.md) | 出力劣化や骨格省略を防ぎ、実行可能な完全成果物を保証する常駐納品契約 |
| **criterion-pr-craft** | [`SKILL.md`](./skills/engineering-quality/criterion-pr-craft/SKILL.md) | 実 diff と検証証跡に基づき高信号な PR／Push 説明文を生成 |
| **criterion-release-gate** | [`SKILL.md`](./skills/engineering-quality/criterion-release-gate/SKILL.md) | リモート同期・ビルドテスト・マイグレーション・ロールバック計画のリリース前関門 |
| **criterion-scope-review** | [`SKILL.md`](./skills/engineering-quality/criterion-scope-review/SKILL.md) | 変更範囲が閾値を超えた際に中核変更とスコープ逸脱を仕分け |
| **criterion-security-audit** | [`SKILL.md`](./skills/engineering-quality/criterion-security-audit/SKILL.md) | 認証・SQL・暗号・決済・CI 等高リスク変更に特化した省トークン監査 |
| **orca-cli** | [`SKILL.md`](./skills/engineering-quality/orca-cli/SKILL.md) | `orca` CLI で Worktree・端末・自動化・Agent 間通信・内蔵ブラウザを操作 |

### セキュリティ・自動化・システム連携・3D 制作

| 分野 | Skill | 入口 | 主な用途 |
| :--- | :--- | :---: | :--- |
| `security-audit` | **clown-src** | [`SKILL.md`](./skills/security-audit/clown-src/SKILL.md) | SRC 診断＆ホワイトボックス 0day 監査（JS 解析・認可不備／注入・WAF 回避・報告作成） |
| `automation` | **windows-computer-use** | [`SKILL.md`](./skills/automation/windows-computer-use/SKILL.md) | Enhanced Windows-MCP v3.1 による高精度デスクトップ操作（UIA・単語 OCR・一括実行） |
| `system-workflow` | **context-anchor** | [`SKILL.md`](./skills/system-workflow/context-anchor/SKILL.md) | 文脈圧縮後も重要決定・制約を保持するためのアンカー管理 |
| `system-workflow` | **handoff** | [`SKILL.md`](./skills/system-workflow/handoff/SKILL.md) | 現在セッションを構造化引き継ぎ文書に要約し別 Agent へ円滑にバトンタッチ |
| `system-workflow` | **mark** | [`SKILL.md`](./skills/system-workflow/mark/SKILL.md) | Agent 生成物を軽量追跡・整理する `MARK.md` 運用（`/mark`、`/mark clear`） |
| `system-workflow` | **skill-catalog** | [`SKILL.md`](./skills/system-workflow/skill-catalog/SKILL.md) | 0-Token ローカル Skill 検索（`sk`）＆ Web ダッシュボード（`127.0.0.1:47891`） |
| `3d-creative` | **cos-backplate-lab** | [`SKILL.md`](./skills/3d-creative/cos-backplate-lab/SKILL.md) | Blender/UE5 によるコスプレ撮影用 3D 空景制作・16 区画実写検証・300 PPI 納品 |

---

## クイックインストール

### 方法 1：内蔵ゼロ依存インストーラー（推奨）

```bash
git clone https://github.com/StarsofDeduce/SKILL.git
cd SKILL

# インストール可能な全 Skill を表示
node scripts/install.mjs --list

# 指定 Skill を複数クライアントへ同時導入
node scripts/install.mjs mem skill-catalog handoff --target antigravity,claude,codex,agents

# 全 26 Skill を ~/.agents/skills へ一括導入
node scripts/install.mjs --all --target agents
```

| Target | 導入先パス |
| :--- | :--- |
| `antigravity` | `~/.gemini/config/skills` |
| `agy-cli` | `~/.gemini/antigravity-cli/skills` |
| `claude` | `~/.claude/skills` |
| `codex` | `~/.codex/skills` |
| `agents` | `~/.agents/skills` |

### 方法 2：個別コピー

```bash
cp -r skills/research-memory/mem ~/.claude/skills/mem
```

---

## ディレクトリ構成

<details>
<summary><strong>ディレクトリツリーを展開</strong></summary>

```text
SKILL/
├── README.md                              # 簡体字中国語（主ドキュメント）
├── README.en.md                           # English
├── README.ja.md                           # 日本語
├── README.fr.md                           # Français
├── scripts/
│   └── install.mjs                        # ゼロ依存クロスクライアント導入スクリプト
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

## 謝辞とライセンス

本リポジトリには自作 Skill とオープンソース／公式コミュニティ製 Skill（Google Gemini、`nuwa-skill`、`ui-ux-pro-max`、`cosplay-BLender-UE5-Skill` 等）が含まれます。サードパーティ製 Skill の著作権とライセンスは各原著作者に帰属します。
