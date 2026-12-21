"""求人1件をHTMLテンプレートに流し込み、1080×1350のJPEG画像にする。"""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from scrape import Job
from textfmt import salary_parts, short_hours, short_location, truncate

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
WIDTH, HEIGHT = 1080, 1350

_env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))


def template_vars(job: Job) -> dict:
    sal = salary_parts(job.salary_label, job.salary_main)
    amount = sal["amount"] if sal["numeric"] else truncate(sal["amount"], 10)
    return {
        "job_id": job.job_id,
        "employment": job.employment,
        "department": job.department,
        "location": short_location(job),
        "salary_unit": sal["unit"],
        "salary_amount": amount,
        "title": job.title,
        "hours": job.hours,
        "work": job.work,
        "access": truncate(job.access, 30),
        # 求人一覧と同じ並びで見せるための項目
        "badges": [b for b in ("匿名求人",) if b in job.badges]
                  + (["問い合わせ後に開示"] if "匿名求人" in job.badges else []),
        "meta": " | ".join(x for x in (job.employment, job.department, job.location) if x),
        "salary_label": job.salary_label,
        "salary_main": job.salary_main,
        "salary_note": job.salary_note,
        "place": job.location + (f"｜{job.access}" if job.access else ""),
    }


def render_html(job: Job) -> str:
    return _env.get_template("post.html").render(**template_vars(job))


def render_image(browser, job: Job, out_path: Path) -> Path:
    html = render_html(job)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
    try:
        page.set_content(html, wait_until="networkidle", timeout=60_000)
        page.evaluate("document.fonts.ready")
        page.evaluate("window.fitText()")
        # Instagram の Content Publishing API は JPEG のみ対応
        page.screenshot(path=str(out_path), type="jpeg", quality=92,
                        clip={"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT})
    finally:
        page.close()
    return out_path
