#!/usr/bin/env bash
# huanma 的 Claude Code hooks（v1.4.2，可选，兼容 macOS Bash 3.2 / BSD 工具与 Git Bash）。纯 bash，不依赖 jq。
# 配置方法见 references/claude-code.md §4。
# 子命令：statusline | tap | prompt | precompact | session-start
# 环境变量：
#   HUANMA_CTX_WARN              上下文占用体检提醒阈值（默认 60）
#   HUANMA_CC_BLOCK_SECOND_AUTO  设为 1 时拦截第二次自动压缩（默认 0，仅体检提醒不硬拦）

input=$(cat)
flat=$(printf '%s' "$input" | tr -d '\r\n')

# 取顶层或指定键后的第一个同名 JSON 字段（字符串或数字）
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

# 仅在 context_window 对象本体内提取 used_percentage（支持嵌套对象，绝不越界匹配 rate_limits）
read_ctx_pct_raw() {
  case $flat in
    *'"context_window"'*) ;;
    *) return 1 ;;
  esac
  rest=${flat#*\"context_window\"}
  obj=$(printf '%s' "$rest" | awk '
    BEGIN { depth=0; started=0; in_str=0; esc=0 }
    {
      n = length($0)
      for (i = 1; i <= n; i++) {
        c = substr($0, i, 1)
        if (!started) {
          if (c == "{") { started=1; depth=1; printf "%s", c }
          continue
        }
        printf "%s", c
        if (esc) { esc=0; continue }
        if (c == "\\") { esc=1; continue }
        if (c == "\"") { in_str = !in_str; continue }
        if (!in_str) {
          if (c == "{") depth++
          else if (c == "}") { depth--; if (depth == 0) exit }
        }
      }
    }
  ')
  [ -n "$obj" ] || return 1
  val=$(printf '%s' "$obj" \
    | grep -oE '"used_percentage"[[:space:]]*:[[:space:]]*([0-9]+(\.[0-9]+)?|null)' \
    | head -n 1 \
    | sed -E 's/^[^:]*:[[:space:]]*//')
  case $val in
    ''|null) return 1 ;;
  esac
  pct=${val%%.*}
  case $pct in ''|*[!0-9]*) return 1 ;; esac
  printf '%s' "$pct"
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
tmp_base=${TMPDIR:-/tmp}
tmp_base=${tmp_base%/}
state=""
[ -n "$sid" ] && state="$tmp_base/huanma-cc-$sid"
warn=${HUANMA_CTX_WARN:-60}
case $warn in ''|*[!0-9]*) warn=60 ;; esac

# 原子写小文件，避免直接覆盖可能存在的链接目标
write_atomic() {
  target=$1; val=$2
  tmp=$(mktemp "${target}.XXXXXX" 2>/dev/null) || return 1
  printf '%s' "$val" > "$tmp" && mv -f "$tmp" "$target"
}

# 读取上下文占用率；若为 null/缺失则清空旧缓存，防止沿用过时数值
read_pct() {
  if pct=$(read_ctx_pct_raw); then
    [ -n "$state" ] && write_atomic "$state.ctx" "$pct" 2>/dev/null || true
    printf '%s' "$pct"
    return 0
  else
    [ -n "$state" ] && rm -f "$state.ctx" 2>/dev/null || true
    return 1
  fi
}

# 严格校验便签头部（<=40 行内见 ## 或 EOF）存在唯一状态行且值完整匹配 open / `open`
has_single_open_handoff() {
  dir=${CLAUDE_PROJECT_DIR:-$(field cwd | sed 's/\\\\/\\/g')}
  [ -n "$dir" ] || dir=.
  command -v cygpath >/dev/null 2>&1 && dir=$(cygpath -u "$dir")
  f="$dir/.huanma/handoff.md"
  [ -f "$f" ] || return 1

  # 读取前 41 行判断头部是否在 40 行内结束
  chunk=$(head -n 41 "$f" | tr -d '\r')
  total=$(printf '%s\n' "$chunk" | wc -l | tr -d ' ')
  has_sec=$(printf '%s\n' "$chunk" | head -n 40 | grep -cE '^[[:space:]]*## ' || true)
  if [ "$has_sec" = "0" ] && [ "$total" -gt 40 ]; then
    return 1
  fi

  header=$(printf '%s\n' "$chunk" | head -n 40 | sed '/^[[:space:]]*## /,$d')
  matches=$(printf '%s\n' "$header" | grep -E '^[[:space:]]*-[[:space:]]*\*\*状态\*\*[[:space:]]*(:|：)' || true)
  count=$(printf '%s\n' "$matches" | grep -c . 2>/dev/null || true)
  [ "$count" = "1" ] || return 1

  val=$(printf '%s' "$matches" | sed -E 's/^[[:space:]]*-[[:space:]]*\*\*状态\*\*[[:space:]]*(:|：)[[:space:]]*//; s/[[:space:]]*$//')
  [ "$val" = "open" ] || [ "$val" = '`open`' ]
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
      if ( set -o noclobber; : > "$state.warned" ) 2>/dev/null; then
        echo "[huanma] 新增负载体检提醒：上下文已用 ${pct}%（阈值 ${warn}%）。请按 huanma 做一次快速体检，按需策马 / 卸鞍 / 换马。"
      fi
    fi ;;
  precompact)
    [ -n "$state" ] || exit 0
    if [ "${HUANMA_CC_BLOCK_SECOND_AUTO:-0}" = "1" ] && [ "$(field trigger)" = auto ] && [ -f "$state.compacted" ]; then
      echo "[huanma] 本会话已完成过上下文压缩，已按配置拦下本次自动压缩：请先按 huanma 体检并评估是否换马。确需继续压缩请手动 /compact 或取消 HUANMA_CC_BLOCK_SECOND_AUTO=1。" >&2
      exit 2
    fi ;;
  session-start)
    case $(field source) in
      compact)
        if [ -n "$state" ]; then
          write_atomic "$state.compacted" "1" 2>/dev/null || true
          rm -f "$state.warned" 2>/dev/null || true
        fi
        echo "[huanma] 压缩完成核验提醒：请先对照独立记录核对当前目标、红线约束、已验证事实与下一步（本提醒本身不触发再次压缩）；核对一致可继续策马，存在无法恢复的遗漏或退化再按 huanma 换马。" ;;
      startup|clear)
        if has_single_open_handoff; then
          echo "[huanma] 检测到未接手的交接便签（.huanma/handoff.md）。要接手请运行 /jiema；不接手可忽略。"
        fi ;;
    esac ;;
esac
exit 0
