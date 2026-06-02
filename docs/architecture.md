# Architecture

CodeGraph AI is organized as a small pipeline. Each module has one clear responsibility, which keeps the MVP easy to understand and extend.

## Workflow

```mermaid
flowchart TD
    A["Local Python Project"] --> B["file_scanner.py"]
    B --> C["ast_parser.py"]
    C --> D["dependency_graph.py"]
    D --> E["diff_analyzer.py"]
    A --> F["git_diff.py"]
    F --> E
    C --> G["summarizer.py"]
    E --> G
    G --> H["llm_client.py"]
    D --> I["app.py"]
    E --> I
    F --> I
    G --> I
```

## Modules

### `analyzer/file_scanner.py`

Scans a local project directory recursively and returns sorted relative paths for `.py` files. It skips common irrelevant directories such as `.git`, `venv`, `.venv`, `__pycache__`, `node_modules`, `dist`, and build/cache folders.

### `analyzer/ast_parser.py`

Uses Python's built-in `ast` module to parse a Python file and extract:

- imports
- from-imports
- classes
- top-level functions
- class methods

It does not parse function calls or runtime behavior.

### `analyzer/dependency_graph.py`

Builds a `networkx.DiGraph` from parsed file structures.

Node types:

- `file`
- `class`
- `function`
- `method`

Edge types:

- `contains`
- `imports`

The first MVP uses simple internal module matching, such as `utils.py` -> `utils`.

### `analyzer/diff_analyzer.py`

Analyzes impact from changed files by tracing `imports` edges in reverse. If `main.py -> utils.py` means `main.py` imports `utils.py`, then changing `utils.py` may directly affect `main.py`.

It ignores `contains` edges for cross-file impact.

### `analyzer/git_diff.py`

Reads Git state from a local repository:

- `git diff --name-only`
- `git diff --cached --name-only`
- `git diff -- <file>`
- `git diff --cached -- <file>`

It detects changed Python files and can read real staged/unstaged diff content per file. Failures return warnings rather than crashing the app.

### `llm/summarizer.py`

Provides rule-based module explanations and optional LLM-enhanced summaries.

The rule-based summarizer is the stable fallback. LLM calls are optional and never required for the app to work.

### `llm/llm_client.py`

Calls an OpenAI-compatible Chat Completions API using environment variables:

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`

The client avoids logging secrets and raises clear runtime errors for missing config or failed calls.

### `llm/prompts.py`

Builds prompts for:

- module explanation
- Diff Impact risk summary

Prompts explicitly instruct the model not to invent functionality that is not present in the structured inputs.

### `app.py`

Streamlit UI entry point. It connects the entire workflow:

- project path input
- manual changed files input
- Git diff auto detection
- optional LLM enhancement
- scan/parse/graph/summarize/impact analysis
- pyvis graph rendering
- diff content display

## Data Flow

1. `scan_python_files()` returns relative Python file paths.
2. `parse_python_file()` converts each file into structured metadata.
3. `build_dependency_graph()` creates graph nodes and edges.
4. `get_git_changed_files()` and `get_git_diff_content()` optionally inspect Git changes.
5. `analyze_diff_impact()` finds affected files through reverse import traversal.
6. `generate_module_summary()` and optional LLM helpers produce explanations.
7. Streamlit renders all results.

## Design Principles

- Keep the MVP small and readable.
- Use standard Python tools where possible.
- Make LLM optional and safe to disable.
- Prefer clear warnings over crashes.
- Keep outputs deterministic enough for tests.
