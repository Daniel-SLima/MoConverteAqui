"""Application window and coordination of the local workflow."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from moorganiza.models import JobOptions, JobResult, Operation
from moorganiza.services.outputs import safe_output_path
from moorganiza.services.queue import BatchJob
from moorganiza.ui.theme import APP_STYLESHEET
from moorganiza.ui.workflow import AppServices, OPERATION_TITLES, ProgressPage, ResultsPage, WorkflowPage, _service, parse_ranges


class MainWindow(QMainWindow):
    """White-and-purple offline application shell with four named pages."""

    def __init__(self, services: object | None = None) -> None:
        super().__init__()
        self.services = services or AppServices()
        self.setWindowTitle("MoOrganizaAqui")
        self.setWindowIcon(QIcon(str(_app_icon_path())))
        self.resize(900, 680)
        self.setStyleSheet(APP_STYLESHEET)
        self._worker = None
        self._active_options: JobOptions | None = None
        self._active_sources: list[Path] = []
        self._build_pages()

    def _build_pages(self) -> None:
        self.pages = QStackedWidget(); self.setCentralWidget(self.pages)
        self.home = self._home_page(); self.pages.addWidget(self.home)
        self.configure = QWidget(); self.configure_layout = QVBoxLayout(self.configure); self.configure_layout.setContentsMargins(0, 0, 0, 0); self.pages.addWidget(self.configure)
        self.progress = ProgressPage(); self.progress.cancel_requested.connect(self._cancel); self.pages.addWidget(self.progress)
        self.results = ResultsPage(); self.results.redo_requested.connect(self._redo); self.pages.addWidget(self.results)
        self.pages.setCurrentWidget(self.home)

    def _home_page(self) -> QWidget:
        page = QWidget(); root = QVBoxLayout(page); root.setContentsMargins(30, 26, 30, 26)
        title = QLabel("MoOrganizaAqui"); title.setObjectName("title"); root.addWidget(title)
        root.addWidget(QLabel("Organize e reduza imagens e PDFs no seu computador. Sem conta, sem nuvem."))
        cards = QHBoxLayout(); left = QVBoxLayout(); right = QVBoxLayout()
        for index, operation in enumerate(Operation):
            card = self._operation_card(operation); (left if index < 3 else right).addWidget(card)
        cards.addLayout(left); cards.addLayout(right); root.addLayout(cards)
        root.addWidget(self._history_panel())
        return page

    def _operation_card(self, operation: Operation) -> QFrame:
        title, detail = OPERATION_TITLES[operation]
        card = QFrame(); card.setObjectName("operationCard"); layout = QHBoxLayout(card)
        text = QVBoxLayout(); label = QLabel(title); label.setStyleSheet("font-size: 13pt; font-weight: 700; color: #4a258e;"); text.addWidget(label); text.addWidget(QLabel(detail)); layout.addLayout(text)
        button = QPushButton("Abrir"); button.clicked.connect(lambda _checked=False, op=operation: self.open_operation(op)); layout.addWidget(button)
        return card

    def _history_panel(self) -> QFrame:
        panel = QFrame(); panel.setObjectName("surface"); layout = QVBoxLayout(panel)
        row = QHBoxLayout(); row.addWidget(QLabel("Histórico local")); self.history_search = QLineEdit(); self.history_search.setPlaceholderText("Buscar resultado recente"); self.history_search.textChanged.connect(self._refresh_history); row.addWidget(self.history_search); layout.addLayout(row)
        self.history_table = QTableWidget(0, 3); self.history_table.setHorizontalHeaderLabels(["Arquivo", "Economizado", "Data"]); self.history_table.setMaximumHeight(150); layout.addWidget(self.history_table)
        open_button = QPushButton("Abrir pasta do item selecionado"); open_button.clicked.connect(self._open_history_folder); layout.addWidget(open_button)
        self._refresh_history(); return panel

    @property
    def operation_card_count(self) -> int:
        return len(Operation)

    def open_operation(self, operation: Operation) -> None:
        if self.configure_layout:
            while self.configure_layout.count():
                item = self.configure_layout.takeAt(0)
                if item.widget(): item.widget().deleteLater()
        back = QPushButton("← Início"); back.clicked.connect(lambda: self.pages.setCurrentWidget(self.home)); self.configure_layout.addWidget(back, alignment=Qt.AlignmentFlag.AlignLeft)
        self.workflow = WorkflowPage(operation, self.services); self.workflow.start_requested.connect(self._start); self.configure_layout.addWidget(self.workflow)
        self.pages.setCurrentWidget(self.configure)

    def _start(self, options: JobOptions, sources: list[Path]) -> None:
        self._active_options, self._active_sources = options, sources
        output_dir = Path(self.workflow.output_edit.text())
        self.progress.begin(len(sources)); self.pages.setCurrentWidget(self.progress)
        if options.operation in {Operation.COMPRESS_IMAGE, Operation.COMPRESS_PDF, Operation.PDF_TO_IMAGES}:
            worker = _service(self.services, "worker_factory", None)(BatchJob(options, sources, output_dir))
            self._worker = worker; worker.item_started.connect(self.progress.item_started); worker.item_finished.connect(self.progress.item_finished); worker.batch_finished.connect(lambda results: self._finish(results, output_dir)); worker.start(); return
        try:
            results = self._run_composite(options, sources, output_dir)
            for result in results: self.progress.item_finished(result)
        except (OSError, ValueError) as error:
            results = [JobResult.failure_for(sources[0], str(error))]
            self.progress.item_finished(results[0])
        self._finish(results, output_dir)

    def _run_composite(self, options: JobOptions, sources: list[Path], output_dir: Path) -> list[JobResult]:
        name = self.workflow.extra_input.text().strip()
        if options.operation is Operation.IMAGES_TO_PDF:
            target = safe_output_path(Path(name or "imagens.pdf"), output_dir, "resultado", ".pdf")
            return [_service(self.services, "images_to_pdf", None)(sources, target, options)]
        if options.operation is Operation.MERGE_PDFS:
            target = safe_output_path(Path(name or "pdfs-unidos.pdf"), output_dir, "resultado", ".pdf")
            return [_service(self.services, "merge_pdfs", None)(sources, target)]
        if options.operation is Operation.SPLIT_PDF:
            if len(sources) != 1: raise ValueError("Dividir PDF usa um arquivo por vez.")
            return _service(self.services, "split_pdf", None)(sources[0], output_dir, parse_ranges(name))
        raise ValueError("Operação não reconhecida.")

    def _finish(self, results: list[JobResult], output_dir: Path) -> None:
        history = _service(self.services, "history", None)
        if history:
            for result in results: history.record(result)
        self.results.show_results(results, output_dir, self._active_options or JobOptions(Operation.COMPRESS_IMAGE)); self._refresh_history(); self.pages.setCurrentWidget(self.results)

    def _cancel(self) -> None:
        if self._worker: self._worker.requestInterruption()

    def _redo(self, options: JobOptions) -> None:
        self.open_operation(options.operation); self.workflow.preload(options); self.workflow.file_queue.add_paths(self._active_sources)

    def _refresh_history(self) -> None:
        if not hasattr(self, "history_table"): return
        history = _service(self.services, "history", None); entries = history.recent() if history else []
        query = self.history_search.text().casefold(); entries = [entry for entry in entries if query in entry.source_name.casefold()]
        self.history_table.setRowCount(0); self._history_entries = entries
        for entry in entries:
            row = self.history_table.rowCount(); self.history_table.insertRow(row)
            for column, value in enumerate((entry.source_name, f"{entry.saved_bytes / 1024:.1f} KB", entry.timestamp[:10])): self.history_table.setItem(row, column, QTableWidgetItem(value))

    def _open_history_folder(self) -> None:
        row = self.history_table.currentRow()
        if 0 <= row < len(getattr(self, "_history_entries", [])):
            from PySide6.QtGui import QDesktopServices
            from PySide6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._history_entries[row].output_path.parent)))


def run_app() -> int:
    """Launch the desktop application."""
    application = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow(); window.show()
    return application.exec()


def _app_icon_path() -> Path:
    """Return the logo location in source runs and in the bundled executable."""
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3]))
    return bundle_dir / "assets" / "moorganiza-logo.ico"
