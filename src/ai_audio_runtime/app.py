"""Main application entry point.

Launches the subtitle overlay UI and wires it to the real pipeline.
Run from the project root:

    uv run python -m ai_audio_runtime.app

Or:

    PYTHONPATH=src .venv/bin/python -m ai_audio_runtime.app
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox

import requests

from .config import load_config
from .asr_client import MLXASRClient
from .translation_client import create_translator
from .audio.mic_capture import MicCapture
from .pipeline_real import SubtitlePipeline, PipelineEvent
from .ui.subtitle_window import SubtitleWindow


class ControlPanel(QWidget):
    """Minimal control panel for starting/stopping capture and selecting languages."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Audio Runtime")
        self.setFixedSize(480, 220)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Language selectors
        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("Source:"))
        self.source_combo = QComboBox()
        self.source_combo.addItems(["zh", "en", "ja", "ko", "yue"])
        lang_row.addWidget(self.source_combo)
        lang_row.addWidget(QLabel("Target:"))
        self.target_combo = QComboBox()
        self.target_combo.addItems(["en", "zh", "ja", "ko"])
        lang_row.addWidget(self.target_combo)
        layout.addLayout(lang_row)

        # Device selector
        dev_row = QHBoxLayout()
        dev_row.addWidget(QLabel("Mic:"))
        self.device_combo = QComboBox()
        self.device_combo.addItem("Default", None)
        try:
            for dev in MicCapture.list_devices():
                self.device_combo.addItem(f"[{dev['index']}] {dev['name']}", dev["index"])
        except Exception as e:
            self.device_combo.addItem(f"Unable to list devices: {e}", None)
        dev_row.addWidget(self.device_combo)
        layout.addLayout(dev_row)

        # Buttons
        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setEnabled(False)
        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.stop_btn)
        layout.addLayout(btn_row)

        # Status
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        # Timing
        self.timing_label = QLabel("")
        self.timing_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(self.timing_label)


class App:
    """Coordinates control panel, pipeline, and subtitle overlay."""

    def __init__(self):
        self.cfg = load_config()
        self.pipeline: SubtitlePipeline | None = None
        self.subtitle: SubtitleWindow | None = None

    def run(self):
        app = QApplication.instance() or QApplication(sys.argv)

        panel = ControlPanel()

        # Pre-select language from config
        panel.source_combo.setCurrentText(self.cfg.source_lang)
        panel.target_combo.setCurrentText(self.cfg.target_lang)

        self.subtitle = SubtitleWindow()
        self.subtitle.show()
        panel.show()
        self.subtitle.set_status("Ready - click Start")
        panel.status_label.setText("Checking ASR service...")

        asr = MLXASRClient(
            endpoint=self.cfg.asr_endpoint,
            model=self.cfg.asr.get("model", "Qwen3-ASR-1.7B"),
        )
        translator = create_translator(self.cfg.translation)

        try:
            health = requests.get(f"{self.cfg.asr_endpoint}/health", timeout=2)
            if health.ok:
                panel.status_label.setText("ASR service online")
            else:
                panel.status_label.setText("ASR service returned error")
        except requests.RequestException:
            panel.status_label.setText("ASR service offline - start scripts/start_asr.sh")

        def on_start():
            source = panel.source_combo.currentText()
            target = panel.target_combo.currentText()
            device = panel.device_combo.currentData()

            if isinstance(device, str) and device.startswith("Unable"):
                panel.status_label.setText("No usable microphone detected")
                return

            self.pipeline = SubtitlePipeline(
                asr_client=asr,
                translator=translator,
                source_lang=source,
                target_lang=target,
                sample_rate=self.cfg.sample_rate,
                on_event=lambda e: QTimer.singleShot(0, lambda: handle_event(e)),
            )
            self.pipeline.start_mic(device=device)
            panel.start_btn.setEnabled(False)
            panel.stop_btn.setEnabled(True)
            self.subtitle.set_status("Listening...")

        def on_stop():
            if self.pipeline:
                self.pipeline.stop()
                self.pipeline = None
            panel.start_btn.setEnabled(True)
            panel.stop_btn.setEnabled(False)
            self.subtitle.set_status("Stopped")

        def handle_event(event: PipelineEvent):
            if event.stage == "status":
                panel.status_label.setText(event.message)
                self.subtitle.set_status(event.message)
            elif event.stage == "done":
                panel.status_label.setText("OK")
                self.subtitle.show_subtitle(event.original, event.translated)
                t = event.timings_ms
                panel.timing_label.setText(
                    f"ASR: {t.get('asr_ms', 0)}ms  "
                    f"Translate: {t.get('translation_ms', 0)}ms  "
                    f"Total: {t.get('total_ms', 0)}ms"
                )
            elif event.stage == "error":
                panel.status_label.setText(f"Error: {event.message}")
                self.subtitle.set_status(event.message)

        panel.start_btn.clicked.connect(on_start)
        panel.stop_btn.clicked.connect(on_stop)

        app.exec()


def main():
    App().run()


if __name__ == "__main__":
    main()
