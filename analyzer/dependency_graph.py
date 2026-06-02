"""
依赖图构建模块。

这个模块负责把 AST 解析后的代码结构信息转化为知识图谱：
文件、类、函数和方法会成为节点，包含关系和 import 关系会成为边。
"""

from __future__ import annotations

import networkx as nx


def build_dependency_graph(parsed_files: list[dict]) -> nx.DiGraph:
    """
    根据代码结构信息构建依赖图。

    Args:
        parsed_files: parse_python_file() 返回的结构化字典列表。

    Returns:
        包含文件、类、函数、方法节点，以及 contains/imports 边的有向图。
    """
    graph = nx.DiGraph()
    module_to_file = _build_module_index(parsed_files)

    for parsed_file in parsed_files:
        file_id = _get_file_id(parsed_file)
        graph.add_node(file_id, type="file", label=file_id)

        _add_class_nodes(graph, file_id, parsed_file.get("classes", []))
        _add_function_nodes(graph, file_id, parsed_file.get("functions", []))

    _add_import_edges(graph, parsed_files, module_to_file)

    return graph


def export_graph_to_json(graph: nx.DiGraph) -> dict:
    """
    将依赖图导出为结构化 JSON 数据。

    Args:
        graph: 代码知识图谱。

    Returns:
        包含 nodes 和 edges 的可序列化字典。
    """
    nodes = []
    edges = []

    for node_id, attributes in graph.nodes(data=True):
        nodes.append({"id": node_id, **attributes})

    for source, target, attributes in graph.edges(data=True):
        edges.append(
            {
                "source": source,
                "target": target,
                **attributes,
            }
        )

    return {
        "nodes": nodes,
        "edges": edges,
    }


def _get_file_id(parsed_file: dict) -> str:
    """
    获取文件节点 ID。

    优先使用相对路径，方便图谱在不同机器上保持稳定。
    """
    return parsed_file.get("file_path_relative") or parsed_file["file_path"]


def _add_class_nodes(graph: nx.DiGraph, file_id: str, classes: list[dict]) -> None:
    """
    添加 class 节点和 class method 节点。

    文件包含类，类再包含方法，因此分别添加 contains 边。
    """
    for class_info in classes:
        class_name = class_info["name"]
        class_id = f"{file_id}::class::{class_name}"

        graph.add_node(
            class_id,
            type="class",
            label=class_name,
            file=file_id,
        )
        graph.add_edge(file_id, class_id, type="contains")

        for method_name in class_info.get("methods", []):
            method_label = f"{class_name}.{method_name}"
            method_id = f"{file_id}::method::{method_label}"

            graph.add_node(
                method_id,
                type="method",
                label=method_label,
                file=file_id,
                **{"class": class_name},
                class_name=class_name,
            )
            graph.add_edge(class_id, method_id, type="contains")


def _add_function_nodes(graph: nx.DiGraph, file_id: str, functions: list[str]) -> None:
    """
    添加顶层 function 节点。

    注意这里不处理类方法，类方法已经挂在 class 节点下面。
    """
    for function_name in functions:
        function_id = f"{file_id}::function::{function_name}"

        graph.add_node(
            function_id,
            type="function",
            label=function_name,
            file=file_id,
        )
        graph.add_edge(file_id, function_id, type="contains")


def _add_import_edges(
    graph: nx.DiGraph,
    parsed_files: list[dict],
    module_to_file: dict[str, str],
) -> None:
    """
    根据 imports 和 from_imports 添加内部模块依赖边。

    第一版只做简单的项目内部模块匹配，不记录第三方库或标准库依赖。
    """
    for parsed_file in parsed_files:
        source_file = _get_file_id(parsed_file)
        imported_modules = parsed_file.get("imports", []) + parsed_file.get(
            "from_imports",
            [],
        )

        for imported_module in imported_modules:
            target_file = module_to_file.get(imported_module)

            if target_file is None or target_file == source_file:
                continue

            graph.add_edge(source_file, target_file, type="imports")


def _build_module_index(parsed_files: list[dict]) -> dict[str, str]:
    """
    建立 Python 模块名到文件节点 ID 的映射。

    例如 `utils.py` 会映射为 `utils`，`services/user_service.py`
    会映射为 `services.user_service`。
    """
    module_to_file = {}

    for parsed_file in parsed_files:
        file_id = _get_file_id(parsed_file)
        module_name = _file_path_to_module_name(file_id)

        if module_name is not None:
            module_to_file[module_name] = file_id

    return module_to_file


def _file_path_to_module_name(file_path: str) -> str | None:
    """
    将 Python 文件路径转换成 import 模块名。

    非 .py 路径不会产生模块名；`__init__.py` 会映射为所在包名。
    """
    if not file_path.endswith(".py"):
        return None

    path_without_suffix = file_path[:-3]

    if path_without_suffix == "__init__":
        return ""

    if path_without_suffix.endswith("/__init__"):
        return path_without_suffix[: -len("/__init__")].replace("/", ".")

    return path_without_suffix.replace("/", ".")
