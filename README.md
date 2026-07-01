# AI Audio Runtime

本地优先的实时字幕、按键交替传译、虚拟麦克风语音输出 MVP。

## 当前范围

当前仓库先从一个可部署的骨架开始，而不是一次性接入完整模型栈。第一版可运行目标用于验证运行时链路形状，不需要下载模型：

```text
microphone/system audio -> ASR -> translation -> TTS -> speaker/virtual mic
```

核心使用模式：

- 系统音频实时字幕：抓取 macOS 系统音频（ScreenCaptureKit），为浏览器视频、播放器或会议软件生成实时字幕。
- 快捷键交替传译：按住自定义快捷键说中文，松开后自动转换成选择的外语，并通过扬声器输出。
- 虚拟麦克风输出：后续将合成语音路由到会议软件的麦克风输入。

## 硬件要求

| 项目 | 最低 | 推荐 |
| --- | --- | --- |
| 芯片 | Apple M1 | M2 Pro 及以上 |
| 内存 | 16 GB | 32 GB |
| macOS | 13.0 (Ventura) | 15.0+ |

详细说明见 [架构说明](docs/ARCHITECTURE.md) 的"硬件最低要求"章节。

## 快速开始

```bash
python3 scripts/check_environment.py
python3 scripts/run_mock_pipeline.py --text "你好，我想确认一下今天的会议安排" --target-language en
```

## 文档

- [执行计划](docs/EXECUTION_PLAN.md)
- [需求表与阶段实现表](docs/REQUIREMENTS_AND_PHASES.md)
- [架构说明](docs/ARCHITECTURE.md)
