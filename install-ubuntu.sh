#!/usr/bin/env bash
set -euo pipefail

fail() { echo "エラー: $*" >&2; exit 1; }

usage='使い方: ./install-ubuntu.sh kokusho.example.com [--letsencrypt]'
if [[ ${1:-} == --help ]]; then
    echo "$usage"
    exit 0
fi
letsencrypt=false
if [[ $# == 2 && $2 == --letsencrypt ]]; then
    letsencrypt=true
elif [[ $# != 1 ]]; then
    fail "$usage"
fi
domain=$1
label='[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?'
[[ ${#domain} -le 253 && $domain =~ ^($label\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]$ ]] ||
    fail 'URL やポートを含めず、半角小文字のホスト名を指定してください。'
if [[ ! -d /run/systemd/system ]] || ! grep -qx 'ID=ubuntu' /etc/os-release; then
    fail 'systemd が動作している Ubuntu Server で実行してください。'
fi
(( EUID != 0 )) || fail 'sudo を使える一般ユーザーで実行してください。'
cd "$(dirname "$0")"

base=/opt/kokusho
unit=/etc/systemd/system/kokusho.service
web_config=$unit.d/web.conf
site=/etc/nginx/sites-available/$domain
enabled=/etc/nginx/sites-enabled/$domain
legacy_site=/etc/nginx/sites-available/kokusho
legacy_enabled=/etc/nginx/sites-enabled/kokusho
sudo -v
if [[ -e $unit || -L $unit ]]; then
    sudo cmp -s deploy/kokusho.service "$unit" || fail "既存の $unit と設定が異なります。"
elif id kokusho &>/dev/null || [[ -e $base ]]; then
    fail '既存の kokusho ユーザーまたは /opt/kokusho と競合しています。'
fi
if [[ -e $site || -L $site ]]; then
    sudo grep -Fxq "# kokusho: $domain" "$site" || fail "既存の $site を確認してください。"
fi
if [[ -e $enabled || -L $enabled ]]; then
    [[ $(readlink "$enabled") == "$site" ]] || fail "既存の $enabled を確認してください。"
fi
migrate=false
if [[ -f $legacy_site ]] && sudo grep -Fxq "# kokusho: $domain" "$legacy_site"; then
    [[ ! -e $site && ! -L $enabled ]] || fail "$legacy_site と $site が重複しています。"
    migrate=true
fi

packages=()
command -v go >/dev/null || packages+=(golang-go)
command -v node >/dev/null || packages+=(nodejs)
command -v npm >/dev/null || packages+=(npm)
command -v curl >/dev/null || packages+=(curl)
[[ -x /usr/sbin/nginx ]] || packages+=(nginx)
if $letsencrypt && ! dpkg-query -W -f='${Status}' python3-certbot-nginx 2>/dev/null | grep -qx 'install ok installed'; then
    packages+=(certbot python3-certbot-nginx)
fi
if (( ${#packages[@]} )); then
    sudo apt-get update
    sudo apt-get install -y "${packages[@]}"
fi
node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>=24 || (a===22 && b>=13) ? 0 : 1)' ||
    fail 'Node.js 22.13 以降の 22 系または 24 以上を用意してください。'
go version
bash deploy/download-pdfs.sh
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
go build -trimpath -o "$work/kokusho" .
npm --prefix web ci --include=dev
npm --prefix web run build
bash web/setup-service.sh --print > "$work/web.conf"
if [[ -e $web_config ]]; then sudo cp "$web_config" "$work/previous-web.conf"; fi
[[ -s web/dist/index.html ]] || fail '画面のビルドに失敗しました。'
[[ -z $(find web/dist -type l -print -quit) ]] || fail 'web/dist 内にシンボリックリンクがあります。'

sudo nginx -t
if [[ ! -e $unit ]]; then
    sudo install -m 0644 deploy/kokusho.service "$unit"
fi
if ! id kokusho &>/dev/null; then
    sudo useradd --system --user-group --home-dir "$base" --no-create-home --shell /usr/sbin/nologin kokusho
fi
if [[ ! -e /etc/kokusho.env ]]; then
    sudo install -m 0600 deploy/kokusho.env /etc/kokusho.env
fi
sudo install -d -m 0755 "$base"
previous=$(readlink "$base/current" || true)
release=$(sudo mktemp -d "$base/release.XXXXXXXX")
switched=false
linked=false
moved=false
unlinked=false
web_changed=false
rollback() {
    set +e
    if [[ -f $work/before-certbot ]]; then
        sudo install -m 0644 "$work/before-certbot" "$site"
    fi
    if $linked; then
        sudo unlink "$enabled"
    fi
    if $moved; then sudo mv "$site" "$legacy_site"; fi
    if $unlinked; then sudo ln -s "$legacy_site" "$legacy_enabled"; fi
    if $linked || $moved || [[ -f $work/before-certbot ]]; then
        sudo nginx -t && sudo systemctl reload nginx
    fi
    if $web_changed; then
        if [[ -f $work/previous-web.conf ]]; then
            sudo install -m 0644 "$work/previous-web.conf" "$web_config"
        else
            sudo unlink "$web_config"
        fi
        sudo systemctl daemon-reload
    fi
    if $switched; then
        if [[ -n $previous ]]; then
            sudo ln -sfnT "$previous" "$base/current"
            sudo systemctl restart kokusho
        else
            sudo systemctl stop kokusho
            sudo unlink "$base/current"
        fi
    fi
    sudo rm -rf -- "$release"
    rm -rf "$work"
    echo '設定とログを確認してください。sudo journalctl -u kokusho -n 30' >&2
}
trap rollback EXIT

sudo install -m 0755 "$work/kokusho" "$release/kokusho"
sudo install -d -m 0755 "$release/web/dist" "$release/pdf"
for file in pdf/kokusho{1..9}.pdf; do
    if [[ -n $previous ]] && sudo cmp -s "$file" "$previous/$file"; then
        sudo ln "$previous/$file" "$release/$file"
    else
        sudo install -m 0644 "$file" "$release/$file"
    fi
done
sudo chmod 0755 "$release"
sudo install -D -m 0644 "$work/web.conf" "$web_config"
web_changed=true
sudo systemctl daemon-reload
sudo ln -sfnT "$release" "$base/current"
switched=true
sudo systemctl restart kokusho

check_app() {
    local url=$1
    local -a request=(curl -fsS --noproxy '*' --max-time 10
        --resolve "$domain:80:127.0.0.1" --resolve "$domain:443:127.0.0.1")
    "${request[@]}" "$url/" | grep -F '<div id="app">' >/dev/null &&
    "${request[@]}" "$url/api/volumes" | grep -F '"volume"' >/dev/null &&
    [[ $("${request[@]}" --max-filesize 4 --range 0-3 "$url/api/volumes/1/pdf") == '%PDF' ]]
}
wait_for_app() {
    for ((i=0; i<12; i++)); do
        if sudo systemctl is-active --quiet kokusho && check_app "$1" 2>/dev/null; then
            return 0
        fi
        sleep 1
    done
    return 1
}
wait_for_app http://127.0.0.1:8888 || fail '起動に失敗しました。DB 接続、PDF、ポート 8888 を確認してください。'

if $migrate; then
    if [[ -L $legacy_enabled && $(readlink "$legacy_enabled") == "$legacy_site" ]]; then
        sudo unlink "$legacy_enabled"
        unlinked=true
    fi
    sudo mv "$legacy_site" "$site"
    moved=true
elif [[ ! -e $site ]]; then
    echo "# kokusho: $domain" > "$work/nginx.conf"
    sed "s/@DOMAIN@/$domain/g" deploy/nginx.conf >> "$work/nginx.conf"
    sudo install -m 0644 "$work/nginx.conf" "$site"
fi
if [[ ! -L $enabled ]]; then
    sudo ln -s "$site" "$enabled"
    linked=true
fi
sudo nginx -t 2>&1 | tee "$work/test.log"
if grep -Fq "conflicting server name \"$domain\"" "$work/test.log"; then
    fail "nginx で $domain が重複しています。"
fi
sudo systemctl enable --now nginx
sudo systemctl reload nginx
if $letsencrypt; then
    sudo cp "$site" "$work/before-certbot"
    sudo /usr/bin/certbot --nginx --redirect --keep-until-expiring -d "$domain"
    sudo nginx -t
    sudo systemctl reload nginx
    sudo systemctl enable --now certbot.timer
fi
scheme=http
if $letsencrypt || sudo grep -Eq '^[[:space:]]*ssl_certificate[[:space:]]' "$site"; then
    scheme=https
fi
wait_for_app "$scheme://$domain" || fail "nginx 経由で $scheme://$domain/ に接続できません。"
sudo systemctl enable kokusho
trap - EXIT
rm -rf "$work"
echo "インストールが完了しました。$scheme://$domain/"
