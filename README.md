# MoOrganizaAqui

MoOrganizaAqui is a Windows-only desktop application for organizing and
compressing images and PDF documents. It works offline, never replaces source
files, and does not require an account.

## Development

Create and activate a virtual environment, then install the development and
build dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test,build]"
```

Run the focused UI smoke test or the full suite:

```powershell
python -m pytest tests/ui/test_workflow.py -v
python -m pytest -v
```

Launch the development application with `python -m moorganiza`.

## Windows package

Build the Windows desktop application from the repository root:

```powershell
.\build_windows.ps1
```

The resulting executable is
`dist\MoOrganizaAqui\MoOrganizaAqui.exe`. The application runs completely
offline and has no account or login requirement. Source files are kept intact;
outputs are written separately by the application.
