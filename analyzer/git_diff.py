"""
Git diff 变更文件检测模块。

这个模块负责从本地 Git 仓库中读取 staged 和 unstaged 的变更文件，
并返回适合 Diff Impact Analysis 使用的相对路径列表。

当前版本可以读取 changed files 和逐文件 diff 文本，但不分析函数级变更。
"""

from __future__ import annotations

import subprocess
from pathlib import Path


EMPTY_DIFF_WARNING = "未读取到 diff 内容"


def get_git_changed_files(
    project_path: str | Path,
    include_staged: bool = True,
    include_unstaged: bool = True,
    only_python: bool = True,
) -> dict:
    """
    从本地 Git 仓库中检测 changed files。

    Args:
        project_path: 本地项目路径。
        include_staged: 是否包含已经 git add 但还没 commit 的文件。
        include_unstaged: 是否包含还没 git add 的工作区修改。
        only_python: 是否只保留 .py 文件。

    Returns:
        包含 changed_files、warnings 和 source 的结构化结果。
    """
    root_path = Path(project_path)
    result = {
        "changed_files": [],
        "warnings": [],
        "source": {
            "staged": [],
            "unstaged": [],
        },
    }

    if not root_path.exists():
        result["warnings"].append(f"项目路径不存在: {root_path}")
        return result

    if not root_path.is_dir():
        result["warnings"].append(f"项目路径必须是目录: {root_path}")
        return result

    git_check = _run_git_command(root_path, ["rev-parse", "--is-inside-work-tree"])
    if git_check["returncode"] != 0 or git_check["stdout"].strip() != "true":
        result["warnings"].append("当前路径不是 Git 仓库，无法自动读取 Git diff。")
        return result

    if include_staged:
        staged_files, staged_warnings = _get_changed_files_from_git(
            root_path,
            ["diff", "--cached", "--name-only"],
            only_python,
        )
        result["source"]["staged"] = staged_files
        result["warnings"].extend(staged_warnings)

    if include_unstaged:
        unstaged_files, unstaged_warnings = _get_changed_files_from_git(
            root_path,
            ["diff", "--name-only"],
            only_python,
        )
        result["source"]["unstaged"] = unstaged_files
        result["warnings"].extend(unstaged_warnings)

    changed_files = set(result["source"]["staged"]) | set(result["source"]["unstaged"])
    result["changed_files"] = sorted(changed_files)

    if not result["changed_files"]:
        file_type = "Python " if only_python else ""
        result["warnings"].append(f"当前 Git 工作区没有检测到{file_type}变更文件。")

    return result


def get_git_diff_content(
    project_path: str | Path,
    changed_files: list[str] | None = None,
    include_staged: bool = True,
    include_unstaged: bool = True,
    max_chars_per_file: int = 6000,
) -> dict:
    """
    读取每个 changed file 的真实 Git diff 内容。

    Args:
        project_path: 本地 Git 仓库路径。
        changed_files: 可选文件列表；为空时自动调用 get_git_changed_files()。
        include_staged: 是否读取 staged diff。
        include_unstaged: 是否读取 unstaged diff。
        max_chars_per_file: 每个文件最多保留的 diff 字符数。

    Returns:
        包含 diffs 和 warnings 的结构化结果。
    """
    root_path = Path(project_path)
    result = {
        "diffs": {},
        "warnings": [],
    }

    validation_warning = _validate_git_repository(root_path)
    if validation_warning:
        result["warnings"].append(validation_warning)
        return result

    if not changed_files:
        changed_file_result = get_git_changed_files(
            root_path,
            include_staged=include_staged,
            include_unstaged=include_unstaged,
            only_python=True,
        )
        changed_files = changed_file_result["changed_files"]
        result["warnings"].extend(changed_file_result["warnings"])

    if not changed_files:
        result["warnings"].append("没有可读取 diff 的 changed files。")
        return result

    for file_path in changed_files:
        staged_diff = ""
        unstaged_diff = ""

        if include_staged:
            staged_diff, staged_warnings = _get_file_diff(
                root_path,
                ["diff", "--cached", "--", file_path],
            )
            result["warnings"].extend(staged_warnings)

        if include_unstaged:
            unstaged_diff, unstaged_warnings = _get_file_diff(
                root_path,
                ["diff", "--", file_path],
            )
            result["warnings"].extend(unstaged_warnings)

        combined_diff = _combine_diff_sections(staged_diff, unstaged_diff)
        truncated = False

        if len(combined_diff) > max_chars_per_file:
            combined_diff = combined_diff[:max_chars_per_file]
            truncated = True
            result["warnings"].append(f"{file_path} 的 diff 内容过长，已截断。")

        if not combined_diff:
            result["warnings"].append(f"{file_path}: {EMPTY_DIFF_WARNING}。")

        result["diffs"][file_path] = {
            "unstaged": unstaged_diff,
            "staged": staged_diff,
            "combined": combined_diff,
            "truncated": truncated,
        }

    return result


def _validate_git_repository(project_path: Path) -> str | None:
    """
    校验路径是否存在、是否目录、是否 Git 仓库。
    """
    if not project_path.exists():
        return f"项目路径不存在: {project_path}"

    if not project_path.is_dir():
        return f"项目路径必须是目录: {project_path}"

    git_check = _run_git_command(project_path, ["rev-parse", "--is-inside-work-tree"])
    if git_check["returncode"] != 0 or git_check["stdout"].strip() != "true":
        return "当前路径不是 Git 仓库，无法自动读取 Git diff。"

    return None


def _get_changed_files_from_git(
    project_path: Path,
    git_args: list[str],
    only_python: bool,
) -> tuple[list[str], list[str]]:
    """
    执行指定 Git diff 命令并整理文件列表。
    """
    command_result = _run_git_command(project_path, git_args)

    if command_result["returncode"] != 0:
        return [], [f"Git 命令执行失败: git {' '.join(git_args)}"]

    changed_files = _parse_git_name_only_output(command_result["stdout"], only_python)
    return changed_files, []


def _get_file_diff(project_path: Path, git_args: list[str]) -> tuple[str, list[str]]:
    """
    读取单个文件的 diff 文本。
    """
    command_result = _run_git_command(project_path, git_args)

    if command_result["returncode"] != 0:
        return "", [f"Git 命令执行失败: git {' '.join(git_args)}"]

    return command_result["stdout"], []


def _combine_diff_sections(staged_diff: str, unstaged_diff: str) -> str:
    """
    合并 staged 和 unstaged diff，并保留来源标题。
    """
    sections = []

    if staged_diff:
        sections.append("### staged diff\n" + staged_diff)

    if unstaged_diff:
        sections.append("### unstaged diff\n" + unstaged_diff)

    return "\n".join(sections)


def _run_git_command(project_path: Path, git_args: list[str]) -> dict:
    """
    运行 Git 命令。

    所有 subprocess 调用都使用 capture_output=True 和 text=True，
    避免命令输出直接刷到终端或页面上。
    """
    try:
        completed_process = subprocess.run(
            ["git", *git_args],
            cwd=project_path,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        return {
            "returncode": 1,
            "stdout": "",
            "stderr": str(error),
        }

    return {
        "returncode": completed_process.returncode,
        "stdout": completed_process.stdout,
        "stderr": completed_process.stderr,
    }


def _parse_git_name_only_output(output: str, only_python: bool) -> list[str]:
    """
    解析 git diff --name-only 输出，并按需过滤非 Python 文件。
    """
    changed_files = []

    for line in output.splitlines():
        file_path = line.strip()

        if not file_path:
            continue

        if only_python and not file_path.endswith(".py"):
            continue

        changed_files.append(file_path)

    return sorted(set(changed_files))
