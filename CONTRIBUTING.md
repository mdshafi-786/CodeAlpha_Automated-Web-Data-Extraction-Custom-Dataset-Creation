# Contributing

Thank you for your interest in contributing to this project!

## Development Setup

1. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the offline unit test suite:
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Pull Request Guidelines

- Keep functions modular and well-documented with docstrings and type hints.
- Add or update unit tests in `tests/` for any parsing or dataset-building changes.
- Ensure all tests pass before opening a pull request.
