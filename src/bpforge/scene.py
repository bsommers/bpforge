import math
import subprocess
from typing import Literal

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pydantic import Field, model_validator

from .domain import Failure, Model, Request, Unit
from .drafting import Detail, detail_strip
from .storage import artifact, finish, publish


class Interval(Model):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(gt=0)


class Cue(Interval):
    text: str = Field(min_length=1, max_length=500, pattern=r"^[^<>\r\n]+$")


class Highlight(Interval):
    polygon: list[list[Unit]] | None = Field(None, min_length=3, max_length=128)
    mask_uri: str | None = None
    fade_ms: int = Field(500, ge=0)

    @model_validator(mode="after")
    def simple(self):
        if (self.polygon is None) == (self.mask_uri is None):
            raise ValueError("one region required")
        if self.mask_uri is not None:
            return self
        points = self.polygon
        if any(len(p) != 2 for p in points) or len(set(map(tuple, points))) != len(
            points
        ):
            raise ValueError("invalid vertices")

        def turn(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

        segments = list(zip(points, points[1:] + points[:1]))
        if abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in segments)) < 1e-9:
            raise ValueError("zero area")
        for i, (a, b) in enumerate(segments):
            for c, d in segments[i + 1 :]:
                if a in (c, d) or b in (c, d):
                    continue
                if (
                    turn(a, b, c) * turn(a, b, d) <= 0
                    and turn(c, d, a) * turn(c, d, b) <= 0
                    and all(
                        max(a[k], b[k]) >= min(c[k], d[k])
                        and max(c[k], d[k]) >= min(a[k], b[k])
                        for k in [0, 1]
                    )
                ):
                    raise ValueError("crossing")
        return self

    def opacity(self, t):
        if not self.start_ms <= t < self.end_ms:
            return 0
        if not self.fade_ms:
            return 1
        x = min(1, (t - self.start_ms) / self.fade_ms, (self.end_ms - t) / self.fade_ms)
        return x * x * (3 - 2 * x)


# ink, paper, minor grid, major grid, zoom inset, divisions per canvas height
PALETTES = {
    "navy": ("#f5fbff", "#092643", "#163e5b", "#163e5b", "#092643", 14),
    "blue": ("#f5ffff", "#11458b", "#205299", "#3268a6", "#113f80", 32),
    "black": ("#faf9ef", "#101216", "#1a1d23", "#2c3039", "#101216", 24),
    "draft": ("#203b59", "#f6e6c9", "#dfd2bb", "#cdbfa5", "#f8ecd6", 36),
    "tan": ("#442a19", "#dcb883", "#d1ae7c", "#bd9969", "#e6c491", 28),
    "vellum": ("#38473c", "#f5f0d9", "#ebe5cb", "#d7d5ba", "#fbf8e8", 40),
    "graphite": ("#252931", "#fafafa", "#eaedf1", "#d8dde4", "#ffffff", 32),
}


class Scene(Request):
    diagram_uri: str
    style: Literal["navy", "blue", "black", "draft", "tan", "vellum", "graphite"] = (
        "navy"
    )
    title: str = Field("", max_length=128)
    label: str = Field("", max_length=128)
    width: int = Field(1920, ge=320, le=3840, multiple_of=2)
    height: int = Field(1080, ge=240, le=3840, multiple_of=2)
    duration_ms: int = Field(3000, ge=1, le=60000)
    fps: Literal[24, 30, 60] = 30
    highlights: list[Highlight] = Field(default_factory=list, max_length=32)
    cues: list[Cue] = Field(default_factory=list, max_length=256)
    burn_in: bool = True
    drift: bool = False
    details: list[Detail] = Field(default_factory=list, max_length=3)

    @model_validator(mode="after")
    def timing(self):
        if min(self.width, self.height) > 2160:
            raise ValueError("size")
        for c in self.cues + self.highlights:
            if not c.start_ms < c.end_ms <= self.duration_ms:
                raise ValueError("time")
        if any(a.end_ms > b.start_ms for a, b in zip(self.cues, self.cues[1:])):
            raise ValueError("cue overlap")
        return self

    @property
    def frames(self):
        return math.ceil(self.duration_ms * self.fps / 1000)


def timestamp(t):
    return f"{t // 3600000:02}:{t // 60000 % 60:02}:{t // 1000 % 60:02}.{t % 1000:03}"


class Plate:
    def __init__(self, s):
        self.s = s
        p = artifact(s.diagram_uri)
        if p.name != "ink.png":
            raise Failure("ERR_INVALID", "diagram_uri")
        with Image.open(p) as im:
            self.alpha = im.getchannel("A")
        if self.alpha.getextrema() == (255, 255):
            raise Failure("ERR_INVALID", "transparent ink required")
        w, h = s.width, s.height
        self.color, paper, minor, major, self.inset, divisions = PALETTES[s.style]
        self.bg = Image.new("RGB", (w, h), paper)
        draw = ImageDraw.Draw(self.bg)
        unit = max(10, h // divisions)
        for i in range(0, max(w, h), unit):
            col = minor if i % (unit * 5) else major
            draw.line((i, 0, i, h), col)
            draw.line((0, i, w, i), col)
        pad = h // 32
        draw.rectangle(
            (pad, pad, w - pad, h - pad), outline=self.color, width=max(1, h // 650)
        )
        for x in (pad, w - pad):
            for y in (pad, h - pad):
                draw.rectangle((x - 2, y - 2, x + 2, y + 2), self.color)

    def frame(self, n):
        s = self.s
        if not 0 <= n < s.frames:
            raise Failure("ERR_INVALID", "frame")
        t = n * 1000 / s.fps
        im = self.bg.copy()
        w, h = im.size
        viewport = w * 0.70 if s.details else w
        scale = min(
            viewport * 0.85 / self.alpha.width, h * 0.68 / self.alpha.height
        ) * (1 + 0.08 * n / s.frames if s.drift else 1)
        size = tuple(max(1, round(v * scale)) for v in self.alpha.size)
        x, y = round((viewport - size[0]) / 2), (h - size[1]) // 2
        for region in s.highlights:
            opacity = region.opacity(t)
            if not opacity:
                continue
            mask = Image.new("L", im.size)
            if region.mask_uri:
                src = artifact(region.mask_uri)
                if src.name != "selection.png":
                    raise Failure("ERR_INVALID", "mask_uri")
                import json

                metadata = json.loads(src.with_name("manifest.json").read_text())
                if metadata["selection"]["diagram_uri"] != s.diagram_uri:
                    raise Failure("ERR_INVALID", "mask_uri")
                with Image.open(src) as patch:
                    mask.paste(
                        patch.convert("L")
                        .resize(size)
                        .point(lambda v, amount=opacity: v * 0.8 * amount),
                        (x, y),
                    )
            else:
                ImageDraw.Draw(mask).polygon(
                    [(x + a * size[0], y + b * size[1]) for a, b in region.polygon],
                    int(204 * opacity),
                )
            im.paste("#ffb84d", mask=mask.filter(ImageFilter.GaussianBlur(h / 60)))
            im.paste("#ff9d2e", mask=mask)
        im.paste(
            self.color,
            (x, y, x + size[0], y + size[1]),
            self.alpha.resize(size, Image.Resampling.LANCZOS),
        )
        draw = ImageDraw.Draw(im)

        if s.details:
            detail_strip(
                im, self.alpha, s.details, self.color, (x, y, *size), self.inset
            )

        def text(value, pos, anchor, px, limit, caption=False):
            font = ImageFont.load_default(size=max(11, px))
            if "\n" in value or draw.textlength(value, font) > limit:
                raise Failure("ERR_LAYOUT")
            if caption:
                a, b, c, d = draw.textbbox(pos, value, font, anchor=anchor)
                draw.rectangle((a - 4, b - 2, c + 4, d + 2), "#101822")
            draw.text(
                pos, value, "white" if caption else self.color, font, anchor=anchor
            )

        text(s.title, (w * 0.94, h * 0.09), "rm", h // 24, w * 0.88)
        text(s.label, (w * 0.06, h * 0.91), "lm", h // 42, w * 0.88)
        for cue in s.cues:
            if s.burn_in and cue.start_ms <= t < cue.end_ms:
                font = ImageFont.load_default(size=max(11, h // 32))
                rows = [""]
                for word in cue.text.split():
                    trial = (rows[-1] + " " + word).strip()
                    if draw.textlength(trial, font) > w * 0.86:
                        rows.append(word)
                    else:
                        rows[-1] = trial
                if len(rows) > 2 or not rows[0]:
                    raise Failure("ERR_LAYOUT")
                for idx, line in enumerate(rows):
                    text(
                        line,
                        (
                            w * 0.5,
                            h * (0.80 if s.label else 0.89) + idx * max(16, h * 0.05),
                        ),
                        "mm",
                        h // 32,
                        w * 0.86,
                        True,
                    )
        return im


def compose(s, video=False, frame=0, cancel=lambda: False):
    plate = Plate(s)
    with publish() as (path, base):
        plate.frame(frame).save(path / "preview.png")
        if s.cues:
            (path / "captions.vtt").write_text(
                "WEBVTT\n\n"
                + "".join(
                    f"{timestamp(c.start_ms)} --> {timestamp(c.end_ms)}\n{c.text}\n\n"
                    for c in s.cues
                ),
                encoding="utf8",
            )
        if video:
            cmd = [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{s.width}x{s.height}",
                "-r",
                str(s.fps),
                "-i",
                "pipe:0",
                "-an",
                "-c:v",
                "libx264",
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
                str(path / "clip.mp4"),
            ]
            try:
                with subprocess.Popen(
                    cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL
                ) as proc:
                    try:
                        for n in range(s.frames):
                            if cancel():
                                raise Failure("ERR_CANCELLED")
                            proc.stdin.write(plate.frame(n).tobytes())
                        proc.stdin.close()
                        if proc.wait(timeout=30):
                            raise Failure("ERR_ENCODER")
                    finally:
                        if proc.poll() is None:
                            proc.kill()
            except (OSError, subprocess.TimeoutExpired):
                raise Failure("ERR_ENCODER") from None
        return finish(path, base, {"scene": s.model_dump(), "frame": frame})
