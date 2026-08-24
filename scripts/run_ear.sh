#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS="${G1_ROS_WS:-$ROOT/ros_ws}"

if [[ -f "$ROOT/config/env.local.sh" ]]; then
  # shellcheck source=/dev/null
  source "$ROOT/config/env.local.sh"
fi

source "$WS/install/setup.bash"
echo "Starting ear_service (G1_MCAST_IFACE_IP=${G1_MCAST_IFACE_IP:-unset})"
exec ros2 run my_g1_audio ear_service
