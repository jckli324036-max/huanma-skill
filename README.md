<div align="center">

# 🐎 Huanma Skill (换马) `v1.3.1`

**Fresh Context, Same Mission. — 换马不换信，跨模型通用的 AI 上下文交接规程**

*A lightweight, model-agnostic Agent Skill (`SKILL.md`) for **Context Engineering + Fresh Context Handoff** across OpenAI Codex, Claude Code, Antigravity, and Cursor.*

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-blue?style=flat-square)](#quick-start)
[![Model Agnostic](https://img.shields.io/badge/Works_With-Codex_%7C_Claude_%7C_Antigravity_%7C_Cursor-brightgreen?style=flat-square)](#quick-start)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![中文文档](https://img.shields.io/badge/Docs-简体中文-red?style=flat-square)](README.zh-CN.md)

</div>

---

## 📜 Origin & Philosophy | 灵感来源：古代驿站的“换马不换信”

> **EN:** In ancient China, urgent imperial dispatches traveled 800 *li* a day through **relay stations (*Yìzhàn*, 驿站)**. The secret wasn't forcing one exhausted horse to run forever—it was **"Change the horse, never drop the dispatch" (*Huànmǎ bù huànxìn*, 换马不换信)**.
>
> **中文：** 古代八百里加急之所以快且稳，靠的不是把一匹马跑死，而是进驿站**“换马不换信”**——马跑累了立刻换一匹全新快马，密信原封不动交接继续狂奔。**Huanma（换马）** 把这套智慧带进了 AI 长程协作：与其等上下文腐烂、靠反复压缩硬撑，不如把规则与进度落盘成“密信”，让全新干净的对话窗口无缝接力。

Long AI sessions suffer from **Context Rot**. Repeatedly running `/compact` is lossy compression on top of lossy compression—like photocopying a photocopy until hard constraints vanish.

Inspired by Anthropic's *Effective Context Engineering*, Dex Horthy's *Frequent Intentional Compaction (RPI)*, and *Fresh Context Handoff*—and battle-tested by real-host audits from both **OpenAI Codex** and **Claude Code**—**Huanma v1.3.1** packages the relay workflow into one lean core `SKILL.md` plus hardened native adapters for **Claude Code**, **OpenAI Codex CLI**, and **Antigravity**.

---

## 🏇 The Four Relay Moves | 驿站四招

> **平路策马，脏活派探马，半路太重先卸鞍，到站或累了立刻换马。**
> *Ride on clear roads, send scouts into the mud, shed weight mid-hill, and swap horses at the relay station.*

| Move | Chinese | Meaning | When to Use |
| :--- | :--- | :--- | :--- |
| 🟢 **Cema** | **策马** *(Ride On)* | Keep current session | Default when no trigger fires: tightly coupled micro-steps, no drift. |
| 🔵 **Tanma** | **探马** *(Send Scout)* | Delegate to **Subagent** | Reading >5 files, >300-line logs, or ≥3 search rounds. Scout returns a ≤300-word summary + `file:line` citations. *(Gracefully degrades to bounded batch reads when subagents aren't available.)* |
| 🟡 **Xie'an** | **卸鞍** *(Shed Weight)* | Targeted **Compaction** | Stuck mid-task (*External Truth* not yet closed) with noisy logs **and** never compacted yet. Save a sanitized snapshot first, compact noise once, finish the step, then immediately swap horses. |
| 🔴 **Huanma** | **换马** *(Swap Horse)* | **Fresh Session + Handoff** | Phase boundary, unrelated task switch, already compacted in this window, ≥2 rejected approaches in this window, repeated user corrections, or context usage ≥60% at a closed step. |

---

## 🧭 Top-Down Decision Order (Deterministic, Zero Overlap)

```mermaid
flowchart TD
    Start([Evaluate Session]) --> S1["1. Check Closure<br/>Can a fresh session recover state?"]
    S1 --> S2{"2. Unclosed AND<br/>Compacting / Handing Off?"}
    S2 -->|Yes| Snap["Write Sanitized Snapshot First<br/>(Never compact before saving External Truth)"]
    S2 -->|No| S3
    Snap --> S3{"3. Hard Trigger?<br/>Explicit / Phase / Mode Switch /<br/>Already Compacted / >=2 Rejected / Repeated Fix"}

    S3 -->|Unrelated New Task| Light["⚡ Lightweight Reset<br/>Save global rules → Fresh Session /clear"]
    S3 -->|Same Task Continues| Huanma["🔴 Huanma (换马)<br/>Draft → Conflict Gate → Write Ledger → Starter Prompt"]
    S3 -->|No| S4{"4. Heavy Read Ahead?<br/>>5 files / >300L log / >=3 searches"}

    S4 -->|Yes| Tanma["🔵 Tanma (探马)<br/>Read-only isolated Subagent"]
    S4 -->|No| S5{"5. Context >=60% or<br/>User reports bloat/slowdown?"}
    S5 -->|No| Cema["🟢 Cema (策马)<br/>Continue current session"]
    S5 -->|Yes & Unclosed & Host Can Compact & Never Compacted| Xiean["🟡 Xie'an (卸鞍)<br/>One targeted compact → Finish → 🔴 Huanma"]
    S5 -->|Yes & Closed / Unknown / Already Compacted| Huanma
```

---

## 🛠️ Mid-Flight / Brownfield Adoption | 存量项目中途接入

Already 10 sessions deep into a repo? Calling `huanma` mid-project will **never overwrite existing trackers or hallucinate history**:
1. **Read-Only Recon**: Inspects `AGENTS.md`, `CLAUDE.md`, `PROJECT_STATE.md`, `TODO.md`, and recent `git log` / `git status`, and reuses existing conventions such as `PLANS.md`, `specs/**/tasks.md`, `.kiro/steering/`, `memory-bank/`, `thoughts/`, and `.beads/`.
2. **Responsibility Mapping (Single Source of Truth)**: Maps `phase`, `tasks`, `decisions`, `conflicts`, `failed_approaches`, and `findings` to existing files first—only creates `.huanma/` entries for missing responsibilities (never hijacks an app's own `state.json`).
3. **Fact vs. `to_verify` Split**: Only logs verifiable disk/Git facts and current-session user confirmations; missing historical rationale goes to `to_verify` instead of fake `done`/`active` entries.
4. **3-Question Confirmation Card**: Confirms mapping, current phase + ≤3 redlines, and any past dead-ends before writing the first `handoff.md`.

---

## 🗂️ External Memory & Key Safeguards (`v1.3.1`)

- **Zero-Placeholder Templates**: Initial `decisions.json` and `state.json` ship strictly with empty arrays `[]`—no dummy `D001`/`T001` IDs and no cross-session `session_meta` counters.
- **Strict Sanitization, Zero Repo-Text Injection & Authorization Guardrails**: Never copies raw stack traces, command outputs, secrets, tokens, or customer PII into `.huanma/` or starter prompts. Lifecycle hooks emit fixed notices only (never interpolating free text from repo files). Handoff notes are verification clues, never permission escalations.
- **Unconditional Conflict Gate & Reliable Baseline**: Fresh sessions unconditionally re-check task status, applicable decisions, pending conflicts, exact `HEAD` equality (catching rollbacks/divergences), and key-file SHA-256 digests before running a read-only smoke check and claiming the handoff (`open` → `consumed`).
- **Hardened Hook Scripts**: Cross-process file locking + atomic temp-file replacement, SHA-256 hashed session IDs, explicit UTF-8/ASCII JSON encoding (safe under Windows GBK/CP936 pipes), and idempotent boolean `has_compacted` tracking.

### 🔌 Optional Client Adapters (`1 Core + 3 Hardened Adapters`)

| Client | Adapter Guide | Native Hook Script | Subagent / Command Templates |
| :--- | :--- | :--- | :--- |
| **Claude Code** | [`references/claude-code.md`](references/claude-code.md) | [`scripts/huanma-hook.sh`](scripts/huanma-hook.sh) *(pure bash, no jq)* | `templates/claude-code/tanma.md`, `/jiema` (`disable-model-invocation`) |
| **OpenAI Codex CLI** | [`references/codex.md`](references/codex.md) | [`scripts/huanma-codex-hook.py`](scripts/huanma-codex-hook.py) *(Python 3 stdlib, `continue:false`)* | `templates/codex/tanma.toml`, `hooks.json` |
| **Antigravity** | [`references/antigravity.md`](references/antigravity.md) | [`scripts/huanma-agy-hook.py`](scripts/huanma-agy-hook.py) *(Python 3 stdlib, strict protojson)* | `templates/antigravity/hooks.json` + built-in `research` |

---

## 🚀 Quick Start

### 1. Install the Skill
```bash
# Antigravity / Universal .agents
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.agents/skills/huanma

# Claude Code (or junction to your CLAUDE_CONFIG_DIR/skills/huanma)
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.claude/skills/huanma
```

### 2. Two Modes of Use
- **On-Demand / Mid-Flight (Zero Intrusion)**: Simply tell your agent:
  > *"Use `huanma` to evaluate this session, check for decision conflicts, and prepare a clean handoff."*
- **Always-On Lightweight Mode (Optional)**: Paste the 3-bullet snippet from [`templates/agents-snippet.md`](templates/agents-snippet.md) into your `AGENTS.md` or `CLAUDE.md`.

---

## 📁 Repository Structure

```text
huanma-skill/
├── SKILL.md                          # Core cross-model Agent Skill (v1.3.1)
├── README.md                         # English + Bilingual overview
├── README.zh-CN.md                   # Simplified Chinese documentation
├── LICENSE                           # MIT License
├── references/
│   ├── conflict-and-schema.md        # Guardrail details, scope rules, conflict schema, handoff lifecycle, archiving
│   ├── claude-code.md                # Optional Claude Code adapter guide
│   ├── codex.md                      # Optional OpenAI Codex CLI adapter guide
│   └── antigravity.md                # Optional Antigravity adapter guide
├── scripts/
│   ├── huanma-hook.sh                # Claude Code hooks + statusline (bash, no jq)
│   ├── huanma-codex-hook.py          # Codex CLI hooks (Python 3 stdlib)
│   └── huanma-agy-hook.py            # Antigravity hooks (Python 3 stdlib, strict protojson)
└── templates/
    ├── decisions.json                # Empty v1.2 decision & conflict ledger
    ├── state.json                    # Empty v1.2 state, failed_approaches & findings
    ├── handoff.md                    # Single-use relay note with status, baseline & smoke check
    ├── starter-prompt.md             # Chat-only fresh-session starter prompt template
    ├── agents-snippet.md             # 3-bullet AGENTS.md / CLAUDE.md mount snippet
    ├── claude-code/
    │   ├── jiema.md                  # /jiema command (copy to <CFG>/commands/)
    │   └── tanma.md                  # Read-only audit subagent (copy to <CFG>/agents/)
    ├── codex/
    │   ├── hooks.json                # Codex CLI hooks config (`python -X utf8`)
    │   └── tanma.toml                # Behavioral read-only Codex subagent (`<CODEX_HOME>/agents/`)
    └── antigravity/
        └── hooks.json                # Antigravity hooks config (.agents/hooks.json)
```

---

## 🗺️ Roadmap
- **v1.1**: Cross-model `SKILL.md` hardened by Codex + Claude audits, Mid-Flight Onboarding, responsibility mapping, strict sanitization.
- **v1.2**: Handoff lifecycle (`open`/`consumed` + Git baseline), smoke check before Step 1, pitfalls & discoveries, Claude Code hook script.
- **v1.3**: **1 Core + 3 Thin Adapters** — added native **OpenAI Codex CLI** and **Antigravity** adapters.
- **v1.3.1 (Current)**: Security & real-host hardening from Codex 0.178 audit — fixed Codex `PreCompact` (`continue:false`) & `PostCompact` protocols, removed misleading `tanma` sandbox claim, blocked repo-text prompt injection in all hooks, enforced unconditional conflict + exact `HEAD`/SHA-256 baseline + smoke-before-claim, added cross-process locks, atomic writes, UTF-8/ASCII pipe safety, and `leftover.status` archive protection.
- **v2.0 (Planned)**: Dedicated visual context-dashboard plugins per client (**Antigravity**, **Claude Code**, **Codex**).
