"""Plain-text SRT and WebVTT subset. Reject unsupported styling and placement."""

import re

from .domain import Failure
from .storage import read_input


def parse_time(value):
    m = re.fullmatch(r"(?:(\d{2}):)?([0-5]\d):([0-5]\d)[.,](\d{3})", value)
    if not m:
        raise Failure("ERR_INVALID", "timestamp")
    h, minute, sec, ms = map(int, m.groups("0"))
    return ((h * 60 + minute) * 60 + sec) * 1000 + ms


def load_cues(uri):
    raw = read_input(uri)
    if len(raw) > 1048576:
        raise Failure("ERR_LIMIT")
    blocks = re.split(
        r"\n[ \t]*\n+", raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
    )
    if blocks[0] == "WEBVTT":
        blocks.pop(0)
    cues = []
    for block in blocks:
        lines = block.splitlines()
        if lines and "-->" not in lines[0]:
            lines.pop(0)
        if len(lines) < 2 or lines[0].count("-->") != 1:
            raise Failure("ERR_INVALID", "captions")
        start, end = (parse_time(v.strip()) for v in lines[0].split("-->"))
        cues.append({"start_ms": start, "end_ms": end, "text": " ".join(lines[1:])})
    return cues
