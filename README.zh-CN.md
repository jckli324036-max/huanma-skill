# 🐎 Huanma Skill（换马）`v1.3.1` — 换马不换信的跨模型 AI 上下文交接规程

> **平路策马，脏活派探马，半路太重先卸鞍，到站或累了立刻换马。**
> [English README](README.md)

**Huanma（换马）** 是一套轻量、跨模型通用的 **Agent Skill（`SKILL.md`）**，适用于 **OpenAI Codex、Claude Code、Antigravity、Cursor** 等任意支持自定义 Skill 或规则文件的 AI 工具。`v1.1` 融合了 **Codex 工程边界评审**与 **Claude 提示词与原生机制评审**，并新增**存量项目中途接入（Mid-Flight Onboarding）**流程。

`v1.3.1` 经真实 Codex 宿主（`0.178`）与并发压测加固，保持 `SKILL.md` 极简内核不变，形成 **“1 个跨模型内核 + 3 个安全加固适配器”**：
- **无条件核验与精确防漂移**：新窗口无条件重查任务/决策/冲突、校验精确 `HEAD`（含回退/分叉）与第一步依赖文件 SHA-256 摘要，先过只读冒烟检查再认领 `consumed`。
- **零仓库文本注入与跨进程并发安全**：三端 Hook 仅输出固定安全提醒（绝不回传仓库自由文本），显式 UTF-8/ASCII 编码兼容 Windows GBK 管道，带文件锁、原子替换、SHA-256 会话 ID 与布尔态 `has_compacted`。
- **三端可选原生增强**：
  - **Claude Code**：[`claude-code.md`](references/claude-code.md)（`huanma-hook.sh` + `/jiema` + `tanma.md`）
  - **OpenAI Codex CLI**：[`codex.md`](references/codex.md)（`huanma-codex-hook.py` + `hooks.json` + `tanma.toml`）
  - **Antigravity**：[`antigravity.md`](references/antigravity.md)（`huanma-agy-hook.py` + `hooks.json` + 内置只读 `research`）

---

## 📜 灵感来源：为什么叫“换马”？

古代八百里加急之所以快且稳，靠的不是把一匹马跑死，而是进驿站**“换马不换信”**——马跑累了立刻换一匹全新快马，密信原封不动交接继续狂奔。

长对话聊久了会产生 **Context Rot（上下文腐烂）**；反复使用 `/compact` 相当于“对摘要再做摘要”，硬约束和踩坑记录极易丢失。**Huanma** 借鉴了 Anthropic 官方《Effective Context Engineering》、Dex Horthy 的 *Frequent Intentional Compaction（RPI）* 以及社区的 *Fresh Context Handoff* 实践，将整套交接流程沉淀为一套极简可复用的 SOP。

---

## 🏇 驿站四招（招式速查表，执行优先级见 `SKILL.md` §二）

| 招式 | 工程本质 | 适用场景 |
|---|---|---|
| **🟢 策马** | 继续当前对话 | 未命中任何触发条件时的默认动作：紧密耦合的小步，未跑偏 |
| **🔵 探马** | 派只读子 Agent / 限范围检索 | 预计读 >5 个文件、>300 行日志或 ≥3 轮搜索，只带回 ≤300 字摘要 + `文件:行号` 证据 |
| **🟡 卸鞍** | 定向压缩收尾 | 卡在半山腰（现场未闭合）且宿主支持主动压缩、本窗从未压缩过；**先写脱敏现场快照**，再压缩一次收尾并立刻换马（能力或次数未知则直接换马） |
| **🔴 换马** | 开新对话 + 干净交接 | 大阶段完成、切换无关新任务（轻量 `/clear`）、本窗已压缩过、本窗新否决 ≥2 方案、用户重复纠正，或上下文占用 ≥60% / 过长变慢且已闭合 |

---

## 🛠️ 已经开发了很多轮的存量项目，怎么中途接入？

直接调用 `huanma`，它会走 **4 步只读侦察 → 职责映射 → 事实/待核实切分 → 3 问确认卡**：
1. 先只读扫描 `AGENTS.md` / `CLAUDE.md` / `PROJECT_STATE.md` / `TODO.md` 与 `git log` / `git status`，并识别 `PLANS.md`、`specs/**/tasks.md`、`.kiro/steering/`、`memory-bank/`、`thoughts/`、`.beads/` 等已有约定；
2. 按职责复用现有真源，**绝不覆盖已有状态文件，也不误把应用自己的 `state.json` 当账本**；
3. 只把可验证的磁盘/Git 事实和本轮确认落盘，旧对话里缺失的历史理由全部标为 `to_verify`，绝不脑补成 `done`；
4. 弹出 3 问确认卡（映射对不对、阶段与 ≤3 条红线准不准、有没有历史大坑），你点头后再正式建账与生成首份 `handoff.md`。

---

## 🚀 快速开始

1. **安装到全局或项目 Skills 目录**：
   ```bash
   git clone https://github.com/jckli324036-max/huanma-skill.git ~/.agents/skills/huanma
   ```
   *(Claude Code 用户若使用自定义 `CLAUDE_CONFIG_DIR`，见 [`references/claude-code.md`](references/claude-code.md) 一行命令建立目录联结。)*
2. **按需调用 / 中途接入**：直接说：
   > “用 `huanma` 判断一下现在该继续、压缩还是换新对话，检查决策冲突并准备交接。”
3. **常驻轻模式（可选）**：按需将 [`templates/agents-snippet.md`](templates/agents-snippet.md) 中的 3 条片段贴进项目的 `AGENTS.md` 或 `CLAUDE.md`。

完整规程见 [`SKILL.md`](SKILL.md)，护栏与 Schema 见 [`references/conflict-and-schema.md`](references/conflict-and-schema.md)，三端原生增强见 [`claude-code.md`](references/claude-code.md)、[`codex.md`](references/codex.md) 与 [`antigravity.md`](references/antigravity.md)。
