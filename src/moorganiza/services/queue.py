"""Background batch processing with per-item error isolation."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

try:  # Keep service tests runnable before the optional desktop dependencies are installed.
    from PySide6.QtCore import QThread, Signal
except ModuleNotFoundError:  # pragma: no cover - exercised only in the offline test environment
    class _BoundSignal:
        def __init__(self) -> None:
            self._slots: list[Callable[..., None]] = []

        def connect(self, slot: Callable[..., None]) -> None:
            self._slots.append(slot)

        def emit(self, *args: object) -> None:
            for slot in self._slots[:]:
                slot(*args)

    class Signal:
        def __init__(self, *_types: object) -> None:
            self._attribute_name = ""

        def __set_name__(self, _owner: type, name: str) -> None:
            self._attribute_name = name

        def __get__(self, instance: object, _owner: type | None = None) -> object:
            if instance is None:
                return self
            signals = instance.__dict__.setdefault("_signals", {})
            return signals.setdefault(self._attribute_name, _BoundSignal())

    class QThread:
        def __init__(self, _parent: object | None = None) -> None:
            self._interrupted = False

        def start(self) -> None:
            self.run()

        def requestInterruption(self) -> None:
            self._interrupted = True

        def isInterruptionRequested(self) -> bool:
            return self._interrupted

from PIL import UnidentifiedImageError
from pypdf.errors import PdfReadError

from moorganiza.models import JobOptions, JobResult, Operation
from moorganiza.services.images import process_image
from moorganiza.services.outputs import safe_output_path
from moorganiza.services.pdfs import PasswordProtectedPdfError, compress_pdf, pdf_to_images


Processor = Callable[[Path, Path, JobOptions], JobResult | list[JobResult]]


@dataclass(slots=True)
class BatchJob:
    """One compatible operation and the sources selected for it."""

    options: JobOptions
    sources: list[Path]
    output_dir: Path


class BatchWorker(QThread):
    """Process a batch sequentially while keeping the GUI responsive."""

    item_started = Signal(Path)
    item_finished = Signal(object)
    batch_finished = Signal(list)

    def __init__(
        self, job: BatchJob, processor: Processor | None = None, parent: object | None = None
    ) -> None:
        super().__init__(parent)
        self.job = job
        self._processor = processor or self._route_item

    def run(self) -> None:
        results: list[JobResult] = []
        for source in self.job.sources:
            if self.isInterruptionRequested():
                break

            source = Path(source)
            self.item_started.emit(source)
            try:
                item_results = self._processor(source, self.job.output_dir, self.job.options)
            except (OSError, UnidentifiedImageError, PdfReadError, PasswordProtectedPdfError) as error:
                item_results = JobResult.failure_for(source, str(error))

            if isinstance(item_results, JobResult):
                item_results = [item_results]
            results.extend(item_results)
            for result in item_results:
                self.item_finished.emit(result)

        self.batch_finished.emit(results)

    @staticmethod
    def _route_item(source: Path, output_dir: Path, options: JobOptions) -> JobResult | list[JobResult]:
        output_dir = Path(output_dir)
        if options.operation is Operation.COMPRESS_IMAGE:
            return process_image(
                source,
                safe_output_path(source, output_dir, "comprimida"),
                options,
            )
        if options.operation is Operation.COMPRESS_PDF:
            return compress_pdf(
                source,
                safe_output_path(source, output_dir, "comprimido"),
                options,
            )
        if options.operation is Operation.PDF_TO_IMAGES:
            return pdf_to_images(source, output_dir, options)
        return JobResult.failure_for(
            source,
            f"A operação '{options.operation.value}' precisa de parâmetros adicionais.",
        )
