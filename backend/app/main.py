from __future__ import annotations

import json
import uuid
from collections.abc import Mapping
from io import BytesIO
from pathlib import Path
from typing import Any
import zipfile
import xml.etree.ElementTree as ET

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .ai_client import test_ai_connection
from .models import AIRequestConfig, OPERATIONS, APIStyle, OperationType, TaskConfig, TaskSummary, TaskWorkEvent
from .processor import (
    clear_task_file_result,
    extract_archives,
    process_task,
    request_reprocess_task_file_result,
    save_uploads,
)
from .reports import write_all_reports, zip_outputs
from .security import safe_join
from .settings import ALLOWED_ORIGINS, TASKS_DIR, ensure_runtime_dirs
from .task_store import store


ensure_runtime_dirs()

RULE_FILE_MAX_BYTES = 3 * 1024 * 1024
RULE_FILE_TEXT_LIMIT = 20000
RULE_FILE_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".pdf",
    ".doc",
    ".docx",
    ".rtf",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
}

def _provider_preset(
    value: str,
    *,
    label: str | None = None,
    api_url: str = "",
    api_style: APIStyle = "openai",
    api_version: str = "",
    model: str = "",
    description: str | None = None,
    api_url_placeholder: str | None = None,
    model_placeholder: str | None = None,
    api_key_placeholder: str = "按该提供商要求填写 API Key",
) -> dict[str, Any]:
    display_name = label or value
    resolved_api_url = api_url or ("" if value == "Custom Provider" else (api_url_placeholder or "https://your-provider.example.com/v1"))
    return {
        "value": value,
        "label": display_name,
        "api_url": resolved_api_url,
        "api_style": api_style,
        "api_version": api_version,
        "model": model,
        "description": description or f"{display_name} 提供商预设，可按实际账号信息调整 API URL、模型和请求格式。",
        "api_url_placeholder": api_url_placeholder or resolved_api_url or "https://your-provider.example.com/v1",
        "model_placeholder": model_placeholder or model or "your-model-name",
        "api_key_placeholder": api_key_placeholder,
    }


PROVIDER_PRESETS: list[dict[str, Any]] = [
    _provider_preset(
        "DeepSeek",
        api_url="https://api.deepseek.com",
        model="deepseek-v4-pro",
        description="DeepSeek 官方 OpenAI 兼容接口，作为默认提供商使用。",
        api_url_placeholder="https://api.deepseek.com",
        model_placeholder="deepseek-v4-pro",
        api_key_placeholder="sk-...",
    ),
    _provider_preset(
        "Custom Provider",
        label="自定义配置",
        description="自定义配置需手动填写所有必要字段，适合未列出的兼容接口。",
        api_key_placeholder="按你的服务要求填写",
    ),
    _provider_preset(
        "Claude Official",
        api_url="https://api.anthropic.com",
        api_style="anthropic",
        model="claude-3-5-sonnet-latest",
        description="Claude Official 官方 Anthropic Messages 接口。",
        api_url_placeholder="https://api.anthropic.com",
        model_placeholder="claude-3-5-sonnet-latest",
        api_key_placeholder="sk-ant-...",
    ),
    _provider_preset(
        "Tongyi Qianwen",
        label="千问",
        api_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="qwen3.6-plus",
        description="阿里云百炼通义千问 OpenAI 兼容接口，可按需要切换其他 qwen 模型。",
        api_url_placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_placeholder="qwen3.6-plus",
        api_key_placeholder="填写阿里云百炼 API Key",
    ),
    _provider_preset("胜算云"),
    _provider_preset("ModelScope", api_url_placeholder="https://api-inference.modelscope.cn/v1"),
    _provider_preset("AiHubMix", api_url_placeholder="https://aihubmix.com/v1"),
    _provider_preset("SiliconFlow", api_url_placeholder="https://api.siliconflow.cn/v1"),
    _provider_preset("SiliconFlow en", api_url_placeholder="https://api.siliconflow.cn/v1"),
    _provider_preset("DMXAPI", api_url_placeholder="https://www.dmxapi.com/v1"),
    _provider_preset("优云智算"),
    _provider_preset(
        "OpenRouter",
        api_url="https://openrouter.ai/api/v1",
        model="openai/gpt-4o-mini",
        description="OpenRouter 模型聚合路由，按 OpenAI 兼容格式调用。",
        api_url_placeholder="https://openrouter.ai/api/v1",
        model_placeholder="openai/gpt-4o-mini",
        api_key_placeholder="sk-or-...",
    ),
    _provider_preset("TheRouter", api_url_placeholder="https://api.therouter.ai/v1"),
    _provider_preset("Novita AI", api_url_placeholder="https://api.novita.ai/v3/openai"),
    _provider_preset("Nvidia", api_url_placeholder="https://integrate.api.nvidia.com/v1"),
    _provider_preset("PIPELLM"),
    _provider_preset("Gemini Native", api_url_placeholder="https://generativelanguage.googleapis.com/v1beta/openai"),
    _provider_preset("PackyCode"),
    _provider_preset("Cubence"),
    _provider_preset("AIGoCode"),
    _provider_preset("RightCode"),
    _provider_preset("AICodeMirror"),
    _provider_preset("AICoding"),
    _provider_preset("CrazyRouter"),
    _provider_preset("SSSAiCode"),
    _provider_preset("Micu"),
    _provider_preset("CTok.ai"),
    _provider_preset("DDSHub"),
    _provider_preset("E-FlowCode"),
    _provider_preset("LionCCAPI"),
    _provider_preset("GitHub Copilot"),
    _provider_preset("Codex"),
    _provider_preset("LemonData"),
    _provider_preset(
        "Zhipu GLM",
        api_url_placeholder="https://open.bigmodel.cn/api/paas/v4",
        model_placeholder="glm-4-plus",
        api_key_placeholder="填写智谱 API Key",
    ),
    _provider_preset(
        "Zhipu GLM en",
        api_url_placeholder="https://open.bigmodel.cn/api/paas/v4",
        model_placeholder="glm-4-plus",
        api_key_placeholder="填写智谱 API Key",
    ),
    _provider_preset("Bailian", api_url_placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1"),
    _provider_preset("Bailian For Coding", api_url_placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1"),
    _provider_preset("Kimi", api_url_placeholder="https://api.moonshot.cn/v1"),
    _provider_preset("Kimi For Coding", api_url_placeholder="https://api.moonshot.cn/v1"),
    _provider_preset("StepFun", api_url_placeholder="https://api.stepfun.com/v1"),
    _provider_preset("StepFun en", api_url_placeholder="https://api.stepfun.com/v1"),
    _provider_preset("KAT-Coder"),
    _provider_preset("Longcat"),
    _provider_preset("MiniMax", api_url_placeholder="https://api.minimax.chat/v1"),
    _provider_preset("MiniMax en", api_url_placeholder="https://api.minimax.chat/v1"),
    _provider_preset("DouBaoSeed", api_url_placeholder="https://ark.cn-beijing.volces.com/api/v3"),
    _provider_preset("BaiLing"),
    _provider_preset("Xiaomi MiMo"),
    _provider_preset(
        "AWS Bedrock (AKSK)",
        description="AWS Bedrock AKSK 预设仅展示供应商；当前后端不实现 AWS 签名协议，请接入兼容网关后填写 URL。",
    ),
    _provider_preset(
        "AWS Bedrock (API Key)",
        description="AWS Bedrock API Key 预设仅展示供应商；当前后端不实现 AWS 原生协议，请接入兼容网关后填写 URL。",
    ),
]

API_STYLE_OPTIONS: list[dict[str, str]] = [
    {"value": "openai", "label": "OpenAI / Chat Completions"},
    {"value": "anthropic", "label": "Anthropic / Messages"},
    {"value": "azure-openai", "label": "Azure OpenAI"},
]

DEFAULT_AI_CONFIG: dict[str, Any] = {
    "provider": "DeepSeek",
    "api_url": "https://api.deepseek.com",
    "api_style": "openai",
    "api_version": "",
    "model": "deepseek-v4-pro",
    "extra_headers": {},
}


app = FastAPI(
    title="通用批量文件处理系统",
    version="0.2.0",
    description="Upload files, process them asynchronously, call AI providers, and export JSON/HTML/PDF reports.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/config")
async def get_config() -> dict[str, Any]:
    return {
        "operations": [{"value": value, "label": label} for value, label in OPERATIONS.items()],
        "providers": PROVIDER_PRESETS,
        "api_styles": API_STYLE_OPTIONS,
        "report_types": ["json", "html", "pdf"],
        "supported_uploads": ["single_file", "multiple_files", "zip_archive", "folder"],
        "default_ai": DEFAULT_AI_CONFIG,
    }


@app.post("/api/ai/test")
async def test_ai(config: AIRequestConfig) -> dict[str, Any]:
    try:
        return await test_ai_connection(config)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI 连通性测试失败: {exc}") from exc


@app.get("/api/tasks")
async def list_tasks(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
    tasks = await store.list(limit=limit)
    return {"items": [task.list_dict() for task in tasks]}


@app.post("/api/tasks")
async def create_task(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    rule_files: list[UploadFile] | None = File(default=None),
    rule_file: UploadFile | None = File(default=None),
    relative_paths: str = Form(default="[]"),
    operation: str = Form(default="text_analysis"),
    custom_instruction: str = Form(default=""),
    scoring_standard: str = Form(default="{}"),
    ai_provider: str = Form(default="DeepSeek"),
    api_url: str = Form(default="https://api.deepseek.com"),
    api_key: str = Form(default=""),
    model: str = Form(default="deepseek-v4-pro"),
    api_style: APIStyle = Form(default="openai"),
    api_version: str = Form(default=""),
    extra_headers: str = Form(default="{}"),
) -> dict[str, str]:
    if not files:
        raise HTTPException(status_code=400, detail="请至少上传一个文件。")

    task_id = uuid.uuid4().hex
    paths = _parse_json_list(relative_paths)
    rules = _parse_json_object(scoring_standard)
    valid_operation = _parse_operation(operation)
    header_map = _parse_header_map(extra_headers)
    uploaded_rule_files = [item for item in (rule_files or []) if item and item.filename]
    if rule_file and rule_file.filename:
        duplicate = any(
            item.filename == rule_file.filename
            and getattr(item, "size", None) == getattr(rule_file, "size", None)
            for item in uploaded_rule_files
        )
        if not duplicate:
            uploaded_rule_files.append(rule_file)

    rule_file_instruction = await _read_rule_files(uploaded_rule_files)
    combined_instruction = _combine_instruction(custom_instruction, rule_file_instruction)

    task_config = TaskConfig(
        operation=valid_operation,
        custom_instruction=combined_instruction,
        scoring_standard=rules,
        ai=AIRequestConfig(
            provider=ai_provider,
            api_url=api_url,
            api_key=api_key or None,
            model=model,
            api_style=api_style,
            api_version=api_version or None,
            extra_headers=header_map,
        ),
    )

    task = TaskSummary(
        task_id=task_id,
        operation=valid_operation,
        operation_label=OPERATIONS[valid_operation],
        rule_name=_rule_name(rules),
        ai_provider=ai_provider,
        ai_model=model,
        ai_api_url=api_url,
        message="文件上传中...",
    )
    await store.create(task)
    saved_files = await save_uploads(task_id, files, paths)
    archive_errors = extract_archives(saved_files, task_id)

    def mark_queued(summary: TaskSummary) -> None:
        summary.status = "queued"
        summary.archive_errors = archive_errors
        if archive_errors:
            summary.message = f"任务已入队，ZIP 解压警告: {'; '.join(archive_errors)}"
        else:
            summary.message = "任务已入队"

    await store.update(task_id, mark_queued)
    background_tasks.add_task(process_task, task_id, task_config)
    return {"task_id": task_id, "status": "queued"}


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str) -> dict[str, Any]:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")
    return task.public_dict()


@app.post("/api/tasks/{task_id}/pause")
async def pause_task(task_id: str) -> dict[str, Any]:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")
    if task.status in {"completed", "failed"}:
        raise HTTPException(status_code=400, detail="已结束的任务不能暂停。")

    def apply(summary: TaskSummary) -> None:
        summary.pause_requested = True
        summary.status = "paused"
        summary.message = "已请求暂停批改，当前文件完成后会停在安全节点。"
        summary.work_events.append(
            TaskWorkEvent(
                title="收到暂停请求",
                detail="用户请求暂停批改。若 AI 正在处理当前文件，会在当前文件完成或到达下一个安全节点后暂停。",
                status="paused",
                phase="system",
            )
        )
        summary.work_events = summary.work_events[-120:]

    updated = await store.update(task_id, apply)
    return updated.public_dict()


@app.post("/api/tasks/{task_id}/resume")
async def resume_task(task_id: str) -> dict[str, Any]:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")
    if task.status in {"completed", "failed"}:
        raise HTTPException(status_code=400, detail="已结束的任务不能继续。")

    def apply(summary: TaskSummary) -> None:
        summary.pause_requested = False
        summary.status = "processing"
        summary.message = "已请求继续批改。"
        summary.work_events.append(
            TaskWorkEvent(
                title="收到继续请求",
                detail="用户请求继续批改，后台会从暂停点接着执行。",
                status="running",
                phase="system",
            )
        )
        summary.work_events = summary.work_events[-120:]

    updated = await store.update(task_id, apply)
    return updated.public_dict()


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str) -> dict[str, str]:
    deleted = await store.delete(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="任务不存在。")
    return {"task_id": task_id, "status": "deleted"}


@app.get("/api/tasks/{task_id}/report/{report_type}")
async def download_report(task_id: str, report_type: str) -> FileResponse:
    if report_type not in {"json", "html", "pdf"}:
        raise HTTPException(status_code=400, detail="报告类型只支持 json/html/pdf。")
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")

    report_dir = TASKS_DIR / task_id / "reports"
    paths = write_all_reports(task, report_dir)
    path = paths[report_type]
    media_type = {
        "json": "application/json",
        "html": "text/html",
        "pdf": "application/pdf",
    }[report_type]
    return FileResponse(path, media_type=media_type, filename=path.name)


@app.get("/api/tasks/{task_id}/files/{file_id}/download")
async def download_processed_file(task_id: str, file_id: str) -> FileResponse:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")

    result = next((item for item in task.results if item.id == file_id), None)
    if not result or not result.output_path:
        raise HTTPException(status_code=404, detail="输出文件不存在。")

    task_dir = TASKS_DIR / task_id
    try:
        output_path = safe_join(task_dir, result.output_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not output_path.exists() or not output_path.is_file():
        raise HTTPException(status_code=404, detail="输出文件不存在。")

    return FileResponse(output_path, filename=output_path.name)


@app.post("/api/tasks/{task_id}/files/{file_id}/reprocess")
async def reprocess_single_file(task_id: str, file_id: str, task_config: TaskConfig) -> dict[str, Any]:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")
    try:
        updated = await request_reprocess_task_file_result(task_id, file_id, task_config)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not updated:
        raise HTTPException(status_code=404, detail="任务不存在。")
    return updated.public_dict()


@app.delete("/api/tasks/{task_id}/files/{file_id}/result")
async def delete_single_file_result(task_id: str, file_id: str) -> dict[str, Any]:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")
    try:
        await clear_task_file_result(task_id, file_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    updated = await store.get(task_id)
    if not updated:
        raise HTTPException(status_code=404, detail="任务不存在。")
    return updated.public_dict()


@app.get("/api/tasks/{task_id}/download")
async def download_outputs(task_id: str) -> FileResponse:
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在。")

    task_dir = TASKS_DIR / task_id
    zip_path = task_dir / "batch_outputs.zip"
    zip_outputs(task_dir, zip_path)
    return FileResponse(zip_path, media_type="application/zip", filename=f"{task_id}_outputs.zip")


async def _read_rule_files(rule_files: list[UploadFile]) -> str:
    if not rule_files:
        return ""

    sections: list[str] = []
    for index, rule_file in enumerate(rule_files, start=1):
        section = await _read_single_rule_file(rule_file, index=index, total=len(rule_files))
        if section:
            sections.append(section)
    return "\n\n".join(sections)


async def _read_single_rule_file(rule_file: UploadFile, *, index: int, total: int) -> str:
    filename = Path(rule_file.filename or "").name
    if not filename:
        return ""

    suffix = Path(filename).suffix.lower()
    if suffix not in RULE_FILE_EXTENSIONS:
        allowed = "、".join(sorted(RULE_FILE_EXTENSIONS))
        raise HTTPException(status_code=400, detail=f"批处理逻辑文件类型不支持: {suffix or '无扩展名'}。支持: {allowed}")

    data = await rule_file.read()
    if len(data) > RULE_FILE_MAX_BYTES:
        max_mb = RULE_FILE_MAX_BYTES // (1024 * 1024)
        raise HTTPException(status_code=413, detail=f"批处理逻辑文件不能超过 {max_mb} MB。")

    text = _extract_rule_file_text(filename, data)
    if len(text) > RULE_FILE_TEXT_LIMIT:
        text = f"{text[:RULE_FILE_TEXT_LIMIT]}\n\n[规则文件内容较长，已截断到 {RULE_FILE_TEXT_LIMIT} 字符。]"

    if total > 1:
        return f"[上传的批处理逻辑文件 {index}/{total}]\n文件名: {filename}\n\n{text}"
    return f"[上传的批处理逻辑文件]\n文件名: {filename}\n\n{text}"


def _combine_instruction(text_instruction: str, file_instruction: str) -> str:
    text = text_instruction.strip()
    if text and file_instruction:
        return f"{text}\n\n{file_instruction}"
    return text or file_instruction


def _extract_rule_file_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".docx":
        text = _extract_docx_text(data)
    elif suffix == ".pdf":
        text = _extract_pdf_text(data)
    elif suffix == ".doc":
        text = "已上传 Word .doc 文件。当前运行环境无法直接抽取旧版 .doc 正文，请优先上传 .docx、PDF、TXT 或 Markdown。"
    else:
        text = _decode_text_bytes(data)

    normalized = _normalize_rule_text(text)
    return normalized or "文件已上传，但没有抽取到可读文本。请在上方文本框补充关键批处理要求。"


def _extract_docx_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            document_xml = archive.read("word/document.xml")
    except (KeyError, zipfile.BadZipFile):
        return "Word .docx 文件无法读取，请确认文件未损坏。"

    try:
        root = ET.fromstring(document_xml)
    except ET.ParseError:
        return "Word .docx 正文解析失败，请确认文件内容正常。"

    paragraphs: list[str] = []
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for paragraph in root.iter(f"{namespace}p"):
        chunks = [node.text or "" for node in paragraph.iter(f"{namespace}t")]
        line = "".join(chunks).strip()
        if line:
            paragraphs.append(line)
    if paragraphs:
        return "\n".join(paragraphs)

    chunks = [node.text or "" for node in root.iter() if node.tag.endswith("}t")]
    return "\n".join(chunk.strip() for chunk in chunks if chunk.strip())


def _extract_pdf_text(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "已上传 PDF 文件。当前运行环境未安装 pypdf，无法抽取 PDF 正文；请在文本框补充关键规则，或安装依赖后重启后端。"

    try:
        reader = PdfReader(BytesIO(data))
        pages = []
        for page in reader.pages[:20]:
            pages.append(page.extract_text() or "")
    except Exception as exc:
        return f"PDF 正文解析失败: {exc}"
    return "\n".join(page.strip() for page in pages if page.strip())


def _decode_text_bytes(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _normalize_rule_text(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    compact: list[str] = []
    previous_blank = False
    for line in lines:
        is_blank = not line.strip()
        if is_blank and previous_blank:
            continue
        compact.append(line)
        previous_blank = is_blank
    return "\n".join(compact).strip()


def _parse_json_list(value: str) -> list[str]:
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return []
    return [str(item) for item in data] if isinstance(data, list) else []


def _parse_json_object(value: str) -> dict[str, Any]:
    try:
        data = json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"评分标准 JSON 无效: {exc}") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="评分标准必须是 JSON 对象。")
    return data


def _parse_header_map(value: str) -> dict[str, str]:
    try:
        data = json.loads(value or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"自定义请求头 JSON 无效: {exc}") from exc

    if data in (None, ""):
        return {}
    if not isinstance(data, Mapping):
        raise HTTPException(status_code=400, detail="自定义请求头必须是 JSON 对象。")

    normalized: dict[str, str] = {}
    for key, item in data.items():
        key_text = str(key).strip()
        value_text = str(item).strip()
        if key_text and value_text:
            normalized[key_text] = value_text
    return normalized


def _parse_operation(value: str) -> OperationType:
    if value not in OPERATIONS:
        raise HTTPException(status_code=400, detail=f"不支持的批处理操作: {value}")
    return value  # type: ignore[return-value]


def _rule_name(rules: dict[str, Any]) -> str:
    name = rules.get("name") or rules.get("title") or rules.get("description")
    if isinstance(name, str) and name.strip():
        return name.strip()[:80]
    return "未命名规则"
