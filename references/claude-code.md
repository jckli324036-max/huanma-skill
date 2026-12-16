# Claude Code 增强适配（可选）

只面向 **Claude Code**，用原生子 Agent、斜杠命令和 Hooks 代替模型“自觉”。Codex / Antigravity / Cursor 不必读本文件。

下文 `<CFG>` 指 Claude 配置目录（设置了 `CLAUDE_CONFIG_DIR` 就是它，否则是 `~/.claude`）；`<HUANMA>` 指本技能目录的绝对路径（macOS / Linux 如 `/Users/you/.agents/skills/huanma`，Windows 用正斜杠如 `C:/Users/you/.agents/skills/huanma`）。

---

## 1. 让 Claude Code 扫描到本技能

```powershell
# Windows PowerShell
$cfg = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { "$HOME\.claude" }
New-Item -ItemType Junction -Path "$cfg\skills\huanma" -Target "$HOME\.agents\skills\huanma"
```

macOS / Linux：运行 `bash ~/.agents/skills/huanma/scripts/install-macos.sh --client claude` 自动完成；或手动：

```bash
cfg="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
mkdir -p "$cfg/skills" && ln -s ~/.agents/skills/huanma "$cfg/skills/huanma"
```

---

## 2. 探马分工

- **大范围检索**：直接用内置的只读 `Explore` 子 Agent，委派时写明返回格式（结论 ≤300 字 + `文件:行号`）。
- **换马前核验**：把 [`templates/claude-code/tanma.md`](../templates/claude-code/tanma.md) 复制到 `<CFG>/agents/tanma.md`。它只有 Read / Grep / Glob，不给 Bash：主窗口先核实 `git status --short` 和 `git diff --stat`，把脱敏摘要连同草稿贴进委派提示。
- **查漏记的决定**：当前会话记录在 `<CFG>/projects/<编码后的项目路径>/<session_id>.jsonl`，把路径交给 tanma。`tanma.md` 已明确过滤 `isCompactSummary`、`isMeta` 与系统命令注入，且每条仅截取前 300 字防爆上下文。

---

## 3. 接马命令 `/jiema`

把 [`templates/claude-code/jiema.md`](../templates/claude-code/jiema.md) 复制到 `<CFG>/commands/jiema.md`，所有项目通用。
- 已设置 `disable-model-invocation: true`（仅允许用户显式调用 `/jiema`）；
- 已放行 `git rev-parse`、`git status`、`git log`、`git merge-base`、`git hash-object` 只读校验命令，以及非 Git 项目算摘要用的 `shasum -a 256`（macOS）/ `sha256sum`（Linux、Git Bash），无需频繁弹窗确认；
- 接马详细规程统一指向 [`references/conflict-and-schema.md`](conflict-and-schema.md) §5，新窗口只需 `/clear` → `/jiema`。

---

## 4. Hooks：体检提醒与防呆（可选）

脚本 [`scripts/huanma-hook.sh`](../scripts/huanma-hook.sh) 是纯 bash（无 `jq` 依赖），支持嵌套 `context_window` 对象提取（不越界误读 `rate_limits`），空值自动清理旧缓存，压缩后自动重置 `.warned` 以便后续新一轮负载能再次体检提醒。把下面内容合并进 `<CFG>/settings.json`（`<HUANMA>` 换成绝对路径）：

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
| `statusline` | 状态栏 | 严格提取 `context_window.used_percentage` 显示 `ctx NN%`（`null`/缺失时清缓存显示 `ctx --`） |
| `prompt` | `UserPromptSubmit` | 占用率达阈值时，用原子独占标记发出一次**新增负载体检提醒** |
| `precompact` | `PreCompact` | 默认不硬拦；仅在显式设 `HUANMA_CC_BLOCK_SECOND_AUTO=1` 且已压缩过时拦下自动压缩（`exit 2`），手动 `/compact` 不拦 |
| `session-start` | `SessionStart` | `compact` 时置位已压缩标记、清除 `.warned` 并发出**压缩完成核验提醒**（该提醒本身不触发再次压缩）；`startup` / `clear` 时若便签头部有唯一合法 `open` 状态，输出固定安全提醒，提示运行 `/jiema` |

- **可调环境变量**：
  - `HUANMA_CTX_WARN`：体检提醒阈值，默认 `60`。**注意**：若设置了自定义 `autoCompactWindow`（例如 1M 窗口但自动压缩点设在 500k），建议把阈值设为**自动压缩点 × 0.6**（先观察一次自动压缩前状态栏最高读数再定）。
  - `HUANMA_CC_BLOCK_SECOND_AUTO`：默认关闭（`0`）；如个人希望严格阻止第二次自动压缩，显式设为 `1`。
- **已有状态栏**：不必替换。在原脚本里先 `input=$(cat)`，再加一行 `printf '%s' "$input" | bash "<HUANMA>/scripts/huanma-hook.sh" tap`，后面照常使用 `$input`。
- **版本与风险**：拦截默认关闭；若显式开启拦截，触发时上下文已接近上限，剩余空间可能不够写便签，此时手动 `/compact` 一次即可。旧版不支持 PreCompact 拦截的客户端只会忽略拦截、压缩照常进行。
- 临时状态按会话 ID 的 SHA-256 摘要存在 `${TMPDIR:-/tmp}/huanma-cc-<hash>.*`，可随时删除。

---

## 5. 长期规则放哪（单真源）

团队共享的长期规则写 `CLAUDE.md`，个人偏好留在 auto memory，`.huanma/decisions.json` 只放 `task` 级规则。同一条规则只存一处，其他地方需要时只写引用。

---

## 6. 定向压缩与精确回退

- 噪音集中在连续一段（如一次失败的排查）时，用 `/rewind` 只回退对话、保留代码。
- 确需 🟡 卸鞍时，先存 `.huanma/checkpoint.md`，再用 `/compact 保留:<红线与未闭合现场>`。
