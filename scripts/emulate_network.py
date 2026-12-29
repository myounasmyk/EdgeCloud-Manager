"""Set software network-emulation conditions for local and Windows demos.

On Linux/Raspberry Pi/Azure, also print the equivalent tc/netem commands so the
same scenario can be applied on a real interface.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.network import PRESETS, load_profile, save_profile


def linux_commands(profile: dict, iface: str) -> list[str]:
    commands = [f"sudo tc qdisc del dev {iface} root || true"]
    if not profile.get("connected", True):
        commands.append(f"sudo iptables -A OUTPUT -o {iface} -j DROP")
        commands.append(f"# restore with: sudo iptables -D OUTPUT -o {iface} -j DROP")
        return commands
    latency = int(profile.get("latency_ms") or 0)
    bandwidth = float(profile.get("bandwidth_mbps") or 0)
    loss = float(profile.get("packet_loss") or 0) * 100
    netem = f"sudo tc qdisc add dev {iface} root handle 1: netem delay {latency}ms"
    if loss:
        netem += f" loss {loss:.1f}%"
    commands.append(netem)
    if bandwidth > 0:
        commands.append(
            f"sudo tc qdisc add dev {iface} parent 1: handle 10: tbf rate {bandwidth}mbit burst 32kbit latency 400ms"
        )
    return commands


def main() -> None:
    parser = argparse.ArgumentParser(description="Emulate Edge–Cloud network conditions")
    parser.add_argument("--preset", choices=list(PRESETS) + ["custom"], default=None)
    parser.add_argument("--latency", type=float, default=None, help="One-way-equivalent RTT target in ms")
    parser.add_argument("--bandwidth", type=float, default=None, help="Bandwidth limit in Mbps")
    parser.add_argument("--disconnect", action="store_true")
    parser.add_argument("--connect", action="store_true")
    parser.add_argument("--loss", type=float, default=None, help="Packet loss ratio 0-1")
    parser.add_argument("--iface", default="eth0")
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()

    if args.show:
        print(json.dumps(load_profile(), indent=2))
        return

    profile = load_profile()
    if args.preset and args.preset != "custom":
        profile = {"preset": args.preset, **PRESETS[args.preset]}
    else:
        profile["preset"] = "custom"
        if args.latency is not None:
            profile["latency_ms"] = args.latency
        if args.bandwidth is not None:
            profile["bandwidth_mbps"] = args.bandwidth
        if args.loss is not None:
            profile["packet_loss"] = args.loss
        if args.disconnect:
            profile["connected"] = False
        if args.connect:
            profile["connected"] = True

    saved = save_profile(profile)
    print("Software emulation profile:")
    print(json.dumps(saved, indent=2))
    print("\nEquivalent Linux tc/netem commands:")
    for command in linux_commands(saved, args.iface):
        print(command)


if __name__ == "__main__":
    main()
