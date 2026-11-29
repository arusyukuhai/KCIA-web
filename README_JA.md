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

## オンライン人数修正版

ブラウザは同一オリジンの `/api/rooms` を優先し、HTTPエラー、HTML、JSONスキーマ不正のいずれでも直接APIへ切り替えます。両方失敗した場合は未取得（—）または前回値（更新停止）を表示します。実際に空の一覧が返った場合だけ0人として扱います。通信のキャッシュを無効にし、状態表示のツールチップと開発者コンソールに失敗理由を出します。

Cloudflare Pagesでは `public/` だけの静的アップロードではなく、プロジェクトのルートを作業ディレクトリとして Git連携、または Wrangler CLI で Functions を含めてデプロイしてください（既存のPagesプロジェクト名を指定）。

```sh
cd kcia-site
npx wrangler pages deploy public --project-name YOUR_EXISTING_PROJECT
```

VPSの場合は `deploy/nginx-site-location.conf` のAPI中継設定を適用します。直接APIへのアクセスも許可する場合には、シグナリング側の既存HTTPS server設定に `deploy/nginx-signal-rooms-cors.conf` を統合してください。これは公開ディレクトリ専用であり、実際の上流アドレス・既存location・TLS設定を確認し、`sudo nginx -t` 成功後に `sudo systemctl reload nginx` を実行します。CloudflareにAPIの強制キャッシュ規則がある場合は `/api/rooms` を除外してください。

```sh
curl -i https://kcia.tech/api/rooms
curl -i -H 'Origin: https://kcia.tech' https://signal.kcia.tech/api/rooms
```

前者はHTTP 200かつ `{"rooms":[...]}` のJSONであること、後者は直接アクセスを使う場合に `Access-Control-Allow-Origin` が付くことを確認してください。公開ルームの接続数を集計するため、非公開ルーム、ユニークユーザー数、オフライン学習端末は含みません。API自体が誤った人数を返す場合はサーバー側のグループ接続管理の調査が必要です。

## API中継の修復（online4）

ローカル起動は `python3 serve.py` に変更してください。従来の `http.server` はAPIを中継できません。http://127.0.0.1:8080/ を開くと同一オリジンの `/api/rooms` を通して公開APIを取得します。CORS変更不要です。ローカルサーバーはループバックにのみbindし、上流は固定されています。

Cloudflare Pagesの場合はルートに `functions/api/rooms.js` を配置したまま、**プロジェクトルート**から `npx wrangler pages deploy public --project-name <既存のプロジェクト名>` を実行してください。`public/_routes.json` でAPIだけFunctionsへ振り分けます。Pagesの静的ZIPアップロードだけではFunctionsが動きません。デプロイ後に実際のサイトのURLで `curl -i https://kcia.tech/api/rooms` を確認してください。`X-KCIA-Directory-Proxy: pages-v4` とHTTP 200、rooms JSONが正常な目印です。ローカルの場合は `curl -i http://127.0.0.1:8080/api/rooms` で `local-v4` を確認できます。502の場合はJSONに上流エラーが出ます。HTML/404ならAPI中継がデプロイされていません。画面にも両経路の失敗理由を表示します。

本番APIへの接続はこの開発環境のDNS制限により未検証です。提供された7ルーム相当のデータでローカルHTTP中継の応答とブラウザの模擬通信を個別に検証しました。デザイン・i18nは維持しています。

## 502 / Failed to fetch の修復 (online5)

Macのローカル起動は `python3 serve.py`。システムcurlで上流を取得し、TLS検証は無効化しません。`curl exit 60` は証明書検証失敗、6 はDNS、7 は接続、22 はHTTPエラー、28 はタイムアウトです。実際の詳細はserve.pyのターミナルログに出ます。Cloudflare Pagesでは `npx wrangler pages deploy public --project-name <既存プロジェクト名>` をルートで実行します。`X-KCIA-Directory-Proxy: pages-v5` がない502は中継関数自身の応答とは確認できません。

直接取得のCORS修正はデスクトップ/シグナリング用KCIAリポジトリの `src/main.nim` に対して別添の `KCIA_enable_public_directory_cors.py` を実行します。既存VPSにその変更を反映し、`docker compose --env-file deploy/vps/.env -f deploy/vps/compose.yml up -d --build --no-deps signal` でsignalのみ再構築します。一時的に学習ピアが切断される可能性があるので稼働状況を確認してください。roomsボリュームを削除しないでください。Cloudflareの既存CORSルールがヘッダーを削除・重複させていないかも確認します。
