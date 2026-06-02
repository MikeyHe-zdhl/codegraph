# Usage Guide

This guide explains how to install, run, and use CodeGraph AI.

## 1. Install

Clone the repository:

```bash
git clone <your-repo-url>
cd codegraph-ai
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 2. Run

Start Streamlit:

```bash
streamlit run app.py
```

Open the local URL shown by Streamlit, usually:

```text
http://localhost:8501
```

## 3. Enter Project Path

In the `本地 Python 项目路径` field, enter a local Python project directory.

For a quick demo, use:

```text
examples/demo_fastapi_project
```

The app will scan `.py` files and ignore folders such as `.git`, `venv`, `.venv`, and `__pycache__`.

## 4. Use Git Diff Auto Detection

If the project path is a Git repository, enable:

```text
自动使用 Git diff 检测 changed files
```

The app will detect:

- staged changes: files already added with `git add`
- unstaged changes: modified files not yet added

It will also read real diff content for changed files and show it in the Diff Impact section.

## 5. Manually Enter Changed Files

If you do not want to use Git diff, or if Git diff finds nothing, enter changed files manually:

```text
utils/formatter.py
services/user_service.py
```

Each path should be relative to the project root.

## 6. Enable LLM Enhancement

LLM enhancement is optional. To configure it, copy `.env.example`:

```bash
cp .env.example .env
```

Then fill in:

```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=
OPENAI_MODEL=gpt-4o-mini
```

Enable:

```text
启用 LLM 增强解释
```

If the API key is missing or the API call fails, the app falls back to rule-based module summaries and basic risk summaries.

## 7. Read Output Results

### Python File Scan

Shows how many Python files were found and lists their relative paths.

### Module Explanation

Shows a beginner-friendly explanation for each module.

Sources may be:

- `规则版解释`
- `LLM 增强解释`
- `LLM fallback 到规则版解释`

### Code Knowledge Graph JSON

Shows graph nodes and edges.

Node types:

- file
- class
- function
- method

Edge types:

- contains
- imports

### Diff Impact Analysis

Shows:

- changed files
- directly affected files
- indirectly affected files
- impact paths
- risk summary
- review checklist
- warnings

### Real Git Diff Content

Shows staged and unstaged diff content for changed files. Long diffs are truncated to keep the UI and LLM prompt manageable.

### Interactive Graph

The pyvis graph highlights:

- changed files
- directly affected files
- indirectly affected files
- impact path edges

## 8. Demo Scenario

Use:

```text
examples/demo_fastapi_project
```

Manual changed file:

```text
utils/formatter.py
```

Expected impact:

- `services/user_service.py` directly depends on `utils/formatter.py`
- `api/user_routes.py` indirectly depends through `services/user_service.py`
- `main.py` is another upstream layer beyond the current default depth

This demonstrates why reverse import traversal is useful for impact analysis.

## 9. Run Checks

```bash
python3 -m pytest
python3 -m compileall analyzer llm app.py
```

Or:

```bash
bash scripts/check_project.sh
```
