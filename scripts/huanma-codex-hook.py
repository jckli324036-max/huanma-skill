#!/usr/bin/env python3
"""Huanma (换马) lifecycle hooks for OpenAI Codex CLI (hooks.json) — v1.4.2.

Zero third-party dependencies (Python 3 stdlib only). Hardened against:
  - Windows GBK/CP936 pipes & Emoji (explicit UTF-8 stdin + ensure_ascii JSON stdout)
  - V1 subagent pollution (ignores any event carrying non-empty agent_id globally)
  - Concurrency & lock timeout (raises on timeout instead of entering critical section;
    only warns when state persistence succeeds)
  - Directory junctions / symlinks on state dirs & hardlink targets (atomic replace)
  - Prompt injection & malformed status headers (strict header boundary + exact value match;
    never echoes repository free text)

Environment variables:
  HUANMA_CODEX_TURNS_WARN         Turn-count check-in threshold (default: 25)
  HUANMA_CODEX_TRANSCRIPT_KB      Transcript size check-in threshold in KiB (default: 256)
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
import stat
import sys
import tempfile
import time
from pathlib import Path
from typing import Iterator

if os.name == "nt":
    import msvcrt
else:
    import fcntl

# Captures even empty values so an empty "- **状态**：" counts toward duplicate detection.
STATUS_LINE_RE = re.compile(r"^\s*-\s*\*\*状态\*\*\s*[:：](.*)$")
MAX_HEADER_LINES = 40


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


def is_subagent_event(payload: dict) -> bool:
    agent_id = payload.get("agent_id")
    return isinstance(agent_id, str) and bool(agent_id.strip())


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


def is_reparse_or_link(p: Path) -> bool:
    """Detect POSIX symlinks AND Windows symlinks / NTFS directory junctions."""
    try:
        if p.is_symlink():
            return True
        if hasattr(os.path, "isjunction") and os.path.isjunction(str(p)):
            return True
        st = os.lstat(str(p))
        if stat.S_ISLNK(st.st_mode):
            return True
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        file_attrs = getattr(st, "st_file_attributes", 0)
        if reparse_flag and (file_attrs & reparse_flag):
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def is_within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def safe_state_dir() -> Path | None:
    """Resolve and strictly verify per-user state dir (rejects junctions/symlinks/escapes)."""
    try:
        temp_root = Path(tempfile.gettempdir()).resolve()
        if not temp_root.is_dir():
            return None
        try:
            user = getpass.getuser()
        except Exception:
            user = "user"
        user_tag = hashlib.sha256(user.encode("utf-8")).hexdigest()[:12]
        target = temp_root / f"huanma-codex-{user_tag}"
        if target.exists():
            if is_reparse_or_link(target) or not target.is_dir():
                return None
        else:
            target.mkdir(mode=0o700, parents=False, exist_ok=True)
        if is_reparse_or_link(target):
            return None
        resolved = target.resolve()
        if not is_within(resolved, temp_root):
            return None
        return resolved
    except Exception:
        return None


@contextlib.contextmanager
def session_lock(d: Path, sid: str) -> Iterator[None]:
    lock_path = d / f"{sid}.lock"
    if lock_path.exists() and is_reparse_or_link(lock_path):
        raise OSError("refusing symlinked lock file")
    open_flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(lock_path), open_flags, 0o600)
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
        if not locked:
            raise TimeoutError("session lock unavailable")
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


def save_state_atomic(path: Path, data: dict) -> bool:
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
        return True
    except Exception:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
        return False


def has_single_open_handoff(cwd: str) -> bool:
    """True iff .huanma/handoff.md has a bounded header (<=40 lines) with exactly ONE status line matching 'open'."""
    try:
        base = Path(cwd) if cwd else Path.cwd()
        handoff = base / ".huanma" / "handoff.md"
        if not handoff.is_file():
            return False
        lines = handoff.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return False

    header_closed = False
    status_values: list[str] = []
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("## "):
            header_closed = True
            break
        if idx >= MAX_HEADER_LINES:
            # Header exceeded safe scan limit without reaching a section boundary -> reject.
            return False
        m = STATUS_LINE_RE.match(line)
        if m:
            status_values.append(m.group(1).strip())
    else:
        # Reached EOF within MAX_HEADER_LINES.
        header_closed = True

    if not header_closed or len(status_values) != 1:
        return False
    return status_values[0] in ("open", "`open`")


def handle_session_start(payload: dict) -> int:
    sid = hash_session_id(payload)
    source = str(payload.get("source") or "").strip().lower()

    if source == "compact":
        if sid:
            d = safe_state_dir()
            if d is not None:
                p = d / f"{sid}.json"
                with session_lock(d, sid):
                    st = load_state_unlocked(p)
                    st["has_compacted"] = True
                    st["warned"] = False  # Allow fresh load check-in if context grows heavy again later.
                    save_state_atomic(p, st)
        emit_context(
            "SessionStart",
            "[huanma] 压缩完成核验提醒：请先对照独立记录核对当前目标、红线约束、已验证事实与下一步（本提醒本身不触发再次压缩）；核对一致可继续策马，存在无法恢复的遗漏或退化再按 huanma 换马。",
        )
        return 0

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
    sid = hash_session_id(payload)
    if not sid:
        return 0

    d = safe_state_dir()
    if d is None:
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

        want_warn = bool(reasons) and not st["warned"]
        if want_warn:
            st["warned"] = True
        saved = save_state_atomic(p, st)
        should_warn = want_warn and saved

    if should_warn:
        emit_context(
            "UserPromptSubmit",
            f"[huanma] 新增负载体检提醒（{'，'.join(reasons)}）：请按 huanma 做一次快速体检，按需策马 / 卸鞍 / 换马。",
        )
    return 0


def handle_precompact(payload: dict) -> int:
    sid = hash_session_id(payload)
    if not sid:
        return 0

    trigger = str(payload.get("trigger") or "").strip().lower()
    block_second = os.environ.get("HUANMA_CODEX_BLOCK_SECOND_AUTO", "0").strip() == "1"
    if trigger != "auto" or not block_second:
        return 0

    d = safe_state_dir()
    if d is None:
        return 0
    p = d / f"{sid}.json"
    with session_lock(d, sid):
        st = load_state_unlocked(p)
        already = st["has_compacted"]

    if already:
        emit_json(
            {
                "continue": False,
                "stopReason": (
                    "[huanma] 本会话已压缩过，已按配置中止本次自动压缩：请先按 huanma 体检并评估是否换马"
                    "（或先写独立脱敏快照再继续）。确需压缩请手动执行或取消 HUANMA_CODEX_BLOCK_SECOND_AUTO=1。"
                ),
            }
        )
    return 0


def handle_postcompact(payload: dict) -> int:
    sid = hash_session_id(payload)
    if not sid:
        return 0

    d = safe_state_dir()
    if d is None:
        return 0
    p = d / f"{sid}.json"
    with session_lock(d, sid):
        st = load_state_unlocked(p)
        st["has_compacted"] = True
        st["warned"] = False
        save_state_atomic(p, st)
    return 0


def main() -> int:
    try:
        cmd = sys.argv[1] if len(sys.argv) > 1 else ""
        payload = read_stdin_json()
        # Global V1 subagent filter: subagent events must never pollute parent session state.
        if is_subagent_event(payload):
            return 0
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
