"""
模块解释生成器。

这个模块负责根据结构化代码信息生成适合小白理解的中文解释。

当前版本是 rule-based summarizer，也就是基于规则生成说明，
同时提供可选的 LLM 增强函数。LLM 失败时会 fallback 到规则版结果。
"""

from __future__ import annotations

from llm.llm_client import call_llm, is_llm_configured
from llm.prompts import (
    IMPACT_SUMMARY_SYSTEM_PROMPT,
    MODULE_SUMMARY_SYSTEM_PROMPT,
    build_impact_summary_prompt,
    build_module_summary_prompt,
)


ENTRY_FILE_NAMES = {"main.py", "app.py", "run.py"}


def generate_module_summary(parsed_file: dict) -> dict:
    """
    为单个 Python 文件生成中文模块解释。

    输入来自 parse_python_file() 的结构化结果，输出面向新手开发者的说明。
    这一版只根据文件名、imports、classes 和 functions 做规则判断，
    不推断复杂业务语义，也不调用 LLM API。

    Args:
        parsed_file: parse_python_file() 返回的结构化字典。

    Returns:
        包含 file、summary、details 和 beginner_hint 的解释结果。
    """
    file_name = _get_display_file_name(parsed_file)
    details = _build_details(parsed_file)
    summary = _build_summary(file_name, parsed_file)
    beginner_hint = _build_beginner_hint(file_name, parsed_file)

    return {
        "file": file_name,
        "summary": summary,
        "details": details,
        "beginner_hint": beginner_hint,
    }


def generate_llm_module_summary(
    parsed_file: dict,
    rule_based_summary: dict | None = None,
) -> dict:
    """
    使用 LLM 增强模块解释。

    LLM 只是增强能力：没有配置 API key 或调用失败时，会返回规则版解释。
    """
    if rule_based_summary is None:
        rule_based_summary = generate_module_summary(parsed_file)

    if not is_llm_configured():
        return {
            "enabled": False,
            "summary": rule_based_summary,
            "warning": "未检测到 LLM API key，已使用规则版解释。",
        }

    prompt = build_module_summary_prompt(parsed_file, rule_based_summary)

    try:
        llm_summary = call_llm(
            prompt,
            system_prompt=MODULE_SUMMARY_SYSTEM_PROMPT,
            temperature=0.2,
            max_tokens=800,
        )
    except RuntimeError as error:
        return {
            "enabled": False,
            "summary": rule_based_summary,
            "fallback_summary": rule_based_summary,
            "warning": f"LLM 调用失败，已使用规则版解释。原因：{error}",
        }

    return {
        "enabled": True,
        "summary": llm_summary,
        "fallback_summary": rule_based_summary,
        "warning": None,
    }


def generate_llm_impact_summary(
    impact_report: dict,
    diff_content: dict | None = None,
) -> dict:
    """
    使用 LLM 增强 Diff Impact 风险总结。

    没有 API key 或调用失败时，会 fallback 到基础 risk_summary。
    diff_content 可选；有真实 diff 时会传给 LLM 生成更具体的风险总结。
    """
    fallback_summary = "\n".join(impact_report.get("risk_summary", []))

    if not is_llm_configured():
        return {
            "enabled": False,
            "summary": fallback_summary,
            "warning": "未检测到 LLM API key，已使用基础风险总结。",
        }

    prompt = build_impact_summary_prompt(impact_report, diff_content)

    try:
        llm_summary = call_llm(
            prompt,
            system_prompt=IMPACT_SUMMARY_SYSTEM_PROMPT,
            temperature=0.2,
            max_tokens=800,
        )
    except RuntimeError as error:
        return {
            "enabled": False,
            "summary": fallback_summary,
            "warning": f"LLM 调用失败，已使用基础风险总结。原因：{error}",
        }

    return {
        "enabled": True,
        "summary": llm_summary,
        "fallback_summary": fallback_summary,
        "warning": None,
    }


def _get_display_file_name(parsed_file: dict) -> str:
    """
    获取适合展示的文件路径。

    优先使用相对路径，避免在说明中暴露冗长的本机绝对路径。
    """
    return parsed_file.get("file_path_relative") or parsed_file.get("file_path", "")


def _build_summary(file_name: str, parsed_file: dict) -> str:
    """
    生成模块的主摘要。

    摘要只做温和判断，使用“可能是”“通常用于”等表达，避免过度承诺。
    """
    short_name = file_name.rsplit("/", maxsplit=1)[-1]

    if short_name in ENTRY_FILE_NAMES:
        return f"{file_name} 可能是项目入口文件，通常用于组织主要执行流程。"

    if parsed_file.get("classes"):
        class_names = _join_names([class_info["name"] for class_info in parsed_file["classes"]])
        return f"{file_name} 定义了 {class_names} 等类，通常用于封装一组相关能力。"

    if parsed_file.get("functions"):
        return f"{file_name} 定义了一些顶层函数，通常用于提供可复用的功能。"

    if parsed_file.get("imports") or parsed_file.get("from_imports"):
        return f"{file_name} 主要导入了其他模块，可能用于组织依赖或做简单配置。"

    return f"{file_name} 暂时没有明显的类、函数或依赖，可能是空模块或配置占位文件。"


def _build_details(parsed_file: dict) -> list[str]:
    """
    根据结构化信息生成更细的说明列表。
    """
    details = []

    for imported_module in parsed_file.get("imports", []):
        details.append(f"该文件导入了 {imported_module} 模块。")

    for imported_module in parsed_file.get("from_imports", []):
        details.append(f"该文件从 {imported_module} 导入了需要使用的对象。")

    classes = parsed_file.get("classes", [])
    if classes:
        class_names = _join_names([class_info["name"] for class_info in classes])
        details.append(f"该文件定义了 {len(classes)} 个类：{class_names}。")

    for class_info in classes:
        methods = class_info.get("methods", [])
        if methods:
            method_names = _join_names(methods)
            details.append(f"{class_info['name']} 类包含这些方法：{method_names}。")

    functions = parsed_file.get("functions", [])
    if functions:
        function_names = _join_names(functions)
        details.append(f"该文件定义了 {len(functions)} 个顶层函数：{function_names}。")

    if not details:
        details.append("该文件暂时没有明显的 import、类或函数定义。")

    return details


def _build_beginner_hint(file_name: str, parsed_file: dict) -> str:
    """
    生成给新手开发者的阅读建议。
    """
    short_name = file_name.rsplit("/", maxsplit=1)[-1]

    if short_name in ENTRY_FILE_NAMES:
        return "建议先阅读该文件，因为它可能展示了项目的主要执行流程。"

    if parsed_file.get("classes"):
        return "建议重点查看类名和方法名，它们通常能说明这个模块负责的主要能力。"

    if parsed_file.get("functions"):
        return "建议从这些顶层函数开始阅读，理解每个函数的输入、输出和调用位置。"

    if parsed_file.get("imports") or parsed_file.get("from_imports"):
        return "建议顺着导入的模块继续阅读，了解这个文件依赖了哪些外部能力。"

    return "可以暂时略过该文件，后续如果它开始包含代码逻辑，再回来补充理解。"


def _join_names(names: list[str]) -> str:
    """
    用中文顿号连接名称列表。
    """
    return "、".join(names)
