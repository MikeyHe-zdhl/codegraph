"""Diff Impact 分析模块的基础测试。"""

import networkx as nx

from analyzer.diff_analyzer import analyze_diff_impact


def _build_impact_graph() -> nx.DiGraph:
    """构建包含 imports 和 contains 边的测试图谱。"""
    graph = nx.DiGraph()

    graph.add_node("app.py", type="file", label="app.py")
    graph.add_node("main.py", type="file", label="main.py")
    graph.add_node("utils.py", type="file", label="utils.py")
    graph.add_node("isolated.py", type="file", label="isolated.py")
    graph.add_node("utils.py::function::format_message", type="function")

    graph.add_edge("app.py", "main.py", type="imports")
    graph.add_edge("main.py", "utils.py", type="imports")
    graph.add_edge("utils.py", "utils.py::function::format_message", type="contains")

    return graph


def test_analyze_diff_impact_finds_directly_affected_file() -> None:
    """utils.py 被 main.py import 时，修改 utils.py 应该影响 main.py。"""
    graph = _build_impact_graph()

    result = analyze_diff_impact(graph, ["utils.py"])

    assert result["directly_affected"] == ["main.py"]
    assert ["main.py", "utils.py"] in result["impact_paths"]


def test_analyze_diff_impact_finds_indirectly_affected_file() -> None:
    """两层依赖时，应该识别间接受影响文件。"""
    graph = _build_impact_graph()

    result = analyze_diff_impact(graph, ["utils.py"], max_depth=2)

    assert result["indirectly_affected"] == ["app.py"]
    assert ["app.py", "main.py", "utils.py"] in result["impact_paths"]


def test_analyze_diff_impact_warns_for_missing_changed_file() -> None:
    """changed file 不在图谱中时应该输出 warnings，不应该崩溃。"""
    graph = _build_impact_graph()

    result = analyze_diff_impact(graph, ["missing.py"])

    assert result["warnings"] == ["修改文件不在当前图谱中: missing.py"]
    assert result["directly_affected"] == []
    assert result["indirectly_affected"] == []


def test_analyze_diff_impact_handles_no_affected_files() -> None:
    """没有其他文件依赖修改文件时，应该返回空影响列表和合理风险说明。"""
    graph = _build_impact_graph()

    result = analyze_diff_impact(graph, ["isolated.py"])

    assert result["directly_affected"] == []
    assert result["indirectly_affected"] == []
    assert "当前图谱中未发现其他文件依赖该修改文件" in result["risk_summary"][0]


def test_analyze_diff_impact_ignores_contains_edges() -> None:
    """contains 边不应该被当成跨文件影响关系。"""
    graph = _build_impact_graph()

    result = analyze_diff_impact(graph, ["utils.py::function::format_message"])

    assert result["directly_affected"] == []
    assert result["indirectly_affected"] == []
    assert result["impact_paths"] == []


def test_analyze_diff_impact_returns_non_empty_review_checklist() -> None:
    """输出中应该包含非空 review_checklist。"""
    graph = _build_impact_graph()

    result = analyze_diff_impact(graph, ["utils.py"])

    assert result["review_checklist"]
