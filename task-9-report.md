# Task 9 report — Windows packaging

## Deliverables

- `build_windows.ps1` creates
  `dist/MoOrganizaAqui/MoOrganizaAqui.exe` with PyInstaller.
- `pyproject.toml` provides `build` (PyInstaller) and complete `test`
  optional dependency groups.
- `README.md` documents virtual-environment setup, tests, build command,
  executable location, and the offline/no-login guarantee.

## Verification (2026-08-16)

| Check | Result |
| --- | --- |
| `python -m pytest tests/ui/test_workflow.py -v` | Passed: 2 passed in 0.63 s. It verifies six operation cards and no login control. |
| `./build_windows.ps1` | Passed with PyInstaller 6.22.1. Created `dist/MoOrganizaAqui/MoOrganizaAqui.exe`. |
| Packaged executable smoke test | Passed: launched for 5 seconds, had a non-zero main-window handle (`3214208`), and reported responsive before it was stopped. |

## Limitations

The executable smoke check verifies startup and a native window, not visual
pixel-level rendering or a complete manual conversion flow. The focused Qt
test covers the six-card and no-login requirements; the full test suite was
intentionally not run for this task, per the requested limited test scope.
