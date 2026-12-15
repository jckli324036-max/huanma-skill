# Claude Code 增强适配指南（可选）

本文件仅面向 **Claude Code** 用户，用于在跨模型核心规程之上叠加原生 Subagent、斜杠命令与 Hooks，减少模型靠“自觉”记账的摩擦。其他客户端（Codex / Antigravity / Cursor）无需阅读本文件。

---

## 1. 确保技能被 Claude Code 扫描到

若你的 `CLAUDE_CONFIG_DIR` 指向自定义目录（例如 `D:\claude`），将全局 `huanma` 联结到 `skills/` 下：

```powershell
# Windows PowerShell
New-Item -ItemType Junction -Path "$env:CLAUDE_CONFIG_DIR\skills\huanma" -Target "$HOME\.agents\skills\huanma"
```

---

## 2. 将“探马”固定为只读自定义 Subagent

在 `$CLAUDE_CONFIG_DIR/agents/tanma.md` 中定义只读子 Agent（无需主对话硬记委派规则）：

```markdown
---
name: tanma
description: 预计需要读取 >5 个文件、分析 >300 行日志或进行 ≥3 轮搜索时主动委派；也用于换马前对照磁盘核验增量草稿。
tools: Read, Grep, Glob
model: haiku
---

你是只读侦察探马：
1. 只在指定范围内只读检索，严禁修改文件或写账本。
2. 返回格式：
   - 摘要结论（≤300 字）
   - 证据定位（`相对路径:行号`）
   - 踩坑点 / 未核验项
```

---

## 3. 将“接马”做成斜杠命令 `/jiema`

在项目 `.claude/commands/jiema.md` 中放置固定接手协议，新窗口只需 `/clear` → `/jiema`：

```markdown
---
description: 读取 .huanma/handoff.md 并核对磁盘现状后直接接手当前任务
allowed-tools: Bash(git status:*)
---

当前磁盘状态：
!`git status --short`

交接便签：
@.huanma/handoff.md

请按便签中的职责映射与第一步要求接手：
1. 先核对上方 git status 与便签中的现场快照，若不一致以磁盘为准并在第一行指出。
2. 若便签引用了待决冲突 ID，先重查真源并列出具体后果请我拍板；无冲突则用一行说明从哪接手，并在同一轮直接执行第一步（不复述全文，不问是否开始）。
```

---

## 4. 可选 Hooks（用工具代替模型数数与记账）

1. **压缩计数（`PreCompact` + `SessionStart`）**：
   - `PreCompact` hook 递增临时会话计数文件；
   - `SessionStart` hook（matcher: `compact`）向新上下文注入一行提示：`本会话已压缩 N 次，请在下一个闭合点执行换马`。
2. **用户原始意图留痕（`UserPromptSubmit`）**：
   - 将用户每条输入追加到本地 `.huanma/user-log.md`（**务必加入 `.gitignore`**，因为原文可能含敏感信息）；换马审计时可对照检查是否有漏记决定，落盘前统一脱敏。
3. **定向压缩与精确回退**：
   - 遇到单段失败排查噪音，优先用 `/rewind` 只回退对话、保留代码；
   - 确需 🟡 卸鞍时，用 `/compact 保留:<核心红线与未闭合现场>` 替代无参压缩。
