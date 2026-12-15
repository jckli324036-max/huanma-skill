# Handoff 交接便签（单次有效，每次换马覆盖重写）

- **更新日期**：`<YYYY-MM-DD>`
- **任务 ID / 名称**：`<task_id>` — `<一句话任务名>`
- **当前阶段**：`<current_phase>`
- **换马触发原因**：`<阶段切换 / 已压缩≥1次 / 本窗新否决≥2方案 / 重复纠正 / 显式交接>`
- **真源版本 / 摘要**：`<git short sha 或真源更新时间>`

## 0. 职责映射（单真源，覆盖前须核对）
| 职责 | 项目相对路径与位置 | 权限 |
|---|---|---|
| 阶段 (`phase`) | `.huanma/state.json#current_phase` | `rw` |
| 任务 (`tasks`) | `.huanma/state.json#tasks` | `rw` |
| 长期规则 (`global`) | `AGENTS.md` / `CLAUDE.md` | `ro` |
| 任务规则 (`decisions`) | `.huanma/decisions.json#decisions` | `rw` |
| 冲突 (`conflicts`) | `.huanma/decisions.json#conflicts` | `rw` |
| 失败记录 (`failed_approaches`) | `.huanma/state.json#failed_approaches` | `rw` |

## 1. 置顶红线（从有效规则提炼，最多 3 条，允许为空；每条附一句原因）
- 无

## 2. 与下一步直接相关的废案（1–3 条；完整记录留真源）
- 无

## 3. 待确认冲突引用（仅列 ID；新窗口启动时重查真源）
- 无

## 4. 脱敏现场快照（External Truth，严禁原样粘贴堆栈/日志/凭据）
- **涉及文件**：`<相对路径>`
- **已验证事实**：`<对象 + 方式 + 结果>`
- **未验证项 / 错误类型与定位**：`<符号或行号 + 错误类型 + 安全复现步骤>`

## 5. 下一步第一步
- **具体动作**：`<带文件路径或命令>`
- **完成标准**：`<可验证结果>`
- **做完后**：`<继续第二步「…」 / 停下向我汇报>`
