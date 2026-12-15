<div align="center">

# 🐎 Huanma Skill (换马) `v1.3.1`

**Keep Going, Send a Scout, Compact Once, or Swap to a Fresh Chat? — 换马：一句人话，帮你判断该继续聊、开子代理、压缩，还是开新对话**

*A lightweight, model-agnostic Agent Skill (`SKILL.md`) that diagnoses your AI chat health and picks the right move—continue, delegate to a subagent, do one safe compaction, or hand off cleanly to a fresh chat.*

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
> **"Use `huanma` to check our chat: should we keep going, send a subagent, compact once, or start a fresh chat?"**
> *(中文直接说：**“用换马帮我看看，现在该继续聊、派子代理、压缩，还是开新对话？”**)*

**What happens automatically:**
- **🟢 Keep going (`策马`)** → Tells you the chat is still clean, no action needed.
- **🔵 Send a subagent (`探马`)** → Offloads heavy file/log reading to a scout so your main chat stays spotless.
- **🟡 Compact once (`卸鞍`)** → If you're stuck mid-step and haven't compacted yet, safely saves a snapshot first, trims noise once to finish the step, then hands off.
- **🔴 Start a fresh chat (`换马`)** → Checks for any rule contradictions in plain language, saves progress/rules/pitfalls, and prints **one ready-to-copy message** for your new chat.

### 2️⃣ Picking up in the new chat (zero amnesia, starts immediately)
1. Open a **new chat** (or run `/clear`).
2. **Paste the message** the old chat gave you and hit Enter.
3. The new AI automatically verifies your files, remembers your redlines and past dead-ends, and **starts Step 1 immediately**—no boring recaps, no re-asking background questions.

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
| 🟢 **Cema (策马)** | **Keep going** — chat is still fresh and focused | Nothing—just keep chatting. |
| 🔵 **Tanma (探马)** | **Send a scout (Subagent)** — heavy file/log reading ahead | AI delegates the noisy search and keeps only a short summary, so your main chat stays clean. |
| 🟡 **Xie'an (卸鞍)** | **Quick trim** — stuck mid-step with messy logs, never compressed yet | AI saves your current work safely first, trims noise once to finish the step, then hands off. |
| 🔴 **Huanma (换马)** | **Switch to a new chat** — stage done, new topic, already compressed once, or AI keeps repeating mistakes | Copy the ready-made message into a new chat and continue immediately. |

```mermaid
flowchart LR
    A["💬 Chatting with AI"] --> B{"How's the chat?"}
    B -->|Fresh & focused| C["🟢 Keep Going (策马)"]
    B -->|Big search / 300+ lines log| D["🔵 Send Scout (探马)<br/>Keep main chat clean"]
    B -->|Mid-step & messy<br/>Never compacted yet| E["🟡 Save Snapshot → Trim Once (卸鞍)<br/>Finish step, then switch"]
    B -->|Stage done / New topic /<br/>Already compacted / Repeating errors| F["🔴 Swap Horse (换马)<br/>Save state → Copy starter message → New Chat!"]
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

## ⚡ Install in 30 Seconds

Pick your tool and run one command:

```bash
# Antigravity / OpenAI Codex / Universal .agents
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.agents/skills/huanma

# Claude Code
git clone https://github.com/jckli324036-max/huanma-skill.git ~/.claude/skills/huanma
```

*(Optional: want the AI to proactively remind you to swap chats? Copy the 3 short lines from [`templates/agents-snippet.md`](templates/agents-snippet.md) into your project's `AGENTS.md` or `CLAUDE.md`.)*

---

<details>
<summary>🔧 <strong>Optional Power-User Setup: Native Hooks & Subagents (Claude Code / Codex CLI / Antigravity)</strong></summary>

Out of the box, `SKILL.md` works on **every** model with zero setup. If you also want automatic new-chat reminders, context-length alerts, or dedicated read-only audit scouts, see your client's guide:

| Client | Setup Guide | What It Adds |
| :--- | :--- | :--- |
| **Claude Code** | [`references/claude-code.md`](references/claude-code.md) | Statusbar `%` alert, `/jiema` one-command pickup, read-only `tanma` subagent, blocks 2nd auto-compact |
| **OpenAI Codex CLI** | [`references/codex.md`](references/codex.md) | `SessionStart` open-handoff alert, turn/log-size warning, opt-in `continue:false` on 2nd auto-compact, `tanma.toml` |
| **Antigravity** | [`references/antigravity.md`](references/antigravity.md) | `SessionStart` open-handoff notice, debounced step/transcript-size warning, built-in `research` scout |

### Repository Structure
```text
huanma-skill/
├── SKILL.md                          # Core natural-language SOP (v1.3.1, works everywhere)
├── README.md                         # English + Bilingual quick guide (this file)
├── README.zh-CN.md                   # Foolproof Chinese guide
├── LICENSE                           # MIT License
├── references/
│   ├── conflict-and-schema.md        # Detailed schema, conflict rules & lifecycle
│   ├── claude-code.md                # Optional Claude Code hooks & /jiema setup
│   ├── codex.md                      # Optional Codex CLI hooks & tanma.toml setup
│   └── antigravity.md                # Optional Antigravity hooks setup
├── scripts/
│   ├── huanma-hook.sh                # Claude Code hooks (pure bash, no jq)
│   ├── huanma-codex-hook.py          # Codex CLI hooks (Python 3 stdlib, Windows-safe)
│   └── huanma-agy-hook.py            # Antigravity hooks (Python 3 stdlib, strict protojson)
└── templates/
    ├── decisions.json / state.json   # Clean empty v1.2 templates
    ├── handoff.md / starter-prompt.md
    ├── agents-snippet.md             # Optional 3-line AGENTS.md / CLAUDE.md mount
    ├── claude-code/                  # jiema.md, tanma.md
    ├── codex/                        # hooks.json, tanma.toml
    └── antigravity/                  # hooks.json
```

</details>
