from __future__ import annotations

import asyncio
import shutil
from datetime import datetime, timezone
from typing import Callable

from .models import FileResult, TaskSummary
from .settings import TASKS_DIR


class TaskStore:
    """Small in-memory store with JSON persistence for local development."""

    def __init__(self) -> None:
        self._tasks: dict[str, TaskSummary] = {}
        self._lock = asyncio.Lock()

    async def create(self, task: TaskSummary) -> None:
        async with self._lock:
            self._tasks[task.task_id] = task
            await self._persist(task)

    async def get(self, task_id: str) -> TaskSummary | None:
        async with self._lock:
            task = self._tasks.get(task_id)
            if task:
                return task

        task_file = TASKS_DIR / task_id / "task.json"
        if not task_file.exists():
            return None
        task = TaskSummary.model_validate_json(task_file.read_text(encoding="utf-8"))
        async with self._lock:
            self._tasks[task_id] = task
        return task

    async def list(self, limit: int = 50) -> list[TaskSummary]:
        async with self._lock:
            cached = list(self._tasks.values())

        task_files = sorted(TASKS_DIR.glob("*/task.json"), key=lambda path: path.stat().st_mtime, reverse=True)
        for task_file in task_files:
            task_id = task_file.parent.name
            if any(task.task_id == task_id for task in cached):
                continue
            try:
                task = TaskSummary.model_validate_json(task_file.read_text(encoding="utf-8"))
            except Exception:
                continue
            async with self._lock:
                self._tasks[task_id] = task
            cached.append(task)

        return sorted(cached, key=lambda task: task.created_at, reverse=True)[:limit]

    async def update(self, task_id: str, updater: Callable[[TaskSummary], None]) -> TaskSummary:
        async with self._lock:
            task = self._tasks[task_id]
            updater(task)
            task.updated_at = datetime.now(timezone.utc).isoformat()
            await self._persist(task)
            return task

    async def add_results(self, task_id: str, results: list[FileResult]) -> None:
        async with self._lock:
            task = self._tasks[task_id]
            task.results = results
            task.total_files = len(results)
            task.updated_at = datetime.now(timezone.utc).isoformat()
            await self._persist(task)

    async def delete(self, task_id: str) -> bool:
        async with self._lock:
            existed = self._tasks.pop(task_id, None) is not None

        task_dir = TASKS_DIR / task_id
        if task_dir.exists():
            shutil.rmtree(task_dir)
            return True
        return existed

    async def _persist(self, task: TaskSummary) -> None:
        task_dir = TASKS_DIR / task.task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        task_file = task_dir / "task.json"
        task_file.write_text(task.model_dump_json(indent=2), encoding="utf-8")


store = TaskStore()
