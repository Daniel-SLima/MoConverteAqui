"""Guided queue, configuration, progress, and result widgets."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QPushButton, QComboBox, QProgressBar, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from moconverte.models import JobOptions, JobResult, Operation, QualityProfile
from moconverte.services.history import HistoryStore
from moconverte.services.images import images_to_pdf
from moconverte.services.outputs import default_output_dir, safe_output_path
from moconverte.services.pdfs import merge_pdfs, split_pdf
from moconverte.services.queue import BatchJob, BatchWorker


OPERATION_TITLES = {
    Operation.COMPRESS_IMAGE: ("Comprimir imagem", "Reduza JPG, PNG e WebP."),
    Operation.COMPRESS_PDF: ("Comprimir PDF", "Deixe PDFs mais leves."),
    Operation.IMAGES_TO_PDF: ("Imagem para PDF", "Organize imagens em um documento."),
    Operation.MERGE_PDFS: ("Juntar PDFs", "Una PDFs na ordem que você escolher."),
    Operation.SPLIT_PDF: ("Dividir PDF", "Separe um PDF em partes."),
    Operation.PDF_TO_IMAGES: ("PDF para imagens", "Converta cada página em PNG."),
}


@dataclass(slots=True)
class AppServices:
    """Dependencies exposed to the UI; all implementations remain local."""

    history: HistoryStore = field(default_factory=HistoryStore)
    default_output: Callable[[], Path] = default_output_dir
    worker_factory: Callable[[BatchJob], BatchWorker] = BatchWorker
    images_to_pdf: Callable[[list[Path], Path, JobOptions], JobResult] = images_to_pdf
    merge_pdfs: Callable[[list[Path], Path], JobResult] = merge_pdfs
    split_pdf: Callable[[Path, Path, list[range]], list[JobResult]] = split_pdf


def _service(services: object, name: str, fallback: object) -> object:
    return getattr(services, name, fallback)


class FileQueue(QListWidget):
    """A small accepting drop target with explicit reordering controls."""

    files_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.model().rowsMoved.connect(self.files_changed.emit)

    def dragEnterEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        if event.mimeData().hasUrls():
            self.add_paths([Path(url.toLocalFile()) for url in event.mimeData().urls()])
            event.acceptProposedAction()
            return
        super().dropEvent(event)
        self.files_changed.emit()

    def add_paths(self, paths: list[Path]) -> None:
        existing = set(self.paths())
        for path in paths:
            path = Path(path)
            if path.is_file() and path not in existing:
                self.addItem(str(path))
                existing.add(path)
        self.files_changed.emit()

    def paths(self) -> list[Path]:
        return [Path(self.item(index).text()) for index in range(self.count())]


class WorkflowPage(QWidget):
    """Configuration page shared by all six operations."""

    start_requested = Signal(object, object)

    def __init__(self, operation: Operation, services: object | None = None) -> None:
        super().__init__()
        self.operation = operation
        self.services = services or AppServices()
        self._build()

    def _build(self) -> None:
        title, description = OPERATION_TITLES[self.operation]
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        heading = QLabel(title); heading.setObjectName("title")
        root.addWidget(heading)
        root.addWidget(QLabel(description + " Seus arquivos ficam somente neste computador."))

        card = QFrame(); card.setObjectName("surface"); layout = QVBoxLayout(card)
        layout.addWidget(QLabel("1. Adicione arquivos e arraste para mudar a ordem."))
        self.file_queue = FileQueue(); self.file_queue.setMinimumHeight(135)
        layout.addWidget(self.file_queue)
        row = QHBoxLayout()
        add_button = QPushButton("Adicionar arquivos"); add_button.clicked.connect(self._choose_files)
        remove_button = QPushButton("Remover selecionado"); remove_button.clicked.connect(self._remove_selected)
        up_button = QPushButton("↑"); up_button.clicked.connect(lambda: self._move_current(-1))
        down_button = QPushButton("↓"); down_button.clicked.connect(lambda: self._move_current(1))
        for button in (add_button, remove_button, up_button, down_button): row.addWidget(button)
        row.addStretch(); layout.addLayout(row); root.addWidget(card)

        config = QFrame(); config.setObjectName("surface"); form = QFormLayout(config)
        form.setContentsMargins(18, 14, 18, 14)
        self.profile_combo = QComboBox()
        self.profile_combo.addItem("Recomendado", QualityProfile.RECOMMENDED)
        self.profile_combo.addItem("Menor arquivo", QualityProfile.SMALLER_FILE)
        self.profile_combo.addItem("Melhor qualidade", QualityProfile.BETTER_QUALITY)
        form.addRow("2. Perfil", self.profile_combo)
        self.quality_spinbox = QSpinBox(); self.quality_spinbox.setRange(1, 100); self.quality_spinbox.setValue(82)
        self.quality_spinbox.valueChanged.connect(self._update_warning)
        if self.operation in {Operation.COMPRESS_IMAGE, Operation.COMPRESS_PDF}:
            form.addRow("Qualidade manual (opcional)", self.quality_spinbox)
        else:
            self.quality_spinbox.hide()

        self.extra_label = QLabel()
        self.extra_input = QLineEdit()
        if self.operation is Operation.IMAGES_TO_PDF:
            self.extra_label.setText("Nome do PDF")
            self.extra_input.setPlaceholderText("imagens-organizadas.pdf")
        elif self.operation is Operation.MERGE_PDFS:
            self.extra_label.setText("Nome do PDF unido")
            self.extra_input.setPlaceholderText("pdfs-unidos.pdf")
        elif self.operation is Operation.SPLIT_PDF:
            self.extra_label.setText("Intervalos de páginas")
            self.extra_input.setPlaceholderText("Ex.: 1-3, 4-8")
        if self.extra_label.text(): form.addRow(self.extra_label, self.extra_input)

        output_row = QHBoxLayout(); self.output_edit = QLineEdit(str(self._initial_output_dir()))
        output_button = QPushButton("Escolher pasta"); output_button.clicked.connect(self._choose_output)
        output_row.addWidget(self.output_edit); output_row.addWidget(output_button)
        form.addRow("3. Pasta de saída", output_row)
        self.warning_label = QLabel(); self.warning_label.setObjectName("warning"); self.warning_label.setWordWrap(True); self.warning_label.hide()
        form.addRow(self.warning_label)
        root.addWidget(config)

        footer = QHBoxLayout(); footer.addStretch()
        self.start_button = QPushButton("Processar arquivos"); self.start_button.setObjectName("primaryButton")
        self.start_button.clicked.connect(self.request_start); footer.addWidget(self.start_button); root.addLayout(footer)
        self._update_warning()

    def _initial_output_dir(self) -> Path:
        history = _service(self.services, "history", None)
        saved = history.output_directory() if history else None
        return saved or _service(self.services, "default_output", default_output_dir)()

    def _choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Selecionar arquivos")
        self.file_queue.add_paths([Path(path) for path in paths])

    def _choose_output(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "Selecionar pasta de saída", self.output_edit.text())
        if selected: self.output_edit.setText(selected)

    def _remove_selected(self) -> None:
        for item in self.file_queue.selectedItems(): self.file_queue.takeItem(self.file_queue.row(item))
        self.file_queue.files_changed.emit()

    def _move_current(self, direction: int) -> None:
        current = self.file_queue.currentRow(); target = current + direction
        if 0 <= current < self.file_queue.count() and 0 <= target < self.file_queue.count():
            item = self.file_queue.takeItem(current); self.file_queue.insertItem(target, item); self.file_queue.setCurrentRow(target)

    def _update_warning(self) -> None:
        low_quality = self.operation in {Operation.COMPRESS_IMAGE, Operation.COMPRESS_PDF} and self.quality_spinbox.value() < 50
        self.warning_label.setVisible(low_quality)
        if low_quality: self.warning_label.setText("Qualidade baixa pode reduzir a legibilidade. Você ainda pode continuar.")

    def options(self) -> JobOptions:
        return JobOptions(
            operation=self.operation,
            profile=self.profile_combo.currentData(),
            manual_quality=self.quality_spinbox.value() if self.quality_spinbox.isVisible() else None,
        )

    def request_start(self) -> None:
        sources = self.file_queue.paths()
        if not sources:
            self.warning_label.setText("Adicione pelo menos um arquivo para continuar."); self.warning_label.show(); return
        output_dir = Path(self.output_edit.text())
        output_dir.mkdir(parents=True, exist_ok=True)
        history = _service(self.services, "history", None)
        if history: history.save_output_directory(output_dir)
        self.start_requested.emit(self.options(), sources)

    def preload(self, options: JobOptions) -> None:
        self.profile_combo.setCurrentIndex(max(0, self.profile_combo.findData(options.profile)))
        if options.manual_quality is not None:
            self.quality_spinbox.setValue(options.manual_quality)


class ProgressPage(QWidget):
    cancel_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self); layout.setContentsMargins(28, 24, 28, 24)
        title = QLabel("Processando arquivos"); title.setObjectName("title"); layout.addWidget(title)
        self.current_label = QLabel("Preparando a fila…"); layout.addWidget(self.current_label)
        self.progress = QProgressBar(); self.progress.setRange(0, 100); layout.addWidget(self.progress)
        self.items = QListWidget(); layout.addWidget(self.items)
        self.cancel_button = QPushButton("Cancelar após este arquivo"); self.cancel_button.clicked.connect(self.cancel_requested); layout.addWidget(self.cancel_button)

    def begin(self, total: int) -> None:
        self.items.clear(); self.progress.setValue(0); self._total = max(1, total); self._done = 0

    def item_started(self, source: Path) -> None:
        self.current_label.setText(f"Processando: {source.name}")

    def item_finished(self, result: JobResult) -> None:
        self._done += 1; self.progress.setValue(round(100 * self._done / self._total))
        detail = "Concluído" if result.success else f"Erro: {result.error}"
        self.items.addItem(f"{result.source_path.name} — {detail}")


class ResultsPage(QWidget):
    redo_requested = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self); layout.setContentsMargins(28, 24, 28, 24)
        title = QLabel("Resultados"); title.setObjectName("title"); layout.addWidget(title)
        self.summary_label = QLabel(); layout.addWidget(self.summary_label)
        self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(["Arquivo", "Situação", "Antes", "Depois"]); layout.addWidget(self.table)
        buttons = QHBoxLayout()
        self.open_folder_button = QPushButton("Abrir pasta de saída"); self.open_folder_button.clicked.connect(self._open_folder); buttons.addWidget(self.open_folder_button)
        self.redo_button = QPushButton("Refazer com outra qualidade"); self.redo_button.setObjectName("primaryButton"); self.redo_button.clicked.connect(lambda: self.redo_requested.emit(self._options)); buttons.addWidget(self.redo_button)
        buttons.addStretch(); layout.addLayout(buttons)
        self._output_dir = Path(); self._options = JobOptions(Operation.COMPRESS_IMAGE)

    def show_results(self, results: list[JobResult], output_dir: Path, options: JobOptions) -> None:
        self._output_dir, self._options = output_dir, options
        succeeded = sum(result.success for result in results); self.summary_label.setText(f"{succeeded} de {len(results)} arquivo(s) concluído(s).")
        self.table.setRowCount(0)
        for result in results:
            row = self.table.rowCount(); self.table.insertRow(row)
            values = [result.source_path.name, "Concluído" if result.success else (result.error or "Erro"), _size(result.original_size), _size(result.output_size)]
            for column, value in enumerate(values): self.table.setItem(row, column, QTableWidgetItem(value))
        self.redo_button.setVisible(options.operation in {Operation.COMPRESS_IMAGE, Operation.COMPRESS_PDF})

    def _open_folder(self) -> None:
        if self._output_dir: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._output_dir)))


def _size(value: int | None) -> str:
    if value is None: return "—"
    return f"{value / 1024:.1f} KB"


def parse_ranges(value: str) -> list[range]:
    """Parse a friendly comma-separated set of one-based inclusive ranges."""
    ranges: list[range] = []
    for piece in value.split(","):
        begin_end = [number.strip() for number in piece.split("-")]
        if len(begin_end) != 2: raise ValueError("Use intervalos como 1-3, 4-8.")
        begin, end = (int(number) for number in begin_end)
        if begin < 1 or end < begin: raise ValueError("Os intervalos de páginas são inválidos.")
        ranges.append(range(begin, end + 1))
    return ranges
