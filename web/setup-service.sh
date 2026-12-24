#!/usr/bin/env bash
# Run once in a checkout. Ordinary builds never call systemctl or sudo.
set -euo pipefail
cd "$(dirname "$0")"
web=$(pwd -P)
unit=/etc/systemd/system/kokusho.service
mode=${1:-}
if [[ -z $mode ]]; then
    if [[ -f $unit ]]; then mode=--system; else mode=--user; fi
fi
fail() { echo "エラー: $*" >&2; exit 1; }
[[ $web =~ ^/[a-zA-Z0-9_./-]+$ ]] || fail "パスに空白や特殊文字を含まない場所に置いてください。"
system_config() {
    printf '%s\n' '[Service]' 'ProtectHome=tmpfs' \
        "BindReadOnlyPaths=$web/dist:/opt/kokusho/current/web/dist:norbind"
}
user_config() {
    cat <<UNIT
[Unit]
Description=Kokusho web application

[Service]
WorkingDirectory=${web%/*}
ExecStart=$web/.local/kokusho
Environment=KOKUSHO_HOST=127.0.0.1 PORT=8765
Environment=PGHOST=/var/run/postgresql PGPORT=5432 PGDATABASE=kokusho PGUSER=%u
EnvironmentFile=-$web/kokusho.env
Restart=on-failure
RestartSec=5
NoNewPrivileges=true

[Install]
WantedBy=default.target
UNIT
}
case "$mode" in
    --print) system_config; exit 0 ;;
    --user)
        systemctl --user show-environment >/dev/null || fail 'systemd のユーザーセッションで実行してください。'
        command -v go >/dev/null || fail 'Go 1.25 以降が必要です。'
        ;;
    --system)
        cmp -s ../deploy/kokusho.service "$unit" || fail "既存の $unit が付属の設定と異なります。"
        ;;
    *) fail '使い方: bash setup-service.sh [--user|--system]' ;;
esac
(( EUID != 0 )) || fail 'ログインユーザーで実行してください。'
npm ci --include=dev
npm run build
[[ -s dist/index.html && -z $(find dist -type l -print -quit) ]] || fail 'web/dist を確認してください。'

if [[ $mode == --user ]]; then
    mkdir -p .local
    go build -trimpath -o .local/kokusho ..
    config=${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user
    mkdir -p "$config"
    user_config > "$config/kmoku.service"
    systemctl --user daemon-reload
    systemctl --user enable kmoku.service
    systemctl --user restart kmoku.service
    systemctl --user is-active --quiet kmoku.service
    echo "ユーザーサービス kmoku.service を起動しました。設定は $web/kokusho.env で変更できます。"
    exit 0
fi

# Limit the system service to the compiled site, including when the checkout
# lives below a private home directory. Leave nginx, the API and PDFs in place.
config=$unit.d/web.conf
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
if [[ -e $config ]]; then sudo cp "$config" "$work/previous"; fi
system_config > "$work/web.conf"
sudo install -D -m 0644 "$work/web.conf" "$config"
if sudo systemctl daemon-reload && sudo systemctl restart kokusho; then
    for i in {1..12}; do
        if curl -fsS --noproxy '*' --max-time 3 http://127.0.0.1:8888/ 2>/dev/null | cmp -s - dist/index.html; then
            echo "配信元を $web/dist に変更しました。"
            exit 0
        fi
        sleep 1
    done
fi
if [[ -f $work/previous ]]; then
    sudo install -m 0644 "$work/previous" "$config"
else
    sudo unlink "$config"
fi
sudo systemctl daemon-reload
sudo systemctl restart kokusho
fail '画面の配信を確認できなかったため、設定を戻しました。'
