"""Safe output path helpers."""

from pathlib import Path


def default_output_dir() -> Path:
    """Return the default results directory without creating it."""
    return Path.home() / "Documents" / "MoOrganizaAqui - Resultados"


def safe_output_path(
    source: Path,
    output_dir: Path,
    suffix: str,
    extension: str | None = None,
) -> Path:
    """Build a non-colliding output path while leaving ``source`` untouched."""
    source = Path(source)
    output_dir = Path(output_dir)
    output_extension = source.suffix if extension is None else extension
    if output_extension and not output_extension.startswith("."):
        output_extension = f".{output_extension}"

    base_name = f"{source.stem}_{suffix}{output_extension}"
    candidate = output_dir / base_name
    counter = 2
    while candidate.exists() or candidate == source:
        candidate = output_dir / f"{source.stem}_{suffix}_{counter}{output_extension}"
        counter += 1
    return candidate
