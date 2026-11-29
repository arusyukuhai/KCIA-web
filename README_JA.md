# KCIA / Official website

既存のロゴと指定スクリーンショットを使用した独立した静的サイトです。アクセントは Tailwind emerald-500 (#10b981)。ビルド不要、CDNフォント依存なし。`web/index.html` (WebRTCデモ) やアプリ本体は上書きしません。Myriad Pro Condensed はインストール済みの場合のみ使用し、Webフォントのライセンス配布は行いません。

## ローカルプレビュー

```sh
cd kcia-site
python3 -m http.server 8080 --directory public
```

http://localhost:8080/ を開きます。ブラウザから signal.kcia.tech に直接アクセスできない環境では、ネットワーク欄は取得不可と表示します。実際のインストーラーの公開URLを静的フォールバックとして保持し、GitHub APIで取得できる場合は正式リリース優先で更新します。プレビューはプレビューと表示します。

## Cloudflare Pages（推奨）

このディレクトリをサイト専用のGitリポジトリに配置し、Cloudflare PagesのGit連携を作成します。Framework preset: None、Build command: 空、Build output directory: `public`。ルートの `functions/api/rooms.js` を残してください。同一オリジンの `/api/rooms` が signal.kcia.tech の公開ディレクトリを中継し、CORSに依存しません。デプロイ後にCustom domainsから kcia.tech を設定します。signal.kcia.tech のDNSや既存シグナリングサービスを変更しないでください。

## 既存VPS/Nginxでホストする場合

`public/` の内容を `/var/www/kcia-site/` にコピーし、`deploy/nginx-site-location.conf` のlocation設定を kcia.tech のHTTPS serverブロックに組み込みます。既存locationとの競合、TLS CAパスを確認して `nginx -t` が成功した後にreloadしてください。`signal.kcia.tech` のserverブロックはそのまま維持してください。

## 実装の範囲

- 実際のSVG、指定されたアプリスクリーンショット（旧ビルドの画面と明記）、デザイン案のタイポグラフィ・球体図・グリッドを採用。
- 公開ルーム一覧、オンライン接続数、ピア報告学習時間、モデル数。15秒間隔、0人は非表示、検索・ページ送り、通信失敗時は前回の数値を保持してSTALE表示。非公開ルームやユニークユーザー数は取得しない。学習時間が欠ける場合は集計を非表示。
- トポロジー図は説明用であり実接続関係ではありません。
- GitHub Releasesの実在する両OSインストーラーにリンク。正式版優先、なければ最新プレビュー。現在確認できた v151.16 プレビューを初期リンクとして保持。OS署名・公証が必要な場合は別途対応してください。
- 依存なしのHTML/CSS/JS。実配備先のDNSやCORS、署名済み正式版は未確認。公開環境では `/api/rooms` の取得を必ず確認してください。

## 言語切替
従来のUIを復元。日本語見出しは「団結は革新の王道だ。」。英語は従来の見出し。翻訳は `public/i18n.i18n2.js`、ブラウザ言語・保存済み設定・`?lang=ja` / `?lang=en` に対応。

## i18n修正版
日本語を静的HTMLの初期値とし、見出しは単一の翻訳キーから描画します。旧版ファイルとのキャッシュ混在を避けるためCSS・JSを改名しました。全public/を再配備してください。ブラウザでは `?lang=ja` で日本語を明示できます。ロゴ・製品名・モデル名・単位と、提供されたスクリーンショット内の文字はそのままです。
