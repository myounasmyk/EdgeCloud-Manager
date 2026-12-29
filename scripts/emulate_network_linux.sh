#!/usr/bin/env bash
# Apply or clear Linux tc/netem limits for Edge–Cloud experiments.
# Usage:
#   sudo bash scripts/emulate_network_linux.sh apply eth0 100 10
#   sudo bash scripts/emulate_network_linux.sh down eth0
#   sudo bash scripts/emulate_network_linux.sh clear eth0

set -euo pipefail
ACTION="${1:-}"
IFACE="${2:-eth0}"
LATENCY_MS="${3:-25}"
BANDWIDTH_MBIT="${4:-40}"

clear_limits() {
  tc qdisc del dev "$IFACE" root 2>/dev/null || true
  iptables -D OUTPUT -o "$IFACE" -j DROP 2>/dev/null || true
}

case "$ACTION" in
  apply)
    clear_limits
    tc qdisc add dev "$IFACE" root handle 1: netem delay "${LATENCY_MS}ms"
    tc qdisc add dev "$IFACE" parent 1: handle 10: tbf rate "${BANDWIDTH_MBIT}mbit" burst 32kbit latency 400ms
    echo "Applied delay ${LATENCY_MS}ms and ${BANDWIDTH_MBIT}mbit on ${IFACE}"
    ;;
  down)
    iptables -A OUTPUT -o "$IFACE" -j DROP
    echo "Dropped outbound traffic on ${IFACE}"
    ;;
  clear)
    clear_limits
    echo "Cleared network emulation on ${IFACE}"
    ;;
  *)
    echo "Usage: $0 {apply|down|clear} [iface] [latency_ms] [bandwidth_mbit]"
    exit 1
    ;;
esac
