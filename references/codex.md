# OpenAI Codex CLI 增强适配（可选）

只面向 **OpenAI Codex CLI**，通过自定义只读子 Agent（`tanma.toml`）与 `hooks.json` 补齐原生隔离审计、开窗提醒和压缩防二次失真。其他客户端不必读本文件。

下文 `<HUANMA>` 指本技能目录的绝对路径（Windows 建议正斜杠，如 `C:/Users/you/.agents/skills/huanma`）。

---

## 1. 技能发现

将 `huanma` 放在 `~/.agents/skills/huanma`（或项目 `.agents/skills/huanma`），Codex 可按技能入口或 `AGENTS.md` 直接读取 `SKILL.md`。

---

## 2. 探马分工（`tanma.toml` + 空白上下文隔离）

1. 在 `~/.codex/config.toml`（或项目 `.codex/config.toml`）开启多代理：
   ```toml
   [features]
   multi_agent = true
   ```
2. 将 [`templates/codex/tanma.toml`](../templates/codex/tanma.toml) 复制到 `~/.codex/agents/tanma.toml`（全局）或 `.codex/agents/tanma.toml`（项目级）。
   - `sandbox_mode = "read-only"` 从沙箱层锁死只读，防止审计探马误改文件；
   - 未写死 `model`，默认继承当前会话模型，避免因账号档位差异报错。
3. **关键：显式空白隔离**——Codex 委派子任务默认可能继承父上下文。派 `tanma` 做换马前清醒审计时，**显式选择空白上下文（如 `fork_turns="none"`）**，只传脱敏草稿、`git status --short`、`git diff --stat` 与允许读取的范围。
4. 大范围日常检索可直接用 Codex 内置只读 `explorer` 子 Agent，委派时注明返回 `≤300 字结论 + 相对路径:行号`。

---

## 3. Hooks：开窗提醒 + 压缩计数与提醒（可选）

脚本 [`scripts/huanma-codex-hook.py`](../scripts/huanma-codex-hook.py) 仅使用 Python 3 标准库，跨 Windows / macOS / Linux 运行，不依赖 `jq` 或 Git Bash。

将 [`templates/codex/hooks.json`](../templates/codex/hooks.json) 合并进 `~/.codex/hooks.json`（用户级）或 `.codex/hooks.json`（项目级，替换 `<HUANMA>` 为绝对路径），然后在 Codex 交互界面运行 **`/hooks`** 审核并信任配置哈希（未信任的本地 Hook 会被 Codex 静默跳过）。

| 子命令 | 事件 | 作用 |
|---|---|---|
| `session-start` | `SessionStart` | `startup/clear/resume` 时若 `.huanma/handoff.md` 为 `open`，通过 `additionalContext` 提醒存在未接手便签（不自动执行）；`compact` 时汇报压缩次数 |
| `prompt` | `UserPromptSubmit` | 统计轮次与 `transcript_path` 体积，任一超阈值时每会话仅提醒一次换马 |
| `precompact` | `PreCompact` | 按 `session_id`/`thread_id` 隔离计数；本会话已压缩过且为 `auto` 触发时输出提示至 `stderr` 并返回 `exit 2`（可通过环境变量关闭拦截） |
| `postcompact` | `PostCompact` | 与 `precompact` 协同去重（不重复计数），在压缩完成后注入一次“不再二次压缩、下个闭合点换马”提醒 |

- **可调环境变量**：
  - `HUANMA_CODEX_TURNS_WARN`：轮次预警阈值，默认 `25`；
  - `HUANMA_CODEX_TRANSCRIPT_KB`：会话日志体积阈值（KiB），默认 `256`；
  - `HUANMA_CODEX_BLOCK_SECOND_AUTO`：默认 `1`（第二次 `auto` 压缩返回 `exit 2`）；若当前 Codex 版本或个人习惯不希望拦截，设为 `0` 即可仅计数提醒。
- **版本说明**：不同 Codex CLI 版本对 `PreCompact` 的 `exit 2` 拦截、以及 `hooks.json` 顶层字段支持细节可能随更新调整，首次安装请结合 `/hooks` 实测确认；即使某版本不支持拦截，`PostCompact` 与 `SessionStart` 的计数提醒仍会生效。

---

## 4. 长期规则放哪（单真源）

- 团队/项目长期规则放项目 `AGENTS.md`（每轮自动加载，只读）；
- 任务级规则放 `.huanma/decisions.json`；单次例外不落盘。
