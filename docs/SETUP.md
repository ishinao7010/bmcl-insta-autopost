# 初期設定の手順

所要時間の目安：30〜60分。Meta 側の画面は頻繁に名前や配置が変わるので、見つからない場合は近い名前の項目を探してください。

---

## 1. Instagram をビジネスアカウントにする
1. Instagram アプリでプロフィール → 右上の「≡」→「設定とアクティビティ」
2. 「アカウントの種類とツール」→「プロアカウントに切り替える」
3. カテゴリ（例：人材紹介・求人サービス）を選び、「ビジネス」を選択

## 2. Facebook ページと連携する
1. Facebook ページがなければ作成（ページ名は「BMCL」など）
2. Facebook ページの「設定」→「リンク済みのアカウント」→「Instagram」→「アカウントをリンク」
   （Meta Business Suite の「設定」→「Instagram アカウント」からでも可）

## 3. Meta for Developers でアプリを作る
1. https://developers.facebook.com/ に Facebook アカウントでログイン（初回は開発者登録）
2. 「マイアプリ」→「アプリを作成」
3. ユースケースは「Instagram のメッセージとコンテンツを管理」系、または「その他」→ アプリタイプ「ビジネス」
4. アプリ名（例：BMCL Auto Post）を入れて作成
5. アプリのダッシュボードで「Instagram」の製品を追加し、**Facebook ログインを使う方式**（Instagram API with Facebook Login）を選ぶ

アプリは「開発モード」のままで大丈夫です（自分のアカウントにだけ投稿するため、審査は不要）。

## 4. 投稿用アクセストークンを発行する
1. https://developers.facebook.com/tools/explorer/ （グラフAPIエクスプローラ）を開く
2. 右側の「Meta アプリ」で 3. のアプリを選択、「ユーザーまたはページ」は「ユーザートークン」
3. 「アクセス許可」に次を追加
   - `instagram_basic`
   - `instagram_content_publish`
   - `pages_show_list`
   - `pages_read_engagement`
   - `business_management`
4. 「Generate Access Token」→ ログインして、該当の Facebook ページと Instagram アカウントを選んで許可
5. **長期トークンに変える**：https://developers.facebook.com/tools/debug/accesstoken/ にトークンを貼って「デバッグ」→ 下の「アクセストークンを延長」→ 出てきた長期トークンをコピー
6. グラフAPIエクスプローラに戻り、アクセストークン欄に長期トークンを貼る
7. 上の入力欄に `me/accounts` と入れて「送信」→ 該当ページの `access_token`（ページトークン）と `id`（ページID）をメモ
8. 入力欄に `{ページID}?fields=instagram_business_account` と入れて「送信」→ `instagram_business_account.id` をメモ（**IG_USER_ID**）
9. 7. のページトークンをアクセストークンデバッガーに貼り、「有効期限：なし（Never）」になっていることを確認（**IG_ACCESS_TOKEN**）

> ページトークンは、長期ユーザートークンから取ったものなら期限がありません。パスワード変更やアプリ権限の取り消しをすると無効になるので、その場合は 4. をやり直してください。

## 5. GitHub の設定
1. このフォルダ一式を GitHub リポジトリに置く
   - **リポジトリは公開（Public）にしてください。** Instagram は画像を公開URLから取りに来るため、非公開だと画像を取得できません。中身は bmcl.jp に公開済みの求人情報とプログラムだけで、トークンは下の Secrets に入れるのでリポジトリには載りません。
2. リポジトリの「Settings」→「Secrets and variables」→「Actions」→「New repository secret」で 2 つ登録
   - `IG_USER_ID`：4-8 の数字
   - `IG_ACCESS_TOKEN`：4-9 のページトークン
3. 「Settings」→「Actions」→「General」→「Workflow permissions」を「Read and write permissions」にして保存

## 6. 動作確認
1. リポジトリの「Actions」タブ →「BMCL求人をInstagramに投稿」→「Run workflow」
2. 「投稿せずに画像とキャプションだけ作る」に✓を入れたまま実行 → 終わったら実行結果の「Artifacts」から画像とキャプションをダウンロードして確認
3. 問題なければ ✓ を外して実行 → Instagram に 1 件投稿されれば完了
4. 以降は毎日 18:00 JST に自動で 1 件ずつ投稿されます

## 困ったとき
- **`画像URLにアクセスできません`**：リポジトリが非公開になっていないか確認
- **`(#10) The user is not an Instagram Business`**：1. と 2. の連携を確認
- **`Error validating access token`**：トークンの期限切れ・無効化。4. をやり直して Secret を更新
- **`求人を1件も取得できませんでした`**：bmcl.jp の画面構成が変わった可能性。`scripts/scrape.py` の調整が必要
- **止めたいとき**：「Actions」→ ワークフロー →「…」→「Disable workflow」
