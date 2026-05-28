from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field


TaskStatus = Literal["queued", "processing", "paused", "completed", "failed"]
FileStatus = Literal["queued", "processing", "completed", "failed"]
OperationType = Literal[
    "text_analysis",
    "content_extraction",
    "code_review",
    "format_check",
    "category_tagging",
    "custom",
]
APIStyle = Literal["openai", "anthropic", "azure-openai"]
WorkEventStatus = Literal["info", "running", "paused", "completed", "failed"]
WorkEventPhase = Literal["thinking", "execution", "system"]


class AIRequestConfig(BaseModel):
    provider: str = "DeepSeek"
    api_url: str = "https://api.deepseek.com"
    model: str = "deepseek-v4-pro"
    api_style: APIStyle = "openai"
    api_version: str | None = None
    api_key: str | None = Field(default=None, repr=False)
    extra_headers: dict[str, str] = Field(default_factory=dict, repr=False)


class TaskConfig(BaseModel):
    operation: OperationType = "text_analysis"
    custom_instruction: str = ""
    scoring_standard: dict[str, Any] = Field(default_factory=dict)
    ai: AIRequestConfig = Field(default_factory=AIRequestConfig)


class FileResult(BaseModel):
    id: str
    filename: str
    relative_path: str
    status: FileStatus = "queued"
    reprocess_requested: bool = False
    score: int | None = None
    comment: str = ""
    operation_result: str = ""
    output_path: str | None = None
    error: str | None = None


class TaskWorkEvent(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    title: str
    detail: str = ""
    status: WorkEventStatus = "info"
    phase: WorkEventPhase = "execution"
    file_path: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TaskSummary(BaseModel):
    task_id: str
    status: TaskStatus = "queued"
    operation: OperationType = "text_analysis"
    operation_label: str = "文本分析"
    rule_name: str = "未命名规则"
    ai_provider: str = "DeepSeek"
    ai_model: str = "deepseek-v4-pro"
    ai_api_url: str = ""
    current_file: str | None = None
    pause_requested: bool = False
    total_files: int = 0
    processed_files: int = 0
    failed_files: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str | None = None
    message: str = "任务已创建"
    archive_errors: list[str] = Field(default_factory=list)
    results: list[FileResult] = Field(default_factory=list)
    work_events: list[TaskWorkEvent] = Field(default_factory=list)

    @property
    def progress_percent(self) -> int:
        if self.total_files == 0:
            return 0
        done = self.processed_files + self.failed_files
        return round(done / self.total_files * 100)

    def public_dict(self) -> dict[str, Any]:
        data = self.model_dump()
        data["progress_percent"] = self.progress_percent
        return data

    def list_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status,
            "operation": self.operation,
            "operation_label": self.operation_label,
            "rule_name": self.rule_name,
            "ai_provider": self.ai_provider,
            "ai_model": self.ai_model,
            "pause_requested": self.pause_requested,
            "total_files": self.total_files,
            "processed_files": self.processed_files,
            "failed_files": self.failed_files,
            "progress_percent": self.progress_percent,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "completed_at": self.completed_at,
            "message": self.message,
        }


OPERATIONS: dict[str, str] = {
    "text_analysis": "文本分析",
    "content_extraction": "内容提取",
    "code_review": "代码批改",
    "format_check": "格式检查",
    "category_tagging": "分类标签",
    "custom": "自定义操作",
}
