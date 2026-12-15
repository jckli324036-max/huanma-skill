#!/usr/bin/env bash
# huanma 的 Claude Code hooks（v1.4，可选，其他客户端用不到）。纯 bash，不依赖 jq。
# 配置方法见 references/claude-code.md §4。
# 子命令：statusline | tap | prompt | precompact | session-start
# 环境变量：
#   HUANMA_CTX_WARN              上下文占用体检提醒阈值（默认 60）
#   HUANMA_CC_BLOCK_SECOND_AUTO  设为 1 时拦截第二次自动压缩（默认 0，仅体检提醒不硬拦）

input=$(cat)
flat=$(printf '%s' "$input" | tr -d '\r\n')

# 取第一个同名 JSON 字段的值（字符串或数字）；第二个参数要求先命中父键再向后找
field() {
  src=$flat
  if [ -n "${2:-}" ]; then
    case $flat in
      *"\"$2\""*) src=${flat#*\"$2\"} ;;
      *) return 1 ;;
    esac
  fi
  printf '%s' "$src" \
    | grep -oE "\"$1\"[[:space:]]*:[[:space:]]*(\"[^\"]*\"|[0-9.]+)" \
    | head -n 1 \
    | sed -E 's/^[^:]*:[[:space:]]*//; s/"//g'
}

# 用摘要避免长 ID 截断或清洗后碰撞；无摘要工具时退回清洗值
hash_id() {
  raw=$1
  [ -n "$raw" ] || return 1
  if command -v sha256sum >/dev/null 2>&1; then
    printf '%s' "$raw" | sha256sum | cut -c1-32
  elif command -v shasum >/dev/null 2>&1; then
    printf '%s' "$raw" | shasum -a 256 | cut -c1-32
  else
    printf '%s' "$raw" | tr -cd 'A-Za-z0-9_-' | cut -c1-48
  fi
}

raw_sid=$(field session_id)
sid=$(hash_id "$raw_sid" 2>/dev/null || true)
state=""
[ -n "$sid" ] && state="${TMPDIR:-/tmp}/huanma-cc-$sid"
warn=${HUANMA_CTX_WARN:-60}
case $warn in ''|*[!0-9]*) warn=60 ;; esac

# 原子写小文件，避免直接覆盖可能存在的链接目标
write_atomic() {
  target=$1; val=$2
  tmp=$(mktemp "${target}.XXXXXX" 2>/dev/null) || return 1
  printf '%s' "$val" > "$tmp" && mv -f "$tmp" "$target"
}

# 提取上下文占用率；有 session_id 时才写入临时文件
read_pct() {
  pct=$(field used_percentage context_window) || return 1
  pct=${pct%%.*}
  case $pct in ''|*[!0-9]*) return 1 ;; esac
  [ -n "$state" ] && write_atomic "$state.ctx" "$pct" 2>/dev/null || true
  printf '%s' "$pct"
}

# 仅检查便签头部（首个 ## 之前）是否存在唯一状态行且为 open；不回传任何仓库自由文本
has_single_open_handoff() {
  dir=${CLAUDE_PROJECT_DIR:-$(field cwd | sed 's/\\\\/\\/g')}
  [ -n "$dir" ] || dir=.
  command -v cygpath >/dev/null 2>&1 && dir=$(cygpath -u "$dir")
  f="$dir/.huanma/handoff.md"
  [ -f "$f" ] || return 1
  header=$(head -n 40 "$f" | tr -d '\r' | sed '/^## /q')
  matches=$(printf '%s\n' "$header" | grep -E '^[[:space:]]*-[[:space:]]*\*\*状态\*\*[[:space:]]*(:|：)')
  count=$(printf '%s\n' "$matches" | grep -c . 2>/dev/null || true)
  [ "$count" = "1" ] || return 1
  printf '%s\n' "$matches" | grep -qE '状态\*\*[[:space:]]*(:|：)[[:space:]]*`?open`?([[:space:]]|$)'
}

case "${1:-}" in
  tap)
    read_pct >/dev/null ;;
  statusline)
    if pct=$(read_pct); then printf 'ctx %s%%' "$pct"; else printf 'ctx --'; fi ;;
  prompt)
    [ -n "$state" ] && [ -f "$state.ctx" ] || exit 0
    pct=$(cat "$state.ctx" 2>/dev/null)
    if [ "$pct" -ge "$warn" ] 2>/dev/null; then
      # 原子独占创建标记，防止并发重复提醒
      if ( set -o noclobber; : > "$state.warned" ) 2>/dev/null; then
        echo "[huanma] 体检提醒：上下文已用 ${pct}%（阈值 ${warn}%）。若产出仍稳可继续；若历史已成拖累或到阶段断点，请按 huanma 评估策马 / 卸鞍 / 换马。"
      fi
    fi ;;
  precompact)
    # 仅在显式开启 HUANMA_CC_BLOCK_SECOND_AUTO=1 且已完成过压缩时拦截自动压缩；默认不硬拦
    [ -n "$state" ] || exit 0
    if [ "${HUANMA_CC_BLOCK_SECOND_AUTO:-0}" = "1" ] && [ "$(field trigger)" = auto ] && [ -f "$state.compacted" ]; then
      echo "[huanma] 本会话已完成过上下文压缩，已按配置拦下本次自动压缩：请先按 huanma 评估是否换马。确需继续压缩请手动 /compact 或取消 HUANMA_CC_BLOCK_SECOND_AUTO=1。" >&2
      exit 2
    fi ;;
  session-start)
    case $(field source) in
      compact)
        [ -n "$state" ] && write_atomic "$state.compacted" "1" 2>/dev/null || true
        echo "[huanma] 体检提醒：本会话已完成过压缩。若关键规则与产出仍准确可继续策马；若出现忘规矩、丢细节或已到阶段断点，请按 huanma 换马。" ;;
      startup|clear)
        if has_single_open_handoff; then
          echo "[huanma] 检测到未接手的交接便签（.huanma/handoff.md）。要接手请运行 /jiema；不接手可忽略。"
        fi ;;
    esac ;;
esac
exit 0
