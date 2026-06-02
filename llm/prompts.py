"""
LLM prompt 构造模块。

这里集中管理 prompt 模板，方便后续调整 LLM 输出风格。
所有 prompt 都要求模型只基于输入的结构化信息回答，避免编造业务功能。
"""

from __future__ import annotations

import json


MODULE_SUMMARY_SYSTEM_PROMPT = (
    "你是一个帮助新人开发者理解代码库的中文代码导师。"
    "你必须只基于用户提供的结构化信息解释，不要编造不存在的业务功能。"
)

IMPACT_SUMMARY_SYSTEM_PROMPT = (
    "你是一个谨慎的代码审查助手。"
    "你必须只基于用户提供的影响分析结果和 diff 内容总结风险，不要编造不存在的信息。"
)


def build_module_summary_prompt(parsed_file: dict, rule_based_summary: dict) -> str:
    """
    构造模块解释 prompt。

    Args:
        parsed_file: AST 解析后的结构化文件信息。
        rule_based_summary: 当前规则版解释，用作 LLM 的参考基线。
    """
    payload = {
        "parsed_file": parsed_file,
        "rule_based_summary": rule_based_summary,
    }

    return (
        "请基于下面的结构化代码信息，生成适合小白理解的中文模块解释。\n"
        "要求：\n"
        "1. 只基于提供的信息，不要编造不存在的业务功能。\n"
        "2. 使用“可能”“通常”等谨慎表达。\n"
        "3. 输出包括：模块主要作用、关键依赖、重要类/函数、新人阅读建议。\n"
        "4. 输出自然语言中文即可，不需要 JSON。\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def build_impact_summary_prompt(
    impact_report: dict,
    diff_content: dict | None = None,
) -> str:
    """
    构造 Diff Impact 风险总结 prompt。

    Args:
        impact_report: analyze_diff_impact() 返回的结构化影响分析结果。
        diff_content: get_git_diff_content() 返回的真实 diff 内容。
    """
    payload = {
        "impact_report": impact_report,
        "diff_content": diff_content,
    }

    return (
        "请基于下面的 Diff Impact Analysis 结构化结果和可选 diff 内容，生成中文风险总结。\n"
        "要求：\n"
        "1. 只能基于 impact_report 和 diff_content 进行总结。\n"
        "2. 不要编造不存在的函数、业务逻辑或代码变更。\n"
        "3. 如果 diff 内容不足以判断具体风险，要明确说“需要进一步检查”。\n"
        "4. 说明本次修改涉及哪些文件，以及具体修改内容可能意味着什么。\n"
        "5. 说明哪些模块可能受影响，建议重点检查哪些调用、接口、返回值或测试。\n"
        "6. 输出自然语言中文即可，不需要 JSON。\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
