# Contributing

Thank you for considering a contribution.

## Bug reports

Please include:

- Converter version.
- Windows version and Python version (64-bit).
- Approximately Up version.
- Exact steps to reproduce the issue.
- Relevant `converter_data/logs/` files and the generated JSON report, if available.
- A small STL or BP test file only when you have permission to redistribute it.

Remove private paths, usernames, or other personal information from logs before posting them publicly.

## Changes

- Keep the production conversion pipeline and Blueprint serialization separate from GUI/preview-only changes.
- Add or update a focused smoke test when behavior changes.
- Preserve controlled reference files unless a reference update is intentional and documented.
- Update the relevant changelog or technical documentation.
- Do not commit `.venv`, Python cache files, local output Blueprints, or personal settings.

## Pull requests

Explain the problem, the chosen solution, the tests performed, and any tests that remain outstanding. Please distinguish a static validation from an in-game validation.
