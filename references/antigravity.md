# Antigravity 增强适配（可选）

只面向 **Antigravity（IDE / CLI / 2.0）**，利用原生 `hooks.json` 与内置只读 `research` 子 Agent 降低换马摩擦。其他客户端不必读本文件。

下文 `<HUANMA>` 指本技能目录的绝对路径（Windows 建议正斜杠，如 `C:/Users/you/.agents/skills/huanma`）。

---

## 1. 技能自动发现

Antigravity 自动扫描以下位置（按优先级从高到低）：
- 项目级：`<repo>/.agents/skills/huanma/SKILL.md`
- 全局级：`~/.agents/skills/huanma/SKILL.md` 或 `~/.gemini/config/skills/huanma/SKILL.md`

---

## 2. 探马分工

- **大范围检索 / 多文件排查**：直接委派 Antigravity 内置只读 **`research`** 子 Agent（运行在只读沙箱中，天然无法改业务代码或写账本），委派提示中注明返回格式：`结论 ≤300 字 + 相对路径:行号 + 未核验项`。
- **换马前核验**：主对话先提炼脱敏增量草稿并运行 `git status --short` / `git diff --stat`，再把草稿与输出交给只读 `research` 子 Agent 对照磁盘与账本核验。如需补查本会话遗漏的用户决定，可把当前会话的 `transcript.jsonl` 路径传给探马只读核对（注意脱敏，不原样带回敏感内容）。

---

## 3. Hooks：开窗提醒 + 步数/日志体积防抖预警（可选）

脚本 [`scripts/huanma-agy-hook.py`](../scripts/huanma-agy-hook.py) 仅使用 Python 3 标准库，兼容 Windows（`cmd /c`）与 macOS / Linux（`sh -c`），严格按 Antigravity `hooks.json` 规范输出 camelCase protojson。

将 [`templates/antigravity/hooks.json`](../templates/antigravity/hooks.json) 合并进工作区 `.agents/hooks.json` 或全局 `~/.gemini/config/hooks.json`（替换 `<HUANMA>` 为绝对路径）：

```json
{
  "huanma": {
    "enabled": true,
    "SessionStart": [
      {
        "type": "command",
        "command": "python \"<HUANMA>/scripts/huanma-agy-hook.py\" session-start",
        "timeout": 10
      }
    ],
    "PreInvocation": [
      {
        "type": "command",
        "command": "python \"<HUANMA>/scripts/huanma-agy-hook.py\" pre-invocation",
        "timeout": 10
      }
    ]
  }
}
```

| 子命令 | 事件 | 作用 |
|---|---|---|
| `session-start` | `SessionStart` | 若项目 `.huanma/handoff.md` 状态为 `open`，通过 `injectSteps` + `user_markdown` 在界面提示有未接手便签，不自动执行 |
| `pre-invocation` | `PreInvocation` | 仅在每轮用户输入开始（`invocationNum == 0`）检查 `initialNumSteps` 与 `transcriptPath` 体积；超阈值时每会话仅注入一次换马提醒（状态记录在 `artifactDirectoryPath/scratch/huanma-agy-<conversationId>.json` 防抖） |

- **可调阈值**：
  - `HUANMA_AGY_STEPS_WARN`：轨迹步数阈值，默认 `60`；
  - `HUANMA_AGY_TRANSCRIPT_KB`：会话日志体积阈值（KiB），默认 `256`。
- **安全降级**：任何解析异常或缺失字段都静默输出 `{}` 并返回退出码 `0`，绝不阻塞主对话。
- **插件打包**：如需在多台机器或团队内一键启停，可将 `SKILL.md` + `hooks.json` + `scripts/huanma-agy-hook.py` 打包为标准 Antigravity Plugin（参见内置 `plugin` / `agy-customizations` 指南）。

---

## 4. 长期规则放哪（单真源）

- 团队/项目共享的长期规则放项目 `AGENTS.md` 或 `GEMINI.md`（只读挂载进上下文）；
- 任务级规则放 `.huanma/decisions.json`；同一条规则只存一处。
