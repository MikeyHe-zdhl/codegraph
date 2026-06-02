# CodeGraph AI: AI-Powered Codebase Understanding & Diff Impact Assistant

CodeGraph AI is an AI developer tool for beginner developers, engineering teams, and code review workflows. It helps users understand Python codebases, generate code knowledge graphs, analyze Git diff impact, and optionally use an OpenAI-compatible LLM API to produce more natural module explanations and risk summaries.

The project is designed as a small but complete MVP: it works without an API key, and LLM features are optional enhancements with rule-based fallback.

## Core Features

- Python codebase scanning
- AST-based code structure extraction
- Code knowledge graph generation
- Interactive graph visualization with pyvis
- Rule-based module explanation
- Git diff changed files detection
- Real Git diff content reading
- Diff Impact Analysis
- Impact Graph highlighting
- Optional LLM-enhanced module summary and risk summary
- Rule-based fallback when no API key is configured

## Architecture

CodeGraph AI turns a local Python project into structured code information, a dependency graph, module explanations, and impact analysis results.

```mermaid
flowchart LR
    A["Project Path"] --> B["File Scanner"]
    B --> C["AST Parser"]
    C --> D["Dependency Graph"]
    C --> E["Module Summarizer"]
    A --> F["Git Diff Detector"]
    F --> G["Diff Impact Analyzer"]
    D --> G
    D --> H["Streamlit UI / Pyvis Graph"]
    E --> H
    G --> H
    G --> I["Optional LLM Enhancement"]
    F --> I
    I --> H
```

Main workflow:

1. User enters a local Python project path.
2. File scanner finds Python source files.
3. AST parser extracts imports, classes, functions, and methods.
4. Dependency graph converts structure into file/class/function/method nodes and imports/contains edges.
5. Summarizer generates beginner-friendly module explanations.
6. Git diff detector optionally reads staged and unstaged changed files plus real diff content.
7. Diff Impact Analyzer traces reverse import dependencies.
8. Streamlit and pyvis display summaries, graph JSON, graph visualization, diff content, and impact results.
9. Optional LLM enhancement improves module explanations and risk summaries when an API key is configured.

## Tech Stack

- Python
- Streamlit
- Python `ast`
- networkx
- pyvis
- Git diff
- OpenAI-compatible API
- pytest

## Installation

```bash
git clone <your-repo-url>
cd codegraph-ai

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Then open the local URL shown by Streamlit, usually:

```text
http://localhost:8501
```

## LLM API Configuration

LLM features are optional. Without an API key, CodeGraph AI automatically falls back to rule-based module explanations and basic risk summaries.

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Fill in:

```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=
OPENAI_MODEL=gpt-4o-mini
```

Do not upload a real `.env` file to GitHub.

## Usage Example

1. Start the app with `streamlit run app.py`.
2. Enter a local Python project path.
3. Optionally enable Git diff auto detection.
4. Optionally enter changed files manually, one per line:

```text
utils/formatter.py
services/user_service.py
```

5. Optionally enable LLM-enhanced explanations.
6. Click `分析项目`.
7. Review:
   - scanned Python files
   - module explanations
   - graph JSON nodes and edges
   - Diff Impact Analysis
   - real Git diff content
   - interactive Impact Graph

Try the included demo project:

```text
examples/demo_fastapi_project
```

Manual changed file example:

```text
utils/formatter.py
```

With the current default impact depth, this demonstrates impact from `utils/formatter.py` to `services/user_service.py` and `api/user_routes.py`. `main.py` is another upstream layer in the demo import chain.

## Current Support

- Python projects
- File-level import dependencies
- staged and unstaged Git diff
- Python changed files
- import-based impact analysis
- optional OpenAI-compatible LLM enhancement

## Current Limitations

- No full function-level call graph
- No complex dynamic import support
- No cross-language codebase support
- No full PR platform integration
- LLM output depends on API key availability
- Large repository performance is not optimized yet

## Roadmap

- Function-level call graph
- Better import resolution
- GitHub PR integration
- Multi-language support
- Multi-provider LLM support
- Better UI and graph filtering
- Export PDF/Markdown impact report

## Development Checks

Run tests:

```bash
python3 -m pytest
python3 -m compileall analyzer llm app.py
```

Or run the helper script:

```bash
bash scripts/check_project.sh
```

## Repository Hygiene

Generated files such as `.env`, virtual environments, Python caches, pytest caches, and `outputs/*.html` are ignored by `.gitignore`. Keep `.env.example` committed, but never commit a real `.env`.
