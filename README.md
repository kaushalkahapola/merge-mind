# Root README.md for MergeMinD

# MergeMinD - Semantic Git Conflict Resolver

MergeMinD uses Abstract Syntax Tree (AST) parsing to automatically resolve Git conflicts in Python files and escalates ambiguous ones to your preferred AI model (Anthropic or OpenAI).

## Features

- **AST-Aware Classification:** 7 distinct conflict types (from identical to structural).
- **Auto-Resolution:** Safe conflicts are resolved automatically with high confidence.
- **AI-Human Integration:** Risky structural changes are resolved by AI for your review.
- **VS Code Native:** Seamlessly integrated as a VS Code extension.

## Getting Started

### Backend Setup (Python)

1.  Navigate to `backend/`.
2.  Install `uv` if not already installed: `pip install uv` or follow [uv docs](https://github.com/astral-sh/uv).
3.  Install dependencies and create venv: `uv sync`.
4.  Run the server: `uv run uvicorn app.main:app --host 127.0.0.1 --port 7878`.

Or use Docker:
```bash
docker-compose up --build
```

### Extension Setup (TypeScript)

1.  Navigate to `extension/`.
2.  Install dependencies: `npm install`.
3.  Compile: `npm run compile`.
4.  Open `extension/` in VS Code and hit `F5` to start a new window with the extension loaded.

## Project Structure

- `backend/`: FastAPI server for AST analysis and AI resolution.
- `extension/`: VS Code extension for UI and interaction.
- `docs/`: Design documents and modular development plan.
