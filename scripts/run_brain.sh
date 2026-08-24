#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS="${G1_ROS_WS:-$ROOT/ros_ws}"

if [[ -f "$ROOT/config/env.local.sh" ]]; then
  # shellcheck source=/dev/null
  source "$ROOT/config/env.local.sh"
fi

source "$WS/install/setup.bash"
echo "TTS CLI: ${G1_TTS_CLI_PATH:-default}"
echo "Loco client: ${G1_LOCO_CLIENT_PATH:-default}"
echo "Network: ${G1_NETWORK_INTERFACE:-default}"
exec ros2 run my_g1_audio brain_update_service
