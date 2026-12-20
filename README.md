# BMCL 求人 → Instagram 自動投稿

bmcl.jp/jobs の求人を 1 日 1 件、Instagram のフィード画像（1080×1350）とキャプションにして自動投稿します。
GitHub Actions の無料枠だけで動きます（Claude の利用枠は使いません）。

## 動き
1. 毎日 18:00 JST に GitHub Actions が起動
2. bmcl.jp/jobs の一覧を上（新しい順）から見て、まだ投稿していない求人を 1 件選ぶ
   - 内容がまったく同じ重複掲載（IDだけ違う）はスキップ
   - `config.json` の `exclude_keywords` を含む求人（看護師向け等）はスキップ
3. `templates/post.html` に流し込んで JPEG 画像を作り、キャプションを作る
4. 画像をこのリポジトリの `images/` に置き、その公開 URL を Instagram に渡して投稿
5. 投稿した求人 ID を `data/posted.json` に記録（次回以降は選ばれない）

新しい求人が増えると一覧の一番上に来るので、新着が優先され、そのあと既存の求人を新しい順に消化します。

## ファイル
| パス | 役割 |
|---|---|
| `scripts/scrape.py` | 求人一覧の取得 |
| `templates/post.html` | 画像のデザイン（HTML/CSS） |
| `scripts/render.py` | テンプレート → JPEG |
| `scripts/caption.py` | キャプションとハッシュタグ |
| `scripts/instagram.py` | Instagram Content Publishing API |
| `scripts/main.py` | 全体の流れ（prepare / publish / preview） |
| `.github/workflows/post.yml` | 毎日の自動実行 |
| `data/posted.json` | 投稿済みの記録 |
| `config.json` | 除外キーワード |

## 設定
初期設定の手順は [docs/SETUP.md](docs/SETUP.md) を見てください。

## よくある変更
- **投稿時刻**: `.github/workflows/post.yml` の `cron`（UTC 表記。JST から 9 時間引く）
- **1 日 2 回にする**: `cron` の行を増やす（例: `"0 0 * * *"` と `"0 9 * * *"` で 9 時と 18 時）
- **デザイン**: `templates/post.html` を編集
- **特定の求人を投稿しない**: `data/posted.json` にその求人 ID を `{"job_id": "J00000000"}` の形で追加

## 手元で画像だけ確認する
```
pip install -r requirements.txt
python -m playwright install chromium
python scripts/main.py preview --count 5   # out/preview/ に画像とキャプション
```
