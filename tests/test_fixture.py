"""一覧ページの模型（tests/fixture_jobs.html）で取得〜画像化を確認する。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from browser import launch  # noqa: E402
from caption import build_caption  # noqa: E402
from main import pick_next  # noqa: E402
from render import render_image  # noqa: E402
from scrape import EXTRACT_JS, parse_raw  # noqa: E402


def load_fixture(browser):
    page = browser.new_page()
    page.set_content((ROOT / "tests" / "fixture_jobs.html").read_text(encoding="utf-8"))
    raws = page.evaluate(EXTRACT_JS)
    page.close()
    return [j for j in (parse_raw(r) for r in raws) if j]


def test_fixture(render=False):
    with launch() as browser:
        jobs = load_fixture(browser)
        assert len(jobs) == 8
        j = jobs[0]
        assert j.job_id == "J37841111"
        assert j.department == "美容皮膚科" and j.employment == "常勤" and j.location == "東京都 港区"
        assert j.salary_main == "年収 1,800万円 〜 3,000万円"
        assert j.access.startswith("最寄り駅")
        assert j.url == "https://bmcl.jp/jobs/bm_Z0YGlahd7xGtKTIM"
        # 内容が同じ重複掲載は指紋が一致する
        assert jobs[4].fingerprint == jobs[5].fingerprint
        # 除外キーワード（看護師向け等）は選ばれない
        posted = [{"job_id": x.job_id, "fingerprint": x.fingerprint} for x in jobs[:6]]
        nxt = pick_next(jobs, posted, {"exclude_keywords": ["看護業務", "ナース統括"]})
        assert nxt.job_id == "R93657712"
        if render:
            out = ROOT / "out" / "fixture"
            for job in jobs:
                render_image(browser, job, out / f"{job.job_id}.jpg")
                (out / f"{job.job_id}.txt").write_text(build_caption(job), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    test_fixture(render="--render" in sys.argv)
