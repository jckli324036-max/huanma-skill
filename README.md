<div align="center">

# 🐎 Huanma Skill (换马)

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

Long AI sessions suffer from **Context Rot** (reasoning decay as tool logs and failed attempts pile up). Repeatedly running `/compact` is lossy compression on top of lossy compression—like photocopying a photocopy until hard constraints vanish.

Inspired by Anthropic's *Effective Context Engineering*, Dex Horthy's *Frequent Intentional Compaction (RPI)*, and *Fresh Context Handoff* patterns, **Huanma** packages the entire relay workflow into one portable, zero-dependency `SKILL.md`.

---

## 🏇 The Four Relay Moves | 驿站四招

> **平路策马，脏活派探马，半路太重先卸鞍，到站或累了立刻换马。**
> *Ride on clear roads, send scouts into the mud, shed weight mid-hill, and swap horses at the relay station.*

| Move | Chinese | Meaning | When to Use |
| :--- | :--- | :--- | :--- |
| 🟢 **Cema** | **策马** *(Ride On)* | Keep current session | Tightly coupled micro-step, high signal-to-noise ratio, no drift. |
| 🔵 **Tanma** | **探马** *(Send Scout)* | Delegate to **Subagent** | Heavy research, reading 15+ files, or 500-line error logs. Scout brings back a ≤300-word brief; main window stays spotless. *(Auto-degrades to a copyable Scout Card if host lacks subagents.)* |
| 🟡 **Xie'an** | **卸鞍** *(Shed Weight)* | Targeted **Compaction** | Stuck mid-task (*External Truth* not yet saved to disk) with noisy logs. Shed noise, finish & persist the step, then immediately swap horses. |
| 🔴 **Huanma** | **换马** *(Swap Horse)* | **Fresh Session + Handoff** | Phase boundary (RPI), Mode Switch, already compacted ≥1×, ≥2 rejected approaches, or Context Rot symptoms. Persist state, run conflict gate, and generate a zero-amnesia starter prompt. |

---

## 🧭 Core 2×2 Decision Matrix & Workflow

```mermaid
flowchart TD
    Start([Evaluate Session Health]) --> Q1{Signal-to-Noise Ratio?}
    Q1 -->|High| Q2{Task Boundary Closed?}
    Q1 -->|Low / Noisy| Q3{External Truth Saved?}

    Q2 -->|Mid-task| Dirty{Heavy Read/Search Ahead?}
    Dirty -->|No| Cema["🟢 Cema (策马)<br/>Continue current session"]
    Dirty -->|Yes| Tanma["🔵 Tanma (探马)<br/>Delegate to Subagent / Scout Card"]

    Q2 -->|Phase / Mode Switch| Huanma["🔴 Huanma (换马)<br/>Persist → Conflict Gate → Fresh Session"]

    Q3 -->|Yes / Closed| Already{Already Compacted >= 1x?}
    Q3 -->|No / Mid-debug| Already2{Already Compacted >= 1x?}

    Already --> Huanma
    Already2 -->|No| Xiean["🟡 Xie'an (卸鞍)<br/>Compact noise → Finish & Save → Huanma"]
    Already2 -->|Yes - Hard Rule| Valve["🛡️ External Truth Valve<br/>Dump raw debug state to handoff.md → 🔴 Huanma"]
```

### Hard Priority Rules (Zero Ambiguity)
1. **No Double Compaction**: If the session has already been compacted `>= 1` time, never run 🟡 *Xie'an* again—dump the raw state via the External Truth Valve and immediately 🔴 *Huanma*.
2. **Conflicts Before Execution**: Unresolved decision contradictions (`conflict_pending`) always pause execution in the new session until the user resolves them (`conflict_pending > next_step`).
3. **Single Source of Truth**: If a repo already has `PROJECT_STATE.md` or `state.json`, Huanma maps to it instead of creating a competing ledger.

---

## 🗂️ External Memory Architecture (`.huanma/`)

```mermaid
graph LR
    A[AGENTS.md / CLAUDE.md<br/>5-line lightweight hook] --> B[.huanma/decisions.json<br/>3-Scope Rules + Conflict Gate]
    A --> C[.huanma/state.json<br/>Evidence-backed Tasks + failed_approaches]
    A --> D[.huanma/handoff.md<br/>Single-use Relay Note - Overwritten]
    B -. >20 superseded .-> E[.huanma/archive.json<br/>Cold Storage]
    C -. >20 done .-> E
```

### Key Innovations
- **3-Scope Conflict Detection (`global` / `task` / `once`)**: Saying *"add BGM for **this** video"* while global rule is *"no BGM"* logs a clean `task` override without false alarms. Saying *"add BGM"* without a scope triggers a 3-choice **Diff & Conflict Gate** (`Override Global` / `This Task Only` / `Split Condition`).
- **Anti-Amnesia Prompt Generator (7 Failure Modes Blocked)**: Every handoff outputs a ready-to-paste starter prompt enforcing:
  1. Minimal read set (prevents scanning the whole repo on turn 1)
  2. No re-asking confirmed background
  3. Top 2–3 hard redlines inlined directly in the prompt
  4. Explicit check of `failed_approaches` (never repeat rejected paths)
  5. Disk & JSON truth only (never treat plans as completed)
  6. Conflict gate priority
  7. ≤3-line acknowledgment, then immediately execute Step 1
- **Subagent ("Tanma") Clear-Headed Audit**: When the main session is already degraded, the main agent drafts the chat delta, and a fresh read-only scout verifies those claims against actual disk files and `decisions.json` (with strict anti-recursion).
- **Strict Guardrails**: Zero secrets/keys/tokens written to disk; handoff flow never touches business code or runs `git push` / `git reset`.

---

## 🚀 Quick Start

### 1. Install the Skill
Clone this repository into your agent's skills directory:

```bash
# Antigravity / Universal .agents
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.agents/skills/huanma

# Claude Code
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.claude/skills/huanma
```

*(For OpenAI Codex or Cursor, point your skills path or workspace rules to `SKILL.md`.)*

### 2. Two Modes of Use
- **On-Demand (Zero Intrusion)**: Whenever a chat feels slow, noisy, or reaches a milestone, simply tell your agent:
  > *"Use `huanma` to evaluate whether we should continue, compact, or start a fresh session, check for decision conflicts, and prepare the handoff."*
- **Always-On Lightweight Mode (Recommended)**: Paste the 5-line snippet from [`templates/agents-snippet.md`](templates/agents-snippet.md) into your project's `AGENTS.md` or `CLAUDE.md` to enable event-driven micro-logging and proactive scout delegation.

---

## 📁 Repository Structure

```text
huanma-skill/
├── SKILL.md                      # Core cross-model Agent Skill specification
├── README.md                     # English + Bilingual overview (this file)
├── README.zh-CN.md               # Full Simplified Chinese documentation
├── LICENSE                       # MIT License
└── templates/
    ├── decisions.json            # 3-scope decision ledger & conflict queue
    ├── state.json                # Evidence-backed state machine & failed_approaches
    ├── handoff.md                # Overwritten single-session relay note & starter prompt
    └── agents-snippet.md         # 5-line AGENTS.md / CLAUDE.md mount snippet
```

---

## 🗺️ Roadmap

- **V1 (Current)**: Cross-model `SKILL.md` + `.huanma/` JSON/MD templates + Subagent (`Tanma`) graceful degradation.
- **V2 (Planned)**: Dedicated lightweight context-dashboard plugins per client (**Antigravity**, **Claude Code**, **Codex**) displaying live token pressure, conflict queues, and one-click *Huanma* triggers.
