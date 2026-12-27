import cv2 as cv
import numpy as np
from PIL import Image

from .domain import Failure
from .storage import decode, digest, finish, publish, read_input

cv.setNumThreads(1)


def load(req, reader):
    data = {}
    hashes = {}
    for key in ("input_uri", "subject", "architecture", "openings"):
        uri = getattr(req, key)
        if uri is None:
            continue
        raw = reader(uri)
        hashes[key] = digest(raw)
        im = decode(raw, key != "input_uri")
        if key == "input_uri":
            size = im.size
        if im.size != size:
            raise Failure("ERR_INVALID", key)
        if req.crop:
            x, y, w, h = req.crop
            if min(x, y) < 0 or min(w, h) < 1 or x + w > size[0] or y + h > size[1]:
                raise Failure("ERR_INVALID", "crop")
            im = im.crop((x, y, x + w, y + h))
        arr = np.asarray(im)
        if key != "input_uri":
            if ((arr != 0) & (arr != 255)).any():
                raise Failure("ERR_INVALID", key)
            arr = arr > 0
        data[key] = arr
    return data, hashes


def masks(data, settings):
    rgba = data["input_uri"]
    rgb = rgba[:, :, :3]
    gray = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    visible = rgba[:, :, 3] > 0
    warnings = []
    if max(gray.shape) < 1024:
        warnings.append("low_resolution")
    if "subject" in data:
        subject = data["subject"] & visible
    elif not visible.all():
        subject = visible
    else:
        warnings.append("review_subject")
        hsv = cv.cvtColor(rgb, cv.COLOR_RGB2HSV)
        # Remove only bright, low-chroma or sky-colored regions connected to the top.
        candidate = (gray > 143) & (
            (hsv[:, :, 1] < 50) | ((hsv[:, :, 0] > 90) & (hsv[:, :, 0] < 125))
        )
        # A studio sweep can be lighter or darker than the object. Follow
        # smooth shadows, but stop at sharp transitions, including fine spires.
        strip = gray[: max(1, len(gray) // 16)]
        low, level, high = np.percentile(strip, [10, 50, 90])
        studio = (
            level >= 195
            and high - low <= 14
            and np.median(hsv[: len(strip), :, 1]) < 25
        )
        if studio:
            distance = cv.absdiff(gray, int(level))
            variation = cv.morphologyEx(
                gray, cv.MORPH_GRADIENT, np.ones((3, 3), "uint8")
            )
            candidate = (hsv[:, :, 1] < 24) & (
                (distance <= 14)
                | (
                    (distance <= 65)
                    & (variation <= 10)
                    & (cv.erode(variation, np.ones((3, 3), "uint8")) > 0)
                )
            )
        _, labels = cv.connectedComponents(candidate.astype("uint8"))
        subject = ~np.isin(labels, np.unique(labels[0][candidate[0]]))
        if studio:
            # Quantized gradients leave tiny islands on soft shadows. Retain
            # detached high-contrast marks even when they are a single pixel.
            del labels
            _, components = cv.connectedComponents(subject.astype("uint8"))
            area = np.bincount(components.ravel())
            sharp = np.bincount(components[variation > 20], minlength=len(area))
            subject &= ((area > 64) | (sharp > 0))[components]
    if not subject.any():
        raise Failure("ERR_MASK_EMPTY")
    if "architecture" in data:
        arch = data["architecture"] & subject
    else:
        warnings.append("review_architecture")
        r, g, b = cv.split(rgb.astype("int16"))
        green = (g > b + 6) & (g >= r - 14) & (2 * g > r + b + 6)
        texture = cv.blur(cv.absdiff(gray, cv.GaussianBlur(gray, (5, 5), 0)), (17, 17))
        arch = subject & ~green & (texture < 25 * (1 - settings.arch_threshold))
    holes = data.get("openings", np.zeros_like(subject)) & subject
    return (
        gray,
        {
            "subject": subject,
            "architecture": arch & ~holes,
            "terrain": subject & ~arch & ~holes,
            "openings": holes,
        },
        warnings,
    )


def boundary(mask, width):
    return mask & (cv.distanceTransform(mask.astype("uint8"), cv.DIST_L2, 5) <= width)


def region_bounds(region, shape):
    height, width = shape
    left, top, right, bottom = region.box
    return (
        int(left * width),
        int(top * height),
        int(np.ceil(right * width)),
        int(np.ceil(bottom * height)),
    )


def recover_detail(gray, masks, settings, regions, manual):
    # Nonmaximum suppression keeps parallel strands separate. Use a local
    # magnitude test so a strong edge elsewhere cannot enable a weak region.
    fine = cv.GaussianBlur(gray, (3, 3), 0.65)
    dx = cv.Sobel(fine, cv.CV_16S, 1, 0)
    dy = cv.Sobel(fine, cv.CV_16S, 0, 1)
    peaks = cv.Canny(dx, dy, 5, 10)
    dx, dy = np.abs(dx), np.abs(dy)
    magnitude = dx + dy
    levels = np.zeros_like(gray)
    levels[masks["architecture"]] = settings.detail_recovery
    for region in regions:
        left, top, right, bottom = region_bounds(region, gray.shape)
        area = np.s_[top:bottom, left:right]
        strength = region.recovery
        # Gradients point across the stroke. Accept deviations up to about 27 degrees.
        if region.direction == "vertical":
            strength = strength * (dx[area] >= 2 * dy[area]).astype("uint8")
        elif region.direction == "horizontal":
            strength = strength * (dy[area] >= 2 * dx[area]).astype("uint8")
        np.maximum(levels[area], strength, out=levels[area])
    eligible = (
        masks["architecture"] if manual else masks["subject"] & ~masks["openings"]
    )
    levels[~eligible] = 0
    detail = (levels > 0) & (peaks > 0) & (magnitude >= 112 - levels)
    if settings.detail_min_pixels == 1:
        return detail
    _, labels = cv.connectedComponents(detail.astype("uint8"))
    sizes = np.bincount(labels.ravel())
    return detail & (sizes[labels] >= settings.detail_min_pixels)


def render(gray, m, s, seed, section, datum, regions=(), manual=False):
    subject = m["subject"]
    arch = m["architecture"]
    width = s.line_weight_px
    smooth = cv.bilateralFilter(gray, 7, 10 + s.simplification, 5)
    threshold = 20 + 2 * (100 - s.edge_sensitivity)
    edges = cv.Canny(smooth, threshold * 0.45, threshold)
    if section:
        lines = boundary(arch, max(1, width // 2))
    else:
        if s.bridge_gaps:
            edges = cv.morphologyEx(edges, cv.MORPH_CLOSE, np.ones((2, 2), "uint8"))
        lines = (cv.dilate(edges, np.ones((width, width), "uint8")) > 0) & arch
        if regions or s.detail_recovery:
            lines |= recover_detail(gray, m, s, regions, manual)
    contour = boundary(subject, width) | boundary(m["openings"], max(1, width // 2))
    if not section and s.anchor_strength:
        high = cv.Canny(
            cv.GaussianBlur(gray, (9, 9), 2), 80, 260 - s.anchor_strength * 1.6
        )
        chains, _ = cv.findContours(high, cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)
        high.fill(0)
        cv.drawContours(
            high,
            [
                c
                for c in chains
                if cv.arcLength(c, False) > max(24, min(gray.shape) * 0.06)
            ],
            -1,
            255,
            width,
        )
        contour |= (high > 0) & m["terrain"]
    h, w = gray.shape
    d = s.dot_px
    tone = gray.astype("float32") / 255
    cut = s.shadow_cutoff / 100
    coverage = (
        np.clip((tone - cut) / max(0.01, 1 - cut), 0, 1) * s.stipple_density / 100
    )
    if section:
        coverage *= np.clip((datum - np.arange(h)[:, None] / h) * 4, 0, 1)
    random = np.random.default_rng(seed).random(
        ((h + d - 1) // d, (w + d - 1) // d), dtype=np.float32
    )
    grain = (
        (random.repeat(d, 0).repeat(d, 1)[:h, :w] < coverage)
        & m["terrain"]
        & ~(lines | contour)
    )
    return {
        "lines": lines,
        "grain": grain,
        "contour": contour,
        "ink": lines | grain | contour,
    }


def convert(req, preview=False, reader=read_input):
    data, hashes = load(req, reader)
    gray, m, warnings = masks(data, req.settings)
    with publish() as (path, base):
        for name, mask in m.items():
            Image.fromarray(mask).save(path / (name + ".png"))
        overlay = data["input_uri"].copy()
        for zone, color in [
            ("architecture", [0, 200, 255]),
            ("terrain", [255, 165, 0]),
        ]:
            overlay[m[zone], :3] = overlay[m[zone], :3] // 2 + np.array(color) // 2
        if req.structure:
            for region in req.structure:
                x, y, r, b = region_bounds(region, gray.shape)
                cv.rectangle(overlay, (x, y), (r - 1, b - 1), (255, 60, 180, 255), 1)
        Image.fromarray(overlay).save(path / "overlay.png")
        if not preview:
            layers = render(
                gray,
                m,
                req.settings,
                req.seed,
                req.preset == "cross_section_foundation",
                req.datum,
                req.structure,
                req.architecture is not None,
            )
            for name, mask in layers.items():
                out = Image.new(
                    "RGBA",
                    mask.shape[::-1],
                    {"transparent": (0, 0, 0, 0), "black": "black", "white": "white"}[
                        req.paper
                    ]
                    if name == "ink"
                    else (0, 0, 0, 0),
                )
                out.paste(
                    "black" if req.invert else "white", mask=Image.fromarray(mask)
                )
                out.save(path / (name + ".png"))
        return finish(
            path,
            base,
            {
                "inputs": hashes,
                "recipe": req.model_dump(exclude_unset=True),
                "settings": req.settings.model_dump(),
                "warnings": warnings,
                "backend": cv.__version__,
            },
        )
