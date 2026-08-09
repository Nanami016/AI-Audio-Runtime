# 启动与测试清单

填写人：__________ 日期：__________

状态图例：`✅` 通过 · `❌` 失败 · `⬜` 未测试

## 前置条件

| 编号 | 检查项 | 命令 / 操作 | 预期结果 | 状态 | 备注 |
| --- | --- | --- | --- | --- | --- |
| P-1 | 项目依赖已安装 | `uv sync` | 无错误，生成 `.venv` 和 `uv.lock` | | |
| P-2 | 单元测试通过 | `uv run python -m unittest discover -s tests` | `Ran 8 tests ... OK` | | |
| P-3 | ASR 服务已启动 | `./scripts/start_asr.sh` | 输出 `ASR server ready: http://127.0.0.1:8001/health` | | |
| P-4 | 音频设备可枚举 | `uv run python scripts/list_devices.py` | 列出 `MacBook Pro麦克风` 等输入设备 | | |

### ASR 服务管理

| 操作 | 命令 | 预期结果 |
| --- | --- | --- |
| 启动 | `./scripts/start_asr.sh` 或 `./scripts/start_asr.sh start` | 输出 `ASR server ready: http://127.0.0.1:8001/health` |
| 停止 | `./scripts/start_asr.sh stop` | 输出 `ASR server stopped`，端口 8001 释放 |
| 重启 | `./scripts/start_asr.sh restart` | 先停止，再输出 `ASR server ready` |
| 查看状态 | `./scripts/start_asr.sh status` | 输出 `ASR server is RUNNING on port 8001` |

> 停止后如需继续测试，先运行启动命令，再启动应用。

## 应用启动

| 编号 | 检查项 | 命令 / 操作 | 预期结果 | 状态 | 备注 |
| --- | --- | --- | --- | --- | --- |
| S-1 | 启动应用 | `uv run python -m ai_audio_runtime.app` | 出现控制面板和底部悬浮字幕窗 | | |
| S-2 | ASR 状态 | 观察控制面板状态栏 | 显示 `ASR service online` | | |
| S-3 | 语言默认值 | 观察语言下拉框 | `Source: zh`，`Target: en` | | |
| S-4 | 麦克风可选 | 观察麦克风下拉框 | 包含 `MacBook Pro麦克风` 或 `Default` | | |

## 第一步功能测试：麦克风实时字幕

| 编号 | 测试步骤 | 操作 | 预期结果 | 状态 | 备注 |
| --- | --- | --- | --- | --- | --- |
| T-1 | 开始监听 | 点击 `Start` | 按钮变灰，状态显示 `Listening...` | | |
| T-2 | 第一次识别 | 对麦克风说一句中文，停顿约 1 秒 | 1~2 秒后悬浮字幕窗显示识别文本（stub 翻译下为原文） | | |
| T-3 | 延迟显示 | 观察控制面板 | 显示 `ASR: xxx ms Translate: xxx ms Total: xxx ms` | | |
| T-4 | 连续识别 | 再说 2~3 句，每句之间停顿 | 每句都能更新字幕 | | |
| T-5 | 停止监听 | 点击 `Stop` | 状态显示 `Stopped`，按钮恢复可点 | | |

## 异常场景（可选）

| 编号 | 测试步骤 | 操作 | 预期结果 | 状态 | 备注 |
| --- | --- | --- | --- | --- | --- |
| E-1 | ASR 离线提示 | 停止 ASR 服务后启动应用 | 状态显示 `ASR service offline - start scripts/start_asr.sh` | | |
| E-2 | 无麦克风提示 | 在无可用麦克风的环境启动 | 麦克风下拉显示 `Unable to list devices...`，点击 Start 有提示 | | |

## 结果汇总

- 通过项：____ / ____
- 失败项：____ / ____
- 主要问题：

> 填写完成后告诉我结果，我会根据失败项修复或继续下一阶段。
