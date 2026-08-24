# G1 HRI Open Source Release

Open-source bundle for Unitree G1 voice interaction and task planning:

- **Ear node** `audio_bridge_node.py`: multicast audio → VAD → Whisper → publish `/g1/voice_text`
- **Brain node** `brain_update.py`: subscribe voice text → Ollama structured planning → TTS / arm / locomotion
- **TTS bridge** `g1_tts_bridge`: Unitree SDK2 `g1_tts_cli`
- **Planning benchmark** `g1-planning-benchmark/`: frozen v1.1 benchmark, Full/A1/A2 and recovery experiment results

The original dev workspace remains at `~/unitree_ros2_ws`. This directory is a **standalone release copy** with paths moved to environment variables for easier deployment.

The guide below follows a zero-to-running order with detailed steps. Troubleshooting is organized by symptom.

---

## Directory layout

```text
g1-hri-open-source/
├── README.md
├── requirements.txt
├── requirements-ear.txt
├── config/
│   └── env.example.sh          copy to env.local.sh and edit
├── scripts/
│   ├── build_ros_ws.sh
│   ├── run_ear.sh
│   └── run_brain.sh
├── ros_ws/src/
│   ├── my_g1_audio/            audio_bridge_node.py, brain_update.py, silero_vad.onnx
│   └── g1_tts_bridge/          g1_tts_cli, requires Unitree SDK2
├── g1-planning-benchmark/      full copy with runs/ and reports/
└── third_party/README.md       external dependencies not vendored here
```

---

## 1. Pre-flight checklist

Confirm each item before you proceed:

| # | Item | How to verify |
|---|---|---|
| 1 | G1 is powered on; dev PC reaches the robot over Ethernet or Wi-Fi | `ping 192.168.123.161` — use your robot’s IP on site |
| 2 | Dev PC has a **dedicated NIC** to the robot; do not use a NIC used only for internet | `ip -br addr` shows `192.168.123.x` |
| 3 | ROS 2 is installed. This repo was developed with Foxy and Cyclone DDS | `ros2 --version` |
| 4 | Unitree SDK2 built `g1_loco_client` | `test -x ~/unitree_sdk2/build/bin/g1_loco_client` |
| 5 | unitree_ros2 and Cyclone DDS configured per official docs | `ros2 topic list` works and robot communication is up |
| 6 | Ollama is reachable | `curl -s http://127.0.0.1:11434/api/tags` |
| 7 | Model `qwen2.5:14b` is pulled | JSON from above lists `qwen2.5:14b` |
| 8 | Python 3.8 or newer | `python3 --version` |
| 9 | Ear node Python deps installed | `python3 -c "import onnxruntime, faster_whisper"` succeeds |
| 10 | Robot microphone / voice path is active | Speaking to G1 produces onboard audio multicast; see network section below |

---

## 2. Network and NIC

Do this first. Everything else depends on it.

### 2.1 Typical topology

```text
Dev PC NIC eno1: 192.168.123.222  ←── cable ──→  G1: 192.168.123.161
Multicast audio: 239.168.123.161:5555 UDP
```

Your NIC name may be `eth0`, `enp3s0`, etc. Use `ip link` on your machine. Do not copy `eno1` blindly.

### 2.2 Two values to record

```bash
ip -br addr
```

Record:

1. **NIC name** connected to the robot → `G1_NETWORK_INTERFACE`
2. **IP on that NIC**, e.g. `192.168.123.222` → `G1_MCAST_IFACE_IP`

### 2.3 Multicast receive check

Required before starting the ear node.

```bash
# replace eno1 with your NIC name
sudo tcpdump -i eno1 -n udp port 5555
```

Speak to G1 or clap near it:

- **Steady UDP packets** → multicast path OK; start the ear node
- **No packets at all** → do not start the ear node yet; see Troubleshooting → Ear node / multicast

---

## 3. External dependencies

Not bundled in this repo. See `third_party/README.md`. Minimal steps below.

### 3.1 Unitree SDK2

Locomotion and TTS via SDK2.

```bash
cd ~
git clone https://github.com/unitreerobotics/unitree_sdk2.git
cd unitree_sdk2
mkdir build && cd build
cmake ..
make -j$(nproc)
```

Confirm binary:

```bash
ls -l ~/unitree_sdk2/build/bin/g1_loco_client
```

Manual smoke test only with someone near the robot:

```bash
~/unitree_sdk2/build/bin/g1_loco_client --network_interface=eno1 --damp
```

If you see missing NIC or timeout, `G1_NETWORK_INTERFACE` is wrong or DDS/network is not up.

### 3.2 unitree_ros2 and Cyclone DDS

Follow [unitree_ros2](https://github.com/unitreerobotics/unitree_ros2):

1. Build Cyclone DDS workspace and `source` its `install/setup.bash`
2. `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`
3. Set `CYCLONEDDS_URI` with the **robot NIC name** in `<NetworkInterface name="...">`

Example — change the NIC name to yours:

```bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="eno1" priority="default" multicast="default" /></Interfaces></General></Domain></CycloneDDS>'
```

Every new terminal that runs ROS nodes must `source` ROS, Cyclone, and unitree_ros2.

### 3.3 Ollama

```bash
ollama serve   # if not already running

ollama pull qwen2.5:14b

curl -s http://127.0.0.1:11434/api/tags | grep qwen2.5
```

First `pull` is slow. Reserve about 9 GB disk. RAM 16 GB or more recommended for local 14B inference.

---

## 4. Python dependencies in this repo

```bash
cd /path/to/g1-hri-open-source

python3 -m pip install -r requirements.txt
python3 -m pip install -r requirements-ear.txt
```

Notes:

- `requirements.txt` — brain node: `requests`, `langdetect`, etc.
- `requirements-ear.txt` — ear node adds `onnxruntime`, `faster-whisper`, `opencc-python-reimplemented`
- On **first ear node start**, Whisper weights download from Hugging Face:
  - GPU path: `base` with `float16`
  - If GPU fails: CPU `large` with `int8` — slower but more likely to work

GPU path needs CUDA and matching `onnxruntime-gpu` / `faster-whisper`. Without GPU, first boot may take several extra minutes.

---

## 5. Configure `config/env.local.sh`

```bash
cd /path/to/g1-hri-open-source
cp config/env.example.sh config/env.local.sh
```

Edit `config/env.local.sh` for your machine:

| Variable | Purpose | Example / notes |
|---|---|---|
| `G1_HRI_ROOT` | Repo root | Usually auto-derived; leave default |
| `G1_ROS_WS` | ROS workspace in this repo | Default `$G1_HRI_ROOT/ros_ws` |
| `G1_NETWORK_INTERFACE` | NIC for SDK2 and TTS | `eno1` — same as Cyclone DDS |
| `G1_MCAST_IFACE_IP` | Local IP when joining multicast `239.168.123.161` | Must be IP on robot NIC; not `127.0.0.1` |
| `G1_LOCO_CLIENT_PATH` | Absolute path to `g1_loco_client` | `~/unitree_sdk2/build/bin/g1_loco_client` |
| `G1_TTS_CLI_PATH` | `g1_tts_cli` after colcon install | Under `ros_ws/install/.../g1_tts_cli` after build |
| `G1_LOG_DIR` | Conversation and plan jsonl logs | Default `~/.g1_hri/logs` |
| `G1_TTS_VOLUME` | TTS volume 0–100 | Default `100` |
| `OLLAMA_HOST` | Ollama base URL | Default `http://127.0.0.1:11434` |

Before running scripts in a **new terminal**:

```bash
source /opt/ros/foxy/setup.bash          # adjust for your ROS distro
# source cyclonedds and unitree_ros2 setup.bash
source /path/to/g1-hri-open-source/config/env.local.sh
```

---

## 6. Build ROS workspace in this repo

```bash
cd /path/to/g1-hri-open-source
source config/env.local.sh
source /opt/ros/foxy/setup.bash
# source cyclonedds and unitree_ros2

bash scripts/build_ros_ws.sh
source ros_ws/install/setup.bash
```

Success indicators:

- Terminal prints `Built. Source: source .../ros_ws/install/setup.bash`
- Files exist:
  - `ros_ws/install/g1_tts_bridge/lib/g1_tts_bridge/g1_tts_cli`
  - `ros2 pkg list | grep my_g1_audio`

If `g1_tts_bridge` link fails, Unitree SDK2 headers/libs are usually missing — redo section 3.1 and satisfy `g1_tts_bridge` CMake env.

Update `G1_TTS_CLI_PATH` in `env.local.sh` if you changed install layout.

---

## 7. Startup order on real robot

Use **4 to 5 terminals**. In each, `source` ROS, Cyclone, unitree_ros2, `config/env.local.sh`, and `ros_ws/install/setup.bash`.

### Terminal 0: Ollama

```bash
ollama serve
```

Skip if already running.

### Terminal 1: Unitree arm executor

```bash
ros2 run unitree_ros2_example g1_arm_action_example
```

Package and executable names depend on your unitree_ros2 install. This node subscribes to `/g1_arm_action_cmd` and runs preset arm motions on the robot.

### Terminal 2: Ear node

```bash
cd /path/to/g1-hri-open-source
bash scripts/run_ear.sh
```

Expected log lines, roughly in order:

1. `Silero VAD model loaded: .../silero_vad.onnx`
2. `Faster-Whisper model loaded on CUDA` or `on CPU`
3. `Ear node started, listening on 239.168.123.161:5555` with mono 16 kHz 16-bit and your iface IP

After speaking to G1:

- `Voice detected`
- `Running STT...`
- `Published: ...` with recognized text

### Terminal 3: Brain node

```bash
cd /path/to/g1-hri-open-source
bash scripts/run_brain.sh
```

Startup should print:

- `TTS CLI: .../g1_tts_cli`
- `Loco client: .../g1_loco_client`
- `Network: eno1` or your NIC name
- `Connected voice channel: /g1/voice_text`
- Log paths: `~/.g1_hri/logs/conversation_log.jsonl`, `agent_plan_log.jsonl`

Say a simple command such as “wave your hand”. The brain should plan JSON, then TTS or `/g1_arm_action_cmd`.

### Data flow

```text
G1 mic multicast UDP 5555
    → ear_service VAD + Whisper
    → /g1/voice_text
    → brain_update_service Ollama qwen2.5:14b
        → g1_tts_cli subprocess → robot speech
        → g1_loco_client subprocess → locomotion
        → /g1_arm_action_cmd → g1_arm_action_example → arm
```

---

## 8. Step-by-step verification

Run through on first bring-up.

### 8.1 ROS graph and topics

```bash
ros2 node list
# expect at least /g1_audio_bridge, /g1_ai_controller, and unitree nodes

ros2 topic info /g1/voice_text
ros2 topic echo /g1/voice_text --once
```

After speaking to G1, `echo` should show `std_msgs/String` field `data`.

### 8.2 Ollama alone

```bash
curl -s http://127.0.0.1:11434/api/chat -d '{
  "model": "qwen2.5:14b",
  "messages": [{"role":"user","content":"Say one word: OK"}],
  "stream": false
}' | head
```

Response with `message.content` means Ollama is OK. Check this if brain planning is slow.

### 8.3 TTS alone

```bash
source config/env.local.sh
$G1_TTS_CLI_PATH $G1_NETWORK_INTERFACE 0 $G1_TTS_VOLUME "test playback"
```

Robot should speak. `speaker_id`: `0` Chinese, `1` English.

### 8.4 Locomotion alone

Use caution. Stand clear of the robot.

```bash
$G1_LOCO_CLIENT_PATH --network_interface=$G1_NETWORK_INTERFACE --damp
```

### 8.5 Arm alone

```bash
ros2 topic pub --once /g1_arm_action_cmd std_msgs/msg/Int32 "{data: 25}"
```

`25` is chest-level wave, matching planner prompt. No motion → check Terminal 1 `g1_arm_action_example`.

### 8.6 Logs

```bash
tail -f ~/.g1_hri/logs/agent_plan_log.jsonl
tail -f ~/.g1_hri/logs/conversation_log.jsonl
```

On plan failure, `plan_result` often holds HTTP or parse error text.

---

## 9. Planning benchmark

Offline only. Does not control the robot. Needs Python and Ollama.

```bash
cd g1-hri-open-source/g1-planning-benchmark
python3 -m pip install -r requirements.txt

# 1) Dataset QC — should pass first
PYTHONPATH=. python3 scripts/run_qc.py

# 2) Evaluator unit tests
PYTHONPATH=. python3 -m unittest tests.test_evaluator -v

# 3) Smoke: small set, one repeat each
PYTHONPATH=. python3 -m src.runner.batch_runner --smoke --condition full

# 4) Full: 120 instructions × 3 runs = 360 — long run, writes runs/
PYTHONPATH=. python3 -m src.runner.batch_runner --condition full --repeats 3 --seed 0
```

Archived v1.1 paper results:

- Summary: `reports/full_condition_summary.md`
- Raw run: `runs/full/full_20260821T051022Z_d81f78bf/`
- A1/A2 and recovery: `reports/ablation_*.md`, `reports/replanning_recovery_*.md`

After your run, compare with:

```bash
PYTHONPATH=. python3 -m src.analysis.summarize_results --run-dir runs/full/<your_run_id>
```

---

## 10. Topics and planner tools

| Name | Type | Description |
|---|---|---|
| `/g1/voice_text` | `std_msgs/String` | Ear publishes recognized text |
| `/g1_arm_action_cmd` | `std_msgs/Int32` | Brain publishes preset arm action ID |

Planner JSON `tool` step `name` values used for physical HRI:

| name | Description |
|---|---|
| `execute_arm_action` | `action_id` and `action_name` |
| `move_robot_logic` | `direction` and optional `duration` |

Allowed `action_id` for `execute_arm_action`: `11,12,15,17,18,19,20,21,22,23,24,25,26,27,99`  
For waving, prefer `25` chest-level or `26` overhead.

`move_robot_logic` `direction` values: `forward`, `backward`, `left_strafe`, `right_strafe`, `turn_left`, `turn_right`, `stand_up`, `damp`, `start`.

---

## 11. Troubleshooting by symptom

### 11.1 Ear node crashes on start

| Log / symptom | Likely cause | Fix |
|---|---|---|
| `silero_vad.onnx not found` | colcon install or share dir missing | Re-run `bash scripts/build_ros_ws.sh`; confirm `ros_ws/install/my_g1_audio/share/my_g1_audio/silero_vad.onnx` |
| `Failed to load VAD model` | Corrupt ONNX or bad `onnxruntime` | Reinstall `onnxruntime`; copy `silero_vad.onnx` from source package |
| `Failed to load STT model` | Whisper download failed or bad CUDA | Check network / HF mirror; wait for CPU fallback; `pip install faster-whisper` |
| `ImportError: faster_whisper` | Ear deps missing | `pip install -r requirements-ear.txt` |

### 11.2 Ear node runs but never logs `Voice detected`

| Branch | Check | Fix |
|---|---|---|
| A. No multicast | `tcpdump -i <nic> udp port 5555` silent | Cable/NIC; enable G1 voice; on Wi-Fi pick correct NIC |
| B. Packets but wrong iface | Log shows `iface=0.0.0.0` or wrong IP | `export G1_MCAST_IFACE_IP=192.168.123.xxx` and restart ear |
| C. Packets and iface OK, no VAD | Noise or mic gain | Speak clearly near G1; VAD threshold in code is strict: `vad_prob_limit=0.45` |
| D. `Voice detected` but no `Published` | STT dropped audio | Log `STT dropped non zh/en` → use Chinese or English; `low language confidence` → louder speech, less noise |

### 11.3 Ear node: garbled or clipped text

- Install OpenCC: `pip install opencc-python-reimplemented` for traditional → simplified Chinese
- CPU `large` model is slow; wait longer at end of utterance
- Clipped start: code has pre-roll; move closer and reduce pause before first word

### 11.4 Brain node does not receive `/g1/voice_text`

```bash
ros2 topic hz /g1/voice_text
```

- **hz is 0** → ear not publishing; see 11.2
- **hz OK but brain idle** → rare QoS mismatch; brain uses `BEST_EFFORT`; confirm `ros2 node info /g1_ai_controller` subscribes to the topic
- **Mixed ROS_DOMAIN_ID** → same value in all terminals, e.g. `export ROS_DOMAIN_ID=0`

### 11.5 Brain node: planning fails or hangs

| Branch | Check | Fix |
|---|---|---|
| A. Ollama down | `curl http://127.0.0.1:11434/api/tags` fails | `ollama serve` |
| B. Wrong model | HTTP 404 in logs | `ollama pull qwen2.5:14b`; do not change model tag |
| C. First inference slow | 14B on CPU may take 30s+ | Check timestamps in `agent_plan_log.jsonl`; use GPU Ollama if possible |
| D. JSON parse fail | `plan parse` in logs | Benchmark uses temperature 0; live Ollama default may differ — lower temperature in Modelfile |
| E. Connection refused | `Connection refused 11434` | Check `OLLAMA_HOST` and firewall |

### 11.6 TTS: plan OK but robot silent

```bash
$G1_TTS_CLI_PATH $G1_NETWORK_INTERFACE 0 $G1_TTS_VOLUME "test"
```

| Branch | Symptom | Fix |
|---|---|---|
| A. Manual fails | `code != 0` | `G1_TTS_CLI_PATH` executable; NIC name; robot TTS service on |
| B. Manual OK, auto fails | Log `TtsMaker stopped/failed` | Read stderr; prior TTS may still be running |
| C. User said stop | `stop_speaking` by design | Normal; issue a new command |
| D. Path error | `No such file` | Update `G1_TTS_CLI_PATH` in `env.local.sh` |

### 11.7 Locomotion: walk / stand_up / damp no response

| Branch | Check | Fix |
|---|---|---|
| A. Log shows command then SDK error | Run logged command manually | Wrong NIC, `g1_loco_client` not executable, robot not in controllable mode |
| B. `指令执行超时` / timeout | SDK stuck | 30s timeout; try `--damp` then `--start` |
| C. No `move_robot_logic` in plan | User only asked to wave | Expected: non-motion commands do not trigger walk |
| D. `set_velocity` missing params | Plan missing duration | Inspect `move_robot_logic` args in `agent_plan_log.jsonl` |

### 11.8 Arm: wave does nothing

1. `ros2 topic echo /g1_arm_action_cmd` shows `data: 25` etc.
2. Terminal 1 `g1_arm_action_example` running without errors
3. DDS to robot: `ros2 topic list` shows unitree topics
4. Invalid `action_id` should be blocked by planner schema; if manual pub fails, see unitree_ros2 example docs

### 11.9 ROS / DDS: nodes start but robot unreachable

1. `export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`
2. `CYCLONEDDS_URI` NIC matches `G1_NETWORK_INTERFACE`
3. Disable VPN or extra virtual NICs that steal DDS traffic
4. Multi-machine domain ID and firewall: `sudo ufw status`

### 11.10 Benchmark fails

| Symptom | Fix |
|---|---|
| `run_qc.py` fails | Do not run batch; fix data — bundle is frozen v1.1 |
| Ollama timeout | Same as 11.5; Full 360 takes hours |
| Numbers differ from paper | Use `--seed 0`, `--repeats 3`, `--condition full`, model `qwen2.5:14b` |
| Disk full | Each run writes under `runs/<condition>/<id>/`; reserve several GB |

---

## 12. License and third-party notes

- `silero_vad.onnx` is distributed with this bundle; follow Silero VAD license terms.
- `unitree_sdk2` and `unitree_ros2` follow Unitree official repo licenses; their source is not included here.
- Release copy `brain_update.py` removed hardcoded absolute paths; your local `unitree_ros2_ws` sources were not modified.
