#!/usr/bin/env python3
"""Huanma (换马) lifecycle hooks for OpenAI Codex CLI (hooks.json) — v1.4.

Zero third-party dependencies (Python 3 stdlib only). Safe under Windows GBK/CP936
pipes, concurrent processes, hardlink/symlink targets, and corrupted state files.

Protocol facts verified against Codex CLI 0.178+:
  - SessionStart & UserPromptSubmit accept hookSpecificOutput.additionalContext.
  - PreCompact does NOT honor exit 2; stopping auto-compaction uses {"continue": false, "stopReason": "..."}.
  - PostCompact does NOT accept additionalContext; it updates local state silently.
  - Hook outputs NEVER echo free text from repo files (prevents prompt injection).

Environment variables:
  HUANMA_CODEX_TURNS_WARN         Turn-count warning threshold (default: 25)
  HUANMA_CODEX_TRANSCRIPT_KB      Transcript size threshold in KiB (default: 256)
  HUANMA_CODEX_BLOCK_SECOND_AUTO  Set to exactly "1" to stop a 2nd auto compaction
                                  via continue:false (default: off / "0").
"""

from __future__ import annotations

import contextlib
import getpass
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Iterator

if os.name == "nt":
    import msvcrt
else:
    import fcntl

STATUS_LINE_RE = re.compile(r"^\s*-\s*\*\*状态\*\*\s*[:：]\s*(.+?)\s*$")
STATUS_OPEN_VAL_RE = re.compile(r"^`?open`?(?:\s|$)")


def read_stdin_json() -> dict:
    try:
        raw = sys.stdin.buffer.read()
        if not raw or not raw.strip():
            return {}
        data = json.loads(raw.decode("utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (UnicodeError, ValueError, OSError):
        return {}


def emit_json(obj: dict) -> None:
    # ensure_ascii=True guarantees safe UTF-8/ASCII JSON even on Windows GBK/CP936 pipes.
    sys.stdout.write(json.dumps(obj, ensure_ascii=True))
    sys.stdout.write("\n")
    sys.stdout.flush()


def emit_context(event_name: str, text: str) -> None:
    emit_json(
        {
            "hookSpecificOutput": {
                "hookEventName": event_name,
                "additionalContext": text,
            }
        }
    )


def hash_session_id(payload: dict) -> str:
    for key in ("session_id", "thread_id"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return hashlib.sha256(val.encode("utf-8")).hexdigest()[:32]
    return ""


def parse_int_env(name: str, default: int) -> int:
    try:
        val = int(os.environ.get(name, str(default)).strip())
        return val if val > 0 else default
    except Exception:
        return default


def state_dir() -> Path:
    try:
        user = getpass.getuser()
    except Exception:
        user = "user"
    user_tag = hashlib.sha256(user.encode("utf-8")).hexdigest()[:12]
    d = Path(tempfile.gettempdir()) / f"huanma-codex-{user_tag}"
    d.mkdir(parents=True, exist_ok=True)
    return d


@contextlib.contextmanager
def session_lock(d: Path, sid: str) -> Iterator[None]:
    lock_path = d / f"{sid}.lock"
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    locked = False
    try:
        deadline = time.monotonic() + 5.0
        while True:
            try:
                if os.name == "nt":
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = True
                break
            except OSError:
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.01)
        yield
    finally:
        if locked:
            try:
                if os.name == "nt":
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        try:
            os.close(fd)
        except OSError:
            pass


def normalize_state(raw: object) -> dict:
    if not isinstance(raw, dict):
        raw = {}
    turns = raw.get("turns", 0)
    if not isinstance(turns, int) or isinstance(turns, bool) or turns < 0:
        turns = 0
    warned = raw.get("warned", False)
    if not isinstance(warned, bool):
        warned = False
    has_compacted = raw.get("has_compacted", False)
    if not isinstance(has_compacted, bool):
        has_compacted = False
    return {
        "turns": turns,
        "warned": warned,
        "has_compacted": has_compacted,
    }


def load_state_unlocked(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return normalize_state(data)
    except Exception:
        return normalize_state({})


def save_state_atomic(path: Path, data: dict) -> None:
    tmp_path = None
    try:
        fd, tmp_name = tempfile.mkstemp(prefix=".huanma-", suffix=".tmp", dir=str(path.parent))
        tmp_path = Path(tmp_name)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(normalize_state(data), f, ensure_ascii=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(str(tmp_path), str(path))
        tmp_path = None
    except Exception:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def has_single_open_handoff(cwd: str) -> bool:
    """Return True iff .huanma/handoff.md header has exactly ONE status line and it is 'open'."""
    try:
        base = Path(cwd) if cwd else Path.cwd()
        handoff = base / ".huanma" / "handoff.md"
        if not handoff.is_file():
            return False
        lines = handoff.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return False

    status_values: list[str] = []
    for line in lines[:40]:
        # Only inspect header metadata before the first level-2 section.
        if line.lstrip().startswith("## "):
            break
        m = STATUS_LINE_RE.match(line)
        if m:
            status_values.append(m.group(1).strip())
    if len(status_values) != 1:
        return False
    return bool(STATUS_OPEN_VAL_RE.match(status_values[0]))


def handle_session_start(payload: dict) -> int:
    sid = hash_session_id(payload)
    source = str(payload.get("source") or "").strip().lower()

    if source == "compact":
        if sid:
            d = state_dir()
            p = d / f"{sid}.json"
            with session_lock(d, sid):
                st = load_state_unlocked(p)
                st["has_compacted"] = True
                save_state_atomic(p, st)
        emit_context(
            "SessionStart",
            "[huanma] 体检提醒：本会话已完成过上下文压缩。若关键规则与产出仍准确可继续策马；若出现忘规矩、丢细节或已到阶段断点，请按 huanma 换马。",
        )
        return 0

    # Do not inject open-handoff notice on forked sessions (they already carry parent context).
    if source in ("", "startup", "clear", "resume"):
        cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else ""
        if has_single_open_handoff(cwd):
            emit_context(
                "SessionStart",
                "[huanma] 检测到未接手的交接便签（.huanma/handoff.md）。"
                "不要自动执行便签步骤；仅在用户明确要求接手后读取并核验。",
            )
    return 0


def handle_prompt(payload: dict) -> int:
    # Skip V1 subagent events that reuse the parent session_id.
    agent_id = payload.get("agent_id")
    if isinstance(agent_id, str) and agent_id.strip():
        return 0

    sid = hash_session_id(payload)
    if not sid:
        return 0

    turns_warn = parse_int_env("HUANMA_CODEX_TURNS_WARN", 25)
    kb_warn = parse_int_env("HUANMA_CODEX_TRANSCRIPT_KB", 256)

    transcript_kb = 0
    tpath = payload.get("transcript_path")
    if isinstance(tpath, str) and tpath.strip():
        try:
            transcript_kb = Path(tpath).stat().st_size // 1024
        except Exception:
            transcript_kb = 0

    d = state_dir()
    p = d / f"{sid}.json"
    should_warn = False
    reasons: list[str] = []

    with session_lock(d, sid):
        st = load_state_unlocked(p)
        st["turns"] += 1
        turns = st["turns"]

        if turns >= turns_warn:
            reasons.append(f"本会话已进行 {turns} 轮（阈值 {turns_warn} 轮）")
        if transcript_kb >= kb_warn:
            reasons.append(f"会话日志已达 {transcript_kb} KB（阈值 {kb_warn} KB）")

        if reasons and not st["warned"]:
            st["warned"] = True
            should_warn = True
        save_state_atomic(p, st)

    if should_warn:
        emit_context(
            "UserPromptSubmit",
            f"[huanma] 体检提醒：当前会话负载偏高（{'，'.join(reasons)}）。若产出仍稳可继续；若历史已成拖累或到阶段断点，请按 huanma 评估策马 / 卸鞍 / 换马。",
        )
    return 0


def handle_precompact(payload: dict) -> int:
    sid = hash_session_id(payload)
    if not sid:
        return 0

    trigger = str(payload.get("trigger") or "").strip().lower()
    # Explicit opt-in only ("1"); defaults to off so exhausted contexts aren't unexpectedly trapped.
    block_second = os.environ.get("HUANMA_CODEX_BLOCK_SECOND_AUTO", "0").strip() == "1"

    d = state_dir()
    p = d / f"{sid}.json"
    with session_lock(d, sid):
        st = load_state_unlocked(p)
        already = st["has_compacted"]

    if trigger == "auto" and already and block_second:
        emit_json(
            {
                "continue": False,
                "stopReason": (
                    "[huanma] 本会话已压缩过，已按配置中止本次自动压缩：请先按 huanma 评估是否换马"
                    "（或先写脱敏快照再继续）。确需压缩请手动执行或取消 HUANMA_CODEX_BLOCK_SECOND_AUTO=1。"
                ),
            }
        )
    return 0


def handle_postcompact(payload: dict) -> int:
    # PostCompact does NOT accept additionalContext; only persist compacted state silently.
    sid = hash_session_id(payload)
    if not sid:
        return 0

    d = state_dir()
    p = d / f"{sid}.json"
    with session_lock(d, sid):
        st = load_state_unlocked(p)
        st["has_compacted"] = True
        save_state_atomic(p, st)
    return 0


def main() -> int:
    try:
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
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
