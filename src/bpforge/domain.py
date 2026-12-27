from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MESSAGES = {
    "ERR_INVALID": "Check the request against the command schema.",
    "ERR_ACCESS": "Check the workspace, URI and file permissions.",
    "ERR_LIMIT": "Reduce the file size, dimensions or request length.",
    "ERR_DECODE": "Use a valid supported single-frame image.",
    "ERR_LAYOUT": "Shorten the text or increase the available space.",
    "ERR_MASK_EMPTY": "Review the subject mask or select a closed region.",
    "ERR_CONFLICT": "The input changed or the key belongs to another request.",
    "ERR_QUEUE_FULL": "Wait for the worker to finish pending items.",
    "ERR_TIMEOUT": "Check worker health before retrying this item.",
    "ERR_WORKER": "The render process exited unexpectedly. Inspect the input before retrying.",
    "ERR_ENCODER": "Check the encoder executable and available storage.",
    "ERR_IO": "Check workspace permissions and available disk space.",
    "ERR_CANCELLED": "The job was cancelled.",
}


class Failure(Exception):
    def __init__(self, code, field="request"):
        self.code = code
        self.field = field
        super().__init__(code)

    def result(self):
        return {
            "error": {
                "code": self.code,
                "field": self.field,
                "message": MESSAGES.get(self.code, "Processing failed."),
                "retryable": self.code in ("ERR_IO", "ERR_QUEUE_FULL", "ERR_TIMEOUT"),
            }
        }


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Request(Model):
    schema_version: Literal[1]


Percent = Annotated[int, Field(ge=0, le=100)]
Unit = Annotated[float, Field(ge=0, le=1)]


class StructureRegion(Model):
    part: str = Field(min_length=1, max_length=80, pattern=r"\S")
    box: list[Unit] = Field(min_length=4, max_length=4)
    recovery: Percent = 75
    direction: Literal["any", "vertical", "horizontal"] = "any"

    @model_validator(mode="after")
    def ordered(self):
        left, top, right, bottom = self.box
        if left >= right or top >= bottom:
            raise ValueError("expected left, top, right, bottom")
        return self


class Settings(Model):
    bridge_gaps: bool = True
    detail_recovery: Percent = 0
    detail_min_pixels: int = Field(12, ge=1, le=512)
    line_weight_px: int = Field(3, ge=1, le=10)
    dot_px: int = Field(1, ge=1, le=5)
    edge_sensitivity: Percent = 55
    simplification: Percent = 40
    stipple_density: Percent = 65
    shadow_cutoff: Percent = 15
    anchor_strength: Percent = 75
    arch_threshold: float = Field(0.5, ge=0.1, le=0.9)


PRESETS = {
    "aerial_monument": {},
    "dense_foliage_cliff": {"stipple_density": 80},
    "clean_facade": {"stipple_density": 0},
    "cross_section_foundation": {"line_weight_px": 5},
}


class Conversion(Request):
    input_uri: str
    preset: Literal[
        "aerial_monument",
        "dense_foliage_cliff",
        "clean_facade",
        "cross_section_foundation",
    ] = "aerial_monument"
    overrides: Settings = Field(default_factory=Settings)
    seed: int = Field(0, ge=0, lt=2**32)
    crop: list[int] | None = Field(None, min_length=4, max_length=4)
    structure: list[StructureRegion] = Field(default_factory=list, max_length=32)
    subject: str | None = None
    architecture: str | None = None
    openings: str | None = None
    datum: Unit = 1
    output_format: Literal["png"] = "png"
    paper: Literal["transparent", "black", "white"] = "transparent"
    invert: bool = False

    @property
    def settings(self):
        return Settings(
            **(PRESETS[self.preset] | self.overrides.model_dump(exclude_unset=True))
        )

    @model_validator(mode="after")
    def validate_mode(self):
        if self.preset == "cross_section_foundation" and not (
            self.subject and self.architecture and self.openings
        ):
            raise ValueError("section masks required")
        if self.preset == "cross_section_foundation" and (
            self.structure or self.overrides.detail_recovery
        ):
            raise ValueError("edge recovery is for photographic presets")
        if self.paper == ("black" if self.invert else "white"):
            raise ValueError("invisible ink")
        return self
