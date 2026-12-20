"""BMCL 求人 → Instagram 自動投稿のエントリーポイント。

使い方:
  python scripts/main.py prepare            # 次に投稿する求人を選び、画像とキャプションを作る
  python scripts/main.py publish --image-url URL   # prepare で作ったものを投稿し、記録する
  python scripts/main.py preview [--count N] [--job-id ID]  # 投稿せずに画像だけ作る（確認用）
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from browser import launch  # noqa: E402
from caption import build_caption  # noqa: E402
from render import render_image  # noqa: E402
from scrape import Job, fetch_jobs  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POSTED = ROOT / "data" / "posted.json"
NEXT = ROOT / "out" / "next.json"
IMAGES = ROOT / "images"
PREVIEW = ROOT / "out" / "preview"
CONFIG = ROOT / "config.json"
JST = timezone(timedelta(hours=9))


def load_posted() -> list[dict]:
    if POSTED.exists():
        return json.loads(POSTED.read_text(encoding="utf-8"))
    return []


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}


def set_output(**kv) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"{k}={v}\n")


def pick_next(jobs: list[Job], posted: list[dict], config: dict) -> Job | None:
    """一覧の上（新しい順）から、まだ投稿していない求人を1件選ぶ。"""
    done_ids = {p["job_id"] for p in posted}
    done_fp = {p.get("fingerprint") for p in posted}
    excludes = config.get("exclude_keywords", [])
    for job in jobs:
        if job.job_id in done_ids or job.fingerprint in done_fp:
            continue
        text = f"{job.title} {job.work}"
        if any(k in text for k in excludes):
            continue
        return job
    return None


def cmd_prepare(_args) -> None:
    posted = load_posted()
    with launch() as browser:
        jobs = fetch_jobs(browser)
        print(f"一覧から {len(jobs)} 件取得、投稿済み {len(posted)} 件")
        if not jobs:
            raise SystemExit("求人を1件も取得できませんでした。サイトの構造が変わった可能性があります。")
        job = pick_next(jobs, posted, load_config())
        if job is None:
            print("未投稿の求人はありません。")
            set_output(has_job="false")
            return
        img = render_image(browser, job, IMAGES / f"{job.job_id}.jpg")

    caption = build_caption(job)
    NEXT.parent.mkdir(parents=True, exist_ok=True)
    NEXT.write_text(json.dumps({"job": job.to_dict(), "caption": caption,
                                "image": str(img.relative_to(ROOT))}, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    (IMAGES / f"{job.job_id}.txt").write_text(caption, encoding="utf-8")
    print(f"次の投稿: {job.job_id} {job.title}\n---\n{caption}\n---")
    set_output(has_job="true", job_id=job.job_id, image=str(img.relative_to(ROOT)))


def cmd_publish(args) -> None:
    from instagram import publish_image

    nxt = json.loads(NEXT.read_text(encoding="utf-8"))
    job = nxt["job"]
    alt = f"{job['location']}の{job['department']}（{job['employment']}）医師求人。{job['title']}"
    media_id, permalink = publish_image(args.image_url, nxt["caption"], alt_text=alt[:1000])

    posted = load_posted()
    posted.append({
        "job_id": job["job_id"],
        "fingerprint": job["fingerprint"],
        "title": job["title"],
        "media_id": media_id,
        "permalink": permalink,
        "posted_at": datetime.now(JST).isoformat(timespec="seconds"),
    })
    POSTED.parent.mkdir(parents=True, exist_ok=True)
    POSTED.write_text(json.dumps(posted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"投稿しました: {job['job_id']} → {permalink or media_id}")
    set_output(media_id=media_id, permalink=permalink)


def cmd_preview(args) -> None:
    with launch() as browser:
        jobs = fetch_jobs(browser)
        if args.job_id:
            jobs = [j for j in jobs if j.job_id in args.job_id]
        else:
            jobs = jobs[: args.count]
        PREVIEW.mkdir(parents=True, exist_ok=True)
        for job in jobs:
            render_image(browser, job, PREVIEW / f"{job.job_id}.jpg")
            (PREVIEW / f"{job.job_id}.txt").write_text(build_caption(job), encoding="utf-8")
            print(f"作成: out/preview/{job.job_id}.jpg  {job.title}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    p = sub.add_parser("publish")
    p.add_argument("--image-url", required=True)
    v = sub.add_parser("preview")
    v.add_argument("--count", type=int, default=5)
    v.add_argument("--job-id", nargs="*")
    args = ap.parse_args()
    {"prepare": cmd_prepare, "publish": cmd_publish, "preview": cmd_preview}[args.cmd](args)


if __name__ == "__main__":
    main()
