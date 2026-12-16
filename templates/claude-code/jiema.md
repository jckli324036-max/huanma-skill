---
description: 接手上一个窗口留下的换马交接
disable-model-invocation: true
allowed-tools: Bash(git rev-parse:*), Bash(git status:*), Bash(git log:*), Bash(git merge-base:*), Bash(git hash-object:*), Bash(shasum -a 256:*), Bash(sha256sum:*)
---

交接便签：
@.huanma/handoff.md

请严格按 `huanma` 接马规程（`references/conflict-and-schema.md` §5）接手上方便签：
1. 核对便签头部唯一 `状态`（必须为 `open`）与 `交接编号`（缺失、重复或非 `open` 即停）；按便签头部“职责映射”无条件重查任务状态、适用决策与未决冲突（默认 `.huanma/state.json` 与 `.huanma/decisions.json`），核验当前授权。
2. 核对基线与第一步依赖文件摘要：先判断是否为 Git 工作树——若是，`HEAD` 等于基线或基线是 `HEAD` 祖先（`git merge-base --is-ancestor`）且关键文件 `git hash-object` 摘要一致即通过（多了新提交用一句话带过）；回退、分叉或关键文件摘要变化即停。非 Git 项目直接核对第 4 节关键文件与摘要。
3. 跑第 5 节只读开局冒烟检查；全部通过后复核状态与编号未变，再改为 `consumed <当天日期>`，除便签与第一步直接涉及文件外不扫全仓，用一行说明从哪接手，同一轮直接执行第 5 节第一步（不复述、不问是否开始）。
4. 任一核验未通过时，保留 `open` 不消费便签，不执行受影响动作，只用一句直白人话向用户说明原因和可选方案（SHA 与哈希仅在用户追问时展示）。
