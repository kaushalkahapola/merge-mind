# MergeMinD - Semantic Git Conflict Resolver

MergeMinD uses Abstract Syntax Tree (AST) parsing to automatically resolve Git conflicts in Python files and escalates complex ones to your preferred AI model via an OpenAI-compatible interface.

## Core Features

- **AST-Aware Classification:** Automatically classifies conflicts into 7 categories (IDENTICAL, WHITESPACE, COMMENT, IMPORT, ADDITIVE, STRUCTURAL, UNKNOWN).
- **Intelligent Auto-Resolution:** Safely resolves formatting, import, and additive changes with high confidence.
- **AI-Powered Escalation:** Complex structural conflicts are sent to an LLM of your choice (OpenAI, Anthropic via proxy, etc.) for resolution.
- **Human-in-the-Loop:** AI-proposed resolutions are presented in a Webview for user approval before being applied.
- **VS Code Native:** Integrated UI including CodeLens, Sidebar TreeView, and Status Bar indicators.

## Tech Stack

- **Backend:** Python 3.12, FastAPI, `uv`, `tree-sitter-python`.
- **Frontend:** TypeScript, VS Code Extension API, Axios.
- **AI:** OpenAI-compatible client (Supports custom base URLs and any model like `gpt-4o`).

## Getting Started

For a complete step-by-step setup and verification guide, see [Manual Verification Guide](docs/manual_check.md).

### 1. Backend Setup
1. `cd backend`
2. `cp .env.example .env` (Add your `OPENAI_API_KEY`)
3. `uv sync`
4. `uv run uvicorn app.main:app --host 127.0.0.1 --port 7878 --reload`

### 2. Extension Setup
1. `cd extension`
2. `npm install`
3. `npm run compile`
4. Open the project in VS Code, go to the `Run and Debug` tab, and select `Launch Extension`.

## Project Structure

- `backend/`: FastAPI server for AST analysis and AI resolution.
- `extension/`: VS Code extension for UI and interaction.
- `docs/`: Design documents, modular development plan, and manual check guide.
- `tests/`: Extensive unit and integration tests for both backend logic and AI pipeline.
