# Development Log

This log summarizes the Step 1 to Step 11 build process.

## Step 1: Project Skeleton

- Built the initial `codegraph-ai` directory structure.
- Added placeholder modules, README, requirements, examples, outputs, and tests.
- Why: establish a small, modular project shape before implementation.
- Technical point: every Python module started with clear docstrings.
- Tests: syntax compile check.
- Limitation: no real logic yet.

## Step 2: File Scanner

- Implemented `scan_python_files(project_path)`.
- Added ignored directories and sample project files.
- Why: scanning is the first step for any codebase analysis workflow.
- Technical point: uses `os.walk()` and prunes ignored directories.
- Tests: verifies discovered files, ignored directories, relative paths, and invalid paths.
- Limitation: only scans Python `.py` files.

## Step 3: AST Parser

- Implemented `parse_python_file(file_path, project_root=None)`.
- Extracted imports, from-imports, classes, top-level functions, and class methods.
- Why: structured code information is needed before graph generation.
- Technical point: uses Python `ast`, not regex matching.
- Tests: covers imports, classes, methods, functions, relative paths, missing files, non-Python files, and syntax errors.
- Limitation: no function call analysis.

## Step 4: Dependency Graph

- Implemented `build_dependency_graph(parsed_files)` and `export_graph_to_json(graph)`.
- Added file/class/function/method nodes and contains/imports edges.
- Why: graph structure makes code relationships easier to inspect visually.
- Technical point: uses `networkx.DiGraph`.
- Tests: covers node types, contains edges, import edges, and JSON export.
- Limitation: import matching is simple and file-level only.

## Step 5: Rule-Based Summarizer

- Implemented `generate_module_summary(parsed_file)`.
- Why: MVP should explain modules even without LLM API.
- Technical point: rule-based explanations identify entry files, imports, classes, methods, functions, and empty modules.
- Tests: covers entry file, imports, functions, classes, methods, and empty files.
- Limitation: explanation is structural, not semantic.

## Step 6: Basic Streamlit UI

- Connected scanner, parser, graph builder, summarizer, and pyvis rendering in `app.py`.
- Why: create an end-to-end demo experience.
- Technical point: pyvis HTML is generated under `outputs/code_graph.html`.
- Tests: existing tests passed; smoke test generated graph HTML.
- Limitation: no impact analysis UI yet.

## Step 7: Diff Impact Analysis

- Implemented `analyze_diff_impact(graph, changed_files, max_depth=2)`.
- Why: users need to know what a code change may affect.
- Technical point: traces `imports` edges in reverse.
- Tests: covers direct impact, indirect impact, missing files, no affected files, contains-edge ignoring, and review checklist.
- Limitation: file-level only; no real Git diff.

## Step 8: Impact UI and Graph Highlighting

- Integrated Diff Impact Analysis into Streamlit.
- Added manual changed files input and graph highlighting.
- Why: make impact analysis visible and interactive.
- Technical point: changed/direct/indirect file nodes use different colors; impact edges are highlighted.
- Tests: existing tests passed; smoke test verified `utils.py -> main.py` impact.
- Limitation: changed files still manual unless Git detection is enabled later.

## Step 9: Git Diff Changed Files Detection

- Added `analyzer/git_diff.py`.
- Implemented staged and unstaged changed file detection.
- Why: manual changed file input is useful, but Git-aware detection improves workflow.
- Technical point: uses `git diff --name-only` and `git diff --cached --name-only`.
- Tests: covers non-Git repo, clean repo, staged changes, unstaged changes, merging, filtering, sorting, and missing paths.
- Limitation: reads filenames only, not diff content.

## Step 10: Optional LLM Enhancement

- Added `llm/llm_client.py` and `llm/prompts.py`.
- Added LLM-enhanced module summaries and impact risk summaries.
- Why: LLM can make explanations more natural, but must not be required.
- Technical point: OpenAI-compatible API via `requests`; rule-based fallback always remains.
- Tests: uses mocks for no-key, success, and failure cases.
- Limitation: single provider, no streaming, no real API calls in tests.

## Step 11: Real Git Diff Content

- Added `get_git_diff_content()`.
- Passed real diff content into LLM impact prompt.
- Updated UI to show staged and unstaged diff content.
- Why: knowing changed files is useful, but seeing what changed allows more specific review summaries.
- Technical point: uses `git diff -- <file>` and `git diff --cached -- <file>`, with truncation for long diffs.
- Tests: covers staged diff, unstaged diff, combined diff, truncation, non-Git repo, auto detection, and command failure.
- Limitation: no hunk-level semantic analysis or rename/delete-specific handling.

## Current Test Result

Latest full test run:

```text
58 passed
```

One environment warning may appear from urllib3/OpenSSL on macOS; it does not affect current functionality.
