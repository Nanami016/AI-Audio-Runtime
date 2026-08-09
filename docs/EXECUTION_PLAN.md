# AI Audio Runtime 执行计划

> 状态图例：`[ ]` 未开始 · `[~]` 进行中 · `[x]` 已完成 · `[?]` 需要确认
>
> 本文件是当前唯一执行依据。每完成一个步骤，立即更新对应状态；全部完成后同步更新 `REQUIREMENTS_AND_PHASES.md`。

## 项目现状

- Phase 0 已提交：文档、环境自检、基础测试。
- 已有一批未提交的 Phase 1 代码骨架：`config.py`、`interfaces.py`、`asr_client.py`、`translation_client.py`、`audio/mic_capture.py`、`audio/vad.py`、`pipeline_real.py`、`ui/subtitle_window.py`、`app.py`。
- 尚未验证：真实 ASR 联调、麦克风采集、字幕 UI 启动、端到端 pipeline。
- 尚未实现：ScreenCaptureKit 系统音频采集、快捷键交替传译、TTS、虚拟麦克风、打包。

## 模型与资源选型

### ASR（已验证）

- 模型：Qwen3-ASR-1.7B，8-bit MLX 量化。
- 推理方式：由独立项目 `qwen3-asr-server`（FastAPI + MLX）提供 OpenAI/Whisper 兼容 API，本项目通过 HTTP 调用，不加载模型。
- 模型实际路径：`/Users/kazami_kei/llm/mlx-community/Qwen3-ASR-1.7B-8bit`
- 服务加载路径：`qwen3-asr-server/models/Qwen3-ASR-1.7B` 是指向上述路径的符号链接。
- 服务端口：本机 8000 被其他服务占用，使用 8001。

### 翻译（待确认，建议先 stub）

- Phase 1 先用 `StubTranslator` 跑通链路，不引入外部依赖。
- 备选后端（已实现 OpenAI 兼容 adapter）：
  - 云端：OpenAI、DeepSeek 或其他 OpenAI 兼容 API。
  - 本地：Ollama / LM Studio 提供的 OpenAI 兼容端点。
- 若使用本地翻译模型，建议放在 `~/llm/` 下（与 ASR 模型同级），通过配置引用，不复制进本仓库。

### TTS（Phase 2 待确认）

- 候选：
  - 云端：OpenAI TTS、Azure TTS、ElevenLabs（低延迟，但需 API key）。
  - 本地：Kokoro（Apple Silicon 可跑，轻量）、Piper。
  - 折中：Edge-TTS（免费、走网络、低延迟）。
- 本地 TTS 模型建议放在 `~/llm/tts/` 下，通过配置引用。

### VAD

- Phase 1：使用现有零依赖 `EnergyVAD`（RMS 能量阈值），够 MVP。
- Phase 2 再评估 silero-vad / webrtcvad；本地模型若使用，放 `~/llm/vad/`。

## 目标目录结构

```text
AI-Audio-Runtime/
├── .venv/                          # uv 管理，不提交
├── pyproject.toml                  # 项目元数据 + 依赖声明
├── uv.lock                         # 依赖锁文件
├── README.md
├── Makefile                        # check / test / run / start-asr
├── config/
│   └── config.toml                 # 默认配置（运行时复制到 ~/.config/ai-audio-runtime/）
├── docs/
│   ├── EXECUTION_PLAN.md           # 本文件：执行计划
│   ├── REQUIREMENTS_AND_PHASES.md  # 需求表
│   └── ARCHITECTURE.md             # 架构说明
├── scripts/
│   ├── check_environment.py        # 环境自检
│   ├── test_asr.py                 # ASR 本地样本联调（Phase 1）
│   ├── start_asr.sh                # 启动 qwen3-asr-server（8001）并等待健康检查
│   └── list_devices.py             # 音频设备枚举 CLI
├── src/ai_audio_runtime/
│   ├── __init__.py
│   ├── app.py                      # 桌面应用入口
│   ├── config.py                   # TOML 配置加载
│   ├── interfaces.py               # ASR / Translation / TTS 协议
│   ├── pipeline_real.py            # 实时 pipeline 编排
│   ├── asr_client.py               # MLX ASR HTTP 客户端
│   ├── translation_client.py       # 翻译 adapter（stub + OpenAI 兼容）
│   ├── tts_client.py               # TTS adapter（Phase 2 新增）
│   ├── audio/
│   │   ├── __init__.py
│   │   ├── mic_capture.py          # sounddevice 麦克风采集
│   │   ├── system_capture.py       # ScreenCaptureKit Python bridge（Phase 1 新增）
│   │   ├── vad.py                  # EnergyVAD 分段
│   │   └── ring_buffer.py          # 环形缓冲（如需独立，Phase 1 评估）
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── subtitle_window.py      # 悬浮字幕窗
│   │   └── control_panel.py        # 控制面板（可从 app.py 拆分）
│   └── hotkey/
│       ├── __init__.py
│       └── hotkey_manager.py       # Phase 2 新增
├── native/
│   └── screen_capture/             # Swift helper（Phase 1 新增）
│       ├── Package.swift
│       └── Sources/ScreenCaptureKitHelper/
│           ├── main.swift
│           └── AudioStreamer.swift
├── tests/
│   ├── test_config.py              # Phase 1 新增
│   ├── test_vad.py                 # Phase 1 新增
│   ├── test_asr_client.py          # Phase 1 新增
│   ├── test_translation.py         # Phase 1 新增
│   └── test_pipeline_real.py       # Phase 1 新增
├── assets/
│   ├── audio/samples/              # 测试音频样本（WAV）
│   └── icons/                      # 应用图标（Phase 5）
└── models/
    └── README.md                   # 说明模型路径引用方式，不放模型本体
```

模型存放约定：

- 大模型统一放在 `~/llm/`（已有 ASR 模型），项目仓库只保存引用路径说明。
- 本仓库 `models/` 目录仅放说明文档，不提交模型文件或符号链接。
- 运行配置中的模型路径通过 `config.toml` 指定。

## 环境管理决策

- [x] 使用 uv 管理环境（本机已装 uv 0.11.16）。
- [ ] 将运行依赖写入 `pyproject.toml`：sounddevice、PySide6、numpy、requests。
- [ ] 开发依赖加入 pytest。
- [ ] 用 `uv sync` 生成 `uv.lock` 并重建 `.venv`，统一用 `uv run` 启动应用和测试。
- [ ] ASR 服务（qwen3-asr-server）保持独立项目，不并入本仓库依赖；通过 `scripts/start_asr.sh` 管理。

## 待用户确认的决策

- [ ] 翻译后端：先用 stub 跑通链路，还是直接接云端/本地 LLM？
- [ ] TTS 后端：Phase 2 使用哪个（OpenAI TTS / Azure / ElevenLabs / Kokoro / Edge-TTS）？
- [ ] 系统音频采集：确认允许申请 macOS 屏幕录制权限（ScreenCaptureKit）？

## Phase 1：实时字幕 MVP

目标：监听 macOS 系统音频或麦克风，经 VAD、ASR、翻译后显示实时字幕。

链路：

```text
macOS system audio or microphone
-> VAD
-> Qwen3-ASR-1.7B (MLX)
-> translation
-> subtitle overlay
```

实现要点：

- 使用 ScreenCaptureKit（macOS 13+）采集系统音频，无需安装 BlackHole 或 Loopback。
- 第一阶段字幕 UI 作为独立悬浮窗存在，不嵌入 Zoom、Teams、Meet 或浏览器页面。
- 先做句段级字幕，因为 Qwen3-ASR 流式模式不提供 timestamps。
- 源语种和目标语种由用户手动选择，不做自动语种检测。

> Phase 1 以"先验证核心风险、再补外围"为顺序：ASR 是最大不确定性，优先跑通。

- [x] P1-1 环境准备：`pyproject.toml` 补齐依赖，`uv sync` 生成 `uv.lock`，新增 `scripts/start_asr.sh`（8001 端口，等待 `/health`）。
- [x] P1-2 ASR 联调（本地样本）：启动 qwen3-asr-server，用 `assets/audio/samples/` 的 WAV 验证转写、语种、延迟记录。
- [x] P1-3 接口契约：落实 `interfaces.py`，为 ASR/翻译/TTS 补协议测试。
- [x] P1-4 配置管理：补齐默认 `config/config.toml`、加载/容错测试。
- [x] P1-5 设备枚举：实现 `scripts/list_devices.py`，枚举麦克风/扬声器。
- [x] P1-6 麦克风采集：验证 `MicCapture` 能持续采集 16kHz PCM 帧。
- [x] P1-7 VAD 分段：为 `EnergyVAD` 补单元测试并调参（静音阈值、最短语音、尾部静音）。
- [x] P1-8 翻译后端：接上目标翻译实现（stub 或所选后端），补测试。
- [x] P1-9 无 UI 链路验证：WAV 文件 -> ASR -> 翻译，验证事件流和延迟字段。
- [x] P1-10 字幕 UI：验证悬浮窗置顶、透明度、文本刷新。
- [~] P1-11 实时 pipeline：采集线程 -> VAD -> ASR -> 翻译 -> UI 事件全链路（等待首次实测）。
- [x] P1-12 应用入口：启动 `app.py`，手动验证麦克风字幕。
- [ ] P1-13 ScreenCaptureKit：编写 `native/screen_capture/` Swift helper，包含屏幕录制权限检测与错误提示。
- [ ] P1-14 系统音频字幕：Swift helper 音频接入 `audio/system_capture.py`，验证浏览器视频场景。
- [ ] P1-15 端到端验证：按延迟门禁验收，记录各阶段延迟。
- [ ] P1-16 打包选型：确定 macOS 打包工具（pyinstaller 或 briefcase），确认 Swift helper 的打包方式（bundle 或独立二进制）。
- [ ] P1-17 收尾：更新文档、补充测试、git 提交。

### Phase 1 验收门禁

- [ ] 环境用 uv 可复现：`uv sync` 后能运行测试和 `app.py`。
- [ ] 本地 WAV 样本能返回稳定 transcript，ASR 延迟可记录。
- [ ] 麦克风实时语音可显示字幕，语音段结束后 1~2 秒内显示。
- [ ] 字幕窗口独立置顶，不嵌入具体应用。
- [ ] 系统播放音频时，ScreenCaptureKit 能采集并出字幕；权限缺失时有明确提示。
- [ ] 每个语音片段记录 capture/vad/asr/translation/output/total 延迟。

## Phase 2：快捷键交替传译

目标：按住快捷键时通过麦克风收中文，松开后自动识别、翻译成当前选择的外语，并通过扬声器输出。

链路：

```text
custom hotkey down
-> microphone recording
custom hotkey up
-> ASR
-> translation
-> TTS
-> local speaker
```

交互要求：

- 快捷键可自定义。
- 目标语言可选择。
- 按住快捷键期间持续录音。
- 松开快捷键后自动停止录音并开始转换。
- 第一版默认从扬声器输出，不依赖虚拟麦克风。

> 该模式为交替传译（consecutive interpretation），用户先说完一段话再翻译，非同声传译。

- [ ] P2-1 全局快捷键：实现可配置快捷键监听（按下/松开事件）。
- [ ] P2-2 按住录音：按下开始麦克风录音，松开生成完整音频片段。
- [ ] P2-3 TTS 后端：接入所选 TTS，生成目标语言语音（新增 `tts_client.py`）。
- [ ] P2-4 扬声器播放：播放 TTS 音频，支持选择输出设备。
- [ ] P2-5 交替传译闭环：验证"说中文 -> 松开 -> 1~3 秒内播外语"。
- [ ] P2-6 延迟测量与调优：记录各阶段延迟，对照预算拆解（ASR 400~800ms、翻译 500~1000ms、TTS 首包 300~600ms）。

## Phase 3：虚拟麦克风输出

目标：将翻译后的 TTS 音频作为麦克风输入发送到 Zoom、Teams、Meet 或 Discord。

实现要点：

- 使用 BlackHole/Loopback/VB-CABLE 作为虚拟音频设备。
- 在产品闭环验证前，避免自研虚拟音频驱动。

- [ ] P3-1 虚拟设备验证：确认 BlackHole/Loopback 安装与路由可用。
- [ ] P3-2 输出路由：将 TTS 音频写入虚拟麦克风。
- [ ] P3-3 会议软件验证：Zoom/Teams/Meet/Discord 至少一个能收到合成语音。

## Phase 4：声纹资料与声音克隆

目标：录制和管理用户声音样本，为后续 TTS 声音克隆做准备。

实现要点：

- 先存储干净的声音样本和元数据。
- 在基础语音翻译闭环稳定后，再集成声音克隆服务。

- [ ] P4-1 声纹资料管理：录制、保存、回放、删除样本和元数据。
- [ ] P4-2 声音克隆集成：选定 voice profile 后 TTS 生成对应音色语音。

## Phase 5：打包发布

目标：将可用功能打包为 macOS 桌面应用。

- [ ] P5-1 macOS 应用打包：基于 P1-16 的选型生成可安装应用包，包含权限说明和启动检查。
- [ ] P5-2 安装验证：非开发模式安装、授权并启动核心功能。

## 执行记录

- 2026-06-26: 创建初始执行计划和本地 MVP 骨架。
- 2026-06-26: 环境自检通过（Python 3.14.6、macOS arm64、ffmpeg）。
- 2026-06-26: Phase 1 实时字幕范围扩展为系统音频字幕，不绑定会议软件。
- 2026-06-26: 追加快捷键交替传译模式。
- 2026-07-01: 系统音频采集从 BlackHole 优先改为 ScreenCaptureKit 优先。
- 2026-07-01: 快捷键模式命名从"同声传译"修正为"交替传译"。
- 2026-07-01: ASR 后端确认为 MLX（非 vLLM），已在 qwen3-asr-server 项目验证可用。
- 2026-07-01: 新增源语种手动选择、硬件最低要求和延迟预算拆解。
- 2026-08-09: 移除 Phase 0 mock 链路，改用 uv 管理环境。
- 2026-08-09: 合并 plan.md 至本文件，统一执行计划。
- 2026-08-09: uv 环境重建完成，8 个单元测试通过；ASR 服务在 8001 联调成功（30s 样本约 2s 完成转写）。
- 2026-08-09: 补齐默认配置、设备枚举脚本、GUI 冒烟测试和麦克风采集验证（1s 32 帧）；P1-1~P1-10、P1-12 完成，等待首次端到端实测。

## 下一批命令

验证 ScreenCaptureKit 音频采集：

```bash
uv sync
uv run python scripts/check_environment.py
```
