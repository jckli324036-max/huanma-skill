#!/usr/bin/env bash
# Huanma (换马) macOS / Linux 通用安装与配置助手（兼容 macOS 默认 Bash 3.2）
#
# 用法：
#   bash scripts/install-macos.sh [选项]
#
# 选项：
#   --client <all|claude|codex|antigravity>  指定要安装的客户端（默认 all）
#   --with-templates                         同时复制探马 / /jiema 模板（绝不覆盖已有文件）
#   --print-hooks                            打印替换好本机真实路径的 Hooks JSON 片段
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
  --print-hooks                            打印填好本机真实路径的 Hooks JSON 片段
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

# 解析 huanma 仓库绝对路径（不依赖 GNU readlink -f，兼容旧版 macOS）
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
HUANMA_DIR=$(cd "$SCRIPT_DIR/.." && pwd)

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

link_skill() {
  dest_dir="$1"
  dest="$dest_dir/huanma"
  if [ "$dest" = "$HUANMA_DIR" ]; then
    echo "  ✓ 已在目标位置：$dest"
    return 0
  fi
  if [ -L "$dest" ]; then
    current=$(readlink "$dest" 2>/dev/null || true)
    if [ "$current" = "$HUANMA_DIR" ]; then
      echo "  ✓ 软链接已就绪：$dest -> $HUANMA_DIR"
      return 0
    fi
    echo "  ↻ 更新软链接：$dest -> $HUANMA_DIR（原指向：$current）"
    run_cmd ln -sfn "$HUANMA_DIR" "$dest"
    return 0
  fi
  if [ -e "$dest" ]; then
    echo "  ! 跳过：$dest 已存在且不是软链接（为保护你的本地修改，不自动覆盖）"
    return 0
  fi
  run_cmd mkdir -p "$dest_dir"
  run_cmd ln -s "$HUANMA_DIR" "$dest"
  echo "  + 已建立软链接：$dest -> $HUANMA_DIR"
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
  echo "  + 已安装模板：$dst"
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
echo "  ✓ scripts/*.sh 与 scripts/*.py 已设置可执行权限"

# 2. 检查 python3（Hooks 可选依赖）
echo ""
echo "[2/3] 检查可选运行环境"
if command -v python3 >/dev/null 2>&1; then
  py_ver=$(python3 --version 2>&1 || true)
  echo "  ✓ 检测到 $py_ver ($(command -v python3))"
else
  echo "  ! 未检测到 python3（核心 SKILL.md 仍可直接使用；如需启用 Codex / Antigravity Hooks，请运行 xcode-select --install 或 brew install python）"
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
  echo ""
  echo "=== 可选 Hooks 配置片段（已填入你的真实路径，按需合并，绝不自动覆盖你的配置文件） ==="
  if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "claude" ]; then
    echo ""
    echo "--- Claude Code: 合并进 $CLAUDE_CFG/settings.json ---"
    sed "s|<HUANMA>|$HUANMA_DIR|g" <<'EOF'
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
  if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "codex" ]; then
    echo ""
    echo "--- Codex CLI: 合并进 $CODEX_CFG/hooks.json（完成后在 Codex 运行 /hooks 信任） ---"
    sed "s|<HUANMA>|$HUANMA_DIR|g" "$HUANMA_DIR/templates/codex/hooks.macos.json"
  fi
  if [ "$CLIENT" = "all" ] || [ "$CLIENT" = "antigravity" ]; then
    echo ""
    echo "--- Antigravity: 合并进 $AGY_CFG/hooks.json 或项目 .agents/hooks.json ---"
    sed "s|<HUANMA>|$HUANMA_DIR|g" "$HUANMA_DIR/templates/antigravity/hooks.macos.json"
  fi
fi

echo ""
echo "完成！现在可以直接在对话里说：“用换马帮我看看，现在该继续聊、派子代理、压缩，还是开新对话？”"
