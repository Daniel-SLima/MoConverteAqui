# MoOrganizaAqui Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Windows-only, offline desktop executable for compressing, converting, combining, splitting, and organizing image and PDF documents.

**Architecture:** A PySide6 application presents one guided workflow per operation and sends immutable job descriptions to a background queue. Focused services process images with Pillow and PDFs with pypdf/PyMuPDF; UI code only coordinates user input, progress, local history, and safe output paths.

**Tech Stack:** Python 3.12+, PySide6, Pillow, pypdf, PyMuPDF, pytest, PyInstaller.

## Global Constraints

- Target Windows users only; package as an executable with PyInstaller.
- Process every document offline; do not make network requests or include account/login functionality.
- Never replace the original file; all output uses a distinct, collision-safe name.
- Use a clear white-and-purple guided interface called `MoOrganizaAqui`.
- Let users choose manual quality/resolution values; warnings inform but never block a choice.
- Process one compatible operation per batch and continue the batch when one item fails.
- Detect password-protected PDFs and report them without attempting to bypass protection.

---

## Planned file structure

```text
pyproject.toml                         dependencies, test and packaging settings
src/moorganiza/__main__.py             executable entry point
src/moorganiza/models.py               operation, profile, job and result data types
src/moorganiza/services/images.py      image inspection, conversion and compression
src/moorganiza/services/pdfs.py        PDF inspection, compression and page operations
src/moorganiza/services/outputs.py     safe output naming and folders
src/moorganiza/services/history.py     local JSON preferences and recent results
src/moorganiza/services/queue.py       background batch worker and progress signals
src/moorganiza/ui/main_window.py       home screen, history and navigation
src/moorganiza/ui/workflow.py          file queue, configuration and results screens
src/moorganiza/ui/theme.py             white/purple QSS theme and shared widgets
tests/services/test_images.py          image-service unit tests
tests/services/test_pdfs.py            PDF-service unit tests
tests/services/test_outputs.py         output-safety unit tests
tests/services/test_history.py         persistence unit tests
tests/services/test_queue.py           batch continuation/progress tests
tests/ui/test_workflow.py              focused UI workflow tests
build_windows.ps1                      repeatable executable build command
README.md                              install, run and package instructions
```

### Task 1: Bootstrap the application and test harness

**Files:**
- Create: `pyproject.toml`, `src/moorganiza/__init__.py`, `src/moorganiza/__main__.py`, `src/moorganiza/models.py`, `tests/test_models.py`, `README.md`

**Interfaces:**
- Produces: `Operation`, `QualityProfile`, `JobOptions`, `JobResult`, and `python -m moorganiza`.

- [ ] **Step 1: Write the failing model test**

```python
from moorganiza.models import Operation, QualityProfile, JobOptions

def test_job_options_defaults_to_recommended_profile():
    options = JobOptions(operation=Operation.COMPRESS_IMAGE)
    assert options.profile is QualityProfile.RECOMMENDED
    assert options.manual_quality is None
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_models.py -v`

Expected: FAIL because `moorganiza.models` does not exist.

- [ ] **Step 3: Add the package configuration and minimal data model**

```python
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
```

Define `JobOptions` and `JobResult` as dataclasses, configure `src` layout and pytest in `pyproject.toml`, and make `__main__.py` call `ui.main_window.run_app()`.

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest tests/test_models.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the bootstrap**

Run: `git add pyproject.toml src tests README.md; git commit -m "chore: bootstrap MoOrganizaAqui"`

### Task 2: Implement safe output naming and the default results folder

**Files:**
- Create: `src/moorganiza/services/outputs.py`, `tests/services/test_outputs.py`

**Interfaces:**
- Consumes: `pathlib.Path` source paths.
- Produces: `default_output_dir() -> Path` and `safe_output_path(source: Path, output_dir: Path, suffix: str, extension: str | None = None) -> Path`.

- [ ] **Step 1: Write failing safety tests**

```python
def test_safe_output_path_preserves_source_and_avoids_collisions(tmp_path):
    source = tmp_path / "recibo.pdf"; source.write_bytes(b"original")
    target = safe_output_path(source, tmp_path, "comprimido")
    target.write_bytes(b"first")
    second = safe_output_path(source, tmp_path, "comprimido")
    assert source.read_bytes() == b"original"
    assert target.name == "recibo_comprimido.pdf"
    assert second.name == "recibo_comprimido_2.pdf"
```

- [ ] **Step 2: Run the output test to verify it fails**

Run: `python -m pytest tests/services/test_outputs.py -v`

Expected: FAIL because `safe_output_path` is undefined.

- [ ] **Step 3: Implement output service**

Use `Path.home() / "Documents" / "MoOrganizaAqui - Resultados"` as the default, create it only when selected for output, and loop `_2`, `_3` while `candidate.exists()` or equals the source path.

- [ ] **Step 4: Run the output test to verify it passes**

Run: `python -m pytest tests/services/test_outputs.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the output safety feature**

Run: `git add src/moorganiza/services/outputs.py tests/services/test_outputs.py; git commit -m "feat: add safe output paths"`

### Task 3: Implement image inspection, orientation, conversion and compression

**Files:**
- Create: `src/moorganiza/services/images.py`, `tests/services/test_images.py`

**Interfaces:**
- Consumes: `process_image(source: Path, target: Path, options: JobOptions) -> JobResult`.
- Produces: `inspect_image(source: Path) -> ImageInfo` and a new image file in JPG, PNG, or WebP.

- [ ] **Step 1: Write failing image tests**

```python
def test_process_image_applies_exif_orientation_and_keeps_original(tmp_path, rotated_jpeg):
    result = process_image(rotated_jpeg, tmp_path / "fixed.jpg", JobOptions(Operation.COMPRESS_IMAGE))
    assert result.success is True
    assert Image.open(result.output_path).size == (40, 80)
    assert rotated_jpeg.exists()

def test_low_manual_quality_returns_nonblocking_warning(tmp_path, jpeg_file):
    result = process_image(jpeg_file, tmp_path / "small.jpg", JobOptions(Operation.COMPRESS_IMAGE, manual_quality=25))
    assert "legibilidade" in result.warnings[0].lower()
```

- [ ] **Step 2: Run the image tests to verify they fail**

Run: `python -m pytest tests/services/test_images.py -v`

Expected: FAIL because the image service is missing.

- [ ] **Step 3: Implement image profiles and processing**

Use `PIL.ImageOps.exif_transpose` before resizing. Map profiles to JPEG/WebP qualities of 82, 62 and 92; preserve PNG unless the user explicitly selects a lossy format; accept optional width/height while preserving aspect ratio. Return a warning for manual quality below 50 or a maximum dimension below 1200 pixels, but write the output anyway.

- [ ] **Step 4: Run the image tests to verify they pass**

Run: `python -m pytest tests/services/test_images.py -v`

Expected: PASS.

- [ ] **Step 5: Commit image processing**

Run: `git add src/moorganiza/services/images.py tests/services/test_images.py; git commit -m "feat: process and compress images"`

### Task 4: Implement PDF validation and structural page operations

**Files:**
- Create: `src/moorganiza/services/pdfs.py`, `tests/services/test_pdfs.py`

**Interfaces:**
- Consumes: `merge_pdfs(sources: list[Path], target: Path)`, `split_pdf(source: Path, target_dir: Path, ranges: list[range])`, `extract_pages(source: Path, target: Path, pages: list[int])`, `rotate_pages(source: Path, target: Path, pages: list[int], degrees: int)`.
- Produces: `JobResult` values and `PasswordProtectedPdfError`.

- [ ] **Step 1: Write failing PDF page-operation tests**

```python
def test_merge_preserves_input_order_and_page_count(tmp_path, two_page_pdf, one_page_pdf):
    target = tmp_path / "merged.pdf"
    result = merge_pdfs([two_page_pdf, one_page_pdf], target)
    assert result.success is True
    assert len(PdfReader(target).pages) == 3

def test_encrypted_pdf_is_reported_without_output(tmp_path, encrypted_pdf):
    with pytest.raises(PasswordProtectedPdfError):
        merge_pdfs([encrypted_pdf], tmp_path / "out.pdf")
```

- [ ] **Step 2: Run the PDF tests to verify they fail**

Run: `python -m pytest tests/services/test_pdfs.py -v`

Expected: FAIL because `pdfs.py` does not exist.

- [ ] **Step 3: Implement pypdf operations**

Open each source with `PdfReader`, check `reader.is_encrypted` before accessing pages, build new files through `PdfWriter`, and validate that page selections are one-based, sorted and within `1..len(reader.pages)`. Keep supplied source order for merging.

- [ ] **Step 4: Run the PDF tests to verify they pass**

Run: `python -m pytest tests/services/test_pdfs.py -v`

Expected: PASS.

- [ ] **Step 5: Commit PDF page operations**

Run: `git add src/moorganiza/services/pdfs.py tests/services/test_pdfs.py; git commit -m "feat: add PDF page operations"`

### Task 5: Implement image-to-PDF, PDF-to-images and PDF compression

**Files:**
- Modify: `src/moorganiza/services/images.py`, `src/moorganiza/services/pdfs.py`, `tests/services/test_images.py`, `tests/services/test_pdfs.py`

**Interfaces:**
- Produces: `images_to_pdf(sources: list[Path], target: Path, options: JobOptions) -> JobResult`, `pdf_to_images(source: Path, target_dir: Path, options: JobOptions) -> list[JobResult]`, and `compress_pdf(source: Path, target: Path, options: JobOptions) -> JobResult`.

- [ ] **Step 1: Write failing conversion and compression tests**

```python
def test_images_to_pdf_keeps_user_order(tmp_path, red_png, blue_png):
    target = tmp_path / "photos.pdf"
    result = images_to_pdf([red_png, blue_png], target, JobOptions(Operation.IMAGES_TO_PDF))
    assert result.success and len(PdfReader(target).pages) == 2

def test_pdf_to_images_writes_one_png_per_page(tmp_path, two_page_pdf):
    results = pdf_to_images(two_page_pdf, tmp_path, JobOptions(Operation.PDF_TO_IMAGES))
    assert [item.output_path.name for item in results] == ["two_page_page_1.png", "two_page_page_2.png"]
```

- [ ] **Step 2: Run the conversion tests to verify they fail**

Run: `python -m pytest tests/services/test_images.py tests/services/test_pdfs.py -v`

Expected: FAIL because conversion functions are undefined.

- [ ] **Step 3: Implement conversions and compression profiles**

Create image PDFs from orientation-corrected RGB images at 150/110/220 DPI for Recommended/Smaller/Better profiles. Render PDF pages with PyMuPDF at the same profile DPI and rebuild compressed PDFs from rendered pages only when the user requests compression; include a warning that selectable text may become an image. Use PyMuPDF page rendering for PDF-to-PNG conversion.

- [ ] **Step 4: Run the conversion tests to verify they pass**

Run: `python -m pytest tests/services/test_images.py tests/services/test_pdfs.py -v`

Expected: PASS.

- [ ] **Step 5: Commit conversion features**

Run: `git add src/moorganiza/services tests/services; git commit -m "feat: convert and compress PDFs"`

### Task 6: Add local history and preferences

**Files:**
- Create: `src/moorganiza/services/history.py`, `tests/services/test_history.py`

**Interfaces:**
- Produces: `HistoryStore(path: Path)`, `record(result: JobResult) -> None`, `recent(limit: int = 20) -> list[HistoryEntry]`, and `save_output_directory(path: Path) -> None`.

- [ ] **Step 1: Write failing persistence tests**

```python
def test_history_keeps_newest_entries_and_output_folder(tmp_path):
    store = HistoryStore(tmp_path / "settings.json")
    store.save_output_directory(tmp_path / "results")
    store.record(JobResult.success_for(Path("a.pdf"), Path("a_comprimido.pdf"), 100, 40))
    assert store.recent()[0].saved_bytes == 60
    assert store.output_directory() == tmp_path / "results"
```

- [ ] **Step 2: Run the persistence test to verify it fails**

Run: `python -m pytest tests/services/test_history.py -v`

Expected: FAIL because `HistoryStore` is undefined.

- [ ] **Step 3: Implement atomic local JSON storage**

Store data under `%LOCALAPPDATA%/MoOrganizaAqui/settings.json`. Write to a sibling `.tmp` file then replace it with `Path.replace`; retain only the 50 newest successful results and store file names, paths, timestamps and byte counts—not document contents.

- [ ] **Step 4: Run the persistence test to verify it passes**

Run: `python -m pytest tests/services/test_history.py -v`

Expected: PASS.

- [ ] **Step 5: Commit local history**

Run: `git add src/moorganiza/services/history.py tests/services/test_history.py; git commit -m "feat: store local history and preferences"`

### Task 7: Build a resilient background batch queue

**Files:**
- Create: `src/moorganiza/services/queue.py`, `tests/services/test_queue.py`

**Interfaces:**
- Consumes: `BatchJob(options: JobOptions, sources: list[Path], output_dir: Path)`.
- Produces: Qt signals `item_started(Path)`, `item_finished(JobResult)`, `batch_finished(list[JobResult])` from `BatchWorker(QThread)`.

- [ ] **Step 1: Write the failing queue-continuation test**

```python
def test_worker_continues_after_one_file_fails(qtbot, tmp_path):
    worker = BatchWorker(BatchJob(options, [bad_file, good_file], tmp_path), processor)
    with qtbot.waitSignal(worker.batch_finished, timeout=2000) as blocker:
        worker.start()
    assert [result.success for result in blocker.args[0]] == [False, True]
```

- [ ] **Step 2: Run the queue test to verify it fails**

Run: `python -m pytest tests/services/test_queue.py -v`

Expected: FAIL because `BatchWorker` is undefined.

- [ ] **Step 3: Implement worker routing and error conversion**

Route each `Operation` to its service function. Wrap each source item in `try/except (OSError, UnidentifiedImageError, PdfReadError, PasswordProtectedPdfError)` and turn exceptions into failed `JobResult`s; only terminate on user cancellation. Emit progress after every item.

- [ ] **Step 4: Run the queue test to verify it passes**

Run: `python -m pytest tests/services/test_queue.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the batch worker**

Run: `git add src/moorganiza/services/queue.py tests/services/test_queue.py; git commit -m "feat: add resilient batch processing"`

### Task 8: Implement the white-and-purple desktop workflow

**Files:**
- Create: `src/moorganiza/ui/theme.py`, `src/moorganiza/ui/main_window.py`, `src/moorganiza/ui/workflow.py`, `tests/ui/test_workflow.py`

**Interfaces:**
- Consumes: all model types, `HistoryStore`, `BatchWorker`.
- Produces: `run_app() -> int` and `MainWindow` with pages `home`, `configure`, `progress`, and `results`.

- [ ] **Step 1: Write failing workflow tests**

```python
def test_home_has_six_operations_and_no_account_controls(qtbot):
    window = MainWindow(fake_services)
    qtbot.addWidget(window)
    assert window.operation_card_count == 6
    assert window.findChild(QPushButton, "loginButton") is None

def test_low_quality_configuration_shows_warning_without_disabling_start(qtbot):
    workflow = WorkflowPage(Operation.COMPRESS_IMAGE, fake_services)
    workflow.quality_spinbox.setValue(25)
    assert workflow.warning_label.isVisible()
    assert workflow.start_button.isEnabled()
```

- [ ] **Step 2: Run the UI tests to verify they fail**

Run: `python -m pytest tests/ui/test_workflow.py -v`

Expected: FAIL because UI modules are missing.

- [ ] **Step 3: Implement the guided UI**

Apply a shared QSS theme using white surfaces, purple primary actions and readable neutral text. Create six home cards, drag-and-drop file intake, queue reordering controls, profile/manual configuration, output-folder picker, item progress, result-size comparison, history search/open-folder action, and a “Refazer com outra qualidade” action that preloads the completed job options. Do not create login, cloud, or account controls.

- [ ] **Step 4: Run the UI tests to verify they pass**

Run: `python -m pytest tests/ui/test_workflow.py -v`

Expected: PASS.

- [ ] **Step 5: Commit the interface**

Run: `git add src/moorganiza/ui tests/ui; git commit -m "feat: add guided desktop interface"`

### Task 9: Verify end-to-end flows and create Windows package script

**Files:**
- Create: `build_windows.ps1`
- Modify: `pyproject.toml`, `README.md`

**Interfaces:**
- Produces: `dist/MoOrganizaAqui/MoOrganizaAqui.exe` through `./build_windows.ps1`.

- [ ] **Step 1: Write end-to-end smoke tests**

```python
def test_image_to_pdf_batch_creates_distinct_outputs(tmp_path, red_png, blue_png):
    result = images_to_pdf([red_png, blue_png], tmp_path / "documentos.pdf", JobOptions(Operation.IMAGES_TO_PDF))
    assert result.success
    assert result.output_path.exists()
    assert red_png.exists() and blue_png.exists()
```

- [ ] **Step 2: Run the full suite before packaging**

Run: `python -m pytest -v`

Expected: PASS.

- [ ] **Step 3: Add deterministic build command and packaging metadata**

Create `build_windows.ps1` containing `python -m PyInstaller --noconfirm --windowed --name MoOrganizaAqui --collect-all fitz --collect-all PIL src/moorganiza/__main__.py`. Document virtual-environment setup, test command, build command, executable location, and the offline/no-login guarantee in `README.md`.

- [ ] **Step 4: Build and smoke-test the executable**

Run: `./build_windows.ps1; & .\dist\MoOrganizaAqui\MoOrganizaAqui.exe`

Expected: the application opens, displays six operation cards, and does not show an account/login control.

- [ ] **Step 5: Commit the release tooling**

Run: `git add build_windows.ps1 pyproject.toml README.md tests; git commit -m "build: package Windows executable"`

## Self-review

- Spec coverage: Tasks 3–5 implement all image and PDF operations; Task 7 supplies sequential batch behavior and per-item failure continuation; Task 8 implements the approved visual flow, drag/drop, history, previews, warnings and no-login requirement; Tasks 2 and 6 enforce safe output and local history; Task 9 packages and verifies Windows distribution.
- Scope: one coherent desktop application with independently testable service and UI increments.
- Version control: the current folder is not yet a Git repository; initialize it before the first commit step or omit commits if the user declines source control.
