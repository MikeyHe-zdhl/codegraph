"""
Diff Impact 分析模块。

这个模块负责根据用户输入的 changed files，结合代码知识图谱分析
可能直接或间接受影响的文件，并生成基础风险说明和 Review 清单。

当前版本只基于 imports 边分析文件间依赖，不接入真实 Git diff。
"""

from __future__ import annotations

from collections import deque

import networkx as nx


def analyze_diff_impact(
    graph: nx.DiGraph,
    changed_files: list[str],
    max_depth: int = 2,
) -> dict:
    """
    分析代码变更可能影响的范围。

    imports 边方向表示“谁依赖谁”，例如 main.py -> utils.py 表示
    main.py import 了 utils.py。因此当 utils.py 发生变化时，需要沿
    imports 边的反方向查找依赖者，才能找到可能受影响的文件。

    Args:
        graph: 已构建的代码依赖图。
        changed_files: 用户输入的变更文件列表。
        max_depth: 最多向反向依赖方向追踪几层。

    Returns:
        包含直接影响、间接影响、影响路径、风险摘要和 Review 清单的结果。
    """
    directly_affected: set[str] = set()
    indirectly_affected: set[str] = set()
    impact_paths: list[list[str]] = []
    warnings = []

    for changed_file in changed_files:
        if changed_file not in graph:
            warnings.append(f"修改文件不在当前图谱中: {changed_file}")
            continue

        file_direct, file_indirect, file_paths = _find_reverse_import_dependents(
            graph,
            changed_file,
            max_depth,
        )
        directly_affected.update(file_direct)
        indirectly_affected.update(file_indirect)
        impact_paths.extend(file_paths)

    indirectly_affected.difference_update(directly_affected)
    indirectly_affected.difference_update(changed_files)

    sorted_direct = sorted(directly_affected)
    sorted_indirect = sorted(indirectly_affected)
    sorted_paths = sorted(impact_paths)

    return {
        "changed_files": changed_files,
        "directly_affected": sorted_direct,
        "indirectly_affected": sorted_indirect,
        "impact_paths": sorted_paths,
        "risk_summary": _build_risk_summary(changed_files, sorted_paths),
        "review_checklist": _build_review_checklist(sorted_direct, sorted_indirect),
        "warnings": warnings,
    }


def _find_reverse_import_dependents(
    graph: nx.DiGraph,
    changed_file: str,
    max_depth: int,
) -> tuple[set[str], set[str], list[list[str]]]:
    """
    从 changed_file 开始，沿 imports 边反方向查找依赖者。

    只把 file 节点纳入影响结果，contains 边不会被当作影响传播关系。
    """
    directly_affected: set[str] = set()
    indirectly_affected: set[str] = set()
    impact_paths: list[list[str]] = []

    queue = deque([(changed_file, 0, [changed_file])])
    visited_depth = {changed_file: 0}

    while queue:
        current_file, current_depth, current_path = queue.popleft()

        if current_depth >= max_depth:
            continue

        for dependent_file in graph.predecessors(current_file):
            edge_type = graph.edges[dependent_file, current_file].get("type")

            if edge_type != "imports":
                continue

            if graph.nodes[dependent_file].get("type") != "file":
                continue

            next_depth = current_depth + 1
            next_path = [dependent_file, *current_path]

            if next_depth == 1:
                directly_affected.add(dependent_file)
            else:
                indirectly_affected.add(dependent_file)

            impact_paths.append(next_path)

            if visited_depth.get(dependent_file, max_depth + 1) <= next_depth:
                continue

            visited_depth[dependent_file] = next_depth
            queue.append((dependent_file, next_depth, next_path))

    return directly_affected, indirectly_affected, impact_paths


def _build_risk_summary(changed_files: list[str], impact_paths: list[list[str]]) -> list[str]:
    """
    根据影响路径生成中文风险摘要。
    """
    if not impact_paths:
        changed_text = "、".join(changed_files)
        return [f"当前图谱中未发现其他文件依赖该修改文件：{changed_text}。"]

    risk_summary = []

    for path in impact_paths:
        affected_file = path[0]
        changed_file = path[-1]

        if len(path) == 2:
            risk_summary.append(
                f"{changed_file} 被 {affected_file} 依赖，修改后可能影响 {affected_file} 的执行流程。"
            )
        else:
            middle_path = " -> ".join(path[1:-1])
            risk_summary.append(
                f"{changed_file} 的变化可能经由 {middle_path} 间接影响 {affected_file}。"
            )

    return sorted(risk_summary)


def _build_review_checklist(
    directly_affected: list[str],
    indirectly_affected: list[str],
) -> list[str]:
    """
    生成基础 Review 清单。
    """
    checklist = ["确认修改后模块接口没有发生不兼容变化。"]

    for file_path in directly_affected:
        checklist.append(f"检查 {file_path} 中对修改模块的调用是否仍然正确。")
        checklist.append(f"运行与 {file_path} 相关的测试。")

    for file_path in indirectly_affected:
        checklist.append(f"关注 {file_path} 是否会被上游依赖链间接影响。")

    return checklist
