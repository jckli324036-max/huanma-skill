#!/usr/bin/env bash
# huanma 的 Claude Code hooks（可选，其他客户端用不到）。纯 bash，不依赖 jq。
# 配置方法见 references/claude-code.md §4。
# 子命令：statusline | tap | prompt | precompact | session-start
# 环境变量：HUANMA_CTX_WARN（上下文占用提醒阈值，默认 60）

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

sid=$(field session_id | tr -cd 'A-Za-z0-9_-')
state=""
[ -n "$sid" ] && state="${TMPDIR:-/tmp}/huanma-$sid"
warn=${HUANMA_CTX_WARN:-60}

# 提取上下文占用率；有 session_id 时才写入临时文件，避免多会话碰撞
read_pct() {
  pct=$(field used_percentage context_window) || return 1
  pct=${pct%%.*}
  case $pct in ''|*[!0-9]*) return 1 ;; esac
  [ -n "$state" ] && printf '%s' "$pct" > "$state.ctx"
  printf '%s' "$pct"
}

# 项目里有状态为 open 的便签时输出其路径
handoff_open() {
  dir=${CLAUDE_PROJECT_DIR:-$(field cwd | sed 's/\\\\/\\/g')}
  [ -n "$dir" ] || dir=.
  command -v cygpath >/dev/null 2>&1 && dir=$(cygpath -u "$dir")
  f="$dir/.huanma/handoff.md"
  [ -f "$f" ] \
    && grep -m 1 '^- \*\*状态\*\*' "$f" | tr -d '\r' | grep -qE '状态\*\*(:|：)[[:space:]]*`?open`?([[:space:]]|$)' \
    && printf '%s' "$f"
}

case "${1:-}" in
  tap)
    read_pct >/dev/null ;;
  statusline)
    if pct=$(read_pct); then printf 'ctx %s%%' "$pct"; else printf 'ctx --'; fi ;;
  prompt)
    [ -n "$state" ] && [ -f "$state.ctx" ] && [ ! -f "$state.warned" ] || exit 0
    pct=$(cat "$state.ctx")
    if [ "$pct" -ge "$warn" ] 2>/dev/null; then
      : > "$state.warned"
      echo "[huanma] 上下文已用 ${pct}%（提醒阈值 ${warn}%）：到下一个闭合点请按 huanma 换马。"
    fi ;;
  precompact)
    [ -n "$state" ] || exit 0
    n=$(cat "$state.compact" 2>/dev/null); n=${n:-0}
    if [ "$(field trigger)" = auto ] && [ "$n" -ge 1 ]; then
      echo "[huanma] 本会话已压缩过 ${n} 次，已拦下这次自动压缩：请先按 huanma 换马（写脱敏快照，生成开场词）。确需压缩请手动 /compact。" >&2
      exit 2
    fi
    echo $((n + 1)) > "$state.compact" ;;
  session-start)
    case $(field source) in
      compact)
        n=1
        [ -n "$state" ] && n=$(cat "$state.compact" 2>/dev/null)
        n=${n:-1}
        echo "[huanma] 本会话已压缩 ${n} 次：按 huanma 规则不再二次压缩，在下一个闭合点换马。" ;;
      startup|clear)
        f=$(handoff_open) || exit 0
        when=$(grep -m 1 '^- \*\*写于\*\*' "$f" | tr -d '\r' | sed 's/.*写于\*\*：//; s/`//g')
        echo "[huanma] 有未接手的交接便签（写于 ${when:-未知}）。要接手请运行 /jiema；不接手可忽略。" ;;
    esac ;;
esac
exit 0
