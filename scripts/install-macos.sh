#!/usr/bin/env bash
# Huanma (换马) macOS / Linux 通用安装与配置助手（兼容 macOS 默认 Bash 3.2）
#
# 用法：
#   bash scripts/install-macos.sh [选项]
#
# 选项：
#   --client <all|claude|codex|antigravity>  指定要安装的客户端（默认 all）
#   --with-templates                         同时复制探马 / /jiema 模板（绝不覆盖已有文件）
#   --print-hooks                            打印替换好本机真实路径（含 python3 绝对路径）的 Hooks JSON 片段
#   --dry-run                                只预览将要执行的操作，不改动任何文件
#   -h, --help                               显示帮助

set -eu

CLIENT="all"
WITH_TEMPLATES=0
PRINT_HOOKS=0
DRY_RUN=0

usage() {
  cat <<'EOF'
Huanma (换马) macOS / Linux 通用安装助手

用法：
  bash scripts/install-macos.sh [选项]

选项：
  --client <all|claude|codex|antigravity>  指定客户端（默认 all）
  --with-templates                         安装可选探马与 /jiema 模板（不覆盖已有文件）
  --print-hooks                            打印填好本机真实路径（含 python3 绝对路径）的 Hooks JSON 片段
  --dry-run                                仅预览，不修改磁盘
  -h, --help                               显示本帮助
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --client)
      [ $# -ge 2 ] || { echo "错误：--client 缺少参数" >&2; exit 1; }
      CLIENT="$2"
      shift 2
      ;;
    --with-templates)
      WITH_TEMPLATES=1
      shift
      ;;
    --print-hooks)
      PRINT_HOOKS=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "未知参数：$1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

case "$CLIENT" in
  all|claude|codex|antigravity) ;;
  *)
    echo "不支持的 --client 值：$CLIENT（可选：all / claude / codex / antigravity）" >&2
    exit 1
    ;;
esac

# 预览模式下提示一律写“将……”，避免看起来像已经执行
if [ "$DRY_RUN" = "1" ]; then ACT="将"; else ACT="已"; fi

# 解析 huanma 仓库的物理绝对路径（pwd -P 去掉软链接写法；不依赖 GNU readlink -f，兼容旧版 macOS）
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd -P)
HUANMA_DIR=$(cd "$SCRIPT_DIR/.." && pwd -P)

CLAUDE_CFG="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
CODEX_CFG="${CODEX_HOME:-$HOME/.codex}"
AGY_CFG="$HOME/.gemini/config"
UNIVERSAL_SKILLS="$HOME/.agents/skills"

run_cmd() {
  if [ "$DRY_RUN" = "1" ]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

# 转义 sed 替换文本里的 \ & |，防止路径中的 &（如 R&D 目录）被替换成匹配文本
sed_escape() {
  printf '%s' "$1" | sed -e 's/[\\&|]/\\&/g'
}

link_skill() {
  dest_dir="$1"
  dest="$dest_dir/huanma"
  # 用 -ef 按实际目录比较，不受尾斜杠或软链接写法影响
  if [ -e "$dest" ] && [ "$dest" -ef "$HUANMA_DIR" ]; then
    if [ -L "$dest" ]; then
      echo "  ✓ 软链接已就绪：$dest -> $HUANMA_DIR"
    else
      echo "  ✓ 已在目标位置：$dest"
    fi
    return 0
  fi
  if [ -L "$dest" ]; then
    current=$(readlink "$dest" 2>/dev/null || true)
    echo "  ↻ ${ACT}更新软链接：$dest -> $HUANMA_DIR（原指向：$current）"
    run_cmd ln -sfn "$HUANMA_DIR" "$dest"
    return 0
  fi
  if [ -e "$dest" ]; then
    echo "  ! 跳过：$dest 是另一份独立副本，对应客户端会继续使用它，而不是本目录。"
    echo "    确认里面没有你的本地修改后，删除或改名该目录，再重跑本脚本即可改为软链接。"
    return 0
  fi
  run_cmd mkdir -p "$dest_dir"
  run_cmd ln -s "$HUANMA_DIR" "$dest"
  echo "  + ${ACT}建立软链接：$dest -> $HUANMA_DIR"
}

copy_if_absent() {
  src="$1"
  dst="$2"
  dst_dir=$(dirname "$dst")
  if [ -e "$dst" ]; then
    echo "  = 跳过已有文件：$dst"
    return 0
  fi
  run_cmd mkdir -p "$dst_dir"
  run_cmd cp "$src" "$dst"
  echo "  + ${ACT}安装模板：$dst"
}

# 填入真实路径；找到可用 python3 时改用加引号的绝对路径（从 Dock 启动的桌面客户端可能拿不到终端里的 PATH）
render_py_hooks() {
  if [ -n "$PY_BIN" ]; then
    sed -e "s|<HUANMA>|$HUANMA_SED|g" -e "s|python3 -X utf8|\\\\\"$PY_SED\\\\\" -X utf8|g" "$1"
  else
    sed -e "s|<HUANMA>|$HUANMA_SED|g" "$1"
  fi
}

echo "=== Huanma (换马) macOS / Linux 安装检查 ==="
echo "技能目录：$HUANMA_DIR"

# 1. 确保脚本具备可执行权限
echo ""
echo "[1/3] 检查脚本执行权限"
for f in "$HUANMA_DIR"/scripts/*.sh "$HUANMA_DIR"/scripts/*.py; do
  [ -f "$f" ] || continue
  run_cmd chmod +x "$f"
done
echo "  ✓ scripts/*.sh 与 scripts/*.py ${ACT}设置可执行权限"

# 2. 检查 python3（只有 Codex / Antigravity Hooks 需要）
#    macOS 未装命令行开发者工具时，/usr/bin/python3 只是占位程序，一调用就弹安装窗口，所以先查 xcode-select 再调用
echo ""
echo "[2/3] 检查可选运行环境"
PY_BIN=""
py_hint="核心 SKILL.md 不受影响；Codex / Antigravity Hooks 需要 Python 3.8+，可运行 xcode-select --install 或 brew install python 后重跑本脚本"
py_path=$(command -v python3 2>/dev/null || true)
if [ -z "$py_path" ]; then
  echo "  ! 未检测到 python3（$py_hint）"
elif [ "$py_path" = "/usr/bin/python3" ] && [ "$(uname -s)" = "Darwin" ] && ! xcode-select -p >/dev/null 2>&1; then
  echo "  ! /usr/bin/python3 只是系统占位程序（未安装命令行开发者工具），为免弹出安装窗口未调用它（$py_hint）"
elif py_ver=$("$py_path" -c 'import sys; assert sys.version_info >= (3, 8); print("%d.%d.%d" % sys.version_info[:3])' </dev/null 2>/dev/null); then
  PY_BIN=$py_path
  echo "  ✓ 检测到 Python $py_ver（$PY_BIN）"
else
  echo "  ! $py_path 无法正常运行或版本低于 3.8（$py_hint）"
fi

# 3. 链接技能与可选模板
echo ""
echo "[3/3] 配置客户端技能目录（目标：$CLIENT）"

# 通用目录（Antigravity / Codex / 其他支持 .agents 的客户端）
link_skill "$UNIVERSAL_SKILLS"

if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "antigravity" ]; then
  if [ -d "$HOME/.gemini" ] || [ "$CLIENT" = "antigravity" ]; then
    link_skill "$AGY_CFG/skills"
  fi
fi

if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "claude" ]; then
  if [ -d "$CLAUDE_CFG" ] || [ "$CLIENT" = "claude" ]; then
    link_skill "$CLAUDE_CFG/skills"
    if [ "$WITH_TEMPLATES" = "1" ]; then
      copy_if_absent "$HUANMA_DIR/templates/claude-code/tanma.md" "$CLAUDE_CFG/agents/tanma.md"
      copy_if_absent "$HUANMA_DIR/templates/claude-code/jiema.md" "$CLAUDE_CFG/commands/jiema.md"
    fi
  else
    echo "  - 未检测到 Claude Code 目录（$CLAUDE_CFG），已跳过（如需强制安装请传 --client claude）"
  fi
fi

if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "codex" ]; then
  if [ -d "$CODEX_CFG" ] || [ "$CLIENT" = "codex" ]; then
    if [ "$WITH_TEMPLATES" = "1" ]; then
      copy_if_absent "$HUANMA_DIR/templates/codex/tanma.toml" "$CODEX_CFG/agents/tanma.toml"
    fi
  else
    echo "  - 未检测到 Codex 目录（$CODEX_CFG），已跳过（如需强制安装请传 --client codex）"
  fi
fi

if [ "$PRINT_HOOKS" = "1" ]; then
  HUANMA_SED=$(sed_escape "$HUANMA_DIR")
  PY_SED=$(sed_escape "$PY_BIN")
  echo ""
  echo "=== 可选 Hooks 配置片段（已填入你的真实路径，按需合并，绝不自动覆盖你的配置文件） ==="
  if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "claude" ]; then
    echo ""
    echo "--- Claude Code: 合并进 $CLAUDE_CFG/settings.json ---"
    sed "s|<HUANMA>|$HUANMA_SED|g" <<'EOF'
{
  "statusLine": { "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" statusline" },
  "hooks": {
    "UserPromptSubmit": [{ "hooks": [{ "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" prompt" }] }],
    "PreCompact": [{ "hooks": [{ "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" precompact" }] }],
    "SessionStart": [{ "matcher": "startup|clear|compact", "hooks": [{ "type": "command", "command": "bash \"<HUANMA>/scripts/huanma-hook.sh\" session-start" }] }]
  }
}
EOF
  fi
  if [ -z "$PY_BIN" ] && { [ "$CLIENT" = "all" ] || [ "$CLIENT" = "codex" ] || [ "$CLIENT" = "antigravity" ]; }; then
    echo ""
    echo "（未找到可用的 python3：下方片段仍写 python3。装好 Python 后重跑本命令，会自动换成绝对路径。）"
  fi
  if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "codex" ]; then
    echo ""
    echo "--- Codex CLI: 合并进 $CODEX_CFG/hooks.json（完成后在 Codex 运行 /hooks 信任） ---"
    render_py_hooks "$HUANMA_DIR/templates/codex/hooks.macos.json"
  fi
  if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "antigravity" ]; then
    echo ""
    echo "--- Antigravity: 合并进 $AGY_CFG/hooks.json 或项目 .agents/hooks.json ---"
    render_py_hooks "$HUANMA_DIR/templates/antigravity/hooks.macos.json"
  fi
fi

echo ""
if [ "$DRY_RUN" = "1" ]; then
  echo "预览结束，未改动任何文件。确认无误后去掉 --dry-run 重新运行即可。"
else
  echo "完成！现在可以直接在对话里说：“用换马帮我看看，现在该继续聊、派子代理、压缩，还是开新对话？”"
fi
