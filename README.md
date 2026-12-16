<div align="center">

# 🐎 Huanma Skill (换马) `v1.4.3`

**Keep Going, Send a Scout, Compact, or Swap to a Fresh Chat? — 换马：一句人话，帮你判断该继续聊、开子代理、压缩，还是开新对话**

*A lightweight, model-agnostic Agent Skill (`SKILL.md`) that diagnoses whether your chat history is still helping or dragging you down—and picks the right move: continue, delegate to a subagent, compact safely, or hand off cleanly to a fresh chat.*

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-blue?style=flat-square)](#how-to-use-3-simple-sentences)
[![Works Everywhere](https://img.shields.io/badge/Works_With-Codex_%7C_Claude_Code_%7C_Antigravity_%7C_Cursor-brightgreen?style=flat-square)](#install-in-30-seconds)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![简体中文](https://img.shields.io/badge/中文文档-傻瓜式教程-red?style=flat-square)](README.zh-CN.md)

</div>

---

## 💡 What Does Huanma Do? | 一句话看懂这是干嘛的

> **EN:** When an AI session gets long or messy, you shouldn't have to guess whether to keep chatting, offload heavy work to a subagent, run `/compact`, or start a new chat. **Huanma** (named after ancient China's relay stations — 驿站) acts as your **context traffic controller**: say one plain sentence, and it diagnoses your session and executes the exact right move—from keeping your main chat clean with a scout subagent, to doing a safe one-time trim, to a zero-amnesia fresh-chat handoff (*"Change the horse, never drop the dispatch"* — 换马不换信).
>
> **中文：** 用 AI 做长项目时，最让人纠结的不是“只能开新对话”，而是**不知道现在该硬撑、该开子代理、该压缩，还是该换新窗口**。**Huanma（换马）** 借用古代驿站的调度智慧，先给当前对话做一次**“体检”**，明确告诉你该用哪一招：**能继续就直接跑（策马），前面有脏活就派子代理（探马），卡在半山腰就先存盘压一次（卸鞍），真该换窗口才无缝交接（换马不换信）**。

---

## 🎯 How to Use (3 Simple Sentences — Zero Jargon!) | 傻瓜式操作：你只需要会说这 3 句话

You **never** need to memorize commands, JSON schemas, or technical terms. Just talk to your AI normally:

### 1️⃣ Check your chat health & get the right move (anytime!)
Say:
> **"Use `huanma` to check our chat: should we keep going, send a subagent, compact, or start a fresh chat?"**
> *(中文直接说：**“用换马帮我看看，现在该继续聊、派子代理、压缩，还是开新对话？”**)*

**How Huanma decides (First Principles — not dumb counters!):**
Huanma does **not** force a new chat just because you hit 1 compaction or 60% context (some healthy chats work fine even after 3+ compactions!). It asks one real question: **Is the current chat history still helping your next step, or has it become zero-value / toxic / degraded?**
- **🟢 Keep going (`策马`)** → History is still helping and output is sharp (even if already compacted before!).
- **🔵 Send a subagent (`探马`)** → Chat is healthy, but heavy file/log reading is ahead—offload it so your main chat stays clean.
- **🟡 Compact (`卸鞍`)** → Stuck mid-step with heavy context, but history passes the quick health check—saves a separate temporary `.huanma/checkpoint.md` (never touching an open `handoff.md`), trims noise, reads back the checkpoint, and finishes the step.
- **🔴 Start a fresh chat (`换马`)** → Triggered when **stage/task switched**, **history is toxic** (rejected assumptions keep steering the agent wrong), **health check fails** (forgetting redlines, repeated corrections, or stuck after 3 fixes), or **heavy context at an already-closed step**. Prints a **3–5 line** starter message with a unique handoff ID (or full version if the new chat lacks `huanma`).

### 2️⃣ Picking up in the new chat (zero amnesia, starts immediately)
- **Claude Code (with `/jiema`)**: Simply run `/clear`, then `/jiema`—no copy-pasting needed.
- **All other tools**: **Copy the short starter message first**, then open a new chat (or run `/clear`) and paste it.
- The new AI verifies the handoff ID, rules, files, and runs a quick read-only check—if everything is clean, it **starts Step 1 immediately**; if key files changed in the meantime, it stops and asks you in one plain sentence before touching anything.

### 3️⃣ Dropping into an existing project (already 10+ chats deep)
Say:
> **"Use `huanma` to onboard this existing project."**
> *(中文直接说：**“这个项目已经做了很久了，用换马中途接入一下。”**)*

**What happens automatically:**
- It reads your existing docs and Git history (reusing your existing `TODO.md` / `PROJECT_STATE.md` / `AGENTS.md` without overwriting them).
- It asks you **at most 3 quick questions** to confirm your current stage, top rules, and past pitfalls—then sets everything up for you.

---

## 🏇 The Four Relay Moves | 驿站四招（口诀秒懂）

> **平路策马，脏活派探马，半路太重先卸鞍，到站或累了立刻换马。**
> *Ride on clear roads, send scouts into the mud, shed weight mid-hill, and swap horses at the relay station.*

| Move | Plain-English Meaning | What You Do |
| :--- | :--- | :--- |
| 🟢 **Cema (策马)** | **Keep going** — history is still helping and output is solid *(even after multiple compactions)* | Nothing—just keep chatting. |
| 🔵 **Tanma (探马)** | **Send a scout (Subagent)** — heavy file/log reading ahead | AI delegates the noisy search and keeps only a short summary, so your main chat stays clean. |
| 🟡 **Xie'an (卸鞍)** | **Compact to shed weight** — stuck mid-step with heavy chat, no toxic history or drift | AI saves your current work safely first, compacts noise, and keeps finishing the step. |
| 🔴 **Huanma (换马)** | **Switch to a new chat** — stage/task switched, toxic dead-ends (≥2 rejected / major pivot), or real degradation | Copy the ready-made message into a new chat and continue immediately. |

```mermaid
flowchart LR
    A["💬 Chatting with AI<br/>(Usage % / Compaction count = Check-in light only)"] --> B{"Is history still helping?"}
    B -->|Yes & output is sharp| C["🟢 Keep Going (策马)<br/>Even if compacted 3+ times"]
    B -->|Healthy, but big search / 300+L log ahead| D["🔵 Send Scout (探马)<br/>Keep main chat clean"]
    B -->|Mid-step & heavy,<br/>not toxic or degraded| E["🟡 Save Snapshot → Compact (卸鞍)<br/>Keep finishing the step"]
    B -->|Stage/task switched /<br/>Toxic dead-ends / Real drift| F["🔴 Swap Horse (换马)<br/>Save state → Copy starter message → New Chat!"]
```

---

## ✨ What Huanma Quietly Protects For You (Behind the Scenes)

You don't have to manage any of this—the AI handles it automatically:
- **Never forgets your rules or traps**: Saves confirmed rules, failed approaches (so the next chat won't repeat dead-ends), and hard-won discoveries.
- **Catches contradictions gently**: If your new request conflicts with an earlier rule (e.g., *"no BGM globally"* vs *"add BGM here"*), it asks in plain language whether it's *"just for this task"* or *"change the global rule"*.
- **Won't overwrite your existing docs**: Reuses your project's existing trackers (`PROJECT_STATE.md`, `TODO.md`, `PLANS.md`, `specs/`, `memory-bank/`, `.beads/`).
- **Safe by default**: Never writes API keys, tokens, passwords, raw crash logs, or customer private data into handoff files; never edits business code or runs `git push` during handoff.
- **Detects stale handoffs**: Automatically checks if files or Git commits changed since the last handoff before touching anything.

---

## ⚡ Install in 30 Seconds (macOS / Linux / Windows)

### macOS & Linux (One-Command Auto Setup)
```bash
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.agents/skills/huanma
bash ~/.agents/skills/huanma/scripts/install-macos.sh --with-templates --print-hooks
```
*(Sets executable bits, checks that `python3` actually runs (without triggering the macOS developer-tools prompt), links into `~/.agents/skills`, `~/.gemini/config/skills`, and `~/.claude/skills`, optionally installs `/jiema` & `tanma` without overwriting existing files, and prints ready-to-paste hook snippets with absolute paths, including `python3`. Add `--dry-run` to preview first. If an older separate copy already sits in `~/.claude/skills/huanma`, it tells you instead of overwriting it.)*

### Windows
```powershell
# Antigravity / OpenAI Codex / Universal .agents
git clone https://github.com/jckli324036-max/huanma-skill.git "$HOME\.agents\skills\huanma"

# Claude Code (or Junction to $env:CLAUDE_CONFIG_DIR\skills\huanma)
git clone https://github.com/jckli324036-max/huanma-skill.git "$HOME\.claude\skills\huanma"
```

*(Optional: want the AI to proactively remind you to check in? Copy the 3 short lines from [`templates/agents-snippet.md`](templates/agents-snippet.md) into your project's `AGENTS.md` or `CLAUDE.md`.)*

---

<details>
<summary>🔧 <strong>Optional Power-User Setup: Native Hooks & Subagents (Claude Code / Codex CLI / Antigravity)</strong></summary>

Out of the box, `SKILL.md` works on **every** model with zero setup. If you also want automatic new-chat reminders, context-length alerts, or dedicated read-only audit scouts, see your client's guide:

| Client | Setup Guide | What It Adds |
| :--- | :--- | :--- |
| **Claude Code** | [`references/claude-code.md`](references/claude-code.md) | Statusbar `%` check-in alert, `/jiema` one-command pickup, read-only `tanma` subagent, opt-in 2nd auto-compact stop |
| **OpenAI Codex CLI** | [`references/codex.md`](references/codex.md) | `SessionStart` open-handoff alert, turn/log-size check-in, opt-in `continue:false` on 2nd auto-compact, `tanma.toml` |
| **Antigravity** | [`references/antigravity.md`](references/antigravity.md) | `SessionStart` open-handoff notice, debounced step/transcript-size check-in, built-in `research` scout |

### Repository Structure
```text
huanma-skill/
├── SKILL.md                          # Core natural-language SOP (v1.4.3, works everywhere)
├── README.md                         # English + Bilingual quick guide (this file)
├── README.zh-CN.md                   # Foolproof Chinese guide
├── LICENSE                           # MIT License
├── references/
│   ├── conflict-and-schema.md        # Detailed schema, conflict rules & lifecycle
│   ├── claude-code.md                # Optional Claude Code hooks & /jiema setup
│   ├── codex.md                      # Optional Codex CLI hooks & tanma.toml setup
│   └── antigravity.md                # Optional Antigravity hooks setup
├── scripts/
│   ├── install-macos.sh              # One-command macOS/Linux installer (Bash 3.2 compatible)
│   ├── huanma-hook.sh                # Claude Code hooks (pure bash, BSD/GNU safe, no jq)
│   ├── huanma-codex-hook.py          # Codex CLI hooks (Python 3 stdlib, macOS/Windows safe)
│   └── huanma-agy-hook.py            # Antigravity hooks (Python 3 stdlib, strict protojson)
└── templates/
    ├── decisions.json / state.json   # Clean empty v1.2 templates
    ├── handoff.md / starter-prompt.md
    ├── agents-snippet.md             # Optional 3-line AGENTS.md / CLAUDE.md mount
    ├── claude-code/                  # jiema.md, tanma.md
    ├── codex/                        # hooks.json (Win), hooks.macos.json (Mac/Linux), tanma.toml
    └── antigravity/                  # hooks.json (Win), hooks.macos.json (Mac/Linux)
```

</details>
