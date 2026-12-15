# 🐎 Huanma Skill（换马）— 换马不换信的跨模型 AI 上下文交接规程

> **平路策马，脏活派探马，半路太重先卸鞍，到站或累了立刻换马。**
> [English README](README.md)

**Huanma（换马）** 是一套轻量、跨模型通用的 **Agent Skill（`SKILL.md`）**，适用于 **OpenAI Codex、Claude Code、Antigravity、Cursor** 等任意支持自定义 Skill 或规则文件的 AI 工具。

---

## 📜 灵感来源：为什么叫“换马”？

古代八百里加急之所以快且稳，靠的不是把一匹马跑死，而是进驿站**“换马不换信”**——马跑累了立刻换一匹全新快马，密信原封不动交接继续狂奔。

长对话聊久了会产生 **Context Rot（上下文腐烂）**；反复使用 `/compact` 相当于“对摘要再做摘要”，硬约束和踩坑记录极易丢失。**Huanma** 借鉴了 Anthropic 官方《Effective Context Engineering》、Dex Horthy 的 *Frequent Intentional Compaction（RPI）* 以及社区的 *Fresh Context Handoff* 实践，将整套交接流程沉淀为一套极简可复用的 SOP。

---

## 🏇 驿站四招（围绕 2×2 极简矩阵）

| 招式 | 工程本质 | 适用场景 |
|---|---|---|
| **🟢 策马** | 继续当前对话 | 紧密耦合小步，信噪比高，未跑偏 |
| **🔵 探马** | 派子 Agent / 临时侦察窗 | 大范围调研、翻多文件、看长日志，只带回 ≤300 字结论；换马前必要时派只读探马核验磁盘真值 |
| **🟡 卸鞍** | 定向压缩收尾 | 卡在半山腰（现场未落盘）且混入大量一次性噪音，先减负收尾落盘，闭合立刻换马 |
| **🔴 换马** | 开新对话 + 干净交接 | 大阶段切换（RPI）、任务类型切换（Mode Switch）、已压缩 ≥1 次、堆积 ≥2 个废案或出现腐烂信号 |

---

## 🚀 快速开始

1. **安装到全局或项目 Skills 目录**：
   ```bash
   git clone https://github.com/jckli324036-max/huanma-skill.git ~/.agents/skills/huanma
   ```
2. **按需调用**：准备换窗口或觉得 AI 变慢变笨时，直接说：
   > “用 `huanma` 判断一下现在该继续、压缩还是换新对话，检查决策冲突并生成交接提示词。”
3. **常驻轻模式（推荐）**：把 [`templates/agents-snippet.md`](templates/agents-snippet.md) 中的 5 行片段贴进项目的 `AGENTS.md` 或 `CLAUDE.md`。

完整规程见 [`SKILL.md`](SKILL.md)。
