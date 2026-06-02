"""
CodeGraph AI 的 Streamlit 应用入口。

这个文件负责启动基础 Web 界面，把文件扫描、AST 解析、依赖图构建
规则版模块解释和 Diff Impact Analysis 串成一个可演示的 MVP 工作流。

当前 Step 10 不做函数级调用影响分析，LLM 只作为可选增强能力。
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

from analyzer.ast_parser import parse_python_file
from analyzer.dependency_graph import build_dependency_graph, export_graph_to_json
from analyzer.diff_analyzer import analyze_diff_impact
from analyzer.file_scanner import scan_python_files
from analyzer.git_diff import get_git_changed_files, get_git_diff_content
from llm.summarizer import (
    generate_llm_impact_summary,
    generate_llm_module_summary,
    generate_module_summary,
)


APP_ROOT = Path(__file__).parent
OUTPUT_DIR = APP_ROOT / "outputs"
GRAPH_HTML_PATH = OUTPUT_DIR / "code_graph.html"

NODE_COLORS = {
    "file": "#4C78A8",
    "class": "#F58518",
    "function": "#54A24B",
    "method": "#B279A2",
}

IMPACT_NODE_STYLES = {
    "changed": {"color": "#E45756", "prefix": "[changed]"},
    "direct": {"color": "#F2CF5B", "prefix": "[direct]"},
    "indirect": {"color": "#72B7B2", "prefix": "[indirect]"},
}


def main() -> None:
    """
    启动 CodeGraph AI 的基础 Streamlit 页面。
    """
    st.set_page_config(page_title="CodeGraph AI", layout="wide")

    st.title("CodeGraph AI：AI 代码理解助手")
    st.write(
        "当前版本支持 Python 项目的代码扫描、结构解析、代码知识图谱、模块解释和基础变更影响分析。"
    )
    st.caption("LLM 增强是可选能力；未配置 API key 时会自动使用规则版结果。")

    default_path = str(APP_ROOT / "examples" / "sample_project")
    project_path_input = st.text_input(
        "本地 Python 项目路径",
        value=default_path,
        help="请输入一个本机可访问的 Python 项目目录路径。",
    )
    changed_files_input = st.text_area(
        "变更文件（可选，每行一个相对路径）",
        value="",
        placeholder="utils.py\nservices/user_service.py",
        help="可以手动输入 changed files。即使启用 Git diff 自动检测，也可以把这里作为 fallback。",
    )
    use_git_diff = st.checkbox(
        "自动使用 Git diff 检测 changed files",
        value=False,
        help="从当前 Git 工作区读取 staged 和 unstaged 的 Python 变更文件。",
    )
    use_llm = st.checkbox(
        "启用 LLM 增强解释",
        value=False,
        help="需要配置 OPENAI_API_KEY；失败时会自动 fallback 到规则版解释。",
    )

    if st.button("分析项目", type="primary"):
        analyze_and_render(project_path_input, changed_files_input, use_git_diff, use_llm)


def analyze_and_render(
    project_path_input: str,
    changed_files_input: str,
    use_git_diff: bool,
    use_llm: bool,
) -> None:
    """
    执行完整分析流程，并把结果展示到页面上。

    关键步骤包括：扫描 Python 文件、逐个 AST 解析、构建图谱、
    生成规则版模块解释、运行可选影响分析，以及渲染 JSON 和 pyvis 图谱。
    """
    project_path = Path(project_path_input).expanduser()

    try:
        python_files = scan_python_files(project_path)
    except ValueError as error:
        st.error(str(error))
        return

    if not python_files:
        st.warning("这个目录下没有扫描到 Python 文件，请确认项目路径是否正确。")
        return

    parsed_files, parse_errors = parse_project_files(project_path, python_files)

    if parse_errors:
        st.warning("部分文件解析失败，已跳过这些文件。")
        for file_path, message in parse_errors:
            st.error(f"{file_path}: {message}")

    if not parsed_files:
        st.error("没有可用于构建图谱的 Python 文件，请先修复解析错误。")
        return

    graph = build_dependency_graph(parsed_files)
    graph_json = export_graph_to_json(graph)
    summaries = build_module_summaries(parsed_files, use_llm)
    changed_files, changed_files_source, git_diff_result = resolve_changed_files(
        project_path,
        changed_files_input,
        use_git_diff,
    )
    impact_report = None
    llm_impact_summary = None
    diff_content = None

    if changed_files:
        diff_content = get_git_diff_content(project_path, changed_files=changed_files)
        impact_report = analyze_diff_impact(graph, changed_files, max_depth=2)
        if use_llm:
            llm_impact_summary = generate_llm_impact_summary(impact_report, diff_content)

    render_scan_result(python_files)
    render_module_summaries(summaries)
    render_graph_json(graph_json)
    display_impact_report(
        changed_files,
        impact_report,
        changed_files_source,
        git_diff_result,
        llm_impact_summary,
        diff_content,
    )
    render_graph(graph, impact_report)


def parse_project_files(
    project_path: Path,
    python_files: list[str],
) -> tuple[list[dict], list[tuple[str, str]]]:
    """
    逐个解析 Python 文件。

    单个文件解析失败时只记录错误，不中断整个项目的分析流程。
    """
    parsed_files = []
    parse_errors = []

    for relative_file_path in python_files:
        full_file_path = project_path / relative_file_path

        try:
            parsed_files.append(
                parse_python_file(full_file_path, project_root=project_path)
            )
        except ValueError as error:
            parse_errors.append((relative_file_path, str(error)))

    return parsed_files, parse_errors


def build_module_summaries(parsed_files: list[dict], use_llm: bool) -> list[dict]:
    """
    根据 UI 选项生成模块解释。

    不启用 LLM 时只返回规则版解释；启用后会尝试 LLM 增强，
    失败则保留规则版解释并附带 warning。
    """
    summaries = []

    for parsed_file in parsed_files:
        rule_summary = generate_module_summary(parsed_file)

        if not use_llm:
            summaries.append(
                {
                    **rule_summary,
                    "source": "规则版解释",
                    "warning": None,
                    "fallback_summary": None,
                }
            )
            continue

        llm_result = generate_llm_module_summary(parsed_file, rule_summary)

        if llm_result["enabled"]:
            summaries.append(
                {
                    "file": rule_summary["file"],
                    "summary": llm_result["summary"],
                    "details": [],
                    "beginner_hint": "",
                    "source": "LLM 增强解释",
                    "warning": None,
                    "fallback_summary": rule_summary,
                }
            )
        else:
            summaries.append(
                {
                    **rule_summary,
                    "source": "LLM fallback 到规则版解释",
                    "warning": llm_result["warning"],
                    "fallback_summary": rule_summary,
                }
            )

    return summaries


def parse_changed_files_input(changed_files_input: str) -> list[str]:
    """
    将文本框中的 changed files 转换成去重后的路径列表。

    用户每行输入一个相对路径；空行会被忽略。
    """
    changed_files = []
    seen = set()

    for line in changed_files_input.splitlines():
        file_path = line.strip()

        if not file_path or file_path in seen:
            continue

        changed_files.append(file_path)
        seen.add(file_path)

    return changed_files


def resolve_changed_files(
    project_path: Path,
    changed_files_input: str,
    use_git_diff: bool,
) -> tuple[list[str], str, dict | None]:
    """
    根据 UI 选择决定 changed files 来源。

    Git diff 自动检测是增强功能；如果没有检测到结果，
    仍然允许使用手动输入作为 fallback。
    """
    manual_changed_files = parse_changed_files_input(changed_files_input)
    git_diff_result = None

    if not use_git_diff:
        return manual_changed_files, "手动输入", git_diff_result

    git_diff_result = get_git_changed_files(project_path)
    git_changed_files = git_diff_result["changed_files"]

    if git_changed_files:
        return git_changed_files, "Git diff 自动检测", git_diff_result

    if manual_changed_files:
        return manual_changed_files, "手动输入（Git diff 未检测到可用文件）", git_diff_result

    return [], "Git diff 自动检测", git_diff_result


def render_scan_result(python_files: list[str]) -> None:
    """
    展示扫描到的 Python 文件数量和文件列表。
    """
    st.subheader("1. Python 文件扫描结果")
    st.metric("扫描到的 Python 文件数量", len(python_files))

    with st.expander("查看 Python 文件列表", expanded=True):
        st.write(python_files)


def render_module_summaries(summaries: list[dict]) -> None:
    """
    展示每个模块的规则版中文解释。
    """
    st.subheader("2. 模块中文解释")

    for summary in summaries:
        with st.expander(summary["file"], expanded=False):
            st.caption(f"解释来源：{summary.get('source', '规则版解释')}")
            if summary.get("warning"):
                st.warning(summary["warning"])
            st.write(summary["summary"])
            if summary.get("details"):
                st.markdown("**细节说明**")
                for detail in summary["details"]:
                    st.write(f"- {detail}")
            if summary.get("beginner_hint"):
                st.info(summary["beginner_hint"])
            if summary.get("fallback_summary") and summary["source"] == "LLM 增强解释":
                with st.expander("查看规则版 fallback 解释", expanded=False):
                    fallback = summary["fallback_summary"]
                    st.write(fallback["summary"])
                    for detail in fallback["details"]:
                        st.write(f"- {detail}")


def render_graph_json(graph_json: dict) -> None:
    """
    展示图谱 JSON，包括 nodes 和 edges。
    """
    st.subheader("3. 代码知识图谱 JSON")

    nodes_tab, edges_tab = st.tabs(["Nodes", "Edges"])

    with nodes_tab:
        st.json(graph_json["nodes"])

    with edges_tab:
        st.json(graph_json["edges"])


def display_impact_report(
    changed_files: list[str],
    impact_report: dict | None,
    changed_files_source: str,
    git_diff_result: dict | None = None,
    llm_impact_summary: dict | None = None,
    diff_content: dict | None = None,
) -> None:
    """
    展示 Diff Impact Analysis 结果。
    """
    st.subheader("4. Diff Impact Analysis")
    st.caption(f"Changed files 来源：{changed_files_source}")

    if git_diff_result is not None:
        render_git_diff_result(git_diff_result)

    if not changed_files:
        st.info("未输入变更文件，因此跳过 Diff Impact Analysis。")
        return

    if diff_content is not None:
        render_diff_content(diff_content)

    if impact_report is None:
        st.warning("影响分析未生成结果。")
        return

    if llm_impact_summary is not None:
        st.markdown("**LLM 增强风险总结**")
        if llm_impact_summary.get("warning"):
            st.warning(llm_impact_summary["warning"])
        st.write(llm_impact_summary["summary"])

    col_changed, col_direct, col_indirect = st.columns(3)
    col_changed.metric("Changed Files", len(impact_report["changed_files"]))
    col_direct.metric("Directly Affected", len(impact_report["directly_affected"]))
    col_indirect.metric("Indirectly Affected", len(impact_report["indirectly_affected"]))

    impact_tabs = st.tabs(
        [
            "Changed",
            "Direct",
            "Indirect",
            "Paths",
            "Risks",
            "Checklist",
            "Warnings",
        ]
    )

    with impact_tabs[0]:
        st.write(impact_report["changed_files"])

    with impact_tabs[1]:
        st.write(impact_report["directly_affected"])

    with impact_tabs[2]:
        st.write(impact_report["indirectly_affected"])

    with impact_tabs[3]:
        st.json(impact_report["impact_paths"])

    with impact_tabs[4]:
        for risk in impact_report["risk_summary"]:
            st.write(f"- {risk}")

    with impact_tabs[5]:
        for item in impact_report["review_checklist"]:
            st.write(f"- {item}")

    with impact_tabs[6]:
        if impact_report["warnings"]:
            for warning in impact_report["warnings"]:
                st.warning(warning)
        else:
            st.write("没有 warnings。")


def render_git_diff_result(git_diff_result: dict) -> None:
    """
    展示 Git diff 自动检测结果。
    """
    with st.expander("Git diff 自动检测结果", expanded=True):
        st.write("自动检测到的 changed files：")
        st.write(git_diff_result["changed_files"])

        source_tabs = st.tabs(["Staged", "Unstaged", "Warnings"])

        with source_tabs[0]:
            st.write(git_diff_result["source"]["staged"])

        with source_tabs[1]:
            st.write(git_diff_result["source"]["unstaged"])

        with source_tabs[2]:
            if git_diff_result["warnings"]:
                for warning in git_diff_result["warnings"]:
                    st.warning(warning)
            else:
                st.write("没有 Git diff warnings。")


def render_diff_content(diff_content: dict) -> None:
    """
    展示每个 changed file 的真实 diff 内容。
    """
    with st.expander("真实 Git diff 内容", expanded=False):
        if diff_content["warnings"]:
            for warning in diff_content["warnings"]:
                st.warning(warning)

        if not diff_content["diffs"]:
            st.info("没有可展示的 diff 内容。")
            return

        for file_path, file_diff in diff_content["diffs"].items():
            label = f"{file_path}"
            if file_diff["truncated"]:
                label += "（已截断）"

            with st.expander(label, expanded=False):
                if file_diff["staged"]:
                    st.markdown("**Staged diff**")
                    st.code(file_diff["staged"], language="diff")

                if file_diff["unstaged"]:
                    st.markdown("**Unstaged diff**")
                    st.code(file_diff["unstaged"], language="diff")

                if not file_diff["combined"]:
                    st.info("该文件当前没有可展示的 diff 内容。")


def render_graph(graph, impact_report: dict | None = None) -> None:
    """
    使用 pyvis 生成基础交互式图谱，并嵌入 Streamlit 页面。
    """
    st.subheader("5. 交互式代码知识图谱")

    try:
        html_content = build_pyvis_html(graph, impact_report=impact_report)
    except Exception as error:
        st.warning(f"交互式图谱生成失败，但 JSON 图谱仍可查看。错误信息：{error}")
        return

    st.caption(f"图谱 HTML 已保存到：{GRAPH_HTML_PATH}")
    components.html(html_content, height=680, scrolling=True)


def build_pyvis_html(graph, impact_report: dict | None = None) -> str:
    """
    将 networkx 图谱转换成 pyvis HTML。

    节点 title 和边 title 会显示类型，方便用户 hover 时理解图谱含义。
    如果传入影响分析结果，会高亮 changed/direct/indirect 文件和影响路径边。
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    highlighted_edges = build_highlighted_impact_edges(impact_report)

    network = Network(height="650px", width="100%", directed=True, notebook=False)
    network.barnes_hut()

    for node_id, attributes in graph.nodes(data=True):
        node_type = attributes.get("type", "unknown")
        label = attributes.get("label", node_id)
        impact_style = get_impact_node_style(node_id, impact_report)
        color = impact_style.get("color") or NODE_COLORS.get(node_type, "#BAB0AC")
        label_prefix = impact_style.get("prefix")
        display_label = f"{label_prefix} {label}" if label_prefix else label
        title = f"类型：{node_type}<br>节点：{node_id}"

        if attributes.get("file"):
            title += f"<br>所属文件：{attributes['file']}"

        if label_prefix:
            title += f"<br>影响状态：{label_prefix}"

        network.add_node(
            node_id,
            label=f"{display_label}\n({node_type})",
            title=title,
            color=color,
            borderWidth=3 if label_prefix else 1,
        )

    for source, target, attributes in graph.edges(data=True):
        edge_type = attributes.get("type", "unknown")
        is_impact_edge = (source, target) in highlighted_edges

        network.add_edge(
            source,
            target,
            title=f"关系类型：{edge_type}",
            label=edge_type,
            color="#E45756" if is_impact_edge else "#848484",
            width=4 if is_impact_edge else 1,
        )

    network.write_html(str(GRAPH_HTML_PATH), notebook=False)

    return GRAPH_HTML_PATH.read_text(encoding="utf-8")


def get_impact_node_style(node_id: str, impact_report: dict | None) -> dict:
    """
    根据影响分析结果决定节点高亮样式。

    只高亮文件节点 ID；class/function/method 节点保持默认类型颜色。
    """
    if not impact_report:
        return {}

    if node_id in impact_report["changed_files"]:
        return IMPACT_NODE_STYLES["changed"]

    if node_id in impact_report["directly_affected"]:
        return IMPACT_NODE_STYLES["direct"]

    if node_id in impact_report["indirectly_affected"]:
        return IMPACT_NODE_STYLES["indirect"]

    return {}


def build_highlighted_impact_edges(impact_report: dict | None) -> set[tuple[str, str]]:
    """
    从 impact_paths 中提取需要高亮的 imports 边。

    impact_paths 的顺序是 affected -> ... -> changed，正好对应图中的 imports 边方向。
    """
    highlighted_edges = set()

    if not impact_report:
        return highlighted_edges

    for path in impact_report.get("impact_paths", []):
        for index in range(len(path) - 1):
            highlighted_edges.add((path[index], path[index + 1]))

    return highlighted_edges


if __name__ == "__main__":
    main()
