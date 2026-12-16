# Antigravity 增强适配（可选）

只面向 **Antigravity（IDE / CLI / 2.0）**，利用原生 `hooks.json` 与内置只读 `research` 子 Agent 降低换马摩擦。其他客户端不必读本文件。

下文 `<HUANMA>` 指本技能目录的绝对路径（macOS / Linux 如 `/Users/you/.agents/skills/huanma`，Windows 建议正斜杠如 `C:/Users/you/.agents/skills/huanma`）。

---

## 1. 技能自动发现与优先级

Antigravity 按以下优先级从高到低发现自定义技能：
1. 工作区项目级：`<repo>/.agents/skills/huanma/SKILL.md`
2. 全局配置目录：`~/.gemini/config/skills/huanma/SKILL.md`
3. 通用全局目录：`~/.agents/skills/huanma/SKILL.md`（位于全局配置目录之后；若同时存在则以前者为准）

---

## 2. 探马分工

- **大范围检索 / 多文件排查**：委派 Antigravity 内置只读 **`research`** 子 Agent（运行在只读沙箱中），注明返回格式：`结论 ≤300 字 + 相对路径:行号 + 未核验项`。
- **换马前核验**：主对话先提炼脱敏增量草稿并核实 `git status --short` / `git diff --stat`，再把草稿与摘要交给只读 `research` 子 Agent 对照磁盘与账本核验。如需补查本会话遗漏的用户决定，可传当前会话 `transcript.jsonl` 路径只读核对（注意脱敏，不带回敏感原文）。

---

## 3. Hooks：开窗提醒 + 步数/日志体积防抖体检（可选）

脚本 [`scripts/huanma-agy-hook.py`](../scripts/huanma-agy-hook.py) 仅使用 Python 3 标准库，显式 UTF-8 解码与 ASCII 转义 JSON 输出（免疫 Windows GBK/CP936 乱码），带跨进程文件锁（超时拒绝无锁写入）、目录联结/符号链接校验与原子替换；输出严格匹配 Antigravity camelCase protojson，且绝不回传仓库自由文本。

将对应平台的模板合并进工作区 `.agents/hooks.json` 或全局 `~/.gemini/config/hooks.json`（替换 `<HUANMA>` 为绝对路径）：
- **macOS / Linux**：使用 [`templates/antigravity/hooks.macos.json`](../templates/antigravity/hooks.macos.json)（调用 `python3 -X utf8`；或运行 `bash scripts/install-macos.sh --client antigravity --print-hooks` 生成填好真实路径的片段，`python3` 会自动换成绝对路径）；
- **Windows**：使用 [`templates/antigravity/hooks.json`](../templates/antigravity/hooks.json)（调用 `python -X utf8`）。
- **macOS 从 Dock 启动找不到 Python 时**：桌面应用可能拿不到终端里的 PATH，手动合并时把 `python3` 换成终端里 `command -v python3` 输出的绝对路径。

```json
{
  "huanma": {
    "enabled": true,
    "SessionStart": [
      {
        "type": "command",
        "command": "python3 -X utf8 \"<HUANMA>/scripts/huanma-agy-hook.py\" session-start",
        "timeout": 10
      }
    ],
    "PreInvocation": [
      {
        "type": "command",
        "command": "python3 -X utf8 \"<HUANMA>/scripts/huanma-agy-hook.py\" pre-invocation",
        "timeout": 10
      }
    ]
  }
}
```
*(Windows 用户将上面的 `python3` 改为 `python`。)*

| 子命令 | 事件 | 作用 |
|---|---|---|
| `session-start` | `SessionStart` | 若项目 `.huanma/handoff.md` 头部存在唯一合法 `open` 状态，通过 `injectSteps` 输出固定安全提醒，不自动执行 |
| `pre-invocation` | `PreInvocation` | 仅在每轮用户输入开始（`invocationNum == 0`）检查 `initialNumSteps` 与 `transcriptPath` 体积；超阈值时仅在状态持久化成功后每会话注入一次**新增负载体检提醒**（状态顺畅可继续，不强迫换马） |

- **状态目录与安全边界**：校验最终实际写入目录（含追加的 `scratch/` 与用户临时回退目录），拒绝符号链接、Windows 目录联结（Junction）及解析后超出用户主目录/系统临时目录的路径；不满足安全边界时静默降级不写入。会话 ID 使用 SHA-256 截断摘要防碰撞。
- **可调阈值**：
  - `HUANMA_AGY_STEPS_WARN`：轨迹步数体检阈值，默认 `60`；
  - `HUANMA_AGY_TRANSCRIPT_KB`：会话日志体检阈值（KiB），默认 `256`。
- **客户端差异与降级**：`metadata.user_markdown` 的内联渲染效果取决于具体 Antigravity 客户端实现（模型始终读取 `systemMessage`）；脚本对常规解析异常做 fail-open 返回 `{}`。
- **插件打包**：如需多机或团队一键启停，可将 `SKILL.md` + `hooks.json` + `scripts/huanma-agy-hook.py` 打包为标准 Antigravity Plugin。

---

## 4. 长期规则放哪（单真源）

- 团队/项目共享长期规则放项目 `AGENTS.md` 或 `GEMINI.md`（只读；新增规则未获写权限时输出待应用补丁并标“未持久化”）；
- 任务级规则放 `.huanma/decisions.json`；同一条规则只存一处。
