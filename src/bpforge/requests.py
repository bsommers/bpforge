"""Shared wire models, distinct from fully resolved rendering inputs."""

from pydantic import Field

from .domain import Conversion, Model, Request
from .scene import Scene
from .selection import Selection


class Empty(Model):
    pass


class Job(Model):
    job_id: str = Field(pattern=r"^[a-f0-9]{32}$")


class Page(Job):
    cursor: int = Field(0, ge=0, le=100)


class SceneInput(Scene):
    captions_uri: str | None = None


class Still(SceneInput):
    frame: int = Field(0, ge=0)


class Bulk(Request):
    idempotency_key: str | None = Field(None, min_length=1, max_length=128)


class ConvertBatch(Bulk):
    items: list[Conversion] = Field(min_length=1, max_length=100)


class SceneBatch(Bulk):
    items: list[SceneInput] = Field(min_length=1, max_length=100)
    video: bool = False


class Resource(Model):
    uri: str


# Command, protocol name, request model, operator guidance.
OPERATIONS = {
    "presets": (
        "list_style_presets",
        Empty,
        "List resolved rendering defaults. Send an empty object.",
    ),
    "masks": (
        "preview_segmentation_masks",
        Conversion,
        "Inspect an input://local/ image. Review overlay.png before bulk conversion.",
    ),
    "convert": (
        "convert_image_to_diagram",
        Conversion,
        "Render one image to separate layers. Use transparent ink.png for scenes.",
    ),
    "select": (
        "generate_highlight_mask",
        Selection,
        "Select one normalized box, closed point region or polygon on an ink URI. Review selection.png.",
    ),
    "plate": (
        "render_annotated_diagram",
        Still,
        "Preview a scene at a zero-based frame. Use the ink.png URI as diagram_uri.",
    ),
    "animate": (
        "render_diagram_animation",
        SceneInput,
        "Queue silent MP4 rendering. A separate worker must be running. Poll by job_id.",
    ),
    "batch": (
        "submit_batch_diagrams",
        ConvertBatch,
        "Queue ordered conversions. Reuse idempotency_key only for identical submissions. Requires worker.",
    ),
    "annotate-batch": (
        "submit_batch_annotations",
        SceneBatch,
        "Queue ordered scenes. Set video for MP4 instead of stills. Requires worker.",
    ),
    "status": (
        "get_batch_status",
        Page,
        "Poll by job_id. Follow next_cursor until null. Check each item for failures.",
    ),
    "cancel": (
        "cancel_batch_job",
        Job,
        "Cancel unfinished items by job_id. Completed outputs remain available.",
    ),
}
