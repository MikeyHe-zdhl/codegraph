"""Git diff 变更文件检测模块的基础测试。"""

from pathlib import Path
import subprocess

from analyzer import git_diff
from analyzer.git_diff import get_git_changed_files, get_git_diff_content


def _run(command: list[str], cwd: Path) -> None:
    """运行测试 Git 命令，失败时让测试直接报错。"""
    subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=True)


def _init_git_repo(repo_path: Path) -> None:
    """创建一个带初始提交的临时 Git 仓库。"""
    repo_path.mkdir()
    _run(["git", "init"], repo_path)
    _run(["git", "config", "user.name", "CodeGraph Test"], repo_path)
    _run(["git", "config", "user.email", "codegraph@example.com"], repo_path)

    (repo_path / "main.py").write_text("print('hello')\n", encoding="utf-8")
    (repo_path / "utils.py").write_text("def helper():\n    return 1\n", encoding="utf-8")
    (repo_path / "README.md").write_text("# Demo\n", encoding="utf-8")

    _run(["git", "add", "."], repo_path)
    _run(["git", "commit", "-m", "initial commit"], repo_path)


def test_get_git_changed_files_warns_for_non_git_repo(tmp_path: Path) -> None:
    """非 Git 仓库时应该返回 warnings。"""
    result = get_git_changed_files(tmp_path)

    assert result["changed_files"] == []
    assert "当前路径不是 Git 仓库" in result["warnings"][0]


def test_get_git_changed_files_returns_empty_for_clean_repo(tmp_path: Path) -> None:
    """Git 仓库没有变更时应该返回空列表和提示。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)

    result = get_git_changed_files(repo_path)

    assert result["changed_files"] == []
    assert "当前 Git 工作区没有检测到Python 变更文件。" in result["warnings"]


def test_get_git_changed_files_detects_unstaged_changes(tmp_path: Path) -> None:
    """unstaged 修改应该被检测到。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "utils.py").write_text("def helper():\n    return 2\n", encoding="utf-8")

    result = get_git_changed_files(repo_path)

    assert result["changed_files"] == ["utils.py"]
    assert result["source"]["unstaged"] == ["utils.py"]


def test_get_git_changed_files_detects_staged_changes(tmp_path: Path) -> None:
    """staged 修改应该被检测到。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "main.py").write_text("print('changed')\n", encoding="utf-8")
    _run(["git", "add", "main.py"], repo_path)

    result = get_git_changed_files(repo_path)

    assert result["changed_files"] == ["main.py"]
    assert result["source"]["staged"] == ["main.py"]


def test_get_git_changed_files_merges_staged_and_unstaged_changes(tmp_path: Path) -> None:
    """staged 和 unstaged 应该合并、去重并排序。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "main.py").write_text("print('changed')\n", encoding="utf-8")
    (repo_path / "utils.py").write_text("def helper():\n    return 3\n", encoding="utf-8")
    _run(["git", "add", "main.py"], repo_path)

    result = get_git_changed_files(repo_path)

    assert result["changed_files"] == ["main.py", "utils.py"]
    assert result["source"]["staged"] == ["main.py"]
    assert result["source"]["unstaged"] == ["utils.py"]


def test_get_git_changed_files_filters_non_python_files(tmp_path: Path) -> None:
    """only_python=True 时应该过滤 README.md 等非 Python 文件。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "README.md").write_text("# Changed\n", encoding="utf-8")

    result = get_git_changed_files(repo_path, only_python=True)

    assert result["changed_files"] == []
    assert result["source"]["unstaged"] == []


def test_get_git_changed_files_returns_sorted_relative_paths(tmp_path: Path) -> None:
    """changed_files 应该是排序后的相对路径。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    nested_dir = repo_path / "services"
    nested_dir.mkdir()
    (nested_dir / "user_service.py").write_text("class UserService:\n    pass\n", encoding="utf-8")
    (repo_path / "utils.py").write_text("def helper():\n    return 4\n", encoding="utf-8")
    _run(["git", "add", "services/user_service.py"], repo_path)

    result = get_git_changed_files(repo_path)

    assert result["changed_files"] == ["services/user_service.py", "utils.py"]


def test_get_git_changed_files_warns_for_missing_path(tmp_path: Path) -> None:
    """路径不存在时应该返回 warnings，不应该抛异常。"""
    result = get_git_changed_files(tmp_path / "missing")

    assert result["changed_files"] == []
    assert "项目路径不存在" in result["warnings"][0]


def test_get_git_diff_content_reads_unstaged_diff(tmp_path: Path) -> None:
    """unstaged diff 内容应该可以被读取。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "utils.py").write_text("def helper():\n    return 2\n", encoding="utf-8")

    result = get_git_diff_content(repo_path, changed_files=["utils.py"])

    assert "return 2" in result["diffs"]["utils.py"]["unstaged"]
    assert "### unstaged diff" in result["diffs"]["utils.py"]["combined"]


def test_get_git_diff_content_reads_staged_diff(tmp_path: Path) -> None:
    """staged diff 内容应该可以被读取。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "main.py").write_text("print('changed')\n", encoding="utf-8")
    _run(["git", "add", "main.py"], repo_path)

    result = get_git_diff_content(repo_path, changed_files=["main.py"])

    assert "changed" in result["diffs"]["main.py"]["staged"]
    assert "### staged diff" in result["diffs"]["main.py"]["combined"]


def test_get_git_diff_content_combines_staged_and_unstaged_diff(tmp_path: Path) -> None:
    """同一个文件同时存在 staged 和 unstaged diff 时应该组合展示。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "utils.py").write_text("def helper():\n    return 2\n", encoding="utf-8")
    _run(["git", "add", "utils.py"], repo_path)
    (repo_path / "utils.py").write_text("def helper():\n    return 3\n", encoding="utf-8")

    result = get_git_diff_content(repo_path, changed_files=["utils.py"])
    file_diff = result["diffs"]["utils.py"]

    assert "return 2" in file_diff["staged"]
    assert "return 3" in file_diff["unstaged"]
    assert "### staged diff" in file_diff["combined"]
    assert "### unstaged diff" in file_diff["combined"]


def test_get_git_diff_content_truncates_long_diff(tmp_path: Path) -> None:
    """diff 超过 max_chars_per_file 时应该截断并标记 truncated。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    long_content = "\n".join([f"print({index})" for index in range(200)])
    (repo_path / "main.py").write_text(long_content, encoding="utf-8")

    result = get_git_diff_content(
        repo_path,
        changed_files=["main.py"],
        max_chars_per_file=120,
    )

    assert result["diffs"]["main.py"]["truncated"] is True
    assert len(result["diffs"]["main.py"]["combined"]) == 120
    assert any("main.py 的 diff 内容过长，已截断" in item for item in result["warnings"])


def test_get_git_diff_content_warns_for_non_git_repo(tmp_path: Path) -> None:
    """非 Git 仓库时应该返回 warnings。"""
    result = get_git_diff_content(tmp_path, changed_files=["utils.py"])

    assert result["diffs"] == {}
    assert "当前路径不是 Git 仓库" in result["warnings"][0]


def test_get_git_diff_content_auto_detects_changed_files(tmp_path: Path) -> None:
    """changed_files 为空时应该自动检测 changed files。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)
    (repo_path / "utils.py").write_text("def helper():\n    return 5\n", encoding="utf-8")

    result = get_git_diff_content(repo_path, changed_files=[])

    assert "utils.py" in result["diffs"]
    assert "return 5" in result["diffs"]["utils.py"]["combined"]


def test_get_git_diff_content_handles_git_command_failure(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """Git 命令失败时不应该崩溃，应该返回 warnings。"""
    repo_path = tmp_path / "repo"
    _init_git_repo(repo_path)

    def fake_run_git_command(project_path: Path, git_args: list[str]) -> dict:
        if git_args == ["rev-parse", "--is-inside-work-tree"]:
            return {"returncode": 0, "stdout": "true\n", "stderr": ""}
        return {"returncode": 1, "stdout": "", "stderr": "boom"}

    monkeypatch.setattr(git_diff, "_run_git_command", fake_run_git_command)

    result = get_git_diff_content(repo_path, changed_files=["utils.py"])

    assert result["diffs"]["utils.py"]["combined"] == ""
    assert any("Git 命令执行失败" in warning for warning in result["warnings"])
