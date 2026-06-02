"""AST 解析模块的基础测试。"""

from pathlib import Path

import pytest

from analyzer.ast_parser import parse_python_file


PROJECT_ROOT = Path("examples/sample_project")


def test_parse_python_file_extracts_imports() -> None:
    """应该正确提取普通 import 语句。"""
    result = parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT)

    assert "utils" in result["imports"]


def test_parse_python_file_extracts_from_imports() -> None:
    """应该正确提取 from import 的来源模块。"""
    result = parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT)

    assert "services.user_service" in result["from_imports"]
    assert "utils" in result["from_imports"]


def test_parse_python_file_extracts_class() -> None:
    """应该正确提取类名称。"""
    result = parse_python_file(
        PROJECT_ROOT / "services/user_service.py",
        project_root=PROJECT_ROOT,
    )

    assert result["classes"][0]["name"] == "UserService"


def test_parse_python_file_extracts_class_methods() -> None:
    """应该正确提取类方法。"""
    result = parse_python_file(
        PROJECT_ROOT / "services/user_service.py",
        project_root=PROJECT_ROOT,
    )

    assert result["classes"][0]["methods"] == ["get_user", "create_user"]


def test_parse_python_file_extracts_top_level_functions() -> None:
    """应该正确提取顶层函数，并且不把类方法放入顶层函数列表。"""
    main_result = parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT)
    user_service_result = parse_python_file(
        PROJECT_ROOT / "services/user_service.py",
        project_root=PROJECT_ROOT,
    )

    assert main_result["functions"] == ["main"]
    assert user_service_result["functions"] == []


def test_parse_python_file_returns_relative_path() -> None:
    """传入 project_root 时应该返回相对路径。"""
    result = parse_python_file(
        PROJECT_ROOT / "services/user_service.py",
        project_root=PROJECT_ROOT,
    )

    assert result["file_path_relative"] == "services/user_service.py"


def test_parse_python_file_rejects_missing_file() -> None:
    """文件不存在时应该抛出清晰的 ValueError。"""
    with pytest.raises(ValueError, match="Python 文件不存在"):
        parse_python_file(PROJECT_ROOT / "missing.py")


def test_parse_python_file_rejects_non_python_file() -> None:
    """非 .py 文件应该抛出清晰的 ValueError。"""
    with pytest.raises(ValueError, match="只支持解析 .py 文件"):
        parse_python_file(PROJECT_ROOT / "README.md")


def test_parse_python_file_rejects_syntax_error(tmp_path: Path) -> None:
    """Python 语法错误时应该抛出清晰的 ValueError。"""
    broken_file = tmp_path / "broken.py"
    broken_file.write_text("def broken(:\n    pass\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Python 文件解析失败"):
        parse_python_file(broken_file)
