#!/usr/bin/env bash
# 重签局域网 HTTPS 服务器证书，然后重启静态服务（复刻 ghibli-ride 同款方案）。
#
# 用途：Mac 的局域网 IP 变了（DHCP 重新分配）之后，旧服务器证书的 SAN 对不上，
# iPhone 会报「证书地址不匹配」。跑一次本脚本即可——iPhone 不用动，它信任的是
# 根 CA（certs/ca.pem），不是这张服务器证书。日常用 mDNS 域名
# https://<主机名>.local:8443 访问的话，域名恒定、证书恒匹配，IP 变了也不必重签。
#
# CA 复用：优先拷贝 ghibli-ride 的根 CA（iPhone 已装过并信任，零重装）；
# 两处都没有才生成新的（此时 iPhone 需重新安装信任一次，Safari 开
# https://<主机名>.local:8443/ca.crt 下载描述文件）。
#
# 用法：tools/regen-cert.sh [port]     默认 8443
set -euo pipefail
cd "$(dirname "$0")/.."

PORT="${1:-8443}"
GHIBLI_CA_DIR="$HOME/Workspace/Creation/ghibli-ride/certs"
IP="$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || true)"
HOST="$(scutil --get LocalHostName 2>/dev/null || true)"
[ -n "$IP" ] || { echo "拿不到局域网 IP：确认已连 Wi-Fi / 有线网"; exit 1; }
[ -n "$HOST" ] || HOST="$(hostname -s)"
HOST_LC="$(printf '%s' "$HOST" | tr '[:upper:]' '[:lower:]')"

mkdir -p certs
cd certs

# CA 三级来源：本目录已有 → 直接用；ghibli-ride 有 → 拷贝复用（iPhone 免重装）；
# 都没有 → 现生成一套新 CA。
if [ -f ca.pem ] && [ -f ca-key.pem ]; then
  echo "使用本地已有根 CA"
elif [ -f "$GHIBLI_CA_DIR/ca.pem" ] && [ -f "$GHIBLI_CA_DIR/ca-key.pem" ]; then
  cp "$GHIBLI_CA_DIR/ca.pem" "$GHIBLI_CA_DIR/ca-key.pem" .
  chmod 600 ca-key.pem
  echo "复用 ghibli-ride 根 CA（iPhone 已信任，无需重装）"
else
  echo "未找到任何根 CA，生成一套新的（iPhone 需安装并信任一次：https://${HOST_LC}.local:${PORT}/ca.crt）"
  openssl req -x509 -newkey rsa:2048 -sha256 -days 3650 -nodes \
    -keyout ca-key.pem -out ca.pem -subj "/CN=Pov Ride Local CA/O=Local Dev" 2>/dev/null
fi

cat > server.ext <<EOF
subjectAltName=DNS:localhost,DNS:${HOST}.local,DNS:${HOST_LC}.local,IP:127.0.0.1,IP:${IP}
basicConstraints=CA:FALSE
keyUsage=digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
EOF

openssl req -newkey rsa:2048 -sha256 -nodes \
  -keyout server-key.pem -out server.csr -subj "/CN=${HOST}.local" 2>/dev/null
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca-key.pem -CAcreateserial \
  -out server.pem -days 397 -sha256 -extfile server.ext 2>/dev/null

echo "已重签服务器证书（397 天）："
openssl x509 -in server.pem -noout -ext subjectAltName | sed 's/^/  /'
cd ..

# 重启服务：nohup 自管（ghibli-ride 同款；dtl 只认 http.server/range_server/vite
# 三类进程，node HTTPS 服务不在其册）。停止可用 `dtl stop 8443`——dtl 也能停未注册进程。
OLD="$(lsof -ti tcp:"$PORT" -sTCP:LISTEN 2>/dev/null || true)"
if [ -n "$OLD" ]; then
  kill $OLD 2>/dev/null || true
  sleep 0.5
fi
nohup node tools/serve-https.mjs "$PORT" > /tmp/pov-ride-https.log 2>&1 &
sleep 1.2
CODE="$(curl -sk -o /dev/null -w '%{http_code}' "https://127.0.0.1:${PORT}/index.html" || true)"
echo "服务已就绪：https://${HOST_LC}.local:${PORT}/  (本机回环 ${CODE:-failed})"
echo "iPhone 访问：https://${HOST_LC}.local:${PORT}/index.html"
echo "日志：/tmp/pov-ride-https.log"
