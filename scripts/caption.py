"""投稿キャプションを作る。"""
from __future__ import annotations

import re

from scrape import Job
from textfmt import salary_parts, short_location, truncate

BASE_TAGS = ["#医師求人", "#医師転職", "#美容医療", "#美容医師", "#BMCL"]
LICENSE = "有料職業紹介事業許可番号：13-ユ-315883"


def _tag(s: str) -> str:
    s = re.sub(r"[\s・／/（）()、,]", "", s)
    return f"#{s}" if s else ""


def build_caption(job: Job) -> str:
    sal = salary_parts(job.salary_label, job.salary_main)
    loc = short_location(job)
    head = " ".join(x for x in [loc, job.department, job.employment] if x)

    lines = [
        f"【{head}】",
        job.title,
        "",
        f"■ 給与：{sal['unit']} {sal['amount']}" if sal["numeric"] else f"■ 給与：{sal['amount']}",
    ]
    if job.salary_note:
        lines.append(f"　{truncate(job.salary_note, 80)}")
    if job.hours:
        lines.append(f"■ 勤務時間：{truncate(job.hours, 80)}")
    if job.work:
        lines.append(f"■ 仕事内容：{truncate(job.work, 160)}")
    place = loc + (f"（{job.access}）" if job.access else "")
    lines.append(f"■ 勤務地：{place}")
    lines += [
        "",
        "詳しい条件・ご相談は、プロフィールのリンクからお気軽にどうぞ。",
        "BMCLは美容医師専門の転職支援サービスです。ご相談は無料・匿名でも可能です。",
        "",
        f"求人ID：{job.job_id}",
        f"求人ページ：{job.url}",
        LICENSE,
        "",
    ]

    tags = list(BASE_TAGS)
    for t in [_tag(job.department), _tag(f"{job.department}求人") if job.department else "",
              _tag(f"{job.prefecture}医師求人") if job.prefecture else "",
              "#非常勤医師" if job.employment == "非常勤" else "#常勤医師" if job.employment == "常勤" else ""]:
        if t and t not in tags:
            tags.append(t)
    lines.append(" ".join(tags))

    caption = "\n".join(lines)
    return caption[:2200]  # Instagram のキャプション上限
