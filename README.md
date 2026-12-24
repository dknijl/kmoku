# 国書総目録データベース

https://github.com/dknijl/kokusho-mokuroku-ocr で取り込んだOCRデータを検索可能にするサービス

### 利用技術
backend: Go\
frontend: Svelte\
db: PostgreSQL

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
