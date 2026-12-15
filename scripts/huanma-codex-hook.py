#!/usr/bin/env python3
"""Huanma (换马) lifecycle hooks for OpenAI Codex CLI (hooks.json).

Zero third-party dependencies (Python 3 stdlib only). Works on Windows, macOS,
and Linux without bash/jq quirks.

Subcommands:
  session-start   Detect open .huanma/handoff.md on startup/clear/resume, or report
                  compaction count after compact.
  prompt          On UserPromptSubmit, warn once when turn count or transcript size
                  exceeds threshold.
  precompact      Track per-session compaction count; optionally block a 2nd auto
                  compaction (exit 2 with stderr message).
  postcompact     Confirm compaction completion without double-counting and inject
                  a reminder to hand off at the next closed boundary.

Environment variables:
  HUANMA_CODEX_TURNS_WARN         Turn-count warning threshold (default: 25)
  HUANMA_CODEX_TRANSCRIPT_KB      Transcript size threshold in KiB (default: 256)
  HUANMA_CODEX_BLOCK_SECOND_AUTO  "1" (default) to exit 2 on 2nd auto compaction,
                                  "0" to warn/count without blocking.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

STATUS_OPEN_RE = re.compile(r"^\s*-\s*\*\*状态\*\*\s*[:：]\s*`?open`?(?:\s|$)")
WRITTEN_AT_RE = re.compile(r"^\s*-\s*\*\*写于\*\*\s*[:：]\s*(.+?)\s*$")


def read_stdin_json() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def emit_context(event_name: str, text: str) -> None:
    payload = {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": text,
        }
    }
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))
    sys.stdout.flush()


def safe_session_id(payload: dict) -> str:
    for key in ("session_id", "thread_id"):
        val = payload.get(key)
        if isinstance(val, str):
            cleaned = re.sub(r"[^A-Za-z0-9_-]", "", val)
            if cleaned:
                return cleaned
    return ""


def parse_int_env(name: str, default: int) -> int:
    try:
        val = int(os.environ.get(name, str(default)))
        return val if val > 0 else default
    except Exception:
        return default


def state_path(sid: str) -> Path:
    return Path(tempfile.gettempdir()) / f"huanma-codex-{sid}.json"


def load_state(sid: str) -> dict:
    if not sid:
        return {}
    p = state_path(sid)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(sid: str, data: dict) -> None:
    if not sid:
        return
    p = state_path(sid)
    try:
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def inspect_open_handoff(cwd: str) -> tuple[bool, str]:
    base = Path(cwd) if cwd else Path.cwd()
    handoff = base / ".huanma" / "handoff.md"
    if not handoff.is_file():
        return False, ""
    try:
        lines = handoff.read_text(encoding="utf-8", errors="replace").splitlines()[:40]
    except Exception:
        return False, ""

    is_open = False
    written_at = ""
    for line in lines:
        if not is_open and STATUS_OPEN_RE.match(line):
            is_open = True
        if not written_at:
            m = WRITTEN_AT_RE.match(line)
            if m:
                written_at = m.group(1).strip().strip("`")
    return is_open, written_at


def handle_session_start(payload: dict) -> int:
    sid = safe_session_id(payload)
    source = str(payload.get("source") or "").strip().lower()
    if source == "compact":
        st = load_state(sid)
        n = int(st.get("compact_count") or 1)
        emit_context(
            "SessionStart",
            f"[huanma] 本会话已压缩 {n} 次：按 huanma 规则不再二次压缩，在下一个闭合点换马。",
        )
        return 0

    if source in ("", "startup", "clear", "resume"):
        cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else ""
        is_open, written_at = inspect_open_handoff(cwd)
        if is_open:
            when = written_at or "未知"
            emit_context(
                "SessionStart",
                f"[huanma] 项目中存在未接手的交接便签（.huanma/handoff.md，写于 {when}）。"
                "不要自动执行便签步骤；若用户要求接手，再按 huanma 核对基线并接手。",
            )
    return 0


def handle_prompt(payload: dict) -> int:
    sid = safe_session_id(payload)
    if not sid:
        return 0

    st = load_state(sid)
    turns = int(st.get("turns") or 0) + 1
    st["turns"] = turns

    turns_warn = parse_int_env("HUANMA_CODEX_TURNS_WARN", 25)
    kb_warn = parse_int_env("HUANMA_CODEX_TRANSCRIPT_KB", 256)

    transcript_kb = 0
    tpath = payload.get("transcript_path")
    if isinstance(tpath, str) and tpath.strip():
        try:
            transcript_kb = Path(tpath).stat().st_size // 1024
        except Exception:
            transcript_kb = 0

    reasons: list[str] = []
    if turns >= turns_warn:
        reasons.append(f"本会话已进行 {turns} 轮（阈值 {turns_warn} 轮）")
    if transcript_kb >= kb_warn:
        reasons.append(f"会话日志已达 {transcript_kb} KB（阈值 {kb_warn} KB）")

    if reasons and not st.get("warned"):
        st["warned"] = True
        save_state(sid, st)
        emit_context(
            "UserPromptSubmit",
            f"[huanma] 上下文负载偏高（{'，'.join(reasons)}）：到下一个闭合点请按 huanma 换马。",
        )
    else:
        save_state(sid, st)
    return 0


def handle_precompact(payload: dict) -> int:
    sid = safe_session_id(payload)
    if not sid:
        return 0

    st = load_state(sid)
    count = int(st.get("compact_count") or 0)
    trigger = str(payload.get("trigger") or "").strip().lower()
    block_second = os.environ.get("HUANMA_CODEX_BLOCK_SECOND_AUTO", "1") != "0"

    if trigger == "auto" and count >= 1 and block_second:
        sys.stderr.write(
            f"[huanma] 本会话已压缩过 {count} 次，建议停止自动压缩并按 huanma 换马"
            "（先写脱敏快照，再生成新对话开场词）。确需压缩请手动执行或设 HUANMA_CODEX_BLOCK_SECOND_AUTO=0。\n"
        )
        sys.stderr.flush()
        return 2

    st["compact_count"] = count + 1
    st["pending_precompact"] = True
    save_state(sid, st)
    return 0


def handle_postcompact(payload: dict) -> int:
    sid = safe_session_id(payload)
    if not sid:
        return 0

    st = load_state(sid)
    count = int(st.get("compact_count") or 0)
    if st.get("pending_precompact"):
        st["pending_precompact"] = False
    else:
        count = max(count + 1, 1)
        st["compact_count"] = count
    save_state(sid, st)

    emit_context(
        "PostCompact",
        f"[huanma] 本会话已完成第 {count} 次压缩：按 huanma 规则不再二次压缩，在下一个闭合点换马。",
    )
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    payload = read_stdin_json()
    if cmd == "session-start":
        return handle_session_start(payload)
    if cmd == "prompt":
        return handle_prompt(payload)
    if cmd == "precompact":
        return handle_precompact(payload)
    if cmd == "postcompact":
        return handle_postcompact(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
