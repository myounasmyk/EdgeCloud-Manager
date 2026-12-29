#!/usr/bin/env bash
# One-click start for macOS and Linux. Double-click start.command on a Mac,
# or run ./start.sh from a terminal.
set -euo pipefail
cd "$(dirname "$0")"

echo
echo "EdgeCloud Manager"
echo "Starting the farm dashboard. Please wait..."
echo

pick_python() {
  local candidate
  for candidate in python3.12 python3.14 python3.13 python3.11 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" -c 'import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)' >/dev/null 2>&1; then
        echo "$candidate"
        return 0
      fi
    fi
  done
  return 1
}

if ! PYTHON="$(pick_python)"; then
  echo "Python 3.11, 3.12, 3.13 or 3.14 was not found."
  echo "Python 3.15 is too new for one required package."
  echo
  echo "Install Python from https://www.python.org/downloads/"
  echo "On Ubuntu or Raspberry Pi you can also run: sudo apt install python3 python3-venv python3-pip"
  echo "Then run ./start.sh again."
  echo
  if [ -t 0 ]; then
    read -r -p "Press Enter to close." _
  fi
  exit 1
fi

set +e
"$PYTHON" "$(pwd)/scripts/start.py" "$@"
code=$?
set -e
if [ "$code" -ne 0 ]; then
  echo
  echo "EdgeCloud Manager did not start. Read the message above."
  echo
  if [ -t 0 ]; then
    read -r -p "Press Enter to close." _
  fi
fi
exit "$code"
