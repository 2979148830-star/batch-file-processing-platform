from __future__ import annotations

from pathlib import Path, PurePosixPath


def sanitize_relative_path(raw_path: str) -> Path:
    """Return a safe relative path and reject traversal attempts."""

    normalized = raw_path.replace("\\", "/").strip()
    candidate = PurePosixPath(normalized)
    parts = [part for part in candidate.parts if part not in ("", ".")]
    if not parts:
        raise ValueError("文件路径为空")
    if any(part == ".." for part in parts):
        raise ValueError(f"非法路径: {raw_path}")
    if any(":" in part for part in parts):
        raise ValueError(f"非法路径: {raw_path}")
    return Path(*parts)


def safe_join(base: Path, relative_path: str | Path) -> Path:
    rel = sanitize_relative_path(str(relative_path))
    target = (base / rel).resolve()
    base_resolved = base.resolve()
    if base_resolved != target and base_resolved not in target.parents:
        raise ValueError(f"路径超出工作目录: {relative_path}")
    return target
