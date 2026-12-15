#!/usr/bin/env python3
"""Huanma (换马) lifecycle hooks for Antigravity (hooks.json) — v1.4.

Zero third-party dependencies (Python 3 stdlib only). Safe under Windows GBK/CP936
pipes, concurrent invocations, untrusted relative paths, hardlinks, and corrupted state.
Outputs strict protojson matching Antigravity's hook contract and NEVER echoes free text
from repository files (prevents prompt injection).

Environment variables:
  HUANMA_AGY_STEPS_WARN       Step-count threshold (default: 60)
  HUANMA_AGY_TRANSCRIPT_KB    Transcript size threshold in KiB (default: 256)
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


def emit(obj: dict) -> None:
    # ensure_ascii=True avoids GBK/CP936 encoding errors on Windows pipes.
    sys.stdout.write(json.dumps(obj, ensure_ascii=True))
    sys.stdout.write("\n")
    sys.stdout.flush()


def hash_conv_id(val: object) -> str:
    if isinstance(val, str) and val.strip():
        return hashlib.sha256(val.encode("utf-8")).hexdigest()[:32]
    return ""


def parse_int_env(name: str, default: int) -> int:
    try:
        val = int(os.environ.get(name, str(default)).strip())
        return val if val > 0 else default
    except Exception:
        return default


def fallback_state_dir() -> Path:
    try:
        user = getpass.getuser()
    except Exception:
        user = "user"
    user_tag = hashlib.sha256(user.encode("utf-8")).hexdigest()[:12]
    d = Path(tempfile.gettempdir()) / f"huanma-agy-{user_tag}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def resolve_trusted_state_dir(payload: dict) -> Path:
    """Use artifactDirectoryPath/scratch only when absolute and under home/temp; else fallback."""
    art = payload.get("artifactDirectoryPath")
    if isinstance(art, str) and art.strip():
        raw = art.strip()
        try:
            expanded = Path(os.path.expanduser(raw))
            if expanded.is_absolute():
                resolved = expanded.resolve()
                trusted_roots = [Path.home().resolve(), Path(tempfile.gettempdir()).resolve()]
                if any(resolved == r or r in resolved.parents for r in trusted_roots):
                    d = resolved / "scratch"
                    d.mkdir(parents=True, exist_ok=True)
                    return d
        except Exception:
            pass
    return fallback_state_dir()


@contextlib.contextmanager
def session_lock(d: Path, cid: str) -> Iterator[None]:
    lock_path = d / f"huanma-agy-{cid}.lock"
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
    warned = raw.get("warned", False)
    if not isinstance(warned, bool):
        warned = False
    return {"warned": warned}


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


def resolve_project_dir(payload: dict) -> Path | None:
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        p = Path(cwd)
        if p.exists():
            return p
    workspaces = payload.get("workspacePaths")
    if isinstance(workspaces, list):
        for w in workspaces:
            if isinstance(w, str) and w.strip():
                p = Path(w)
                if p.exists():
                    return p
    return None


def has_single_open_handoff(project_dir: Path) -> bool:
    handoff = project_dir / ".huanma" / "handoff.md"
    if not handoff.is_file():
        return False
    try:
        lines = handoff.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return False

    status_values: list[str] = []
    for line in lines[:40]:
        if line.lstrip().startswith("## "):
            break
        m = STATUS_LINE_RE.match(line)
        if m:
            status_values.append(m.group(1).strip())
    if len(status_values) != 1:
        return False
    return bool(STATUS_OPEN_VAL_RE.match(status_values[0]))


def handle_session_start(payload: dict) -> dict:
    proj = resolve_project_dir(payload)
    if proj is None or not has_single_open_handoff(proj):
        return {}
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": (
                        "[huanma] 检测到未接手的交接便签（.huanma/handoff.md）。"
                        "不要自动执行便签里的步骤；仅在用户明确要求接手后，再按 huanma 核对基线并接手。"
                    ),
                    "metadata": {
                        "user_markdown": (
                            "**[huanma]** 检测到未接手的交接便签（`.huanma/handoff.md`）。"
                            "要接手请直接说“按 huanma 接手”；不接手可忽略。"
                        )
                    },
                }
            }
        ]
    }


def handle_pre_invocation(payload: dict) -> dict:
    if payload.get("invocationNum") != 0:
        return {}

    cid = hash_conv_id(payload.get("conversationId"))
    if not cid:
        return {}

    steps_warn = parse_int_env("HUANMA_AGY_STEPS_WARN", 60)
    kb_warn = parse_int_env("HUANMA_AGY_TRANSCRIPT_KB", 256)

    steps = payload.get("initialNumSteps")
    steps_int = steps if (isinstance(steps, int) and not isinstance(steps, bool)) else 0

    transcript_kb = 0
    tpath = payload.get("transcriptPath")
    if isinstance(tpath, str) and tpath.strip():
        try:
            transcript_kb = Path(tpath).stat().st_size // 1024
        except Exception:
            transcript_kb = 0

    reasons: list[str] = []
    if steps_int >= steps_warn:
        reasons.append(f"轨迹步数已达 {steps_int}（阈值 {steps_warn}）")
    if transcript_kb >= kb_warn:
        reasons.append(f"会话日志已达 {transcript_kb} KB（阈值 {kb_warn} KB）")

    if not reasons:
        return {}

    d = resolve_trusted_state_dir(payload)
    sf = d / f"huanma-agy-{cid}.json"
    should_warn = False

    with session_lock(d, cid):
        st = load_state_unlocked(sf)
        if not st["warned"]:
            st["warned"] = True
            should_warn = True
            save_state_atomic(sf, st)

    if not should_warn:
        return {}

    reason_text = "，".join(reasons)
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": (
                        f"[huanma] 体检提醒：当前会话较长（{reason_text}）。"
                        "若历史仍是正资产且产出稳定可继续策马；若已到阶段断点或开始偏航，请按 huanma 评估卸鞍或换马。"
                    ),
                    "metadata": {
                        "user_markdown": (
                            f"**[huanma] 体检提醒**：当前会话较长（{reason_text}）。"
                            "状态顺畅可继续；若感觉变慢或到阶段断点，可说“用换马看看现在该怎么处理”。"
                        )
                    },
                }
            }
        ],
        "terminationBehavior": "",
    }


def main() -> int:
    try:
        cmd = sys.argv[1] if len(sys.argv) > 1 else ""
        payload = read_stdin_json()
        if cmd == "session-start":
            emit(handle_session_start(payload))
        elif cmd == "pre-invocation":
            emit(handle_pre_invocation(payload))
        else:
            emit({})
    except Exception:
        emit({})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
