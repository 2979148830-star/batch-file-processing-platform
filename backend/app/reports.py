from __future__ import annotations

import html
import json
import zipfile
from pathlib import Path

from .models import TaskSummary


REPORT_LABELS = {
    "code_review": {"score": "分数", "comment": "评语", "result": "批改结果"},
    "text_analysis": {"score": "分析质量", "comment": "摘要", "result": "分析结果"},
    "content_extraction": {"score": "提取完整度", "comment": "提取摘要", "result": "提取结果"},
    "format_check": {"score": "规范度", "comment": "检查结论", "result": "检查结果"},
    "category_tagging": {"score": "置信度", "comment": "分类摘要", "result": "分类 / 标签"},
    "custom": {"score": "完成度", "comment": "简要说明", "result": "处理结果"},
}


def _report_labels(task: TaskSummary) -> dict[str, str]:
    return REPORT_LABELS.get(task.operation, REPORT_LABELS["custom"])


def write_json_report(task: TaskSummary, report_dir: Path) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / "report.json"
    path.write_text(json.dumps(task.public_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_html_report(task: TaskSummary, report_dir: Path) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    labels = _report_labels(task)
    rows = []
    for item in task.results:
        rows.append(
            "<tr>"
            f"<td>{html.escape(item.relative_path)}</td>"
            f"<td>{html.escape(item.status)}</td>"
            f"<td>{'' if item.score is None else item.score}</td>"
            f"<td>{html.escape(item.comment)}</td>"
            f"<td>{html.escape(item.operation_result)}</td>"
            "</tr>"
        )

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>批处理报告 {html.escape(task.task_id)}</title>
  <style>
    body {{ font-family: Arial, "Microsoft YaHei", sans-serif; margin: 32px; color: #17213a; }}
    h1 {{ margin-bottom: 8px; }}
    .meta {{ color: #5f6f8b; margin-bottom: 24px; }}
    .summary {{ display: grid; grid-template-columns: repeat(4, minmax(120px, 1fr)); gap: 12px; margin: 24px 0; }}
    .summary div {{ background: #f4f7fd; border: 1px solid #e4eaf4; border-radius: 8px; padding: 12px; }}
    .summary strong {{ display: block; font-size: 22px; margin-top: 4px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid #e4eaf4; text-align: left; }}
    th {{ background: #f4f7fd; }}
  </style>
</head>
<body>
  <h1>批处理报告</h1>
  <div class="meta">任务 ID: {html.escape(task.task_id)} | 操作: {html.escape(task.operation_label)} | 状态: {html.escape(task.status)} | 进度: {task.progress_percent}%</div>
  <div class="summary">
    <div>文件总数<strong>{task.total_files}</strong></div>
    <div>已完成<strong>{task.processed_files}</strong></div>
    <div>失败<strong>{task.failed_files}</strong></div>
    <div>规则<strong>{html.escape(task.rule_name)}</strong></div>
  </div>
  <table>
    <thead><tr><th>文件</th><th>状态</th><th>{html.escape(labels["score"])}</th><th>{html.escape(labels["comment"])}</th><th>{html.escape(labels["result"])}</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</body>
</html>"""
    path = report_dir / "report.html"
    path.write_text(page, encoding="utf-8")
    return path


def write_pdf_report(task: TaskSummary, report_dir: Path) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    labels = _report_labels(task)
    path = report_dir / "report.pdf"
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen import canvas

        font_name = "Helvetica"
        for font_path in (
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ):
            if Path(font_path).exists():
                pdfmetrics.registerFont(TTFont("BatchFont", font_path))
                font_name = "BatchFont"
                break

        c = canvas.Canvas(str(path), pagesize=A4)
        width, height = A4
        y = height - 48
        c.setFont(font_name, 16)
        c.drawString(42, y, "批处理报告")
        y -= 28
        c.setFont(font_name, 10)
        c.drawString(42, y, f"任务 ID: {task.task_id}  操作: {task.operation_label}  状态: {task.status}  进度: {task.progress_percent}%")
        y -= 18
        c.drawString(42, y, f"文件总数: {task.total_files}  已完成: {task.processed_files}  失败: {task.failed_files}  规则: {task.rule_name}")
        y -= 24

        for item in task.results:
            if y < 80:
                c.showPage()
                c.setFont(font_name, 10)
                y = height - 48
            line = f"{item.relative_path} | {item.status} | {labels['score']}: {item.score if item.score is not None else '-'}"
            c.drawString(42, y, line[:110])
            y -= 15
            c.drawString(58, y, (item.comment or item.operation_result)[:100])
            y -= 20

        c.save()
    except Exception:
        # Minimal fallback PDF if reportlab is unavailable.
        content = f"BT /F1 18 Tf 50 780 Td (Batch Processing Report {task.task_id}) Tj ET"
        path.write_bytes(
            b"%PDF-1.4\n1 0 obj<<>>endobj\n"
            b"2 0 obj<< /Type /Page /Parent 3 0 R /Contents 4 0 R >>endobj\n"
            b"3 0 obj<< /Type /Pages /Kids [2 0 R] /Count 1 >>endobj\n"
            + f"4 0 obj<< /Length {len(content)} >>stream\n{content}\nendstream endobj\n".encode("utf-8")
            + b"5 0 obj<< /Type /Catalog /Pages 3 0 R >>endobj\n"
            b"trailer<< /Root 5 0 R >>\n%%EOF"
        )
    return path


def write_all_reports(task: TaskSummary, report_dir: Path) -> dict[str, Path]:
    return {
        "json": write_json_report(task, report_dir),
        "html": write_html_report(task, report_dir),
        "pdf": write_pdf_report(task, report_dir),
    }


def zip_outputs(task_dir: Path, destination: Path) -> Path:
    output_dir = task_dir / "output"
    report_dir = task_dir / "reports"
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder in (output_dir, report_dir):
            if not folder.exists():
                continue
            for file_path in folder.rglob("*"):
                if file_path.is_file():
                    archive.write(file_path, file_path.relative_to(task_dir))
    return destination
