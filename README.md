# asdlc-skills

Agent skills shared for reuse.

## Included skills

- `architecture-diagram/`: Create, update, or compare software architecture diagrams as standalone interactive offline HTML.

## Leak prevention

This repository includes safeguards to keep secrets, local machine paths, and scratch artifacts out of git history:

1. **`.gitignore`**: Ignores OS metadata (`.DS_Store`), environment/credential files (`.env*`, `*.pem`, `*.key`, `*secret*`), diagram check outputs (`*.check/`, `contact-sheet.*`), and temporary directories (`scratch/`, `tmp/`).
2. **Pre-commit hook (`.githooks/pre-commit`)**: Runs `scripts/check_leaks.py --staged` before every commit. Enable it once per clone:
   ```sh
   git config core.hooksPath .githooks
   ```
3. **CI check (`.github/workflows/leak-check.yml`)**: Runs `scripts/check_leaks.py --all` on every push and pull request.
