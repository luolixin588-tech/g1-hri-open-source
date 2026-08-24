# Third-party dependencies (not vendored in this repo)

These are required on the robot PC but are **not** copied here due to size,
licensing, or machine-specific builds.

| Component | Purpose | Notes |
|---|---|---|
| [Unitree SDK2](https://github.com/unitreerobotics/unitree_sdk2) | `g1_loco_client`, TTS audio client | Build `g1_loco_client`; set `G1_LOCO_CLIENT_PATH` |
| [unitree_ros2](https://github.com/unitreerobotics/unitree_ros2) | DDS to robot, arm action subscriber | Run `g1_arm_action_example` (or equivalent) for `/g1_arm_action_cmd` |
| ROS 2 Foxy (or your distro) | `rclpy`, `std_msgs` | Match your Unitree ROS2 install guide |
| Ollama + `qwen2.5:14b` | Task planner in `brain_update.py` | `ollama pull qwen2.5:14b` |
| CUDA (optional) | Faster Whisper on GPU | Ear node falls back to CPU |

Optional: a local HTTP service on port `5001` for `ask_lab_assistant` /
`normalize_neuro_query` tools. Pure physical HRI and the bundled planning
benchmark do not require it.
