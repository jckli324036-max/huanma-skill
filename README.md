<div align="center">

# 🐎 Huanma Skill (换马) `v1.3.1`

**Fresh Context, Same Mission. — 换马不换信：AI 聊久了变笨？一句话无缝换新窗口接着干**

*Stop fighting AI amnesia and lossy context compression. Just tell your AI one sentence—it saves everything, checks for contradictions, and hands you a ready-to-paste prompt for a fresh chat.*

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-blue?style=flat-square)](#how-to-use-3-simple-sentences)
[![Works Everywhere](https://img.shields.io/badge/Works_With-Codex_%7C_Claude_Code_%7C_Antigravity_%7C_Cursor-brightgreen?style=flat-square)](#install-in-30-seconds)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![简体中文](https://img.shields.io/badge/中文文档-傻瓜式教程-red?style=flat-square)](README.zh-CN.md)

</div>

---

## 💡 What Problem Does It Solve? | 一句话看懂这是干嘛的

> **EN:** Long AI chats get slow, forget your rules, and repeat old mistakes. Compressing the chat over and over is like photocopying a photocopy—crucial details disappear. **Huanma** (from ancient China's relay stations: *"Change the horse, never drop the dispatch" — 换马不换信*) lets you **switch to a brand-new chat at any time without losing progress, rules, or lessons learned**.
>
> **中文：** AI 聊久了就会变慢、忘规矩、老踩同一个坑；反复压缩对话就像“复印件拿去再复印”，细节越压越丢。**Huanma（换马）** 借用古代驿站**“换马不换信”**的做法：只要觉得 AI 累了或做完一个阶段，说一句人话，它就自动把进度、定过的规矩和踩过的坑存进文件，再给你一段开场白——你直接**复制粘贴进新对话，AI 立刻满血接着干**，完全不会“突然不认识项目”。

---

## 🎯 How to Use (3 Simple Sentences — Zero Jargon!) | 傻瓜式操作：你只需要会说这 3 句话

You **never** need to memorize commands, JSON schemas, or technical terms. Just talk to your AI normally:

### 1️⃣ Starting a fresh handoff (when chat feels slow, messy, or finishes a stage)
Say:
> **"Use `huanma` to save our progress and prepare a new chat."**
> *(中文直接说：**“用换马帮我整理进度，准备开新对话。”**)*

**What happens automatically:**
1. The AI tells you plainly whether you should **keep going**, **delegate heavy reading**, **trim once**, or **start a new chat**.
2. If any of your new decisions contradict earlier rules, it asks you a simple plain-language question so you stay in control.
3. It saves a clean handoff note in `.huanma/` and prints **one ready-to-copy message** at the bottom of the chat.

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
