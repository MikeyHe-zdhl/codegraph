"""文件扫描模块的基础测试。"""

from pathlib import Path

import pytest

from analyzer.file_scanner import scan_python_files


def test_scan_python_files_finds_source_files() -> None:
    """应该扫描出示例项目中的 Python 源代码文件。"""
    project_path = Path("examples/sample_project")

    result = scan_python_files(project_path)

    assert result == [
        "main.py",
        "services/user_service.py",
        "utils.py",
    ]


def test_scan_python_files_ignores_unrelated_directories() -> None:
    """应该忽略缓存目录和虚拟环境目录中的 Python 文件。"""
    project_path = Path("examples/sample_project")

    result = scan_python_files(project_path)

    assert "__pycache__/ignored.py" not in result
    assert "venv/ignored.py" not in result


def test_scan_python_files_returns_relative_paths() -> None:
    """返回值应该是相对路径，而不是绝对路径。"""
    project_path = Path("examples/sample_project")

    result = scan_python_files(project_path)

    assert result
    assert all(not Path(path).is_absolute() for path in result)


def test_scan_python_files_rejects_missing_path() -> None:
    """路径不存在时应该抛出清晰的 ValueError。"""
    with pytest.raises(ValueError, match="项目路径不存在"):
        scan_python_files("missing_project")


def test_scan_python_files_rejects_file_path() -> None:
    """输入路径不是目录时应该抛出清晰的 ValueError。"""
    with pytest.raises(ValueError, match="项目路径必须是目录"):
        scan_python_files("examples/sample_project/main.py")
