"""
AST 解析模块。

这个模块负责使用 Python 标准库 ast 解析源代码文件，
提取文件中的 import、类、函数等基础结构信息。
"""

from __future__ import annotations

import ast
from pathlib import Path


def parse_python_file(file_path: str | Path, project_root: str | Path | None = None) -> dict:
    """
    解析单个 Python 文件的结构信息。

    这个函数只提取 MVP 阶段需要的基础结构：
    import、from import、顶层 class、顶层 function，以及 class 内部的方法。
    它不会分析函数调用关系，也不会生成依赖图。

    Args:
        file_path: 需要解析的 Python 文件路径。
        project_root: 可选的项目根目录，用于生成相对路径。

    Returns:
        包含文件路径、imports、from_imports、classes 和 functions 的结构化字典。

    Raises:
        ValueError: 当文件不存在、不是 .py 文件，或 Python 语法解析失败时抛出。
    """
    source_path = Path(file_path)

    if not source_path.exists():
        raise ValueError(f"Python 文件不存在: {source_path}")

    if source_path.suffix != ".py":
        raise ValueError(f"只支持解析 .py 文件: {source_path}")

    try:
        source_code = source_path.read_text(encoding="utf-8")
        syntax_tree = ast.parse(source_code, filename=str(source_path))
    except SyntaxError as error:
        raise ValueError(f"Python 文件解析失败: {source_path}. {error}") from error

    result = {
        "file_path": str(source_path),
        "imports": [],
        "from_imports": [],
        "classes": [],
        "functions": [],
    }

    if project_root is not None:
        root_path = Path(project_root)
        result["file_path_relative"] = source_path.relative_to(root_path).as_posix()

    for node in syntax_tree.body:
        if isinstance(node, ast.Import):
            result["imports"].extend(_extract_import_names(node))
        elif isinstance(node, ast.ImportFrom):
            result["from_imports"].append(_extract_from_import_module(node))
        elif isinstance(node, ast.ClassDef):
            result["classes"].append(_extract_class_info(node))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result["functions"].append(node.name)

    return result


def _extract_import_names(node: ast.Import) -> list[str]:
    """
    从 import 语句中提取模块名称。

    例如 `import pandas as pd` 会记录为 `pandas`。
    """
    return [alias.name for alias in node.names]


def _extract_from_import_module(node: ast.ImportFrom) -> str:
    """
    从 from import 语句中提取来源模块名称。

    例如 `from services.user_service import UserService`
    会记录为 `services.user_service`。
    """
    if node.module is None:
        return "." * node.level

    return f"{'.' * node.level}{node.module}"


def _extract_class_info(node: ast.ClassDef) -> dict:
    """
    提取类名称和类内部定义的方法名称。

    这里只读取类 body 第一层的方法，不把类方法误放到顶层 functions 中。
    """
    methods = [
        child.name
        for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    return {
        "name": node.name,
        "methods": methods,
    }
