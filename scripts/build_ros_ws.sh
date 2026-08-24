#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS="${G1_ROS_WS:-$ROOT/ros_ws}"

if [[ -f "$ROOT/config/env.local.sh" ]]; then
  # shellcheck source=/dev/null
  source "$ROOT/config/env.local.sh"
fi

if [[ -z "${ROS_DISTRO:-}" ]]; then
  echo "ROS 2 not sourced. Example: source /opt/ros/foxy/setup.bash" >&2
  exit 1
fi

cd "$WS"
colcon build --symlink-install --packages-select my_g1_audio g1_tts_bridge
echo "Built. Source: source $WS/install/setup.bash"
