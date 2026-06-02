"""
文件扫描模块。

这个模块负责扫描用户指定的本地代码仓库，找出 Python 源代码文件，
并过滤掉虚拟环境、缓存目录、构建产物等不需要分析的内容。
"""

from __future__ import annotations

import os
from pathlib import Path


IGNORED_DIRECTORIES = {
    ".git",
    "venv",
    ".venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
}


def scan_python_files(project_path: str | Path) -> list[str]:
    """
    递归扫描项目目录中的 Python 源代码文件。

    这个函数会把输入路径转换为 Path 对象，先检查路径是否存在且是否为目录，
    然后递归查找所有 `.py` 文件。扫描过程中会跳过常见的无关目录，
    例如虚拟环境、缓存目录和构建产物目录。

    Args:
        project_path: 用户输入的项目路径。

    Returns:
        按字母顺序排序的相对路径字符串列表，便于后续展示和测试。

    Raises:
        ValueError: 当路径不存在，或输入路径不是目录时抛出。
    """
    root_path = Path(project_path)

    if not root_path.exists():
        raise ValueError(f"项目路径不存在: {root_path}")

    if not root_path.is_dir():
        raise ValueError(f"项目路径必须是目录: {root_path}")

    python_files: list[str] = []

    for current_dir, dir_names, file_names in os.walk(root_path):
        # 原地修改 dir_names 可以阻止 os.walk 继续进入这些无关目录。
        dir_names[:] = [
            dir_name for dir_name in dir_names if dir_name not in IGNORED_DIRECTORIES
        ]

        for file_name in file_names:
            if not file_name.endswith(".py"):
                continue

            file_path = Path(current_dir) / file_name
            relative_path = file_path.relative_to(root_path)
            python_files.append(relative_path.as_posix())

    return sorted(python_files)
