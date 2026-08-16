"""Offline image inspection and conversion helpers."""

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from moconverte.models import JobOptions, JobResult, QualityProfile


@dataclass(frozen=True, slots=True)
class ImageInfo:
    """Basic metadata collected from an image without changing it."""

    path: Path
    format: str
    width: int
    height: int


_PROFILE_QUALITIES = {
    QualityProfile.RECOMMENDED: 82,
    QualityProfile.SMALLER_FILE: 62,
    QualityProfile.BETTER_QUALITY: 92,
}

_OUTPUT_FORMATS = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".webp": "WEBP",
}

_PROFILE_DPI = {
    QualityProfile.RECOMMENDED: 150,
    QualityProfile.SMALLER_FILE: 110,
    QualityProfile.BETTER_QUALITY: 220,
}


def inspect_image(source: Path) -> ImageInfo:
    """Return the source image's file format and stored dimensions."""
    source = Path(source)
    with Image.open(source) as image:
        return ImageInfo(source, image.format or "UNKNOWN", image.width, image.height)


def process_image(source: Path, target: Path, options: JobOptions) -> JobResult:
    """Write a compressed or converted image, leaving the source unchanged."""
    source = Path(source)
    target = Path(target)
    if source.resolve() == target.resolve():
        return JobResult.failure_for(source, "O arquivo de saída não pode substituir o original.")

    output_format = _OUTPUT_FORMATS.get(target.suffix.lower())
    if output_format is None:
        return JobResult.failure_for(source, "Formato de saída não suportado.")

    warnings = _quality_warnings(options)
    try:
        with Image.open(source) as opened_image:
            image = ImageOps.exif_transpose(opened_image)
            image = _resize_to_constraints(
                image, options.max_dimension, options.width, options.height
            )
            if output_format == "JPEG" and image.mode not in {"RGB", "L"}:
                image = image.convert("RGB")

            target.parent.mkdir(parents=True, exist_ok=True)
            save_options = _save_options(output_format, options)
            image.save(target, output_format, **save_options)
    except (OSError, UnidentifiedImageError) as error:
        return JobResult.failure_for(source, str(error))

    result = JobResult.success_for(source, target, source.stat().st_size, target.stat().st_size)
    result.warnings.extend(warnings)
    return result


def images_to_pdf(sources: list[Path], target: Path, options: JobOptions) -> JobResult:
    """Combine source images in the user's order without changing them."""
    if not sources:
        raise ValueError("Selecione ao menos uma imagem para converter.")

    normalized_sources = [Path(source) for source in sources]
    target = Path(target)
    if any(source.resolve() == target.resolve() for source in normalized_sources):
        raise ValueError("O arquivo de saída não pode substituir o original.")

    try:
        prepared_images: list[Image.Image] = []
        for source in normalized_sources:
            with Image.open(source) as opened_image:
                prepared_images.append(ImageOps.exif_transpose(opened_image).convert("RGB"))

        target.parent.mkdir(parents=True, exist_ok=True)
        dpi = _PROFILE_DPI[options.profile]
        prepared_images[0].save(
            target,
            "PDF",
            save_all=True,
            append_images=prepared_images[1:],
            resolution=dpi,
        )
    except (OSError, UnidentifiedImageError) as error:
        return JobResult.failure_for(normalized_sources[0], str(error))

    return JobResult.success_for(
        normalized_sources[0],
        target,
        sum(source.stat().st_size for source in normalized_sources),
        target.stat().st_size,
    )


def _resize_to_constraints(
    image: Image.Image,
    max_dimension: int | None,
    width: int | None,
    height: int | None,
) -> Image.Image:
    scales = [1.0]
    if max_dimension is not None and max_dimension > 0:
        scales.append(max_dimension / max(image.size))
    if width is not None and width > 0:
        scales.append(width / image.width)
    if height is not None and height > 0:
        scales.append(height / image.height)

    scale = min(scales)
    if scale >= 1:
        return image
    size = (round(image.width * scale), round(image.height * scale))
    return image.resize(size, Image.Resampling.LANCZOS)


def _save_options(output_format: str, options: JobOptions) -> dict[str, int | bool]:
    if output_format == "PNG":
        return {}
    quality = options.manual_quality if options.manual_quality is not None else _PROFILE_QUALITIES[options.profile]
    return {"quality": max(0, min(100, quality)), "optimize": True}


def _quality_warnings(options: JobOptions) -> list[str]:
    warnings: list[str] = []
    if options.manual_quality is not None and options.manual_quality < 50:
        warnings.append("A qualidade selecionada pode reduzir a legibilidade da imagem.")
    if options.max_dimension is not None and options.max_dimension < 1200:
        warnings.append("A dimensão máxima selecionada pode reduzir a legibilidade da imagem.")
    return warnings
