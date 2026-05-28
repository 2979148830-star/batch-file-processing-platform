from __future__ import annotations

import json
import re
import time
import asyncio
from typing import Any
from urllib.parse import quote

import httpx

from .models import AIRequestConfig


ANSI_PATTERN = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
SUPPORTED_API_STYLES = {"openai", "anthropic", "azure-openai"}
DEFAULT_AZURE_API_VERSION = "2024-10-21"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_AI_RETRIES = 4


def build_prompt(
    *,
    filename: str,
    operation: str,
    content: str,
    scoring_standard: dict[str, Any],
    custom_instruction: str,
) -> str:
    operation_guidance = {
        "code_review": (
            "当前是代码批改任务。score 表示代码得分；comment 写批改评语；operation_result 写问题、建议和修改结论；"
            "public_reasoning_process 重点说明检查点、问题证据、给分依据、扣分原因和文件改动。"
        ),
        "text_analysis": (
            "当前是文本分析任务。score 表示分析完整度或质量，不要写成代码批改分；comment 写简短摘要；"
            "operation_result 写主题、关键词、结构、主要发现和结论；deduction_reasons 写文本分析中的不足或“未发现明显不足”；"
            "file_changes 写输出说明，不要写成代码改动。"
        ),
        "content_extraction": (
            "当前是内容提取任务。score 表示提取完整度或置信度；comment 写提取摘要；"
            "operation_result 写提取出的字段、事实、数字、实体和关键结论；deduction_reasons 写遗漏风险或“未发现明显遗漏”；"
            "file_changes 写输出说明，不要写成代码改动。"
        ),
        "format_check": (
            "当前是格式检查任务。score 表示格式规范度；comment 写检查结论；"
            "operation_result 写命中的格式规则、异常项、字段问题和修正建议；deduction_reasons 写异常项或“未发现明显异常”；"
            "file_changes 写输出说明，不要写成代码改动。"
        ),
        "category_tagging": (
            "当前是分类标签任务。score 表示分类置信度；comment 写分类摘要；"
            "operation_result 写分类结果、标签列表、标签依据和不确定因素；deduction_reasons 写不确定因素或“无明显不确定因素”；"
            "file_changes 写输出说明，不要写成代码改动。"
        ),
        "custom": (
            "当前是自定义处理任务。score 表示完成度或结果质量；comment 写简短说明；"
            "operation_result 按用户自定义规则输出处理结果；deduction_reasons 写注意事项或“无明显问题”；file_changes 写输出说明。"
        ),
    }.get(operation, "请按当前操作类型组织结果，不要固定套用代码批改话术。")
    return (
        "你是通用批量文件处理助手。请根据用户指定的操作处理文件，并返回 JSON。\n"
        "返回格式必须是严格 JSON，不要输出 Markdown。格式为: "
        '{"score": 0-100, "comment": "...", "operation_result": "...", '
        '"score_basis": "...", "deduction_reasons": "...", "file_changes": "...", '
        '"public_reasoning_process": "...", "modified_content": "..."}\n'
        "public_reasoning_process 用于展示给用户，请写成处理完成后的可公开复盘记录，"
        "说明文件识别、采用的规则、逐项检查点、主要证据、结果值如何得出、发现的问题以及最终输出了什么。"
        "不要实时展示或编造隐藏链式思维，不要写无法公开的内部推理，只写可核查的判断依据、操作步骤和处理结果。\n"
        "score_basis 单独写结果值依据；deduction_reasons 单独写问题、不足、异常或不确定因素，没有时按任务类型写“未发现明显问题”；"
        "file_changes 单独写输出说明或文件内容变化。\n"
        f"操作说明: {operation_guidance}\n"
        "如果无法直接修改文件，也要在 modified_content 中保留原内容或给出可保存的处理说明。\n"
        f"文件名: {filename}\n"
        f"操作类型: {operation}\n"
        f"自定义说明: {custom_instruction or '无'}\n"
        f"评分标准/规则 JSON: {json.dumps(scoring_standard, ensure_ascii=False)}\n"
        "文件内容如下:\n"
        f"{content}"
    )


def build_process_record_prompt(
    *,
    filename: str,
    operation: str,
    score: int | None,
    comment: str,
    operation_result: str,
    score_basis: str,
    deduction_reasons: str,
    file_changes: str,
    output_path: str | None,
) -> str:
    operation_guidance = {
        "code_review": "按代码批改口径复盘：评分、给分依据、扣分原因、问题证据、修改建议和文件改动。",
        "text_analysis": "按文本分析口径复盘：分析完成度、主题/结构/关键词、主要发现、文本不足和输出说明，不要写成代码批改。",
        "content_extraction": "按内容提取口径复盘：提取完整度、字段/事实/实体、遗漏风险和输出说明，不要写成代码批改。",
        "format_check": "按格式检查口径复盘：格式规范度、命中规则、异常项、修正建议和输出说明，不要写成代码批改。",
        "category_tagging": "按分类标签口径复盘：分类置信度、标签结果、分类依据、不确定因素和输出说明，不要写成代码批改。",
        "custom": "按自定义处理口径复盘：完成度、规则命中、主要证据、处理结论和输出说明。",
    }.get(operation, "按当前操作类型复盘，不要固定套用代码批改话术。")
    return (
        "你刚刚已经完成了一份文件的批量处理。现在不要重新处理，也不要展示内部思考过程，"
        "只把你刚才做过的操作用可公开、可核查的方式复盘一遍，并返回严格 JSON。\n"
        "返回格式: "
        '{"public_reasoning_process": "...", "score_basis": "...", '
        '"deduction_reasons": "...", "file_changes": "..."}\n'
        f"复盘要求: {operation_guidance} 输出写到了哪里也要说明。"
        "不要包含上传的批处理逻辑文件全文，不要复制规则文件内容，不要写隐藏链式思维。\n"
        f"文件名: {filename}\n"
        f"操作类型: {operation}\n"
        f"最终结果值: {score if score is not None else '未给出'}\n"
        f"简要说明: {comment or '无'}\n"
        f"操作结果: {operation_result or '无'}\n"
        f"已有结果值依据: {score_basis or '无'}\n"
        f"已有问题/不足/异常: {deduction_reasons or '无'}\n"
        f"已有输出说明: {file_changes or '无'}\n"
        f"输出路径: {output_path or '未生成'}"
    )


async def call_ai(config: AIRequestConfig, prompt: str) -> dict[str, Any] | None:
    """Call a compatible AI endpoint.

    API keys are only used in-memory for the current request and are never persisted.
    """

    if not config.api_key:
        return None

    style = resolve_api_style(config)
    if style == "anthropic":
        return await _call_anthropic_compatible(config, prompt)
    if style == "azure-openai":
        return await _call_azure_openai(config, prompt)
    return await _call_openai_compatible(config, prompt)


async def test_ai_connection(config: AIRequestConfig) -> dict[str, Any]:
    if not config.api_key:
        raise ValueError("请先填写 API Key 再测试连通性。")
    if not config.api_url.strip():
        raise ValueError("请先填写 API URL。")

    style = resolve_api_style(config)
    started = time.perf_counter()

    if style == "anthropic":
        endpoint = await _probe_anthropic_compatible(config)
    elif style == "azure-openai":
        endpoint = await _probe_azure_openai(config)
    else:
        endpoint = await _probe_openai_compatible(config)

    latency_ms = round((time.perf_counter() - started) * 1000)
    model = _model_or_deployment_name(config)

    return {
        "ok": True,
        "provider": config.provider,
        "api_style": style,
        "endpoint": endpoint,
        "model": model,
        "latency_ms": latency_ms,
        "message": f"已成功连接 {config.provider}。",
    }


def resolve_api_style(config: AIRequestConfig) -> str:
    candidate = (config.api_style or "").strip().lower()
    if candidate in SUPPORTED_API_STYLES:
        return candidate
    return _infer_api_style(config.provider, config.api_url)


async def _call_openai_compatible(config: AIRequestConfig, prompt: str) -> dict[str, Any]:
    endpoint, headers, payload = _openai_request_parts(config, prompt, test_mode=False)
    data = await _post_json_with_optional_json_mode_retry(
        endpoint,
        headers,
        payload,
        not_found_message=(
            f"AI 接口 404: 当前按 OpenAI Chat Completions 请求 {endpoint}。"
            "如果使用 DeepSeek，请确认 API URL 为 https://api.deepseek.com；"
            "如果是 Anthropic 风格接口，请切换接口格式。"
        ),
    )
    content = _extract_model_text(data)
    return _parse_json_object(content)


async def _call_azure_openai(config: AIRequestConfig, prompt: str) -> dict[str, Any]:
    endpoint, headers, payload = _azure_openai_request_parts(config, prompt, test_mode=False)
    data = await _post_json_with_optional_json_mode_retry(
        endpoint,
        headers,
        payload,
        not_found_message=(
            f"AI 接口 404: 当前按 Azure OpenAI Chat Completions 请求 {endpoint}。"
            "请确认 API URL 为 Azure 资源地址，模型字段填写的是部署名称。"
        ),
    )
    content = _extract_model_text(data)
    return _parse_json_object(content)


async def _call_anthropic_compatible(config: AIRequestConfig, prompt: str) -> dict[str, Any]:
    endpoint, headers, payload = _anthropic_request_parts(config, prompt, test_mode=False)
    data = await _post_json(
        endpoint,
        headers,
        payload,
        not_found_message=(
            f"AI 接口 404: 当前按 Anthropic Messages 请求 {endpoint}。"
            "如果使用 DeepSeek 的 Anthropic 兼容入口，请确认 API URL 为 https://api.deepseek.com/anthropic；"
            "如果是 OpenAI 兼容接口，请切换接口格式。"
        ),
    )
    content = _extract_model_text(data)
    return _parse_json_object(content)


async def _probe_openai_compatible(config: AIRequestConfig) -> str:
    endpoint, headers, payload = _openai_request_parts(config, "Reply with pong.", test_mode=True)
    await _post_json(
        endpoint,
        headers,
        payload,
        not_found_message=(
            f"测试失败: 当前按 OpenAI Chat Completions 请求 {endpoint}。"
            "请检查 API URL 是否为兼容的 /v1 基地址。"
        ),
        timeout=30,
    )
    return endpoint


async def _probe_azure_openai(config: AIRequestConfig) -> str:
    endpoint, headers, payload = _azure_openai_request_parts(config, "Reply with pong.", test_mode=True)
    await _post_json(
        endpoint,
        headers,
        payload,
        not_found_message=(
            f"测试失败: 当前按 Azure OpenAI Chat Completions 请求 {endpoint}。"
            "请确认 API URL 和部署名称是否正确。"
        ),
        timeout=30,
    )
    return endpoint


async def _probe_anthropic_compatible(config: AIRequestConfig) -> str:
    endpoint, headers, payload = _anthropic_request_parts(config, "Reply with pong.", test_mode=True)
    await _post_json(
        endpoint,
        headers,
        payload,
        not_found_message=(
            f"测试失败: 当前按 Anthropic Messages 请求 {endpoint}。"
            "请确认 API URL 是否正确，或切换到匹配的接口格式。"
        ),
        timeout=30,
    )
    return endpoint


def _openai_request_parts(
    config: AIRequestConfig,
    prompt: str,
    *,
    test_mode: bool,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    model = _require_model(config)
    base_url = config.api_url.rstrip("/")
    endpoint = _openai_chat_endpoint(base_url)
    headers = _merge_headers(
        {
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        },
        config.extra_headers,
    )
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Reply with the single word pong." if test_mode else "Return strict JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0 if test_mode else 0.2,
        "stream": False,
    }
    if test_mode:
        payload["max_tokens"] = 8
    else:
        payload["response_format"] = {"type": "json_object"}
        if "api.deepseek.com" in base_url:
            payload["thinking"] = {"type": "enabled"}
            payload["reasoning_effort"] = "high"
    return endpoint, headers, payload


def _azure_openai_request_parts(
    config: AIRequestConfig,
    prompt: str,
    *,
    test_mode: bool,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    deployment = _model_or_deployment_name(config)
    if not deployment:
        raise ValueError("Azure OpenAI 需要填写部署名称。")

    endpoint = _azure_chat_endpoint(config, deployment)
    headers = _merge_headers(
        {
            "api-key": config.api_key or "",
            "Content-Type": "application/json",
        },
        config.extra_headers,
    )
    payload: dict[str, Any] = {
        "messages": [
            {
                "role": "system",
                "content": "Reply with the single word pong." if test_mode else "Return strict JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0 if test_mode else 0.2,
        "stream": False,
    }
    if test_mode:
        payload["max_tokens"] = 8
    else:
        payload["response_format"] = {"type": "json_object"}
    return endpoint, headers, payload


def _anthropic_request_parts(
    config: AIRequestConfig,
    prompt: str,
    *,
    test_mode: bool,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    model = _require_model(config)
    base_url = config.api_url.rstrip("/")
    endpoint = _anthropic_messages_endpoint(base_url)
    headers = _merge_headers(
        {
            "x-api-key": config.api_key or "",
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        config.extra_headers,
    )
    payload = {
        "model": model,
        "max_tokens": 64 if test_mode else 4096,
        "temperature": 0 if test_mode else 0.2,
        "system": "Reply with the single word pong." if test_mode else "Return strict JSON only.",
        "messages": [
            {
                "role": "user",
                "content": [{"type": "text", "text": prompt}],
            }
        ],
    }
    return endpoint, headers, payload


async def _post_json_with_optional_json_mode_retry(
    endpoint: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    *,
    not_found_message: str,
    timeout: int = 60,
) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await _post_with_retries(client, endpoint, headers, payload)
        if response.status_code == 400 and "response_format" in payload:
            retry_payload = dict(payload)
            retry_payload.pop("response_format", None)
            response = await _post_with_retries(client, endpoint, headers, retry_payload)

    if response.status_code == 404:
        raise ValueError(not_found_message)
    if response.is_error:
        detail = _extract_error_detail(response)
        raise ValueError(f"AI 请求失败 ({response.status_code}): {detail}")
    return response.json()


async def _post_json(
    endpoint: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    *,
    not_found_message: str,
    timeout: int = 60,
) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await _post_with_retries(client, endpoint, headers, payload)

    if response.status_code == 404:
        raise ValueError(not_found_message)
    if response.is_error:
        detail = _extract_error_detail(response)
        raise ValueError(f"AI 请求失败 ({response.status_code}): {detail}")
    return response.json()


async def _post_with_retries(
    client: httpx.AsyncClient,
    endpoint: str,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> httpx.Response:
    response: httpx.Response | None = None
    for attempt in range(MAX_AI_RETRIES + 1):
        response = await client.post(endpoint, headers=headers, json=payload)
        if response.status_code not in RETRYABLE_STATUS_CODES:
            return response
        if attempt >= MAX_AI_RETRIES:
            return response
        await asyncio.sleep(_retry_delay_seconds(response, attempt))
    return response


def _retry_delay_seconds(response: httpx.Response, attempt: int) -> float:
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            return min(30.0, max(1.0, float(retry_after)))
        except ValueError:
            pass
    return min(30.0, 1.5 * (2 ** attempt))


def _infer_api_style(provider: str, api_url: str) -> str:
    provider_lower = provider.lower()
    api_url_lower = api_url.lower()
    if "azure" in provider_lower:
        return "azure-openai"
    if "anthropic" in provider_lower:
        return "anthropic"
    if api_url_lower.rstrip("/").endswith("/anthropic") or "/anthropic/" in api_url_lower:
        return "anthropic"
    if ".azure.com" in api_url_lower or "openai.azure.com" in api_url_lower:
        return "azure-openai"
    return "openai"


def _openai_chat_endpoint(base_url: str) -> str:
    if base_url.endswith("/chat/completions"):
        return base_url
    return f"{base_url}/chat/completions"


def _anthropic_messages_endpoint(base_url: str) -> str:
    if base_url.endswith("/v1/messages") or base_url.endswith("/messages"):
        return base_url
    if base_url.endswith("/v1"):
        return f"{base_url}/messages"
    return f"{base_url}/v1/messages"


def _azure_chat_endpoint(config: AIRequestConfig, deployment: str) -> str:
    base_url = config.api_url.rstrip("/")
    if "/openai/deployments/" in base_url:
        endpoint = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    else:
        endpoint = f"{base_url}/openai/deployments/{quote(deployment, safe='')}/chat/completions"

    api_version = (config.api_version or DEFAULT_AZURE_API_VERSION).strip() or DEFAULT_AZURE_API_VERSION
    if "api-version=" in endpoint:
        return endpoint
    separator = "&" if "?" in endpoint else "?"
    return f"{endpoint}{separator}api-version={api_version}"


def _sanitize_model(model: str) -> str:
    cleaned = ANSI_PATTERN.sub("", model).strip()
    for marker in ("[1m]", "[0m]", "[22m]", "[39m]", "[1m", "[0m", "[22m", "[39m"):
        cleaned = cleaned.replace(marker, "")
    return cleaned.strip()


def _require_model(config: AIRequestConfig) -> str:
    model = _sanitize_model(config.model)
    if not model:
        raise ValueError("请先填写模型名称。")
    return model


def _model_or_deployment_name(config: AIRequestConfig) -> str:
    model = _sanitize_model(config.model)
    if model:
        return model

    match = re.search(r"/openai/deployments/([^/?]+)", config.api_url, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    return ""


def _merge_headers(base_headers: dict[str, str], extra_headers: dict[str, str]) -> dict[str, str]:
    merged = {key: value for key, value in base_headers.items() if value}
    for key, value in extra_headers.items():
        normalized_key = str(key).strip()
        normalized_value = str(value).strip()
        if normalized_key and normalized_value:
            merged[normalized_key] = normalized_value
    return merged


def _extract_error_detail(response: httpx.Response) -> str:
    try:
        data = response.json()
    except Exception:
        return response.text.strip() or "未知错误"

    if isinstance(data, dict):
        if isinstance(data.get("error"), dict):
            error = data["error"]
            message = error.get("message") or error.get("type") or error.get("code")
            if isinstance(message, str) and message.strip():
                return message.strip()
        if isinstance(data.get("error"), str) and data["error"].strip():
            return data["error"].strip()
        if isinstance(data.get("detail"), str) and data["detail"].strip():
            return data["detail"].strip()
        if isinstance(data.get("message"), str) and data["message"].strip():
            return data["message"].strip()

    return response.text.strip() or "未知错误"


def _extract_model_text(data: Any) -> str:
    if isinstance(data, dict):
        if isinstance(data.get("score"), (int, float, str)) and "modified_content" in data:
            return json.dumps(data, ensure_ascii=False)

        content_blocks = data.get("content")
        if isinstance(content_blocks, list):
            text_parts = []
            for block in content_blocks:
                if isinstance(block, dict) and isinstance(block.get("text"), str):
                    text_parts.append(block["text"])
            if text_parts:
                return "\n".join(text_parts)

        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                return content

        for key in ("output_text", "content", "response", "result"):
            value = data.get(key)
            if isinstance(value, str):
                return value
            if isinstance(value, dict):
                return json.dumps(value, ensure_ascii=False)

    raise ValueError("AI 响应中没有找到可解析的文本内容。")


def _parse_json_object(text: str) -> dict[str, Any]:
    value = text.strip()
    if value.startswith("```"):
        value = re.sub(r"^```(?:json)?", "", value, flags=re.IGNORECASE).strip()
        value = re.sub(r"```$", "", value).strip()

    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", value, flags=re.DOTALL)
        if not match:
            raise
        parsed = json.loads(match.group(0))

    if not isinstance(parsed, dict):
        raise ValueError("AI 返回值必须是 JSON 对象。")
    return parsed


def local_fallback_process(
    *,
    filename: str,
    operation: str,
    content: str,
    scoring_standard: dict[str, Any],
    custom_instruction: str,
) -> dict[str, Any]:
    """Deterministic fallback so the project runs without an API key."""

    text_length = len(content)
    line_count = content.count("\n") + 1 if content else 0
    rule_count = len(scoring_standard.get("rules", [])) if isinstance(scoring_standard, dict) else 0
    has_content = bool(content.strip())
    score = 88 if has_content else 45
    if operation == "format_check" and text_length > 0:
        score = 90 if content.endswith("\n") or line_count > 1 else 75
    if operation == "code_review" and any(token in content for token in ("TODO", "FIXME", "console.log", "print(")):
        score -= 8
    if operation == "text_analysis" and text_length < 20:
        score -= 10
    if operation == "content_extraction" and text_length < 40:
        score -= 6
    if operation == "category_tagging" and text_length < 30:
        score -= 5

    profile = _fallback_operation_profile(operation)
    comment = (
        f"{profile['comment_prefix']}文件包含 {line_count} 行、{text_length} 个字符，"
        f"已应用 {rule_count} 条规则。"
    )
    if custom_instruction:
        comment += f" 自定义说明: {custom_instruction[:80]}"

    operation_result = profile["operation_result"]
    modified_content = _fallback_modified_content(
        filename=filename,
        operation=operation,
        score=score,
        comment=comment,
        operation_result=operation_result,
        content=content,
    )
    score_basis = f"本地规则根据{profile['basis']}给出 {score} 的结果值。"
    deduction_reasons = _fallback_issue_text(operation, score)
    file_changes = profile["file_changes"]

    return {
        "score": max(0, min(100, score)),
        "comment": comment,
        "operation_result": operation_result,
        "score_basis": score_basis,
        "deduction_reasons": deduction_reasons,
        "file_changes": file_changes,
        "public_reasoning_process": (
            f"已按本地规则识别 {filename}，执行{profile['label']}；"
            f"{score_basis}{deduction_reasons}{file_changes}"
        ),
        "modified_content": modified_content,
    }


def _fallback_operation_profile(operation: str) -> dict[str, str]:
    return {
        "code_review": {
            "label": "代码批改",
            "comment_prefix": "本地代码批改完成。",
            "operation_result": "生成代码质量建议与评分。",
            "basis": "内容长度、行数、代码提示词和可用规则数量",
            "file_changes": "在文件开头追加代码批改结果注释，保留原始正文。",
        },
        "text_analysis": {
            "label": "文本分析",
            "comment_prefix": "本地文本分析完成。",
            "operation_result": "生成文本摘要、结构观察、关键词和主要发现。",
            "basis": "文本长度、行数、可分析内容量和可用规则数量",
            "file_changes": "输出文件保存文本分析摘要、关键观察和原文摘录，不按代码改动展示。",
        },
        "content_extraction": {
            "label": "内容提取",
            "comment_prefix": "本地内容提取完成。",
            "operation_result": "提取文本中的关键信息、事实、数字和字段。",
            "basis": "文本长度、可识别字段数量、事实密度和可用规则数量",
            "file_changes": "输出文件保存提取结果和原文摘录，不按代码改动展示。",
        },
        "format_check": {
            "label": "格式检查",
            "comment_prefix": "本地格式检查完成。",
            "operation_result": "完成格式规范、字段完整性和异常内容检查。",
            "basis": "行数、换行情况、字段完整性线索和可用规则数量",
            "file_changes": "输出文件保存格式检查结论、异常提示和原文摘录，不按代码改动展示。",
        },
        "category_tagging": {
            "label": "分类标签",
            "comment_prefix": "本地分类标签完成。",
            "operation_result": "完成文本分类并生成候选标签。",
            "basis": "文本长度、主题线索、标签可判定性和可用规则数量",
            "file_changes": "输出文件保存分类标签、依据和原文摘录，不按代码改动展示。",
        },
        "custom": {
            "label": "自定义处理",
            "comment_prefix": "本地自定义处理完成。",
            "operation_result": "完成自定义批处理操作。",
            "basis": "内容长度、规则数量和自定义要求匹配情况",
            "file_changes": "输出文件保存自定义处理结果和原文摘录。",
        },
    }.get(operation, {
        "label": "通用处理",
        "comment_prefix": "本地处理完成。",
        "operation_result": "完成通用批处理操作。",
        "basis": "内容长度、行数、操作类型和可用规则数量",
        "file_changes": "输出文件保存处理结果和原文摘录。",
    })


def _fallback_issue_text(operation: str, score: int) -> str:
    if score >= 90:
        return {
            "code_review": "未发现明显扣分点。",
            "text_analysis": "未发现明显文本分析遗漏。",
            "content_extraction": "未发现明显遗漏风险。",
            "format_check": "未发现明显格式异常。",
            "category_tagging": "未发现明显不确定因素。",
            "custom": "未发现明显注意事项。",
        }.get(operation, "未发现明显问题。")

    return {
        "code_review": "本地规则发现代码质量或可读性存在可改进点。",
        "text_analysis": "本地规则发现文本较短或信息密度有限，分析结论需要人工抽查。",
        "content_extraction": "本地规则发现内容量有限，可能存在关键信息遗漏风险。",
        "format_check": "本地规则发现格式规范或字段完整性可能存在异常。",
        "category_tagging": "本地规则发现主题线索有限，分类标签可能存在不确定性。",
        "custom": "本地规则发现自定义要求的命中证据有限。",
    }.get(operation, "本地规则发现内容完整度、格式或任务匹配度存在不足。")


def _fallback_modified_content(
    *,
    filename: str,
    operation: str,
    score: int,
    comment: str,
    operation_result: str,
    content: str,
) -> str:
    if operation == "code_review":
        return f"<!-- Code Review Result: {operation_result} Score: {score} -->\n{content}"

    label = _fallback_operation_profile(operation)["label"]
    excerpt = content.strip()
    if len(excerpt) > 1200:
        excerpt = f"{excerpt[:1200]}\n..."
    return "\n".join([
        f"# {label}结果",
        "",
        f"- 文件: {filename}",
        f"- 结果值: {score}",
        f"- 摘要: {comment}",
        f"- 结果: {operation_result}",
        "",
        "## 原文摘录",
        excerpt or "原文件没有可读取的文本内容。",
        "",
    ])
