# Claude Code 增强适配（可选）

只面向 **Claude Code**，用原生子 Agent、斜杠命令和 Hooks 代替模型“自觉”。Codex / Antigravity / Cursor 不必读本文件。

下文 `<CFG>` 指 Claude 配置目录（设置了 `CLAUDE_CONFIG_DIR` 就是它，否则是 `~/.claude`）；`<HUANMA>` 指本技能目录的绝对路径，Windows 上用正斜杠，如 `C:/Users/you/.agents/skills/huanma`。

---

## 1. 让 Claude Code 扫描到本技能

```powershell
# Windows PowerShell
$cfg = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { "$HOME\.claude" }
New-Item -ItemType Junction -Path "$cfg\skills\huanma" -Target "$HOME\.agents\skills\huanma"
```

macOS / Linux：`ln -s ~/.agents/skills/huanma "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/huanma"`

---

## 2. 探马分工

- **大范围检索**：直接用内置的只读 `Explore` 子 Agent，委派时写明返回格式（结论 ≤300 字 + `文件:行号`）。
- **换马前核验**：把 [`templates/claude-code/tanma.md`](../templates/claude-code/tanma.md) 复制到 `<CFG>/agents/tanma.md`。它只有 Read / Grep / Glob，不给 Bash：主窗口先核实 `git status --short` 和 `git diff --stat`，把脱敏摘要连同草稿贴进委派提示。
- **查漏记的决定**：当前会话记录在 `<CFG>/projects/<编码后的项目路径>/<session_id>.jsonl`，把路径交给 tanma，它只看用户亲手输入的消息。不另建用户输入日志：原文可能含敏感信息，会话记录也已经存在。

---

## 3. 接马命令 `/jiema`

把 [`templates/claude-code/jiema.md`](../templates/claude-code/jiema.md) 复制到 `<CFG>/commands/jiema.md`，所有项目通用。
- 已设置 `disable-model-invocation: true`（仅允许用户显式调用 `/jiema`，防止模型在未授权时自动消费便签并开工）；
- 已移除无条件 `!git status` 展开，兼容非 Git 目录；
- “开工方式”与 [`templates/starter-prompt.md`](../templates/starter-prompt.md) 逐字一致，改一处同步另一处。

---

## 4. Hooks：用机制代替模型自觉（可选）

脚本 [`scripts/huanma-hook.sh`](../scripts/huanma-hook.sh) 是纯 bash，不依赖 jq；Windows 上 Claude Code 通过 Git Bash 执行它。把下面内容合并进 `<CFG>/settings.json`（`<HUANMA>` 换成绝对路径）：

```json
{
  "statusLine": { "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" statusline" },
  "hooks": {
    "UserPromptSubmit": [{ "hooks": [{ "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" prompt" }] }],
    "PreCompact": [{ "hooks": [{ "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" precompact" }] }],
    "SessionStart": [{ "matcher": "startup|clear|compact", "hooks": [{ "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" session-start" }] }]
  }
}
```

| 子命令 | 事件 | 作用 |
|---|---|---|
| `statusline` | 状态栏 | 显示 `ctx NN%`，原子写入会话占用率 |
| `prompt` | `UserPromptSubmit` | 占用率达到阈值时，用原子独占标记发出一次**体检提醒**（不强迫换马） |
| `precompact` | `PreCompact` | 默认不硬拦；仅在显式设 `HUANMA_CC_BLOCK_SECOND_AUTO=1` 且已压缩过时拦下**自动**压缩（`exit 2`），手动 `/compact` 不拦 |
| `session-start` | `SessionStart` | `compact` 时置位已压缩标记并发出**体检提醒**（产出仍稳可继续策马）；`startup` / `clear` 时若便签头部有唯一 `open` 状态，输出固定安全提醒，提示运行 `/jiema` |

- **可调环境变量**：
  - `HUANMA_CTX_WARN`：体检提醒阈值，默认 `60`。窗口很大（如 1M）时建议调到 25–30。
  - `HUANMA_CC_BLOCK_SECOND_AUTO`：默认关闭（`0`），因为部分会话多次压缩后仍能稳定工作；如个人希望严格禁止第二次自动压缩，显式设为 `1` 即可。
- **已有状态栏**：不必替换。在原脚本里先 `input=$(cat)`，再加一行 `printf '%s' "$input" | bash "<HUANMA>/scripts/huanma-hook.sh" tap`，后面照常使用 `$input`。
- **版本**：状态栏的 `context_window.used_percentage` 和 PreCompact 拦截都需要较新的 Claude Code（社区资料称拦截从 v2.1.105 起）。旧版本只会显示提示，压缩照常进行。
- **风险**：拦截发生时上下文已接近上限，剩余空间可能不够写完便签。60% 提醒是主防线，拦截只是兜底；卡住时手动 `/compact` 一次。
- 临时状态按会话 ID 的 SHA-256 摘要存在 `${TMPDIR:-/tmp}/huanma-cc-<hash>.*`，可随时删除。

---

## 5. 长期规则放哪（单真源）

Claude Code 有三处会持久化规则：项目 `CLAUDE.md`（随仓库共享）、auto memory（本机、个人）、`.huanma/decisions.json`（任务级）。约定：团队共享的长期规则写 `CLAUDE.md`，个人偏好留在 auto memory，`decisions.json` 只放 `task` 级规则。同一条规则只存一处，其他地方需要时只写引用。

---

## 6. 定向压缩与精确回退

- 噪音集中在连续一段（如一次失败的排查）时，用 `/rewind` 只回退对话、保留代码。
- 确需 🟡 卸鞍时，用 `/compact 保留:<红线与未闭合现场>`，不要无参压缩。
