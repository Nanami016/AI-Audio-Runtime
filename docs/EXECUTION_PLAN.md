# AI Audio Runtime 执行计划

## 执行状态

- [x] Phase 0: 初始化仓库结构和执行状态追踪文档。
- [x] Phase 0: 添加本地环境自检脚本。
- [x] Phase 0: 添加 mock 端到端运行时链路。
- [x] Phase 0: 执行本地部署自检。
- [x] Phase 0: 执行 mock 语音翻译链路。
- [ ] Phase 1: 验证 ScreenCaptureKit 系统音频采集（无需安装虚拟音频设备）。
- [ ] Phase 1: 集成 Qwen3-ASR-1.7B（MLX）作为 ASR 后端。
- [ ] Phase 1: 添加麦克风采集和 VAD 分段。
- [ ] Phase 1: 添加 macOS 系统音频采集路径（ScreenCaptureKit），覆盖浏览器视频、播放器和会议软件。
- [ ] Phase 1: 添加悬浮字幕 UI。
- [ ] Phase 1: 添加源语种和目标语种手动选择。
- [ ] Phase 2: 添加自定义快捷键配置。
- [ ] Phase 2: 添加按住快捷键说话、松开后自动处理的麦克风录音流程。
- [ ] Phase 2: 添加中文到目标语言的翻译后端。
- [ ] Phase 2: 添加低延迟 TTS 后端。
- [ ] Phase 2: 将合成语音路由到扬声器输出，形成可单独使用的快捷键交替传译模式。
- [ ] Phase 3: 将合成语音路由到虚拟麦克风输出（此时需要 BlackHole/Loopback）。
- [ ] Phase 3: 添加会议软件设备验证流程。
- [ ] Phase 4: 添加声纹资料录制流程。
- [ ] Phase 4: 集成声纹克隆/TTS profile。
- [ ] Phase 5: 打包 macOS 应用和安装器。

## 推荐部署路径

详细需求、优先级、验收标准和阶段门禁见 [需求表与阶段实现表](REQUIREMENTS_AND_PHASES.md)。

### Phase 0: 本地骨架

目标：在不下载模型的前提下，证明仓库可以执行本地链路和自检。

交付物：

- 仓库结构
- 环境自检脚本
- Mock 运行时链路
- 执行计划

### Phase 1: 实时字幕 MVP

目标：监听 macOS 当前播放出来的系统音频，并显示翻译后的实时字幕。第一阶段不要求集成到会议软件里，浏览器视频、播放器、会议软件等只要能从系统音频链路采集到音频，都属于目标场景。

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
- 从第一天开始记录各阶段延迟。
- 源语种和目标语种由用户手动选择，不做自动语种检测。

### Phase 2: 快捷键交替传译

目标：作为独立功能使用。用户可以配置快捷键，按住快捷键时通过麦克风收中文，松开后自动识别、翻译成当前选择的外语，并通过扬声器输出。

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

目标延迟：

- 短会议语句在松开快捷键后 1 到 3 秒内出声。
- 延迟预算拆解见 [架构说明](ARCHITECTURE.md) 的"延迟预算拆解"章节。

### Phase 3: 虚拟麦克风输出

目标：将翻译后的 TTS 音频作为麦克风输入发送到 Zoom、Teams、Meet 或 Discord。

实现要点：

- 使用 BlackHole/Loopback/VB-CABLE 作为虚拟音频设备。
- 在产品闭环验证前，避免自研虚拟音频驱动。

### Phase 4: 声纹资料

目标：录制和管理用户声音样本，为后续 TTS 声音克隆做准备。

实现要点：

- 先存储干净的声音样本和元数据。
- 在基础语音翻译闭环稳定后，再集成声音克隆服务。

## 部署门禁

- [x] 环境自检通过。
- [x] Mock 运行时链路通过。
- [ ] 音频输入设备枚举可用，能识别麦克风。
- [ ] ScreenCaptureKit 能采集系统音频并送入 ASR 链路。
- [ ] ASR 后端能识别本地样本并返回文本。
- [ ] 字幕窗口能显示增量句段。
- [ ] 源语种和目标语种可手动选择。
- [ ] 自定义快捷键可配置并能触发按住录音、松开转换。
- [ ] 快捷键交替传译能采集中文、转换为选择的外语，并通过扬声器播放目标语言语音。
- [ ] 会议软件中虚拟麦克风能收到合成语音。

## 当前执行记录

- 2026-06-26: 已创建初始执行计划和本地 MVP 骨架。
- 2026-06-26: `python3 scripts/check_environment.py` 已通过。检测到 Python 3.14.6、macOS arm64 和 ffmpeg。进入 Phase 1 前，macOS 虚拟音频仍需要安装 BlackHole 或选择 Loopback。
- 2026-06-26: `python3 scripts/run_mock_pipeline.py --text "我想确认一下今天的会议安排" --target-language en` 已通过，返回 `I would like to confirm today's meeting schedule.`
- 2026-06-26: Phase 1 实时字幕范围已扩展为 macOS 扬声器输出/系统音频字幕，第一阶段不绑定会议软件；浏览器视频、播放器和会议软件都按同一音频采集链路处理。
- 2026-06-26: 追加独立快捷键交替传译模式：用户按住自定义快捷键说中文，松开后转换为选择的外语，并通过扬声器输出。
- 2026-06-26: 新增 [需求表与阶段实现表](REQUIREMENTS_AND_PHASES.md)，用于按需求 ID、阶段门禁和执行状态追踪后续开发。
- 2026-07-01: 系统音频采集方案从 BlackHole 优先改为 ScreenCaptureKit 优先。字幕链路不再需要安装 BlackHole 或 Loopback。
- 2026-07-01: 快捷键模式命名从"同声传译"修正为"交替传译"。
- 2026-07-01: ASR 后端确认为 MLX（非 vLLM），已在 qwen3-asr-server 项目验证可用。
- 2026-07-01: 新增源语种手动选择（R-016）、硬件最低要求和延迟预算拆解。

## 下一批命令

验证 ScreenCaptureKit 音频采集：

```bash
python3 scripts/check_environment.py
python3 scripts/run_mock_pipeline.py --audio-route virtual_mic
```
