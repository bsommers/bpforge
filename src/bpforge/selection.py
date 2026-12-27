"""Select a closed ink cell or a user-defined region without semantic inference."""

from PIL import Image, ImageDraw
from pydantic import Field

from .domain import Failure, Request, Unit
from .storage import artifact, finish, publish


class Selection(Request):
    diagram_uri: str
    point: list[Unit] | None = Field(None, min_length=2, max_length=2)
    bbox: list[Unit] | None = Field(None, min_length=4, max_length=4)
    polygon: list[list[Unit]] | None = Field(None, max_length=128)


def select_mask(req):
    if sum(x is not None for x in (req.point, req.bbox, req.polygon)) != 1:
        raise Failure("ERR_INVALID")
    path = artifact(req.diagram_uri)
    if path.name != "ink.png":
        raise Failure("ERR_INVALID")
    with Image.open(path) as im:
        alpha = im.getchannel("A")
    w, h = alpha.size
    mask = Image.new("L", alpha.size)

    def xy(x, y):
        return min(int(x * w), w - 1), min(int(y * h), h - 1)

    if req.polygon is not None:
        from .scene import Highlight

        Highlight(start_ms=0, end_ms=1, polygon=req.polygon)
        ImageDraw.Draw(mask).polygon([xy(*p) for p in req.polygon], 255)
    elif req.bbox:
        a, b, c, d = req.bbox
        if a >= c or b >= d:
            raise Failure("ERR_INVALID")
        ImageDraw.Draw(mask).rectangle([xy(a, b), xy(c, d)], 255)
    else:
        import cv2
        import numpy as np

        pixels = np.array(alpha)
        point = xy(*req.point)
        if alpha.getpixel(point):
            raise Failure("ERR_MASK_EMPTY", "point")
        _, _, _, (x, y, rw, rh) = cv2.floodFill(pixels, None, point, 128)
        if x == 0 or y == 0 or x + rw == w or y + rh == h:
            raise Failure("ERR_MASK_EMPTY", "point")
        mask = Image.fromarray(pixels == 128)
    with publish() as (folder, base):
        mask.save(folder / "selection.png")
        return finish(
            folder,
            base,
            {"selection": req.model_dump(), "warnings": ["review_selection"]},
        )
