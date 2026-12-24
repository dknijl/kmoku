#!/usr/bin/env bash
# npm postbuild. The full installer stages its own release, including the Go binary.
set -euo pipefail
PATH=/usr/bin:/bin
cd "$(dirname "$0")"
unit=/etc/systemd/system/kokusho.service
base=/opt/kokusho
if [[ ${KOKUSHO_BUILD_ONLY:-0} == 1 || ! -f $unit ]]; then
    exit 0
fi

fail() { echo "画面の公開に失敗しました。$*" >&2; exit 1; }
grep -Fxq "WorkingDirectory=$base/current" "$unit" ||
    fail "$unit の配信先を確認してください。"
release=$(readlink -f "$base/current")
web=$release/web
[[ $release =~ ^/opt/kokusho/release\.[[:alnum:]]+$ &&
   -d $web && ! -L $web && -d $web/dist && ! -L $web/dist ]] ||
    fail "$base/current/web/dist がインストール時の構成と異なります。"
[[ -s dist/index.html && -d dist/assets && ! -L dist ]] ||
    fail 'ビルド結果を確認してください。'

admin=()
if [[ ! -w $web ]]; then
    echo "公開先 $web/dist への書き込みに sudo を使います。"
    admin=(sudo)
fi

# Resolve current once. Even if another release is installed during the copy,
# the temporary directory and cleanup stay inside this release.
stage=$("${admin[@]}" mktemp -d "$web/.dist.XXXXXXXX")
trap '"${admin[@]}" rm -rf -- "$stage"' EXIT
"${admin[@]}" cp -R -- dist/. "$stage/"
other=$("${admin[@]}" find "$stage" ! -type d ! -type f -print -quit)
[[ -z $other ]] || fail '通常のファイルとディレクトリだけを公開できます。'
"${admin[@]}" chmod -R u=rwX,go=rX "$stage"
[[ $(readlink -f "$base/current") == "$release" ]] ||
    fail 'リリースが切り替わりました。もう一度ビルドしてください。'

# Go serves web/dist relative to its working directory. Exchange both trees
# in one rename so failed builds and partial copies never reach the site.
"${admin[@]}" mv --exchange --no-copy -T "$stage" "$web/dist"
echo "画面を公開しました。$base/current/web/dist"
