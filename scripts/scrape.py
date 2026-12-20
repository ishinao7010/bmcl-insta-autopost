"""bmcl.jp/jobs の求人一覧を取得する。

一覧ページを Chromium で開き、各 <article> から求人情報を取り出す。
ページの並び順（新着が上）をそのまま保つ。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field

JOBS_URL = "https://bmcl.jp/jobs"
BASE_URL = "https://bmcl.jp"

# 各 article から生のテキストを取り出す（DOM のクラス名に依存しないように、
# 表示テキストと見出し・リンクの構造だけを使う）
EXTRACT_JS = r"""
() => Array.from(document.querySelectorAll("article")).map(art => {
  const link = art.querySelector('a[href*="/jobs/"]');
  const h = art.querySelector("h1,h2,h3,h4");
  return {
    text: art.innerText || "",
    href: link ? link.getAttribute("href") : "",
    title: h ? h.innerText.trim() : "",
  };
})
"""

LABELS = ("想定年収", "日給", "月給", "時給", "勤務時間", "仕事内容", "勤務地")
STOP_LINES = ("求人詳細を見る", "詳細を見る", "匿名求人概要・募集背景")


def parse_text(text: str) -> dict:
    """article の表示テキスト（innerText）を項目ごとに分ける。

    DOM のクラス名に頼らず、「ラベルの行 → 次のラベルまでが値」という
    見た目の並びだけで読むので、サイトの細かな変更に強い。
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    out: dict = {"fields": {}, "meta": "", "badges": []}
    m = re.search(r"求人ID[:：]\s*([A-Za-z0-9]+)", text)
    out["job_id"] = m.group(1) if m else ""
    for b in ("新着", "匿名求人"):
        if b in lines:
            out["badges"].append(b)
    for ln in lines:
        if "|" in ln and not ln.startswith("求人ID"):
            out["meta"] = ln
            break
    cur = None
    for ln in lines:
        if ln in LABELS and ln not in out["fields"]:
            cur = ln
            out["fields"][cur] = []
            continue
        if any(ln.startswith(s) for s in STOP_LINES):
            cur = None
            continue
        if cur:
            out["fields"][cur].append(ln)
    out["fields"] = {k: "\n".join(v) for k, v in out["fields"].items()}
    return out



@dataclass
class Job:
    job_id: str
    url: str
    title: str
    employment: str  # 常勤 / 非常勤
    department: str  # 美容皮膚科 など
    location: str  # 東京都 港区
    salary_label: str  # 想定年収 / 日給 など（サイト上のラベル）
    salary_main: str  # 給与の1行目
    salary_note: str  # 2行目以降
    hours: str
    work: str
    access: str  # 最寄り駅から徒歩◯分 など
    badges: list[str] = field(default_factory=list)

    @property
    def prefecture(self) -> str:
        m = re.match(r"(東京都|北海道|(?:京都|大阪)府|.{2,3}県)", self.location)
        return m.group(1) if m else ""

    @property
    def fingerprint(self) -> str:
        """内容が同じ求人（IDだけ違う重複掲載）を見分けるための指紋。"""
        key = "|".join([self.title, self.location, self.salary_main, self.hours, self.work])
        return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["prefecture"] = self.prefecture
        d["fingerprint"] = self.fingerprint
        return d


def _clean(s: str) -> str:
    return re.sub(r"[ \t\u3000]+", " ", s or "").strip()


def parse_raw(raw: dict) -> Job | None:
    raw = {**raw, **parse_text(raw.get("text", ""))}
    if not raw.get("job_id"):
        return None
    meta_parts = [_clean(p) for p in raw.get("meta", "").split("|")]
    while len(meta_parts) < 3:
        meta_parts.append("")
    employment, department, location = meta_parts[0], meta_parts[1], " | ".join(meta_parts[2:]).strip(" |")

    fields = raw.get("fields", {})
    salary_label, salary_raw = "", ""
    for lab in ("想定年収", "日給", "月給", "時給"):
        if fields.get(lab):
            salary_label, salary_raw = lab, fields[lab]
            break
    lines = [_clean(x) for x in salary_raw.splitlines() if _clean(x)]
    salary_main = lines[0] if lines else ""
    salary_note = " ".join(lines[1:])

    place = _clean(fields.get("勤務地", ""))
    access = place.split("｜", 1)[1] if "｜" in place else ""

    href = raw.get("href", "")
    url = href if href.startswith("http") else BASE_URL + href

    return Job(
        job_id=raw["job_id"],
        url=url,
        title=_clean(raw.get("title", "")),
        employment=employment,
        department=department,
        location=location,
        salary_label=salary_label,
        salary_main=salary_main,
        salary_note=salary_note,
        hours=_clean(fields.get("勤務時間", "")),
        work=_clean(fields.get("仕事内容", "")),
        access=access,
        badges=list(raw.get("badges", [])),
    )


def fetch_jobs(browser) -> list[Job]:
    page = browser.new_page()
    try:
        page.goto(JOBS_URL, wait_until="networkidle", timeout=60_000)
        page.wait_for_selector("article", timeout=30_000)
        raws = page.evaluate(EXTRACT_JS)
    finally:
        page.close()
    jobs: list[Job] = []
    seen: set[str] = set()
    for raw in raws:
        job = parse_raw(raw)
        if job and job.job_id not in seen:
            seen.add(job.job_id)
            jobs.append(job)
    return jobs


if __name__ == "__main__":
    from browser import launch

    with launch() as browser:
        jobs = fetch_jobs(browser)
    print(json.dumps([j.to_dict() for j in jobs], ensure_ascii=False, indent=2))
    print(f"{len(jobs)} jobs")
