"""Detail bubbles reference the same projection as the original artwork."""

from PIL import Image, ImageDraw, ImageFont
from pydantic import Field

from .domain import Failure, Model, Unit


class Detail(Model):
    x: Unit
    y: Unit
    radius: float = Field(gt=0.005, le=0.25)
    label: str = Field(min_length=1, max_length=32)


def detail_strip(im, alpha, details, color, transform):
    x, y, sw, sh = transform
    w, h = im.size
    draw = ImageDraw.Draw(im)
    r = round(min(w * 0.07, h * 0.102))
    cx = round(w * 0.82)
    font = ImageFont.load_default(size=max(10, h // 56))
    for i, detail in enumerate(details):
        cy = round(h * (0.5 + (i - (len(details) - 1) / 2) * 0.275))
        a, b = alpha.width * detail.x, alpha.height * detail.y
        radius = max(1, round(min(alpha.size) * detail.radius))
        box = (
            round(a) - radius,
            round(b) - radius,
            round(a) + radius,
            round(b) + radius,
        )
        patch = alpha.crop(box).resize((2 * r, 2 * r), Image.Resampling.LANCZOS)
        bubble = Image.new("L", patch.size)
        ImageDraw.Draw(bubble).ellipse((0, 0, 2 * r - 1, 2 * r - 1), 255)
        px, py = round(x + sw * detail.x), round(y + sh * detail.y)
        line = max(1, h // 700)
        draw.line([(px, py), (cx - r - h * 0.03, cy), (cx - r, cy)], color, line)
        draw.ellipse((px - 3, py - 3, px + 3, py + 3), color)
        im.paste(
            "#f8ecd6" if color == "#203b59" else "#092643",
            (cx - r, cy - r, cx + r, cy + r),
            bubble,
        )
        im.paste(
            color,
            (cx - r, cy - r, cx + r, cy + r),
            Image.composite(patch, Image.new("L", patch.size), bubble),
        )
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=line)
        if "\n" in detail.label or draw.textlength(detail.label, font) > w * 0.24:
            raise Failure("ERR_LAYOUT")
        draw.text((cx, cy + r + h * 0.014), detail.label, color, font, anchor="mt")
