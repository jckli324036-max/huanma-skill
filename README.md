# Huanma（换马）— 换马不换信的跨模型 AI 上下文交接 Skill

> **平路策马，脏活派探马，半路太重先卸鞍，到站或累了立刻换马。**

**Huanma（换马）** 是一套轻量、跨模型通用的 **Agent Skill（`SKILL.md`）**，适用于 **OpenAI Codex、Claude Code、Antigravity、Cursor** 等任意支持自定义 Skill 或规则文件的 AI 编程/创作工具。

它借鉴了 Anthropic 官方《Effective context engineering / harnesses for long-running agents》、Dex Horthy 的 *Frequent Intentional Compaction（RPI）* 以及社区的 *Fresh Context Handoff* 实践，将“何时继续、何时派子 Agent、何时压缩、何时开新对话”收敛为一套极简可复用的标准交接规程。

---

## 为什么需要 Huanma？

长对话聊久了会产生 **Context Rot（上下文腐烂）**；而反复使用自动压缩（`/compact`）相当于“对摘要再做摘要”，极易丢失硬约束、混淆“讨论过”与“已做完”，甚至让旧废案反复干扰模型注意力。

**Huanma 不试图替代底层上下文窗口**，而是把“**外置记忆 + 冲突校验 + 子 Agent 分流 + 开新对话无缝接手**”封装成一键复用的标准 SOP：

### 驿站四招（围绕 2×2 极简矩阵）

| | **已闭合（可外部复现）** | **未闭合（卡在半山腰 / 现场未落盘）** |
|---|---|---|
| **信噪比高** | **🟢 策马**（遇大阶段或任务类型切换 → **🔴 换马**） | **🟢 策马**（遇大范围脏活 → **🔵 探马**） |
| **信噪比低** | **🔴 换马**（严禁再压缩；已变笨先派 **🔵 审计探马**） | **🟡 卸鞍**（清理噪音收尾落盘）→ 闭合立刻 **🔴 换马** |

- **🟢 策马（继续）**：紧密耦合小步，信噪比高，直接跑。
- **🔵 探马（子 Agent）**：大范围检索/翻多文件/查长日志外包给子 Agent，主对话只收简报；换马前必要时派只读探马核验磁盘真值（不支持子 Agent 的工具自动降级为“探马任务卡”）。
- **🟡 卸鞍（定向压缩）**：卡在半山腰还没落盘（External Truth 未闭合）且混入大量一次性噪音时，先清理噪音把当前小步收尾落盘，收完即换。
- **🔴 换马（开新对话 + 干净交接）**：大阶段切换（RPI）、任务类型切换（Mode Switch）、已压缩 ≥1 次、堆积 ≥2 个废案或出现腐烂信号时，立刻落盘、做冲突门禁、输出防失忆开场词。

---

## 核心特性

1. **MD + JSON 混合外置档案（`.huanma/`）**
   - `decisions.json`：三层作用域（`global / task / once`）决策台账；
   - `state.json`：结构化任务状态（附验证证据）+ `failed_approaches`（踩坑/已否决方案库，防止新对话重踩旧坑）；
   - `handoff.md`：单次交接便签，每次换马覆盖重写，绝不无限追加；
   - `archive.json`：冷热分离，历史条目超限自动归档。
2. **决策自相矛盾检测（Diff & Conflict Gate）**
   - 区分“局部单次覆盖”与“无声明越级冲突”，不刷假冲突，也绝不静默覆盖长期铁律。
3. **7 条防失忆倒推的新对话开场词**
   - 最小必读集（防扫全仓）+ 内联核心红线 + 避开 `failed_approaches` + 冲突门禁优先 + 3 行内确认直接开工。
4. **严格护栏**
   - 严禁写入密钥/Token/Cookie 等敏感信息；单真源原则防双账本；交接时不越权改业务代码或自动 `git push`。

---

## 快速开始

### 1. 安装 Skill
将本仓库放到你的全局或项目 Skills 目录即可，例如：
- **Antigravity / 通用 `.agents`**：`~/.agents/skills/huanma/`
- **Claude Code**：`~/.claude/skills/huanma/` 或项目内 `.claude/skills/huanma/`
- **Codex / Cursor**：放到对应 Skills 目录，或在项目规则文件中引用 `SKILL.md`。

### 2. 两种使用方式
- **按需使用（零入侵）**：在准备换新对话、觉得 AI 变慢变笨、或想做阶段总结时，直接说：
  > “用 `huanma` 检查一下现在该继续、压缩还是换新对话，并帮我落盘交接。”
- **常驻轻模式（推荐）**：将 [`templates/agents-snippet.md`](templates/agents-snippet.md) 中的 5 行挂载片段贴进项目根目录的 `AGENTS.md` 或 `CLAUDE.md`。

---

## 目录结构

```text
huanma/
├── SKILL.md                      # 核心跨模型 Skill 规程
├── README.md                     # 项目说明
└── templates/
    ├── decisions.json            # 三层作用域决策台账模板
    ├── state.json                # 结构化状态机与踩坑库模板
    ├── handoff.md                # 单次覆盖交接便签与开场词模板
    └── agents-snippet.md         # AGENTS.md / CLAUDE.md 常驻挂载片段
```

---

## Roadmap
- **V1（当前）**：跨模型通用的纯 Skill 规程 + `.huanma/` 模板 + 子 Agent 优雅降级。
- **V2（规划中）**：按客户端分别提供轻量上下文看板插件（Antigravity / Claude Code / Codex 独立适配，展示实时 token 负载、冲突队列与换马提示）。
