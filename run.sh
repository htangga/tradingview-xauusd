#!/usr/bin/env bash
# Jalankan MCP server TradingView XAUUSD di Docker.
#
# Pemakaian:
#   ./run.sh          -> build image (jika belum ada) lalu jalankan server
#   ./run.sh build    -> paksa build ulang image
#
# Simbol bisa diganti lewat environment variable, contoh:
#   TV_SYMBOL=XAGUSD ./run.sh
set -euo pipefail

IMAGE="tradingview-xauusd-mcp"
cd "$(dirname "$0")"

if [[ "${1:-}" == "build" ]] || ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    echo "Membangun image $IMAGE ..." >&2
    docker build -t "$IMAGE" .
fi

# -i wajib: MCP berkomunikasi lewat stdin/stdout
exec docker run -i --rm \
    -e TV_SYMBOL="${TV_SYMBOL:-XAUUSD}" \
    -e TV_EXCHANGE="${TV_EXCHANGE:-OANDA}" \
    -e TV_SCREENER="${TV_SCREENER:-cfd}" \
    "$IMAGE"
