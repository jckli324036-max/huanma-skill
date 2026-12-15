# Huanma Schema 与冲突细则（按需查阅）

本文档定义 `.huanma/` 账本的最小写入约束、作用域覆盖规则、冲突数据结构与归档规范。

---

## 1. 初始化与写入约束（防假数据）

- 初始模板中 `decisions / conflicts / tasks / failed_approaches / key_files` **均为 `[]`**。未知可选值省略或填 `null`，禁止把占位日期（如 `YYYY-MM-DD`）或示例 ID（如 `D001`）落盘。
- 已有 JSON 解析失败或 `schema_version` 不兼容时，**保留原件并提示用户**，禁止用空模板覆盖。
- 写入前检查：ID 唯一、引用目标存在、同一事件重复补录不新增重复条目。

---

## 2. 三层作用域与覆盖规则

| 作用域 | 存储位置 | 必须绑定 | 失效条件 |
|---|---|---|---|
| `global` | 优先写入项目 `AGENTS.md` / `CLAUDE.md` 的“已定规则”段（或映射的真源） | 当前项目，不绑定任务 | 被明确替代（`superseded`）或撤销 |
| `task` | `.huanma/decisions.json`（或映射文件） | 有效的 `task_id` | 任务进入 `done` 或 `cancelled` |
| `once` | 默认不落盘；仅跨步需追踪时写入 | `task_id` + 稳定 `operation_id`（重试沿用同 ID） | 指定操作完成或取消 |

- **覆盖合法性**：先筛选当前对象适用的有效规则，再按 `once > task > global` 比较。`overrides` 必须指向同主题、范围更宽的有效规则。
- **进入冲突队列的条件**：同级互斥、跨主题隐性违背（如“零新依赖”vs“引入图表库”）、适用对象不明，或上层规则换版后与仍在生效的局部例外冲突。

---

## 3. `conflicts` 条目结构

冲突只在指定真源维护；相同 `old_ids + candidate + scope/target` 只登记一次。

```json
{
  "id": "C001",
  "old_ids": ["D012"],
  "candidate": {
    "topic": "audio",
    "rule": "本期导出加入轻背景音乐",
    "scope": "task",
    "target": "T008"
  },
  "status": "pending",
  "resolution": null,
  "effective_rule_id": null,
  "created_at": "2026-12-15"
}
```

- `status` 枚举：`pending | resolved`。
- 解决时允许：**新覆盖旧**（旧标 `superseded`）、**仅本次生效**（保留旧规则、新增窄范围覆盖）、**拆分适用条件**，或**撤回新候选、保留原决定**。
- `conflict_pending` 由适用于当前动作的 `status == "pending"` 条目动态计算；`handoff.md` 仅引用冲突 ID，新窗口启动时重查真源。

---

## 4. `tasks` 与 `failed_approaches` 约束

### `tasks`
- `status` 枚举：`pending | in_progress | done | cancelled`。
- 标为 `done` 时 `evidence` **必须非空**，至少写明：**核验对象 + 核验方式 + 结果**（“文件存在”只证明文件存在，不等于功能或测试通过）。

### `failed_approaches`
- 绑定 `task_id`，区分 `kind`：`technical_failure | user_rejected`，并记录 `precondition`（适用前提）。
- **技术失败**：仅在前提相同且原因仍成立时阻止重试；前提改变（如升级依赖）允许复验。
- **长期用户禁令**：归入 `global` 决策，不混在单任务失败记录里。

---

## 5. 按需归档（冷热分离）

- 若项目在 Git 中，Git 历史本身就是天然归档，不必频繁手工搬运。
- 仅当热文件中终态条目过多（如某类终态 >20 条）影响可读性时，按需执行归档：
  1. 每类终态分别保留最近 20 条，仅迁移超额、最旧且**无任何活跃冲突或例外引用**的条目（任务专属失败记录随任务迁移）。
  2. 先按不可复用 ID 写入 `.huanma/archive.json` 并校验可读，再从热文件移除。
  3. 若归档中已存在同 ID 但内容不同，**立刻停止迁移**并保留两边原件。
