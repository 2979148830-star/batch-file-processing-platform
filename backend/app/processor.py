from __future__ import annotations

import asyncio
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile

from .ai_client import build_process_record_prompt, build_prompt, call_ai
from .models import FileResult, TaskConfig, TaskWorkEvent
from .reports import write_all_reports
from .security import safe_join, sanitize_relative_path
from .settings import (
    MAX_UPLOAD_BYTES,
    MAX_ZIP_MEMBER_BYTES,
    MAX_ZIP_TOTAL_BYTES,
    READ_TEXT_LIMIT,
    TASKS_DIR,
)
from .task_store import store


TEXT_EXTENSIONS = {
    ".txt", ".md", ".json", ".csv", ".tsv", ".py", ".js", ".ts", ".vue", ".java",
    ".cpp", ".c", ".h", ".hpp", ".cs", ".go", ".rs", ".php", ".rb", ".html",
    ".css", ".xml", ".yaml", ".yml", ".sql", ".ini", ".toml", ".sh", ".ps1",
}
MAX_WORK_EVENTS = 120


@dataclass
class PendingReprocessRequest:
    file_id: str
    config: TaskConfig


_pending_reprocess_requests: dict[str, list[PendingReprocessRequest]] = {}
_pending_reprocess_lock = asyncio.Lock()


async def save_uploads(task_id: str, uploads: list[UploadFile], relative_paths: list[str]) -> list[Path]:
    input_dir = TASKS_DIR / task_id / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    seen_targets: set[Path] = set()

    for index, upload in enumerate(uploads):
        rel = relative_paths[index] if index < len(relative_paths) else upload.filename or f"file_{index}"
        try:
            target = safe_join(input_dir, rel)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if target in seen_targets:
            raise HTTPException(status_code=400, detail=f"上传文件路径重复: {rel}")
        seen_targets.add(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        written = 0
        with target.open("wb") as file_out:
            while chunk := await upload.read(1024 * 1024):
                written += len(chunk)
                if written > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail=f"文件过大: {rel}")
                file_out.write(chunk)
        saved.append(target)

    return saved


def extract_archives(saved_files: list[Path], task_id: str) -> list[str]:
    errors: list[str] = []
    extract_root = TASKS_DIR / task_id / "input" / "_extracted"
    for file_path in saved_files:
        if file_path.suffix.lower() != ".zip":
            continue
        target_dir = extract_root / file_path.stem
        target_dir.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(file_path) as archive:
                total_uncompressed = 0
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    if member.file_size > MAX_ZIP_MEMBER_BYTES:
                        raise ValueError(f"ZIP 内文件过大: {member.filename}")
                    total_uncompressed += member.file_size
                    if total_uncompressed > MAX_ZIP_TOTAL_BYTES:
                        raise ValueError("ZIP 解压后总体积过大")
                    safe_member = sanitize_relative_path(member.filename)
                    target = (target_dir / safe_member).resolve()
                    if target_dir.resolve() not in target.parents:
                        raise ValueError(f"ZIP 内存在非法路径: {member.filename}")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(member) as source, target.open("wb") as dest:
                        shutil.copyfileobj(source, dest)
        except Exception as exc:
            errors.append(f"{file_path.name}: {exc}")
    return errors


def discover_files(task_id: str) -> list[Path]:
    input_dir = TASKS_DIR / task_id / "input"
    files = [
        path
        for path in input_dir.rglob("*")
        if path.is_file() and not path.name.startswith(".") and path.suffix.lower() != ".zip"
    ]
    return sorted(files)


def read_file_for_prompt(path: Path) -> tuple[str, bool]:
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        return f"[二进制或暂不直接解析的文件: {path.name}, 大小 {path.stat().st_size} bytes]", False
    raw = path.read_bytes()[:READ_TEXT_LIMIT]
    try:
        return raw.decode("utf-8"), True
    except UnicodeDecodeError:
        return raw.decode("gb18030", errors="replace"), True


def write_processed_file(task_id: str, source_path: Path, content: str, is_text: bool) -> str:
    input_dir = TASKS_DIR / task_id / "input"
    output_dir = TASKS_DIR / task_id / "output"
    relative_path = source_path.relative_to(input_dir)
    if is_text:
        target = output_dir / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    else:
        target = output_dir / f"{relative_path}.processed.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return str(target.relative_to(TASKS_DIR / task_id))


async def initialize_results(task_id: str, files: list[Path]) -> list[FileResult]:
    input_dir = TASKS_DIR / task_id / "input"
    results = [
        FileResult(
            id=str(uuid.uuid4()),
            filename=path.name,
            relative_path=str(path.relative_to(input_dir)).replace("\\", "/"),
        )
        for path in files
    ]
    await store.add_results(task_id, results)
    return results


def _apply_result_stats(task, results: list[FileResult]) -> None:
    task.results = results
    task.total_files = len(results)
    task.processed_files = sum(1 for item in results if item.status == "completed")
    task.failed_files = sum(1 for item in results if item.status == "failed")


def _settle_task_after_result_changes(
    task,
    results: list[FileResult],
    *,
    pending_message: str,
    complete_message: str,
    failed_message: str,
) -> None:
    _apply_result_stats(task, results)
    pending_count = sum(1 for item in results if item.status == "queued")
    processing_count = sum(1 for item in results if item.status == "processing")
    task.current_file = None
    task.pause_requested = False

    if processing_count:
        task.status = "processing"
        task.message = "仍有文件正在处理中。"
        task.completed_at = None
        return

    if pending_count:
        task.status = "queued"
        task.message = pending_message
        task.completed_at = None
        return

    task.status = "completed" if task.failed_files == 0 else "failed"
    task.message = complete_message if task.failed_files == 0 else failed_message
    task.completed_at = datetime.now(timezone.utc).isoformat()


async def process_task(task_id: str, config: TaskConfig) -> None:
    task_dir = TASKS_DIR / task_id
    input_dir = task_dir / "input"
    report_dir = task_dir / "reports"

    await store.update(task_id, lambda task: setattr(task, "status", "processing"))
    await _append_work_event(
        task_id,
        title="任务开始",
        detail="已进入 AI 批处理流程，准备按文件顺序逐个处理。",
        status="running",
        phase="system",
    )

    files = discover_files(task_id)
    results = await initialize_results(task_id, files)

    if not files:
        await store.update(
            task_id,
            lambda task: (
                setattr(task, "status", "failed"),
                setattr(task, "message", "没有可处理的文件"),
                setattr(task, "current_file", None),
            ),
        )
        await _append_work_event(
            task_id,
            title="任务失败",
            detail="没有发现可处理的文件。",
            status="failed",
            phase="system",
        )
        return

    await _append_work_event(
        task_id,
        title="文件已就绪",
        detail=f"共发现 {len(files)} 个文件，接下来会一个一个交给 AI 处理。",
        status="info",
        phase="system",
    )

    result_by_path = {result.relative_path: result for result in results}

    for index, path in enumerate(files, start=1):
        await _wait_if_paused(task_id, next_label=f"第 {index} 个文件")

        rel = str(path.relative_to(input_dir)).replace("\\", "/")
        result = result_by_path[rel]
        result.status = "processing"

        await _flush_results(task_id, results)
        await store.update(
            task_id,
            lambda task, rel=rel, index=index, total=len(files): (
                setattr(task, "current_file", rel),
                setattr(task, "message", f"正在逐个处理文件 ({index}/{total}): {rel}"),
            ),
        )
        await _append_work_event(
            task_id,
            title=f"开始处理第 {index} 个文件",
            detail=f"当前文件: {rel}",
            status="running",
            phase="execution",
            file_path=rel,
        )

        try:
            content, is_text = read_file_for_prompt(path)
            await _append_work_event(
                task_id,
                title="AI 分析准备",
                detail=_build_reasoning_summary(rel, config.operation, is_text, config.custom_instruction),
                status="info",
                phase="execution",
                file_path=rel,
            )

            prompt = build_prompt(
                filename=rel,
                operation=config.operation,
                content=content,
                scoring_standard=config.scoring_standard,
                custom_instruction=config.custom_instruction,
            )

            await _wait_if_paused(task_id, next_label=f"发送 {rel} 给 AI")

            await _append_work_event(
                task_id,
                title="发送给 AI",
                detail=f"已构造提示词，正在请求模型 {config.ai.model or '未命名模型'}。",
                status="running",
                phase="execution",
                file_path=rel,
            )

            ai_payload: dict[str, Any] | None = None
            ai_error: str | None = None
            try:
                ai_payload = await call_ai(config.ai, prompt)
                if ai_payload is not None:
                    await _append_work_event(
                        task_id,
                        title="AI 返回结果",
                        detail="模型响应已收到，开始整理输出内容。",
                        status="completed",
                        phase="execution",
                        file_path=rel,
                    )
                else:
                    ai_error = "未填写 API Key，AI 调用未发起。"
                    await _append_work_event(
                        task_id,
                        title="AI 未调用",
                        detail=f"{ai_error}该文件会计入失败任务。",
                        status="failed",
                        phase="execution",
                        file_path=rel,
                    )
            except Exception as exc:
                ai_error = str(exc)
                await _append_work_event(
                    task_id,
                    title="AI 调用失败",
                    detail=f"{exc}，该文件会计入失败任务。",
                    status="failed",
                    phase="execution",
                    file_path=rel,
                )

            await _wait_if_paused(task_id, next_label=f"整理 {rel} 的处理结果")

            if ai_payload is None:
                failure_reason = ai_error or "AI 未返回可处理结果。"
                result.status = "failed"
                result.score = None
                result.error = failure_reason
                result.comment = f"AI 未成功处理，已计入失败任务：{failure_reason}"
                result.operation_result = failure_reason
                result.output_path = None
                await _append_work_event(
                    task_id,
                    title="文件处理失败",
                    detail="没有成功取得 AI 处理结果，未生成输出文件。",
                    status="failed",
                    phase="execution",
                    file_path=rel,
                )
                continue

            payload = ai_payload
            modified_content = str(payload.get("modified_content") or content)
            result.score = _coerce_score(payload.get("score"))
            result.comment = result.comment or str(payload.get("comment") or "处理完成")
            result.operation_result = str(payload.get("operation_result") or "处理完成")
            result.output_path = write_processed_file(task_id, path, modified_content, is_text)
            result.status = "completed"
            process_record = await _build_or_request_process_record(
                config=config,
                filename=rel,
                is_text=is_text,
                payload=payload,
                original_content=content,
                modified_content=modified_content,
                output_path=result.output_path,
            )
            await _append_work_event(
                task_id,
                title="AI 真实处理过程",
                detail=process_record,
                status="info",
                phase="thinking",
                file_path=rel,
            )

            await _append_work_event(
                task_id,
                title="文件处理完成",
                detail=f"输出已生成: {result.output_path}",
                status="completed",
                phase="execution",
                file_path=rel,
            )
        except Exception as exc:
            result.status = "failed"
            result.error = str(exc)
            result.comment = "文件处理失败"
            result.operation_result = str(exc)
            result.reprocess_requested = False
            await _append_work_event(
                task_id,
                title="文件处理失败",
                detail=str(exc),
                status="failed",
                phase="execution",
                file_path=rel,
            )
        finally:
            await _flush_results(task_id, results)
            await _wait_if_paused(task_id, next_label="执行排队的重新处理")
            await _run_pending_reprocesses(task_id)

    await _wait_if_paused(task_id, next_label="生成报告")
    await _run_pending_reprocesses(task_id)

    await _append_work_event(
        task_id,
        title="开始生成报告",
        detail="所有文件已经处理完成，正在写入 JSON / HTML / PDF 报告。",
        status="running",
        phase="execution",
    )

    def finalize(task):
        task.processed_files = sum(1 for item in results if item.status == "completed")
        task.failed_files = sum(1 for item in results if item.status == "failed")
        task.status = "completed" if task.failed_files == 0 else "failed"
        task.message = "批处理完成" if task.failed_files == 0 else "批处理完成，部分文件 AI 调用失败"
        task.current_file = None
        task.completed_at = datetime.now(timezone.utc).isoformat()

    await store.update(task_id, finalize)
    latest = await store.get(task_id)
    if latest:
        write_all_reports(latest, report_dir)

    await _append_work_event(
        task_id,
        title="报告生成完成",
        detail="任务已结束，可在页面下载处理结果和报告。",
        status="completed",
        phase="system",
    )


async def _flush_results(task_id: str, results: list[FileResult]) -> None:
    def apply(task):
        _apply_result_stats(task, results)

    await store.update(task_id, apply)


async def clear_task_file_result(task_id: str, file_id: str) -> None:
    task = await store.get(task_id)
    if not task:
        raise ValueError("任务不存在。")
    if task.status in {"processing", "paused"} or task.pause_requested:
        raise ValueError("任务处理进行中，暂不能删除单个结果。")

    result = next((item for item in task.results if item.id == file_id), None)
    if not result:
        raise ValueError("文件结果不存在。")
    if result.status == "processing":
        raise ValueError("该文件正在处理中，暂不能删除结果。")

    if result.output_path:
        try:
            output_path = safe_join(TASKS_DIR / task_id, result.output_path)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc
        if output_path.exists() and output_path.is_file():
            output_path.unlink()

    rel = result.relative_path
    result.status = "queued"
    result.score = None
    result.comment = ""
    result.operation_result = ""
    result.output_path = None
    result.error = None

    await _flush_results(task_id, task.results)
    await store.update(
        task_id,
        lambda summary: _settle_task_after_result_changes(
            summary,
            task.results,
            pending_message=f"已删除 {rel} 的处理结果，可重新处理。",
            complete_message="文件结果已更新。",
            failed_message="文件结果已更新，仍有失败文件。",
        ),
    )
    await _append_work_event(
        task_id,
        title="文件结果已删除",
        detail=f"已清空 {rel} 的处理结果和输出文件，可重新处理该文件。",
        status="info",
        phase="system",
        file_path=rel,
    )

    latest = await store.get(task_id)
    if latest:
        write_all_reports(latest, TASKS_DIR / task_id / "reports")


async def request_reprocess_task_file_result(task_id: str, file_id: str, config: TaskConfig):
    task = await store.get(task_id)
    if not task:
        raise ValueError("任务不存在。")

    result = next((item for item in task.results if item.id == file_id), None)
    if not result:
        raise ValueError("文件结果不存在。")
    if result.reprocess_requested:
        return task

    task_is_busy = task.status in {"processing", "paused"} or task.pause_requested
    if task_is_busy:
        if result.status == "queued" and result.score is None and not result.output_path and not result.error:
            raise ValueError("该文件还未完成首次处理，暂不能加入重新处理队列。")

        async with _pending_reprocess_lock:
            queue = _pending_reprocess_requests.setdefault(task_id, [])
            if not any(item.file_id == file_id for item in queue):
                queue.append(PendingReprocessRequest(file_id=file_id, config=config))

        result.reprocess_requested = True
        await _flush_results(task_id, task.results)
        await _append_work_event(
            task_id,
            title="已加入重新处理队列",
            detail=f"{result.relative_path} 会在当前正在处理的文件完成后自动重新处理。",
            status="info",
            phase="system",
            file_path=result.relative_path,
        )
        latest = await store.get(task_id)
        return latest or task

    await reprocess_task_file_result(task_id, file_id, config)
    latest = await store.get(task_id)
    return latest or task


async def reprocess_task_file_result(task_id: str, file_id: str, config: TaskConfig) -> None:
    task = await store.get(task_id)
    if not task:
        raise ValueError("任务不存在。")
    if task.status in {"processing", "paused"} or task.pause_requested:
        raise ValueError("任务处理进行中，暂不能立即重新处理单个文件，请加入重新处理队列。")

    result = next((item for item in task.results if item.id == file_id), None)
    if not result:
        raise ValueError("文件结果不存在。")

    await _execute_reprocess_file(
        task_id=task_id,
        result=result,
        results=task.results,
        config=config,
        settle_after=True,
        queued=False,
    )


async def _run_pending_reprocesses(task_id: str) -> None:
    while True:
        async with _pending_reprocess_lock:
            queue = _pending_reprocess_requests.get(task_id, [])
            request = queue.pop(0) if queue else None
            if not queue:
                _pending_reprocess_requests.pop(task_id, None)
        if request is None:
            return

        task = await store.get(task_id)
        if not task:
            return
        result = next((item for item in task.results if item.id == request.file_id), None)
        if not result:
            continue

        try:
            await _execute_reprocess_file(
                task_id=task_id,
                result=result,
                results=task.results,
                config=request.config,
                settle_after=False,
                queued=True,
            )
        except Exception as exc:
            result.reprocess_requested = False
            result.status = "failed"
            result.error = str(exc)
            result.comment = "排队重新处理失败"
            result.operation_result = str(exc)
            await _flush_results(task_id, task.results)
            await _append_work_event(
                task_id,
                title="排队重新处理失败",
                detail=str(exc),
                status="failed",
                phase="system",
                file_path=result.relative_path,
            )


async def _execute_reprocess_file(
    *,
    task_id: str,
    result: FileResult,
    results: list[FileResult],
    config: TaskConfig,
    settle_after: bool,
    queued: bool,
) -> None:
    task = await store.get(task_id)
    if not task:
        raise ValueError("任务不存在。")

    task_dir = TASKS_DIR / task_id
    input_dir = task_dir / "input"
    report_dir = task_dir / "reports"
    rel = result.relative_path
    try:
        source_path = safe_join(input_dir, rel)
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    if not source_path.exists() or not source_path.is_file():
        raise ValueError("源文件不存在，无法重新处理。")

    if result.output_path:
        try:
            output_path = safe_join(task_dir, result.output_path)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc
        if output_path.exists() and output_path.is_file():
            output_path.unlink()

    result.status = "processing"
    result.reprocess_requested = False
    result.score = None
    result.comment = ""
    result.operation_result = ""
    result.output_path = None
    result.error = None

    await _flush_results(task_id, task.results)
    await store.update(
        task_id,
        lambda summary: (
            setattr(summary, "status", "processing"),
            setattr(summary, "current_file", rel),
            setattr(summary, "message", f"正在执行排队的重新处理: {rel}" if queued else f"正在重新处理: {rel}"),
            setattr(summary, "completed_at", None),
            setattr(summary, "pause_requested", False if not queued else summary.pause_requested),
        ),
    )
    await _append_work_event(
        task_id,
        title="开始排队重新处理文件" if queued else "开始重新处理文件",
        detail=f"当前文件已完成，开始按队列重新处理 {rel}。" if queued else f"将使用当前页面配置重新处理 {rel}。",
        status="running",
        phase="execution",
        file_path=rel,
    )

    try:
        content, is_text = read_file_for_prompt(source_path)
        await _append_work_event(
            task_id,
            title="AI 分析准备",
            detail=_build_reasoning_summary(rel, config.operation, is_text, config.custom_instruction),
            status="info",
            phase="execution",
            file_path=rel,
        )

        prompt = build_prompt(
            filename=rel,
            operation=config.operation,
            content=content,
            scoring_standard=config.scoring_standard,
            custom_instruction=config.custom_instruction,
        )

        await _append_work_event(
            task_id,
            title="发送给 AI",
            detail=f"已构造提示词，正在请求模型 {config.ai.model or '未命名模型'}。",
            status="running",
            phase="execution",
            file_path=rel,
        )

        ai_payload: dict[str, Any] | None = None
        ai_error: str | None = None
        try:
            ai_payload = await call_ai(config.ai, prompt)
            if ai_payload is not None:
                await _append_work_event(
                    task_id,
                    title="AI 返回结果",
                    detail="模型响应已收到，开始整理输出内容。",
                    status="completed",
                    phase="execution",
                    file_path=rel,
                )
            else:
                ai_error = "未填写 API Key，AI 调用未发起。"
                await _append_work_event(
                    task_id,
                    title="AI 未调用",
                    detail=f"{ai_error}该文件会计入失败任务。",
                    status="failed",
                    phase="execution",
                    file_path=rel,
                )
        except Exception as exc:
            ai_error = str(exc)
            await _append_work_event(
                task_id,
                title="AI 调用失败",
                detail=f"{exc}，该文件会计入失败任务。",
                status="failed",
                phase="execution",
                file_path=rel,
            )

        if ai_payload is None:
            failure_reason = ai_error or "AI 未返回可处理结果。"
            result.status = "failed"
            result.score = None
            result.error = failure_reason
            result.comment = f"AI 未成功处理，已计入失败任务：{failure_reason}"
            result.operation_result = failure_reason
            result.output_path = None
            result.reprocess_requested = False
            await _append_work_event(
                task_id,
                title="文件处理失败",
                detail="没有成功取得 AI 处理结果，未生成输出文件。",
                status="failed",
                phase="execution",
                file_path=rel,
            )
        else:
            payload = ai_payload
            modified_content = str(payload.get("modified_content") or content)
            result.score = _coerce_score(payload.get("score"))
            result.comment = str(payload.get("comment") or "处理完成")
            result.operation_result = str(payload.get("operation_result") or "处理完成")
            result.output_path = write_processed_file(task_id, source_path, modified_content, is_text)
            result.status = "completed"
            result.error = None
            result.reprocess_requested = False
            process_record = await _build_or_request_process_record(
                config=config,
                filename=rel,
                is_text=is_text,
                payload=payload,
                original_content=content,
                modified_content=modified_content,
                output_path=result.output_path,
            )
            await _append_work_event(
                task_id,
                title="AI 真实处理过程",
                detail=process_record,
                status="info",
                phase="thinking",
                file_path=rel,
            )

            await _append_work_event(
                task_id,
                title="文件处理完成",
                detail=f"输出已生成: {result.output_path}",
                status="completed",
                phase="execution",
                file_path=rel,
            )
    except Exception as exc:
        result.status = "failed"
        result.error = str(exc)
        result.comment = "文件处理失败"
        result.operation_result = str(exc)
        result.output_path = None
        result.reprocess_requested = False
        await _append_work_event(
            task_id,
            title="文件处理失败",
            detail=str(exc),
            status="failed",
            phase="execution",
            file_path=rel,
        )
    finally:
        await _flush_results(task_id, results)

    if settle_after:
        await store.update(
            task_id,
            lambda summary: _settle_task_after_result_changes(
                summary,
                results,
                pending_message=f"已完成 {rel} 的重新处理，仍有文件待处理。",
                complete_message="重新处理完成。",
                failed_message="重新处理完成，但仍有失败文件。",
            ),
        )
    else:
        await store.update(
            task_id,
            lambda summary: (
                _apply_result_stats(summary, results),
                setattr(summary, "status", "processing"),
                setattr(summary, "current_file", None),
                setattr(summary, "message", f"已完成 {rel} 的排队重新处理，继续处理后续文件。"),
            ),
        )

    await _append_work_event(
        task_id,
        title="排队重新处理结束" if queued else "重新处理结束",
        detail=f"{rel} 的排队重新处理已结束，接下来继续原处理队列。" if queued else f"{rel} 的重新处理已结束，结果和报告已刷新。",
        status="completed" if result.status == "completed" else "failed",
        phase="system",
        file_path=rel,
    )

    latest = await store.get(task_id)
    if latest:
        write_all_reports(latest, report_dir)


async def _append_work_event(
    task_id: str,
    *,
    title: str,
    detail: str,
    status: str,
    phase: str = "execution",
    file_path: str | None = None,
) -> None:
    event = TaskWorkEvent(
        title=title,
        detail=detail,
        status=status,
        phase=phase,
        file_path=file_path,
    )

    def apply(task):
        task.work_events.append(event)
        if len(task.work_events) > MAX_WORK_EVENTS:
            task.work_events = task.work_events[-MAX_WORK_EVENTS:]

    await store.update(task_id, apply)


async def _wait_if_paused(task_id: str, *, next_label: str) -> None:
    pause_event_written = False

    while True:
        task = await store.get(task_id)
        if not task or not task.pause_requested:
            break

        if not pause_event_written:
            await store.update(
                task_id,
                lambda item: (
                    setattr(item, "status", "paused"),
                    setattr(item, "message", f"处理已暂停，将在继续后处理: {next_label}"),
                ),
            )
            await _append_work_event(
                task_id,
                title="处理已暂停",
                detail=f"暂停点: {next_label}。当前 AI 请求不会被强制中断，任务会在安全节点停住。",
                status="paused",
                phase="system",
            )
            pause_event_written = True

        await asyncio.sleep(0.8)

    if pause_event_written:
        await store.update(
            task_id,
            lambda item: (
                setattr(item, "status", "processing"),
                setattr(item, "message", f"处理已继续，正在处理: {next_label}"),
            ),
        )
        await _append_work_event(
            task_id,
            title="处理已继续",
            detail=f"继续执行: {next_label}。",
            status="running",
            phase="system",
        )


async def _build_or_request_process_record(
    *,
    config: TaskConfig,
    filename: str,
    is_text: bool,
    payload: dict[str, Any],
    original_content: str,
    modified_content: str,
    output_path: str | None,
) -> str:
    score = _coerce_score(payload.get("score"))
    comment = str(payload.get("comment") or "")
    operation_result = str(payload.get("operation_result") or "")
    score_basis = _first_non_empty_text(payload, "score_basis", "scoring_basis", "grading_basis")
    deduction_reasons = _first_non_empty_text(
        payload,
        "deduction_reasons",
        "deduction_reason",
        "deductions",
        "penalty_reasons",
    )
    file_changes = _first_non_empty_text(
        payload,
        "file_changes",
        "change_summary",
        "changes",
        "modifications",
    ) or _summarize_content_changes(original_content, modified_content)

    review_payload: dict[str, Any] = {}
    try:
        prompt = build_process_record_prompt(
            filename=filename,
            operation=config.operation,
            score=score,
            comment=comment,
            operation_result=operation_result,
            score_basis=score_basis,
            deduction_reasons=deduction_reasons,
            file_changes=file_changes,
            output_path=output_path,
        )
        ai_review_payload = await call_ai(config.ai, prompt)
        if ai_review_payload:
            review_payload = ai_review_payload
    except Exception:
        review_payload = {}

    merged_payload = {**payload}
    for key in ("public_reasoning_process", "score_basis", "deduction_reasons", "file_changes"):
        value = review_payload.get(key)
        if str(value or "").strip():
            merged_payload[key] = value

    return _build_ai_process_detail(
        filename=filename,
        operation=config.operation,
        is_text=is_text,
        custom_instruction=config.custom_instruction,
        payload=merged_payload,
        original_content=original_content,
        modified_content=modified_content,
        output_path=output_path,
    )


def _build_reasoning_summary(
    filename: str,
    operation: str,
    is_text: bool,
    custom_instruction: str,
) -> str:
    operation_focus = {
        "text_analysis": "先理解文本结构与主要内容，再输出摘要、关键发现和分析结论。",
        "content_extraction": "先定位文本中的实体、事实、数字和关键结论，再提取成清晰结果。",
        "code_review": "先检查代码结构、可读性和潜在问题，再给出评分、评语和修改结果。",
        "format_check": "先核对格式一致性、字段完整性和异常内容，再输出检查结论。",
        "category_tagging": "先判断文本主题、类型和关键特征，再给出分类与标签。",
        "custom": "按自定义批处理逻辑识别目标、组织判断依据并输出结构化结果。",
    }.get(operation, "按当前批处理逻辑组织判断依据并输出结构化结果。")
    content_type = "可直接读取的文本内容" if is_text else "非文本文件的元信息与文件说明"
    instruction = _summarize_custom_instruction(custom_instruction)
    if instruction:
        return (
            f"已识别 {filename}，将基于{content_type}处理。{operation_focus} "
            f"自定义要求: {instruction} 下一步会把规则发送给 AI，并在返回后记录处理复盘。"
        )
    return f"已识别 {filename}，将基于{content_type}处理。{operation_focus} 下一步会把这些规则发送给 AI，并在返回后记录处理复盘。"


def _build_ai_process_detail(
    *,
    filename: str,
    operation: str,
    is_text: bool,
    custom_instruction: str,
    payload: dict[str, Any],
    original_content: str,
    modified_content: str,
    output_path: str | None,
) -> str:
    explicit_process = _first_non_empty_text(
        payload,
        "public_reasoning_process",
        "process_detail",
        "processing_record",
        "operation_review",
    )
    operation_label = {
        "text_analysis": "文本分析",
        "content_extraction": "内容提取",
        "code_review": "代码批改",
        "format_check": "格式检查",
        "category_tagging": "分类标签",
        "custom": "自定义处理",
    }.get(operation, operation)
    content_type = "文本内容" if is_text else "文件元信息/说明"
    score = _coerce_score(payload.get("score"))
    comment = str(payload.get("comment") or "AI 未返回单独评语。")
    operation_result = str(payload.get("operation_result") or "AI 未返回单独操作结果。")
    instruction = _summarize_custom_instruction(custom_instruction) or "无额外自定义要求。"
    score_basis = _first_non_empty_text(payload, "score_basis", "scoring_basis", "grading_basis")
    deduction_reasons = _first_non_empty_text(
        payload,
        "deduction_reasons",
        "deduction_reason",
        "deductions",
        "penalty_reasons",
    )
    file_changes = _first_non_empty_text(
        payload,
        "file_changes",
        "change_summary",
        "changes",
        "modifications",
    )
    if not score_basis:
        score_basis = comment or _default_score_basis(operation)
    if not deduction_reasons:
        deduction_reasons = _default_issue_text(operation, score, comment)
    if not file_changes:
        file_changes = _summarize_output_effect(operation, original_content, modified_content)

    if operation != "code_review":
        return _build_non_code_process_detail(
            filename=filename,
            operation=operation,
            operation_label=operation_label,
            content_type=content_type,
            score=score,
            comment=comment,
            operation_result=operation_result,
            explicit_process=explicit_process,
            instruction=instruction,
            score_basis=score_basis,
            deduction_reasons=deduction_reasons,
            file_changes=file_changes,
            output_path=output_path,
        )

    lines = [
        f"1. 文件识别: 当前处理对象为 {filename}，按「{operation_label}」任务处理，输入依据为{content_type}。",
        f"2. 规则匹配: 已结合页面配置的批处理规则和自定义要求。自定义要求: {instruction}",
        f"3. 评分结果: AI 给出的最终分数为 {score if score is not None else '未给出'}。",
        f"4. 给分依据: {score_basis}",
        f"5. 扣分原因: {deduction_reasons}",
        f"6. 操作复盘: {explicit_process or operation_result}",
        f"7. 文件改动: {file_changes}",
        f"8. 输出记录: 已把处理后的内容写入 {output_path or '输出文件'}，并同步到文件级结果、报告和下载内容。",
    ]
    return "\n".join(lines)


def _build_non_code_process_detail(
    *,
    filename: str,
    operation: str,
    operation_label: str,
    content_type: str,
    score: int | None,
    comment: str,
    operation_result: str,
    explicit_process: str,
    instruction: str,
    score_basis: str,
    deduction_reasons: str,
    file_changes: str,
    output_path: str | None,
) -> str:
    profile = {
        "text_analysis": {
            "scope_label": "分析范围",
            "score_label": "分析完成度",
            "basis_label": "分析依据",
            "issue_label": "文本不足",
            "process_label": "主题与主要发现",
            "output_label": "输出说明",
        },
        "content_extraction": {
            "scope_label": "提取范围",
            "score_label": "提取完整度",
            "basis_label": "提取依据",
            "issue_label": "遗漏风险",
            "process_label": "字段与事实提取",
            "output_label": "输出说明",
        },
        "format_check": {
            "scope_label": "检查范围",
            "score_label": "格式规范度",
            "basis_label": "检查依据",
            "issue_label": "异常项",
            "process_label": "命中规则与检查结论",
            "output_label": "修正建议 / 输出说明",
        },
        "category_tagging": {
            "scope_label": "分类范围",
            "score_label": "分类置信度",
            "basis_label": "分类依据",
            "issue_label": "不确定因素",
            "process_label": "分类与标签结果",
            "output_label": "输出说明",
        },
        "custom": {
            "scope_label": "处理范围",
            "score_label": "完成度",
            "basis_label": "处理依据",
            "issue_label": "注意事项",
            "process_label": "处理结论",
            "output_label": "输出说明",
        },
    }.get(operation, {
        "scope_label": "处理范围",
        "score_label": "完成度",
        "basis_label": "处理依据",
        "issue_label": "注意事项",
        "process_label": "处理结论",
        "output_label": "输出说明",
    })
    issue_text = deduction_reasons or _default_issue_text(operation, score, comment)
    process_text = _non_code_process_text(
        explicit_process=explicit_process,
        operation_result=operation_result,
        comment=comment,
    )
    return "\n".join([
        f"1. 文件识别: 当前处理对象为 {filename}，按「{operation_label}」任务处理，输入依据为{content_type}。",
        f"2. {profile['scope_label']}: 已结合页面配置的批处理规则和自定义要求。自定义要求: {instruction}",
        f"3. {profile['score_label']}: AI 给出的结果值为 {score if score is not None else '未给出'}。",
        f"4. {profile['basis_label']}: {score_basis}",
        f"5. {profile['process_label']}: {process_text}",
        f"6. {profile['issue_label']}: {issue_text}",
        f"7. {profile['output_label']}: {file_changes}",
        f"8. 输出记录: 已把处理结果写入 {output_path or '输出文件'}，并同步到文件级结果、报告和下载内容。",
    ])


def _default_score_basis(operation: str) -> str:
    return {
        "text_analysis": "根据主题覆盖、结构识别、关键信息完整度和结论清晰度综合判断。",
        "content_extraction": "根据关键字段、事实、实体和结论的覆盖完整度综合判断。",
        "format_check": "根据格式规则命中情况、字段完整性和异常数量综合判断。",
        "category_tagging": "根据文本特征、标签匹配度和分类确定性综合判断。",
        "custom": "根据自定义规则命中情况、证据充分度和输出完整性综合判断。",
    }.get(operation, "根据当前任务规则、内容证据和输出完整性综合判断。")


def _default_issue_text(operation: str, score: int | None, comment: str) -> str:
    if operation == "code_review":
        return "无扣分。" if score == 100 else (comment or "未保留单独的扣分原因，请以批改结果为准。")

    if score == 100:
        return {
            "text_analysis": "未发现明显文本分析遗漏。",
            "content_extraction": "未发现明显遗漏风险。",
            "format_check": "未发现明显格式异常。",
            "category_tagging": "未发现明显不确定因素。",
            "custom": "未发现明显注意事项。",
        }.get(operation, "未发现明显问题。")

    return comment or {
        "text_analysis": "存在主题覆盖、结构识别或结论完整度方面的不足。",
        "content_extraction": "存在字段、事实或关键结论遗漏的风险。",
        "format_check": "存在格式规范、字段完整性或异常内容方面的问题。",
        "category_tagging": "存在标签匹配或分类确定性不足。",
        "custom": "存在自定义规则命中或输出完整性方面的注意事项。",
    }.get(operation, "存在需要关注的问题。")


def _summarize_output_effect(operation: str, original_content: str, modified_content: str) -> str:
    if operation == "code_review":
        return _summarize_content_changes(original_content, modified_content)

    if original_content == modified_content:
        return "AI 未改动文件正文，输出文件保留原内容；本次分析、检查或提取结论已写入结果字段和报告。"

    original_lines = original_content.splitlines()
    modified_lines = modified_content.splitlines()
    line_delta = len(modified_lines) - len(original_lines)
    char_delta = len(modified_content) - len(original_content)
    return (
        "AI 返回了可保存的处理结果内容；"
        f"输出文件行数变化 {line_delta:+d} 行，字符数变化 {char_delta:+d}，具体内容以输出文件为准。"
    )


def _non_code_process_text(*, explicit_process: str, operation_result: str, comment: str) -> str:
    if explicit_process and not _looks_like_code_review_process(explicit_process):
        return explicit_process
    return operation_result or comment or explicit_process or "AI 已完成该文件的处理。"


def _looks_like_code_review_process(text: str) -> bool:
    markers = ("给分依据", "扣分原因", "文件改动", "代码批改", "批改复盘")
    return sum(1 for marker in markers if marker in text) >= 2


def _summarize_custom_instruction(custom_instruction: str) -> str:
    text = _strip_uploaded_rule_sections(custom_instruction).strip()
    has_rule_file = "[上传的批处理逻辑文件" in custom_instruction
    if has_rule_file and text:
        return f"{text}；另已读取上传的批处理逻辑文件，过程面板不展示文件全文。"
    if has_rule_file:
        return "已读取上传的批处理逻辑文件，过程面板不展示文件全文。"
    return text


def _strip_uploaded_rule_sections(text: str) -> str:
    if not text:
        return ""
    marker = "[上传的批处理逻辑文件"
    index = text.find(marker)
    if index < 0:
        return text
    return text[:index].rstrip()


def _summarize_content_changes(original_content: str, modified_content: str) -> str:
    if original_content == modified_content:
        return "AI 未改动文件正文，输出文件保留原内容。"

    original_lines = original_content.splitlines()
    modified_lines = modified_content.splitlines()
    line_delta = len(modified_lines) - len(original_lines)
    char_delta = len(modified_content) - len(original_content)
    line_delta_text = f"{line_delta:+d}"
    char_delta_text = f"{char_delta:+d}"
    changed_samples = _content_change_samples(original_lines, modified_lines)
    sample_text = f" 主要变化: {'；'.join(changed_samples)}。" if changed_samples else ""
    return (
        "AI 返回了修改后的文件内容；"
        f"行数 {len(original_lines)} -> {len(modified_lines)}（{line_delta_text} 行），"
        f"字符数变化 {char_delta_text}。{sample_text}具体改动以输出文件为准。"
    )


def _content_change_samples(original_lines: list[str], modified_lines: list[str]) -> list[str]:
    samples: list[str] = []
    max_len = max(len(original_lines), len(modified_lines))
    for index in range(max_len):
        before = original_lines[index] if index < len(original_lines) else ""
        after = modified_lines[index] if index < len(modified_lines) else ""
        if before == after:
            continue
        samples.append(
            f"第 {index + 1} 行由“{_shorten_change_line(before)}”改为“{_shorten_change_line(after)}”"
        )
        if len(samples) >= 3:
            break
    return samples


def _shorten_change_line(value: str, limit: int = 80) -> str:
    text = " ".join(value.strip().split())
    if not text:
        return "空行"
    if len(text) <= limit:
        return text
    return f"{text[:limit - 1]}…"


def _first_non_empty_text(payload: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, list):
            text = "\n".join(str(item).strip() for item in value if str(item).strip())
        elif isinstance(value, dict):
            text = "\n".join(f"{item_key}: {item_value}" for item_key, item_value in value.items())
        else:
            text = str(value or "").strip()
        if text:
            return text
    return ""


def _coerce_score(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return max(0, min(100, int(float(value))))
    except (TypeError, ValueError):
        return None
