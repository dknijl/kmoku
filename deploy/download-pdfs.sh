#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p pdf
tmp=$(mktemp -d pdf/.download.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT

while read -r digest name; do
    file="pdf/$name"
    if [[ -f $file ]] && printf '%s  %s\n' "$digest" "$file" | sha256sum -c - &>/dev/null; then
        continue
    fi

    echo "国文学研究資料館から $name をダウンロードします。"
    curl --fail --location --proto '=https' --retry 3 --connect-timeout 15 \
        --max-time 600 --output "$tmp/$name" "https://kokusho.nijl.ac.jp/page/$name"
    printf '%s  %s\n' "$digest" "$tmp/$name" | sha256sum -c -
    mv -f "$tmp/$name" "$file"
done < deploy/pdf.sha256
