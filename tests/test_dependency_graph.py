"""依赖图构建模块的基础测试。"""

from pathlib import Path

from analyzer.ast_parser import parse_python_file
from analyzer.dependency_graph import build_dependency_graph, export_graph_to_json


PROJECT_ROOT = Path("examples/sample_project")


def _build_sample_graph():
    """基于示例项目构建测试用图谱。"""
    parsed_files = [
        parse_python_file(PROJECT_ROOT / "main.py", project_root=PROJECT_ROOT),
        parse_python_file(PROJECT_ROOT / "utils.py", project_root=PROJECT_ROOT),
        parse_python_file(
            PROJECT_ROOT / "services/user_service.py",
            project_root=PROJECT_ROOT,
        ),
    ]

    return build_dependency_graph(parsed_files)


def test_build_dependency_graph_creates_file_nodes() -> None:
    """应该为每个 Python 文件创建 file 节点。"""
    graph = _build_sample_graph()

    assert graph.nodes["main.py"]["type"] == "file"
    assert graph.nodes["utils.py"]["type"] == "file"
    assert graph.nodes["services/user_service.py"]["type"] == "file"


def test_build_dependency_graph_creates_class_nodes() -> None:
    """应该为类创建 class 节点。"""
    graph = _build_sample_graph()
    class_id = "services/user_service.py::class::UserService"

    assert graph.nodes[class_id]["type"] == "class"
    assert graph.nodes[class_id]["label"] == "UserService"
    assert graph.nodes[class_id]["file"] == "services/user_service.py"


def test_build_dependency_graph_creates_function_nodes() -> None:
    """应该为顶层函数创建 function 节点。"""
    graph = _build_sample_graph()
    function_id = "main.py::function::main"

    assert graph.nodes[function_id]["type"] == "function"
    assert graph.nodes[function_id]["label"] == "main"
    assert graph.nodes[function_id]["file"] == "main.py"


def test_build_dependency_graph_creates_method_nodes() -> None:
    """应该为类方法创建 method 节点。"""
    graph = _build_sample_graph()
    method_id = "services/user_service.py::method::UserService.get_user"

    assert graph.nodes[method_id]["type"] == "method"
    assert graph.nodes[method_id]["label"] == "UserService.get_user"
    assert graph.nodes[method_id]["file"] == "services/user_service.py"
    assert graph.nodes[method_id]["class"] == "UserService"
    assert graph.nodes[method_id]["class_name"] == "UserService"


def test_build_dependency_graph_creates_contains_edges() -> None:
    """应该创建 file -> class/function 和 class -> method 的 contains 边。"""
    graph = _build_sample_graph()

    assert graph.edges["main.py", "main.py::function::main"]["type"] == "contains"
    assert (
        graph.edges[
            "services/user_service.py",
            "services/user_service.py::class::UserService",
        ]["type"]
        == "contains"
    )
    assert (
        graph.edges[
            "services/user_service.py::class::UserService",
            "services/user_service.py::method::UserService.get_user",
        ]["type"]
        == "contains"
    )


def test_build_dependency_graph_creates_import_edge_for_import_statement() -> None:
    """应该根据 `import utils` 创建 main.py -> utils.py 的 imports 边。"""
    graph = _build_sample_graph()

    assert graph.edges["main.py", "utils.py"]["type"] == "imports"


def test_build_dependency_graph_creates_import_edge_for_from_import_statement() -> None:
    """应该根据 from import 创建 main.py -> services/user_service.py 的 imports 边。"""
    graph = _build_sample_graph()

    assert graph.edges["main.py", "services/user_service.py"]["type"] == "imports"


def test_export_graph_to_json_returns_nodes_and_edges() -> None:
    """应该可以把图谱导出为包含 nodes 和 edges 的 JSON 友好结构。"""
    graph = _build_sample_graph()

    result = export_graph_to_json(graph)

    assert "nodes" in result
    assert "edges" in result
    assert any(node["id"] == "main.py" for node in result["nodes"])
    assert any(
        edge["source"] == "main.py"
        and edge["target"] == "utils.py"
        and edge["type"] == "imports"
        for edge in result["edges"]
    )
