"""Instagram Content Publishing API（Facebook ログイン版）で画像を1枚投稿する。

必要な環境変数:
  IG_USER_ID       … Instagram ビジネスアカウントのID（数字）
  IG_ACCESS_TOKEN  … Facebook ページのアクセストークン（無期限のものを推奨）
  GRAPH_API_VERSION … 省略時 v25.0
"""
from __future__ import annotations

import os
import time

import requests

GRAPH = "https://graph.facebook.com"


class InstagramError(RuntimeError):
    pass


def _ver() -> str:
    return os.environ.get("GRAPH_API_VERSION", "v25.0")


def _call(method: str, path: str, **params) -> dict:
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    url = f"{GRAPH}/{_ver()}/{path}"
    r = requests.request(method, url, data=params if method == "POST" else None,
                         params=params if method == "GET" else None, timeout=60)
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        raise InstagramError(f"{method} {path} failed: {err.get('message') or r.text}")
    return data


def publishing_limit() -> dict:
    ig = os.environ["IG_USER_ID"]
    return _call("GET", f"{ig}/content_publishing_limit", fields="quota_usage,config")


def publish_image(image_url: str, caption: str, alt_text: str = "") -> tuple[str, str]:
    """画像を投稿し、(メディアID, 投稿URL) を返す。"""
    ig = os.environ["IG_USER_ID"]
    params = {"image_url": image_url, "caption": caption}
    if alt_text:
        params["alt_text"] = alt_text
    container = _call("POST", f"{ig}/media", **params)["id"]

    # コンテナの準備完了を待つ（最大5分）
    for _ in range(30):
        status = _call("GET", container, fields="status_code,status").get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise InstagramError(f"container {container} status={status}")
        time.sleep(10)
    else:
        raise InstagramError(f"container {container} not ready after 5 minutes")

    media_id = _call("POST", f"{ig}/media_publish", creation_id=container)["id"]
    try:
        link = _call("GET", media_id, fields="permalink").get("permalink", "")
    except InstagramError:
        link = ""
    return media_id, link
