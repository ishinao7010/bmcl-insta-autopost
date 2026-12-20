"""Playwright の Chromium を起動する小さなヘルパー。"""
from __future__ import annotations

import os
from contextlib import contextmanager

from playwright.sync_api import sync_playwright


@contextmanager
def launch():
    # CHROME_PATH があればそのブラウザを使う（ローカル検証用）。
    # GitHub Actions では playwright install した Chromium を使う。
    exe = os.environ.get("CHROME_PATH") or None
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        try:
            yield browser
        finally:
            browser.close()
