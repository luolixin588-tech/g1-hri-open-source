# Copy to config/env.local.sh and edit paths for your machine.
# Then: source config/env.local.sh

# --- ROS workspace (this repo) ---
export G1_HRI_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export G1_ROS_WS="${G1_HRI_ROOT}/ros_ws"

# Robot-facing network interface (must reach G1, e.g. 192.168.123.x)
export G1_NETWORK_INTERFACE="${G1_NETWORK_INTERFACE:-eno1}"

# Multicast interface for onboard audio (see audio_bridge_node.py)
export G1_MCAST_IFACE_IP="${G1_MCAST_IFACE_IP:-192.168.123.222}"

# Unitree SDK2 binaries (build from official unitree_sdk2 repo)
export G1_LOCO_CLIENT_PATH="${G1_LOCO_CLIENT_PATH:-$HOME/unitree_sdk2/build/bin/g1_loco_client}"
export G1_TTS_CLI_PATH="${G1_TTS_CLI_PATH:-$G1_ROS_WS/install/g1_tts_bridge/lib/g1_tts_bridge/g1_tts_cli}"

# Logs
export G1_LOG_DIR="${G1_LOG_DIR:-$HOME/.g1_hri/logs}"
export G1_TTS_VOLUME="${G1_TTS_VOLUME:-100}"

# Planner (brain_update.py)
export OLLAMA_HOST="${OLLAMA_HOST:-http://127.0.0.1:11434}"

# Optional neuroscience RAG tools (brain_update registers ask_lab_assistant / normalize_neuro_query)
export G1_NEURO_SEARCH_URL="${G1_NEURO_SEARCH_URL:-http://127.0.0.1:5001/search}"

# --- ROS 2 + Cyclone DDS (adjust to your Unitree ROS2 setup) ---
# source /opt/ros/foxy/setup.bash
# source "$HOME/unitree_ros2_ws/src/unitree_ros2/cyclonedds_ws/install/setup.bash"
# export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
# export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="eno1" priority="default" multicast="default" /></Interfaces></General></Domain></CycloneDDS>'
