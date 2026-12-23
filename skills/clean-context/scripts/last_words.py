#!/usr/bin/env python3
"""逐字摘出用户在某个 AI 会话里最近说的话。只读本机聊天记录，不联网、不改文件。

  last_words.py --match "最新消息里的一小段" -n 30
  last_words.py --session <会话编号> -n 40

支持 Claude Code、Codex、Antigravity CLI。只用 Python 标准库（3.8+）。
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

HOME = Path.home()
# 整条都不是用户说的：系统通知、命令回显、压缩摘要、其他 agent 的派单
NOT_USER = re.compile(
    r"^\s*(<(task-notification|command-|local-command|system|user_instructions|"
    r"environment_context|permissions|turn_aborted|skill)|# AGENTS\.md|"
    r"\[cc-relay |\[Request interrupted|\[Image: |Caveat: |"
    r"This session is being continued)"
)
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>|<image [^>]*>|</image>", re.S)


def clean(text):
    text = REMINDER.sub("", text or "").strip()
    return "" if not text or NOT_USER.match(text) else text


def read_jsonl(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            try:
                item = json.loads(line)
            except ValueError:
                continue
            if isinstance(item, dict):
                yield item


def join_text(content):
    if isinstance(content, str):
        return content
    return "\n".join(
        b.get("text", "") for b in content or []
        if isinstance(b, dict) and b.get("type") in ("text", "input_text")
    )


def claude_words(path):
    for d in read_jsonl(path):
        if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"):
            continue
        if (d.get("origin") or {}).get("kind") == "task-notification":
            continue
        yield join_text((d.get("message") or {}).get("content"))


def codex_words(path):
    events, items = [], []
    for d in read_jsonl(path):
        p = d.get("payload") or {}
        if d.get("type") == "event_msg" and p.get("type") == "user_message":
            events.append(p.get("message") or "")
        elif d.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "user":
            items.append(join_text(p.get("content")))
    return events or items


def proto_fields(buf):
    """最小 protobuf 解析，只取长度分隔字段。"""
    i = 0

    def varint():
        nonlocal i
        result = shift = 0
        while True:
            byte = buf[i]
            i += 1
            result |= (byte & 127) << shift
            if byte < 128:
                return result
            shift += 7

    while i < len(buf):
        key = varint()
        wire = key & 7
        if wire == 0:
            varint()
        elif wire == 1:
            i += 8
        elif wire == 2:
            size = varint()
            yield key >> 3, buf[i:i + size]
            i += size
        elif wire == 5:
            i += 4
        else:
            return


def agy_words(path):
    # 会话可能正在写入：连同 WAL 复制到临时目录再读，原文件不碰
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "c.db"
        shutil.copyfile(path, copy)
        wal = Path(str(path) + "-wal")
        if wal.is_file() and wal.stat().st_size:
            shutil.copyfile(wal, str(copy) + "-wal")
        con = sqlite3.connect(str(copy))
        try:
            rows = con.execute("SELECT step_payload FROM steps WHERE step_type=14 ORDER BY idx").fetchall()
        finally:
            con.close()
    out = []
    for (payload,) in rows:
        try:
            for num, value in proto_fields(payload or b""):
                if num == 19:
                    out += [v.decode("utf-8", "ignore") for n, v in proto_fields(value) if n == 2][:1]
        except IndexError:
            continue
    return out


def sources():
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or HOME / ".claude")
    codex = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
    yield "Claude Code", claude / "projects", "*/*.jsonl", claude_words
    yield "Codex", codex / "sessions", "**/rollout-*.jsonl", codex_words
    for name in ("antigravity-cli", "antigravity", "antigravity-ide"):
        yield "Antigravity", HOME / ".gemini" / name / "conversations", "*.db", agy_words


def all_sessions():
    found, seen = [], set()
    for tool, root, pattern, reader in sources():
        for path in root.glob(pattern) if root.is_dir() else ():
            real = os.path.realpath(path)
            if real in seen:
                continue
            seen.add(real)
            try:
                mtime = max(os.path.getmtime(p) for p in (real, real + "-wal") if os.path.exists(p))
            except (OSError, ValueError):
                continue
            found.append((mtime, tool, Path(real), reader))
    return sorted(found, key=lambda s: s[0], reverse=True)


def load(reader, path):
    try:
        return [w for w in map(clean, reader(path)) if w]
    except (OSError, sqlite3.Error):
        return []


def squash(text):
    return re.sub(r"\s+", "", text)


def main():
    ap = argparse.ArgumentParser(description="逐字摘出用户最近说的话")
    ap.add_argument("--match", help="用户最新消息里的一小段，用来认出当前会话")
    ap.add_argument("--session", help="会话编号（可只写开头几位）")
    ap.add_argument("-n", type=int, default=30, help="摘最近几条，默认 30")
    ap.add_argument("--max-chars", type=int, default=1500, help="单条最长字数，默认 1500")
    args = ap.parse_args()

    current = os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CODEX_THREAD_ID")
    session = args.session or (None if args.match else current)
    if not session and not squash(args.match or ""):
        ap.error("请给 --match 或 --session")

    hits = []
    if session:
        for _, tool, path, reader in all_sessions():
            if path.stem.startswith(session) or path.stem.endswith(session):
                hits.append((tool, path, load(reader, path)))
    else:
        needle = squash(args.match)
        for _, tool, path, reader in all_sessions()[:80]:
            words = load(reader, path)
            if any(needle in squash(w) for w in words[-3:]):
                hits.append((tool, path, words))
        own = [h for h in hits if current and current in h[1].stem]
        hits = own or hits

    if not hits or not hits[0][2]:
        sys.exit("没找到对应的会话。换一段原话再试，或从对话里逐字抄。")
    if len(hits) > 1:
        print("匹配到多个会话，请换一段更独特的原话，或用 --session 指定：")
        for tool, path, words in hits[:5]:
            print(f"- {tool} {path.stem}｜最后一条：{words[-1][:60]}")
        sys.exit(2)

    tool, path, words = hits[0]
    picked = words[-max(args.n, 1):]
    print(f"会话：{tool} {path.stem}（用户共 {len(words)} 条，下面是最近 {len(picked)} 条）\n")
    for i, w in enumerate(picked, 1):
        if len(w) > args.max_chars:
            w = f"{w[:args.max_chars]}……（本条共 {len(w)} 字，已截断）"
        print(f"{i}. " + w.replace("\n", "\n   "))


if __name__ == "__main__":
    main()
