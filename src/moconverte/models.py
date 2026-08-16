"""Shared data models for MoConverteAqui jobs."""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


class Operation(StrEnum):
    COMPRESS_IMAGE = "compress_image"
    COMPRESS_PDF = "compress_pdf"
    IMAGES_TO_PDF = "images_to_pdf"
    MERGE_PDFS = "merge_pdfs"
    SPLIT_PDF = "split_pdf"
    PDF_TO_IMAGES = "pdf_to_images"


class QualityProfile(StrEnum):
    RECOMMENDED = "recommended"
    SMALLER_FILE = "smaller_file"
    BETTER_QUALITY = "better_quality"


@dataclass(slots=True)
class JobOptions:
    """Immutable-in-practice configuration supplied to a processing job."""

    operation: Operation
    profile: QualityProfile = QualityProfile.RECOMMENDED
    manual_quality: int | None = None
    max_dimension: int | None = None
    width: int | None = None
    height: int | None = None


@dataclass(slots=True)
class JobResult:
    """Outcome of processing one source item."""

    source_path: Path
    output_path: Path | None = None
    success: bool = True
    original_size: int | None = None
    output_size: int | None = None
    warnings: list[str] = field(default_factory=list)
    error: str | None = None

    @classmethod
    def success_for(
        cls, source_path: Path, output_path: Path, original_size: int, output_size: int
    ) -> "JobResult":
        return cls(source_path, output_path, True, original_size, output_size)

    @classmethod
    def failure_for(cls, source_path: Path, error: str) -> "JobResult":
        return cls(source_path, success=False, error=error)
