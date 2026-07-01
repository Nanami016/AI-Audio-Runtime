# AI Audio Runtime 架构说明

## 产品形态

产品有三条链路：

```text
Listen path:
macOS system audio -> VAD -> ASR -> translation -> subtitle overlay

Speak path:
microphone -> VAD -> ASR -> translation -> TTS -> speaker or virtual microphone
```

另外保留一个可独立使用的快捷键交替传译模式：

```text
custom hotkey down -> microphone recording
custom hotkey up   -> ASR -> translation -> TTS -> speaker
```

> 命名说明：该模式是交替传译（consecutive interpretation），用户先说完一段话再翻译，而非同声传译（simultaneous interpretation，边说边译）。

## 组件

### 桌面应用

负责设备选择、快捷键、字幕、源/目标语种选择、设置和会话状态。

快捷键交替传译模式需要提供：

- 自定义快捷键配置。
- 目标语言选择。
- 源语言选择（手动指定，不做自动语种检测）。
- 按下开始录音、松开停止录音的状态反馈。
- 扬声器输出设备选择。

推荐第一版实现：

- Python + PySide6：最快验证原型。
- Tauri + Rust audio layer：更适合正式桌面端基础。

### 音频运行时

负责音频采集、播放、路由、缓冲和延迟测量。

采集策略按用途分两类：

- 系统音频采集（字幕链路）：优先使用 ScreenCaptureKit（macOS 13+），直接抓取系统音频流，无需用户安装或配置虚拟音频设备。浏览器视频、播放器和会议软件都通过同一系统音频链路进入字幕流程。
- 麦克风采集（快捷键交替传译链路）：使用 CoreAudio / PortAudio 直接读取麦克风输入，无需额外虚拟设备。

快捷键交替传译模式使用麦克风作为输入，默认使用扬声器作为输出，不依赖虚拟麦克风。虚拟麦克风输出属于后续扩展链路（Phase 3）。

虚拟音频设备（BlackHole / Loopback）仅在 Phase 3 虚拟麦克风输出时需要——将 TTS 音频路由到会议软件的麦克风输入。字幕链路不需要虚拟音频设备。

第一版部署应优先使用现成虚拟音频设备：

- macOS: BlackHole or Loopback（仅用于虚拟麦克风输出）
- Windows: VB-CABLE or Voicemeeter

> 历史决策：原方案优先使用 BlackHole 抓取系统音频。现改为 ScreenCaptureKit 优先，理由是 ScreenCaptureKit 不需要用户改系统音频配置（BlackHole 需要手动建多输出设备，且会影响系统音量控制），体验更好。BlackHole 保留给虚拟麦克风输出场景。

### 语种选择

源语种由用户在会话开始时手动选择（如中文、英语、日语）。不做自动语种检测。目标语种同样由用户选择。

约束：

- 第一版不做非语音分类（音乐/音效不排除）。
- 第一版不做多说话人分离（多人同时说话时混合处理）。
- 这些约束在后续版本根据实际需求再评估。

### ASR 服务

主要目标：Qwen3-ASR-1.7B，已验证可用。

- 推理后端：MLX（Apple Silicon 原生），已在 `qwen3-asr-server` 项目中验证。
- 部署方式：本地 FastAPI 服务（OpenAI 兼容 API），默认监听 `http://127.0.0.1:8000`。
- 量化：8-bit，模型占用约 1.7GB 内存。

重要约束：

- 流式模式没有 timestamps，第一版按句段级输出处理。
- 使用 `--preload` 启动消除首次请求延迟。

### 翻译服务

从可替换接口开始。第一版后端可以是在线 API 或本地 LLM，取决于延迟和隐私要求。

延迟敏感场景（快捷键交替传译）建议优先使用云端翻译 API 以保证响应速度。

### TTS 服务

从可替换接口开始。第一版应优先保证低延迟和可懂度，声音克隆可以后置。

第一版应使用流式 TTS（收到首个 chunk 即可开始播放），而非等整句合成完再播放。

### 声纹资料存储

存储用户声音样本和元数据。该模块应在接入声音克隆后端前实现，保证样本可迁移。

## 运行时事件字段

每个处理过的语句都应输出延迟元数据：

```text
capture_ms
vad_ms
asr_ms
translation_ms
tts_ms
output_ms
total_ms
```

这些数字是产品关键指标，因为会议场景的可用性取决于端到端延迟。

### 延迟预算拆解

两条链路的延迟目标不同，预算分配也不同：

**Listen path（实时字幕）——目标：语音段结束后 1~2 秒内显示字幕**

| 阶段 | 预算 (ms) | 说明 |
| --- | --- | --- |
| capture_ms | <= 50 | ScreenCaptureKit 流式采集，几乎无延迟 |
| vad_ms | 150 ~ 300 | 端点检测，包含静音等待时间 |
| asr_ms | 300 ~ 800 | MLX 本地推理，取决于段长度 |
| translation_ms | 300 ~ 800 | 云端 API 较快，本地 LLM 较慢 |
| output_ms | <= 50 | 字幕 UI 刷新 |
| **total_ms** | **800 ~ 2000** | 可接受的字幕延迟范围 |

**Speak path（快捷键交替传译）——目标：松开快捷键后 1~3 秒内开始播放目标语言语音**

| 阶段 | 预算 (ms) | 说明 |
| --- | --- | --- |
| capture_ms | <= 50 | 录音已完成，仅读取延迟 |
| asr_ms | 400 ~ 800 | 完整语句，比字幕段更长 |
| translation_ms | 500 ~ 1000 | 完整句子翻译 |
| tts_ms | 300 ~ 600 | 到首个可播放 chunk 的时间 |
| output_ms | <= 100 | 播放启动 |
| **total_ms** | **1250 ~ 2550** | 在 1~3 秒预算范围内 |

关键结论：

- 要打到 1 秒下限，翻译必须走云端 API，TTS 必须流式首包。
- 短句（< 10 秒音频）在本地全链路下有望控制在 3 秒以内。
- 翻译和 TTS 的后端选择（云端 vs 本地）直接影响能否达标，需要在 Phase 2B 做对比测试。

## 硬件最低要求

开发环境：MacBook Pro M5 32GB。

| 项目 | 最低要求 | 推荐配置 | 说明 |
| --- | --- | --- | --- |
| 芯片 | Apple M1 | M2 Pro 及以上 | ASR 使用 MLX，M1 可跑但推理较慢 |
| 内存 | 16 GB | 32 GB | ASR 约 2GB + 翻译/TTS（若本地）+ 应用开销 |
| macOS | 13.0 (Ventura) | 15.0+ | ScreenCaptureKit 音频采集需 13.0+ |
| 磁盘 | 10 GB 可用 | 20 GB | 模型文件 + 应用 + 缓存 |

> 8GB 内存机型不建议运行。ASR 模型 + 系统 + 应用基础开销已接近上限，本地翻译或 TTS 会触发交换导致延迟飙升。若翻译和 TTS 均走云端，8GB 勉强可跑字幕链路，但不保证体验。

## 线程模型

实时音频采集不能被模型推理阻塞，否则会丢帧。三条链路需要独立的执行线程：

```text
Capture thread          Processing worker          UI thread (main)
+--------------+       +------------------+       +--------------+
| audio frames | ----> | VAD -> ASR -> ...| ----> | signal/slot  |
| ring buffer  | queue | (blocking worker)| event | PySide6 main |
+--------------+       +------------------+       +--------------+
     不可阻塞              可阻塞（模型推理）            只做渲染
```

- 采集线程：持续从音频源拉取帧到环形缓冲，任何情况下不被阻塞。当缓冲超过阈值时丢弃旧帧而非等待。
- 处理 worker：从队列取出音频段，依次执行 VAD -> ASR -> translation -> TTS。这是耗时操作，允许阻塞。
- UI 线程：PySide6 主线程。通过 Qt signal/slot 接收处理结果，只负责渲染字幕和更新状态，不做任何耗时计算。

快捷键交替传译模式为一次性任务：松开快捷键后向处理 worker 提交一个完整的录音片段，走完整个 pipeline 后通过 signal 通知 UI 播放。

## 配置管理

用户设置需要持久化。第一版使用单个 TOML 配置文件：

```text
~/.config/ai-audio-runtime/config.toml
```

配置项：

| 分组 | 字段 | 说明 |
| --- | --- | --- |
| hotkey | key, modifiers | 自定义快捷键 |
| language | source, target | 源语种、目标语种 |
| asr | endpoint | ASR 服务地址，默认 `http://127.0.0.1:8000` |
| translation | backend, api_key, model | 翻译后端及凭证 |
| tts | backend, api_key, model | TTS 后端及凭证 |
| devices | input, output | 音频输入/输出设备 |

容错策略：

- 配置文件缺失时使用内置默认值启动。
- 单个字段格式错误时跳过该项并使用默认值，不崩溃。
- 运行时通过 UI 修改设置后立即写入文件。

## 后端接口契约

各环节应定义统一接口（Python Protocol / ABC），让 mock 实现和真实实现共享同一个签名。Phase 1 开始前应完成以下接口定义，使 mock pipeline 自动验证接口形状：

```python
from typing import Protocol


class ASRBackend(Protocol):
    def transcribe(self, audio_bytes: bytes, language: str) -> "TranscriptResult": ...


class TranslationBackend(Protocol):
    def translate(self, text: str, source_lang: str, target_lang: str) -> str: ...


class TTSBackend(Protocol):
    def synthesize(self, text: str, language: str) -> bytes: ...
```

每个接口的 mock 实现已在 Phase 0 的 `MockAudioRuntime` 中验证链路形状。Phase 1+ 的工作是逐个替换 mock 为真实实现，而不需要改 pipeline 编排逻辑。

容错策略（运行时）：

- ASR 超时：保留最后有效字幕，显示"识别中..."状态。
- 翻译失败：显示原文 + 错误提示，不阻断字幕流。
- TTS 失败：快捷键模式下播放提示音并显示错误，不影响字幕链路。
