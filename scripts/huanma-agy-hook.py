#!/usr/bin/env python3
"""Huanma (换马) lifecycle hooks for Antigravity (hooks.json).

Zero third-party dependencies (Python 3 stdlib only). Works on Windows (cmd /c)
and Unix (sh -c). Outputs strict protojson matching Antigravity's hook contract.

Subcommands:
  session-start   Check for an open .huanma/handoff.md and surface a non-intrusive notice.
  pre-invocation  On turn start (invocationNum == 0), check trajectory step count or
                  transcript file size and inject a single debounced handoff reminder.

Environment variables:
  HUANMA_AGY_STEPS_WARN       Step-count threshold (default: 60)
  HUANMA_AGY_TRANSCRIPT_KB    Transcript size threshold in KiB (default: 256)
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


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def safe_id(val: object) -> str:
    if not isinstance(val, str):
        return ""
    return re.sub(r"[^A-Za-z0-9_-]", "", val)


def parse_int_env(name: str, default: int) -> int:
    try:
        val = int(os.environ.get(name, str(default)))
        return val if val > 0 else default
    except Exception:
        return default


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


def inspect_open_handoff(project_dir: Path) -> tuple[bool, str]:
    handoff = project_dir / ".huanma" / "handoff.md"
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


def state_file_path(payload: dict, conv_id: str) -> Path:
    art_dir = payload.get("artifactDirectoryPath")
    if isinstance(art_dir, str) and art_dir.strip():
        base = Path(art_dir) / "scratch"
    else:
        base = Path(tempfile.gettempdir())
    return base / f"huanma-agy-{conv_id}.json"


def load_state(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(path: Path, data: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def handle_session_start(payload: dict) -> dict:
    proj = resolve_project_dir(payload)
    if proj is None:
        return {}
    is_open, written_at = inspect_open_handoff(proj)
    if not is_open:
        return {}
    when = written_at or "未知"
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": (
                        f"[huanma] 检测到未接手的交接便签（.huanma/handoff.md，写于 {when}）。"
                        "不要自动执行便签里的步骤；仅在用户明确要求接手时，再按 huanma 核对基线并接手。"
                    ),
                    "metadata": {
                        "user_markdown": (
                            f"**[huanma]** 检测到未接手的交接便签（写于 `{when}`）。"
                            "要接手请直接说“按 huanma 接手”；不接手可忽略。"
                        )
                    },
                }
            }
        ]
    }


def handle_pre_invocation(payload: dict) -> dict:
    # Only check once at the start of a user turn, never on intermediate tool-loop calls.
    if payload.get("invocationNum") != 0:
        return {}

    conv_id = safe_id(payload.get("conversationId"))
    if not conv_id:
        return {}

    steps_warn = parse_int_env("HUANMA_AGY_STEPS_WARN", 60)
    kb_warn = parse_int_env("HUANMA_AGY_TRANSCRIPT_KB", 256)

    steps = payload.get("initialNumSteps")
    steps_int = steps if isinstance(steps, int) else 0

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

    sf = state_file_path(payload, conv_id)
    st = load_state(sf)
    if st.get("warned"):
        return {}

    st["warned"] = True
    st["steps"] = steps_int
    st["transcript_kb"] = transcript_kb
    save_state(sf, st)

    reason_text = "，".join(reasons)
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": (
                        f"[huanma] 当前会话偏长（{reason_text}）："
                        "请在下一个自然闭合点提示用户考虑按 huanma 换马（不打断当前未闭合的安全步骤）。"
                    ),
                    "metadata": {
                        "user_markdown": (
                            f"**[huanma]** 当前会话已较长（{reason_text}），"
                            "建议在下一个闭合点执行 `huanma` 换马交接。"
                        )
                    },
                }
            }
        ],
        "terminationBehavior": "",
    }


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    payload = read_stdin_json()
    if cmd == "session-start":
        emit(handle_session_start(payload))
    elif cmd == "pre-invocation":
        emit(handle_pre_invocation(payload))
    else:
        emit({})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
