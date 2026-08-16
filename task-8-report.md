# Task 8 report — guided desktop interface

## Completed

- Added the white-and-purple, local-only PySide6 interface and made `python -m moorganiza` launch the application after the project dependencies are installed.
- Home contains six operation cards: compress image/PDF, images to PDF, merge PDFs, split PDF, and PDF to images. There are no login, account, cloud, or network controls.
- Added drag-and-drop file intake, explicit queue reordering, profiles/manual quality warning, output folder persistence, progress, results/size comparison, local history search/open-folder, and redo-with-quality for compression jobs.
- Wired the three worker-supported batch operations to `BatchWorker`. Images-to-PDF and merge ask for an output name; split asks for page ranges and a single PDF, then uses their dedicated local services rather than routing unsupported jobs through the worker.

## Focused checks

- `QT_QPA_PLATFORM=offscreen python -m pytest tests/ui/test_workflow.py -v` — 2 passed.
- Created and displayed `MainWindow` in an offscreen Qt event loop after an editable install to confirm the desktop window can initialize.

## Commit

- `18ec356 feat: add guided desktop interface`

## Remaining concerns

- Composite operations currently run through their dedicated services on the UI event loop; unusually large image-to-PDF, merge, or split jobs can temporarily make the window less responsive. The existing worker deliberately does not route those operations, so this UI preserves correctness rather than presenting an unsupported queue path.
- A normal installation (`python -m pip install -e .` or package installation) is required before `python -m moorganiza`; the project uses a `src/` layout.
