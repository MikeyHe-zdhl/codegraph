"""规则版模块解释生成器的基础测试。"""

from pathlib import Path

from analyzer.ast_parser import parse_python_file
from llm import summarizer
from llm.prompts import build_impact_summary_prompt
from llm.summarizer import (
    generate_llm_impact_summary,
    generate_llm_module_summary,
    generate_module_summary,
)


PROJECT_ROOT = Path("examples/sample_project")


def test_generate_module_summary_returns_expected_keys() -> None:
    """输出应该包含固定的结构化字段。"""
    parsed_file = parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT)

    result = generate_module_summary(parsed_file)

    assert set(result.keys()) == {"file", "summary", "details", "beginner_hint"}


def test_generate_module_summary_identifies_entry_file() -> None:
    """main.py 应该被识别为可能的项目入口文件。"""
    parsed_file = parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT)

    result = generate_module_summary(parsed_file)

    assert result["file"] == "main.py"
    assert "可能是项目入口文件" in result["summary"]
    assert "主要执行流程" in result["beginner_hint"]


def test_generate_module_summary_describes_classes_and_methods() -> None:
    """包含 class 和 methods 的文件应该生成类和方法说明。"""
    parsed_file = parse_python_file(
        PROJECT_ROOT / "services/user_service.py",
        project_root=PROJECT_ROOT,
    )

    result = generate_module_summary(parsed_file)

    assert "UserService" in result["summary"]
    assert "该文件定义了 1 个类：UserService。" in result["details"]
    assert "UserService 类包含这些方法：get_user、create_user。" in result["details"]


def test_generate_module_summary_describes_top_level_functions() -> None:
    """包含顶层函数的文件应该生成函数说明。"""
    parsed_file = parse_python_file(PROJECT_ROOT / "utils.py", project_root=PROJECT_ROOT)

    result = generate_module_summary(parsed_file)

    assert "该文件定义了 1 个顶层函数：format_message。" in result["details"]


def test_generate_module_summary_describes_imports_and_from_imports() -> None:
    """包含 imports 和 from_imports 的文件应该生成依赖说明。"""
    parsed_file = parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT)

    result = generate_module_summary(parsed_file)

    assert "该文件导入了 utils 模块。" in result["details"]
    assert "该文件从 services.user_service 导入了需要使用的对象。" in result["details"]
    assert "该文件从 utils 导入了需要使用的对象。" in result["details"]


def test_generate_module_summary_describes_empty_file() -> None:
    """空文件或无结构文件应该生成合理说明。"""
    parsed_file = {
        "file_path": "empty.py",
        "file_path_relative": "empty.py",
        "imports": [],
        "from_imports": [],
        "classes": [],
        "functions": [],
    }

    result = generate_module_summary(parsed_file)

    assert "可能是空模块或配置占位文件" in result["summary"]
    assert "该文件暂时没有明显的 import、类或函数定义。" in result["details"]
    assert result["beginner_hint"]


def test_generate_llm_module_summary_falls_back_without_api_key(monkeypatch) -> None:
    """没有 API key 时应该 fallback 到规则版解释。"""
    monkeypatch.setattr(summarizer, "is_llm_configured", lambda: False)
    parsed_file = parse_python_file(PROJECT_ROOT / "utils.py", project_root=PROJECT_ROOT)
    rule_summary = generate_module_summary(parsed_file)

    result = generate_llm_module_summary(parsed_file, rule_summary)

    assert result["enabled"] is False
    assert result["summary"] == rule_summary
    assert "未检测到 LLM API key" in result["warning"]


def test_generate_llm_module_summary_falls_back_when_call_fails(monkeypatch) -> None:
    """LLM 调用失败时应该 fallback 到规则版解释。"""
    monkeypatch.setattr(summarizer, "is_llm_configured", lambda: True)

    def fake_call_llm(*args, **kwargs):
        raise RuntimeError("timeout")

    monkeypatch.setattr(summarizer, "call_llm", fake_call_llm)
    parsed_file = parse_python_file(PROJECT_ROOT / "utils.py", project_root=PROJECT_ROOT)
    rule_summary = generate_module_summary(parsed_file)

    result = generate_llm_module_summary(parsed_file, rule_summary)

    assert result["enabled"] is False
    assert result["summary"] == rule_summary
    assert "LLM 调用失败" in result["warning"]


def test_generate_llm_module_summary_returns_llm_text_when_call_succeeds(monkeypatch) -> None:
    """LLM 调用成功时应该返回 enabled=True 和模型文本。"""
    monkeypatch.setattr(summarizer, "is_llm_configured", lambda: True)
    monkeypatch.setattr(summarizer, "call_llm", lambda *args, **kwargs: "LLM 模块解释")
    parsed_file = parse_python_file(PROJECT_ROOT / "utils.py", project_root=PROJECT_ROOT)

    result = generate_llm_module_summary(parsed_file)

    assert result["enabled"] is True
    assert result["summary"] == "LLM 模块解释"
    assert result["warning"] is None


def test_generate_llm_impact_summary_falls_back_without_api_key(monkeypatch) -> None:
    """没有 API key 时，Impact Summary 应该 fallback 到基础 risk_summary。"""
    monkeypatch.setattr(summarizer, "is_llm_configured", lambda: False)
    impact_report = {
        "risk_summary": [
            "utils.py 被 main.py 依赖，修改后可能影响 main.py 的执行流程。"
        ]
    }

    result = generate_llm_impact_summary(impact_report)

    assert result["enabled"] is False
    assert "utils.py 被 main.py 依赖" in result["summary"]
    assert "未检测到 LLM API key" in result["warning"]


def test_build_impact_summary_prompt_includes_diff_content() -> None:
    """传入 diff_content 时 prompt 应该包含真实 diff 内容。"""
    impact_report = {
        "changed_files": ["utils.py"],
        "risk_summary": ["utils.py 被 main.py 依赖。"],
    }
    diff_content = {
        "diffs": {
            "utils.py": {
                "combined": "- return 1\n+ return 2",
                "truncated": False,
            }
        },
        "warnings": [],
    }

    prompt = build_impact_summary_prompt(impact_report, diff_content)

    assert "diff_content" in prompt
    assert "- return 1" in prompt
    assert "+ return 2" in prompt


def test_generate_llm_impact_summary_falls_back_when_call_fails(monkeypatch) -> None:
    """LLM impact summary 调用失败时仍应 fallback。"""
    monkeypatch.setattr(summarizer, "is_llm_configured", lambda: True)

    def fake_call_llm(*args, **kwargs):
        raise RuntimeError("timeout")

    monkeypatch.setattr(summarizer, "call_llm", fake_call_llm)
    impact_report = {
        "risk_summary": [
            "utils.py 被 main.py 依赖，修改后可能影响 main.py 的执行流程。"
        ]
    }

    result = generate_llm_impact_summary(
        impact_report,
        diff_content={"diffs": {"utils.py": {"combined": "diff"}}},
    )

    assert result["enabled"] is False
    assert "utils.py 被 main.py 依赖" in result["summary"]
    assert "LLM 调用失败" in result["warning"]
