# OpenAI Codex CLI 增强适配（可选）

只面向 **OpenAI Codex CLI / Codex Desktop（实测 0.178+）**，通过自定义子 Agent（`tanma.toml`）与 `hooks.json` 补齐开窗提醒、上下文负载预警和防二次自动压缩。其他客户端不必读本文件。

下文 `<CODEX_HOME>` 指环境变量 `CODEX_HOME` 指向的目录（未设置时默认为 `~/.codex`）；`<HUANMA>` 指本技能目录的绝对路径（Windows 建议正斜杠，如 `C:/Users/you/.agents/skills/huanma`）。

---

## 1. 技能发现

将 `huanma` 放在 `~/.agents/skills/huanma`（或项目 `.agents/skills/huanma`），Codex 可按技能入口或项目 `AGENTS.md` 直接读取 `SKILL.md`。

---

## 2. 探马分工（`tanma.toml` + 空白上下文隔离）

1. 在 `<CODEX_HOME>/config.toml`（或项目 `.codex/config.toml`）启用多代理（推荐配置）：
   ```toml
   [agents]
   enabled = true
   ```
   *(注：旧版 `[features] multi_agent = true` 已标记为 deprecated，仅作 V1 兼容。)*
2. 将 [`templates/codex/tanma.toml`](../templates/codex/tanma.toml) 复制到 `<CODEX_HOME>/agents/tanma.toml`（全局）或 `.codex/agents/tanma.toml`（项目级）。
   - 未写死 `model`，实测默认继承父会话模型；
   - **重要权限边界**：根据 OpenAI 官方权限模型与实机验证，自定义 Agent 文件中的 `sandbox_mode` **不会覆盖父会话权限**（例如父会话为 `workspace-write` 时，子 Agent 仍继承写权限）。因此 `tanma` 的只读要求属于**行为约束**而非强制沙箱隔离；内置 `explorer` 同样不保证天然只读。需要强制只读审计时，请使用独立的只读 Codex 会话，或由宿主提供经过确认的只读权限环境；无法确认时在核验报告中标明“未实现权限隔离”。
3. **空白上下文参数（区分 V1 / V2）**：委派前检查当前宿主公开的工具参数：
   - **V1 接口**：使用 `fork_context=false`（默认空白）；
   - **V2 接口**：使用 `fork_turns="none"`（默认继承父历史，务必显式传 `"none"`）。
   - 仅传脱敏草稿、`git status --short` / `git diff --stat` 摘要与允许读取范围；角色选择参数仅在宿主提供时使用。

---

## 3. Hooks：开窗提醒 + 压缩防二次失真（可选）

脚本 [`scripts/huanma-codex-hook.py`](../scripts/huanma-codex-hook.py) 仅使用 Python 3 标准库，内部显式使用 UTF-8 解码与 ASCII 转义 JSON 输出（免疫 Windows GBK/CP936 乱码与 Emoji 崩溃），带跨进程文件锁 + 原子替换，绝不回传仓库中的自由文本。

将 [`templates/codex/hooks.json`](../templates/codex/hooks.json) 合并进 `<CODEX_HOME>/hooks.json`（用户级）或 `.codex/hooks.json`（项目级，替换 `<HUANMA>` 为绝对路径），然后在 Codex 交互界面运行 **`/hooks`** 审核并信任配置哈希。

### Codex 四事件真实协议（经 0.178 实测）

| 子命令 | 事件 | 协议行为 | 作用 |
|---|---|---|---|
| `session-start` | `SessionStart` | 输出 `hookSpecificOutput.additionalContext` | `startup / clear / resume` 时若 `.huanma/handoff.md` 头部存在唯一 `open` 状态，输出固定安全提醒（不回传文件内容、不处理 `fork`）；`compact` 时置位 `has_compacted=true` 并发出**体检提醒**（产出仍稳可继续策马） |
| `prompt` | `UserPromptSubmit` | 输出 `hookSpecificOutput.additionalContext` | 统计主会话轮次（自动跳过带 `agent_id` 的 V1 子任务）与 `transcript_path` 体积，任一超阈值时每会话仅发一次**体检提醒** |
| `precompact` | `PreCompact` | **不靠 `exit 2`**；需中止时输出 `{"continue": false, "stopReason": "..."}` 并 `exit 0` | 只读查询 `has_compacted`；默认不硬拦，仅当显式设 `HUANMA_CODEX_BLOCK_SECOND_AUTO=1` 且 `trigger=="auto"` 时中止第二次自动压缩 |
| `postcompact` | `PostCompact` | **不输出 JSON 上下文**（静默更新状态） | 压缩真正完成后幂等置位 `has_compacted=true`（取消或失败的压缩不产生虚假计数） |

- **可调环境变量**：
  - `HUANMA_CODEX_TURNS_WARN`：轮次体检阈值，默认 `25`；
  - `HUANMA_CODEX_TRANSCRIPT_KB`：会话日志体检阈值（KiB），默认 `256`；
  - `HUANMA_CODEX_BLOCK_SECOND_AUTO`：**默认关闭（`"0"`）**，因为压缩次数只是体检信号而非强制换马依据，且上下文耗尽时硬中止可能阻碍生成交接内容；仅当明确设为 `"1"` 时才中止第二次自动压缩。

---

## 4. 长期规则放哪（单真源）

- 团队/项目长期规则放项目 `AGENTS.md`（Codex 在**会话启动时构建有效指令链**，默认只读；新增长期规则未获写权限时输出待应用补丁并标“未持久化”）；
- 任务级规则放 `.huanma/decisions.json`；单次例外不落盘。
