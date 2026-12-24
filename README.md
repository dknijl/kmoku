# 国書総目録データベース

https://github.com/dknijl/kokusho-mokuroku-ocr で取り込んだOCRデータを検索可能にするサービス

### 利用技術
backend: Go\
frontend: Svelte\
db: PostgreSQL

## ホームディレクトリでの運用

### 初回の設定

Ubuntu 26.04、Node.js 22.13 以降の 22 系または 24 以上、npm を想定しています。リポジトリを置いたディレクトリからログインユーザーで実行します。配信中は `web/dist` を削除したり、リポジトリを移動したりしないでください。

```sh
cd web
bash setup-service.sh
```

スクリプトは初回の `npm ci` とビルドを行い、環境に応じて次のいずれかを設定します。

- **既存の公開サーバー**　付属のインストーラーによる `kokusho.service` があれば、既存の URL、nginx、Go、DB 設定を維持します。初回のみ sudo で systemd の設定を追加し、サービスを再起動します。[BindReadOnlyPaths](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#BindPaths=) で `web/dist` だけをサービスから読み取り専用で参照します。以後は `/opt` に画面をコピーする必要はありません。
- **ユーザーサービス**　既存のサービスがなければ、Go 1.25 以降で `web/.local/kokusho` を作成し、`systemctl --user` で `kmoku.service` を登録します。sudo は不要です。既存のサービスがある環境でも `bash setup-service.sh --user` で明示的に選択できます。標準の接続先は [http://127.0.0.1:8765/](http://127.0.0.1:8765/) です。

ユーザーサービスでは、ログインユーザーに読み取り権限のある PostgreSQL の `kokusho` データベースを使います。標準のソケットは `/var/run/postgresql`、ポートは 5432 です。別の接続先を使う場合は実行前に `web/kokusho.env` に `DATABASE_URL` または `PGHOST`、`PGPORT`、`PGDATABASE`、`PGUSER` を指定してください。原本 PDF はリポジトリ直下の `pdf/` から読み込みます。未取得の場合はリポジトリ直下で `bash deploy/download-pdfs.sh` を実行します。設定変更後は `systemctl --user restart kmoku`、ログの確認には `journalctl --user -u kmoku` を使います。

### 画面の更新

最新のコードを取得後、`web` ディレクトリで実行します。

```sh
npm ci && npm run build
```

両構成とも更新に sudo やサービスの再起動は不要です。ビルドに成功すると、静的ファイルを配置してから `web/dist/index.html` を差し替えます。ブラウザを再読み込みすると新しい画面が表示されます。

OCR行検索では、ページAPIが返す `ocr[].box`（原本の左上を起点に、左・上・右・下の位置をページの幅と高さに対する比率で表したもの）と行内の文字数から検索語の位置を推定します。同じ箇所でPDFの埋め込み文字が一致すれば、その座標を優先します。

座標を返さない旧APIからの更新時は一度、Go側も更新してください。ユーザーサービスの場合は `web` で `bash setup-service.sh --user` を再実行します。旧APIではPDFの埋め込み文字のみを強調表示します。

## Ubuntu Server 26.04 へのインストール

### PostgreSQL と PGroonga

```sh
sudo apt update
sudo apt install -y postgresql
sudo systemctl enable --now postgresql
```

[PGroonga のインストールガイド](https://pgroonga.github.io/install/) の [Ubuntu 向け手順](https://pgroonga.github.io/install/ubuntu.html) に従い、Groonga の APT リポジトリを追加して `postgresql-18-pgroonga` をインストールします。

初回は[接続設定](deploy/kokusho.env)に合わせてデータベースと読み取り用ユーザーを作成し、PGroonga を有効にします。

```sh
sudo -u postgres createdb kokusho
sudo -u postgres createuser kokusho
sudo -u postgres psql -d kokusho -c 'CREATE EXTENSION IF NOT EXISTS pgroonga;'
```

`kokusho` スキーマに検索データを取り込んだら、アプリ用ユーザーに読み取り権限を付与します。

```sh
sudo -u postgres psql -d kokusho -v ON_ERROR_STOP=1 <<'SQL'
GRANT USAGE ON SCHEMA kokusho TO kokusho;
GRANT SELECT ON ALL TABLES IN SCHEMA kokusho TO kokusho;
SQL
```

### アプリと nginx

1. `kokusho.example.com` を実際のドメイン名に置き換え、DNS をサーバーの IP アドレスに向けます。外部から TCP 80・443 番ポートに接続できるようにします。
2. sudo を使える一般ユーザーで、プロジェクト直下から実行します。原本 PDF 全 9 巻（約 690 MiB）は国文学研究資料館から `pdf/` に自動でダウンロードします。

```sh
./install-ubuntu.sh kokusho.example.com --letsencrypt
```

Certbot の案内に従い、完了後に [https://kokusho.example.com/](https://kokusho.example.com/) を開きます。証明書は `certbot.timer` で自動更新されます。HTTP のみで使う場合は `--letsencrypt` を省きます。

nginx の設定ファイルは `/etc/nginx/sites-available/kokusho.example.com`、転送先は `127.0.0.1:8888` です。

## ライセンス

### ソースコード

[MIT License](LICENSE)\
Copyright (c) 2026 Daichi Kuriki @nijl.ac.jp

### 原本 PDF

[『国書総目録』補訂版](https://kokusho.nijl.ac.jp/page/kokusho.html)（岩波書店発行・国文学研究資料館提供）\
[CC BY-SA 4.0（表示・継承）](https://creativecommons.org/licenses/by-sa/4.0/deed.ja)

原本 PDF を OCR 処理・編集し、検索用データを作成しました。
