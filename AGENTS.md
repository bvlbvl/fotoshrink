# Repository Guidelines

## Project Structure & Module Organization

- `fotoshrink.py` contains the Tkinter desktop interface, review state, settings persistence, and Pillow-based JPEG preview.
- `tests/test_fotoshrink.py` contains the automated `unittest` suite.
- `SPEC.md` defines the full application requirements; `MEILENSTEINE.md` describes the implementation milestones. `prototype.html` is the visual reference for the review screen.
- `README.md` documents installation and usage; `requirements.txt` lists runtime dependencies.

## Build, Test, and Development Commands

Use Python 3.10 or newer with Tkinter. From PowerShell in the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python fotoshrink.py
.\.venv\Scripts\python -m unittest discover -s tests -v
```

These commands create an isolated environment, install Pillow, launch the application, and run the test suite. No separate build step is currently required.

## Coding Style & Naming Conventions

Follow the existing Python style: four-space indentation, `snake_case` for functions and variables, and `PascalCase` for classes. Keep user-facing text in German and source files in UTF-8. Prefer small, testable functions for logic independent of Tkinter. No formatter or linter is configured; avoid introducing one implicitly.

## Testing Guidelines

Use the standard-library `unittest` framework. Name test files `test_*.py` and methods `test_*`. Add focused tests for behavior affected by a change, especially settings persistence, keyboard handling, JPEG orientation, and review state. Use temporary directories for file tests. No coverage threshold is configured. For UI changes, also check the Windows interface manually when available, including keyboard focus and real JPEGs; report any unperformed checks.

## Commit & Pull Request Guidelines

The available Git history does not establish a consistent commit convention. Use short, descriptive commit subjects. Pull requests should explain the user-visible change and validation performed, link relevant issues when available, and include screenshots for visible interface changes.

## Configuration & Safety

Settings are stored in `%LOCALAPPDATA%\Fotoshrink\einstellungen.json`; never commit personal paths or photos. The current review and discard actions are simulations. Preserve clear simulation labels and do not introduce real photo mutations without implementing the corresponding safeguards in `SPEC.md`.
