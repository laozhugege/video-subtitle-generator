import sys
import os
import multiprocessing
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel, QHBoxLayout,
                             QProgressBar, QFileDialog, QPushButton, QComboBox, QGroupBox, QFormLayout, QToolButton) # type: ignore
import requests # type: ignore
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize # type: ignore

# Import our backend engine
from core import extract_audio, transcribe_audio, generate_srt_file # type: ignore
from translator import translate_srt_blocks # type: ignore

class SubtitleWorker(QThread):
    """
    Background thread to run the intensive AI pipeline so the UI doesn't freeze.
    """
    progress_update = pyqtSignal(str, int)  # status_msg, progress_percentage
    finished = pyqtSignal(bool, str)        # success, result_msg

    def __init__(self, video_path, whisper_model, ollama_model, output_format):
        super().__init__()
        self.video_path = video_path
        self.whisper_model = whisper_model
        self.ollama_model = ollama_model
        self.output_format = output_format

    def run(self):
        try:
            base_name = os.path.splitext(self.video_path)[0]
            temp_audio_path = f"{base_name}_temp_audio.wav"
            output_srt_path = f"{base_name}.srt"

            # Step 1: Extract Audio
            self.progress_update.emit("步骤 1/4: 正在从视频提取音频轨...", 10)
            success = extract_audio(self.video_path, temp_audio_path)
            if not success:
                self.finished.emit(False, "错误: FFmpeg 音频提取失败")
                return

            # Step 2: Transcribe with Whisper (Auto-detect language)
            self.progress_update.emit(f"步骤 2/4: AI 正在识别语音内容 (模型: {self.whisper_model})...", 30)
            blocks, lang = transcribe_audio(temp_audio_path, model_size=self.whisper_model)
            
            if not blocks:
                # Cleanup
                if os.path.exists(temp_audio_path): os.remove(temp_audio_path)
                self.finished.emit(False, "错误: 视中没有检测到任何有效语音")
                return

            # Step 3: Translate with Ollama
            self.progress_update.emit(f"步骤 3/4: 识别完毕 ({lang})。正在调用本地 {self.ollama_model} 翻译...", 60)
            bilingual_blocks = translate_srt_blocks(blocks, model=self.ollama_model, output_format=self.output_format, max_workers=3)

            # Step 4: Write SRT
            self.progress_update.emit("步骤 4/4: 正在生成并保存同名字幕文件...", 95)
            generate_srt_file(bilingual_blocks, output_srt_path)

            # Cleanup
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)

            self.progress_update.emit("处理完成！", 100)
            self.finished.emit(True, f"成功！字幕已生成在视频同目录: \n{os.path.basename(output_srt_path)}")

        except Exception as e:
            self.finished.emit(False, f"程序崩溃异常: {str(e)}")

class DragDropUI(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.worker = None

    def initUI(self):
        self.setWindowTitle("Subtitle Generator")
        self.setFixedSize(480, 220) # Smaller, more compact
        self.setAcceptDrops(True)
        
        # Deep Dark minimalist IINA style
        self.setStyleSheet("""
            QWidget {
                background-color: #1c1c1e;
                color: #e5e5ea;
                font-family: '-apple-system', 'SF Pro Text', 'Helvetica Neue', sans-serif;
                font-size: 12px;
            }
            QLabel#dropArea {
                border: 1px dashed #3a3a3c;
                border-radius: 10px;
                background-color: #2c2c2e;
                font-size: 13px;
                color: #aeaeb2;
            }
            QLabel#statusLabel {
                font-size: 11px;
                color: #8e8e93;
            }
            QProgressBar {
                border: none;
                background-color: #3a3a3c;
                border-radius: 2px;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background-color: #0a84ff;
                border-radius: 2px;
            }
            QGroupBox { 
                border: none; 
                margin-top: 5px; 
                color: #aeaeb2;
            } 
            QComboBox {
                background-color: #2c2c2e;
                border: 1px solid #3a3a3c;
                border-radius: 4px;
                padding: 4px 8px;
                color: #e5e5ea;
                font-size: 11px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QToolButton {
                border: none;
                background-color: transparent;
                font-size: 15px;
                color: #8e8e93;
            }
            QToolButton:hover {
                color: #ffffff;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)

        # Header with Settings Toggle
        header_layout = QHBoxLayout()
        header_layout.addStretch()
        self.settings_btn = QToolButton()
        self.settings_btn.setText("⚙️")
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.clicked.connect(self.toggle_settings)
        header_layout.addWidget(self.settings_btn)
        layout.addLayout(header_layout)

        # Drop Area
        self.drop_label = QLabel("Drag & Drop Video Here\n(拖入视频开始处理)")
        self.drop_label.setObjectName("dropArea")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.mousePressEvent = self.open_file_dialog  # Click to open
        layout.addWidget(self.drop_label)

        # Settings Panel (Hidden by default)
        self.settings_group = QGroupBox()
        self.settings_group.setVisible(False)
        form_layout = QFormLayout()
        form_layout.setContentsMargins(10, 10, 10, 0)
        form_layout.setHorizontalSpacing(15)

        self.whisper_combo = QComboBox()
        self.whisper_combo.addItems(["tiny", "base", "small", "medium", "large-v3"])
        self.whisper_combo.setCurrentText("small")

        self.ollama_combo = QComboBox()
        self.ollama_combo.addItem("qwen2.5:3b") # default fallback
        
        self.format_combo = QComboBox()
        self.format_combo.addItem("Bilingual (双语)", "bilingual")
        self.format_combo.addItem("Chinese Only (纯中文)", "zh_only")

        # Extremely minimalist short labels
        form_layout.addRow("ASR:", self.whisper_combo)
        form_layout.addRow("LLM:", self.ollama_combo)
        form_layout.addRow("Out:", self.format_combo)
        
        self.settings_group.setLayout(form_layout)
        layout.addWidget(self.settings_group)

        # Status Label
        self.status_label = QLabel(" ")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.setLayout(layout)
        self.load_ollama_models()

    def toggle_settings(self):
        is_visible = self.settings_group.isVisible()
        self.settings_group.setVisible(not is_visible)
        if is_visible:
            self.setFixedSize(480, 220)
        else:
            self.setFixedSize(480, 340)

    def load_ollama_models(self):
        try:
            resp = requests.get("http://127.0.0.1:11434/api/tags", timeout=2.0)
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                if models:
                    self.ollama_combo.clear()
                    self.ollama_combo.addItems(models)
                    if "qwen2.5:3b" in models:
                        self.ollama_combo.setCurrentText("qwen2.5:3b")
                    elif "qwen2.5:7b" in models:
                        self.ollama_combo.setCurrentText("qwen2.5:7b")
        except Exception as e:
            print(f"Could not fetch Ollama models: {e}")

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            # Check if it's a valid media file (simple extension check)
            url = event.mimeData().urls()[0].toLocalFile()
            if url.lower().endswith(('.mp4', '.mkv', '.mov', '.avi', '.webm', '.flv')):
                event.accept()
                self.drop_label.setStyleSheet("border-color: #007aff; background-color: #252e3e;")
            else:
                event.ignore()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.drop_label.setStyleSheet("border-color: #5c5c5c; background-color: #2a2a2a;")

    def dropEvent(self, event):
        self.drop_label.setStyleSheet("border-color: #5c5c5c; background-color: #2a2a2a;")
        file_path = event.mimeData().urls()[0].toLocalFile()
        self.start_processing(file_path)

    def open_file_dialog(self, event):
        # Prevent opening new dialogs while processing
        if self.worker and self.worker.isRunning():
            return
            
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "选择视频文件", 
            "", 
            "Video Files (*.mp4 *.mkv *.mov *.avi *.webm *.flv)"
        )
        if file_path:
            self.start_processing(file_path)

    def start_processing(self, file_path):
        if self.worker and self.worker.isRunning():
            self.status_label.setText("⚠️ 请等待当前视频处理完成！")
            return

        self.drop_label.setText(f"🎥 正准备处理:\n{os.path.basename(file_path)}")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setStyleSheet("color: #ffffff;")
        
        whisper_model = self.whisper_combo.currentText()
        ollama_model = self.ollama_combo.currentText()
        output_format = self.format_combo.currentData() # returns 'bilingual' or 'zh_only'
        
        # Start the background pipeline
        self.worker = SubtitleWorker(file_path, whisper_model, ollama_model, output_format)
        self.worker.progress_update.connect(self.update_progress) # type: ignore
        self.worker.finished.connect(self.on_processing_finished) # type: ignore
        self.worker.start() # type: ignore

    def update_progress(self, msg, value):
        self.status_label.setText(msg)
        self.progress_bar.setValue(value)

    def on_processing_finished(self, success, result_msg):
        self.status_label.setText(result_msg)
        if success:
            self.status_label.setStyleSheet("color: #4cd964; font-weight: bold;")
            self.progress_bar.setValue(100)
            self.drop_label.setText("✅ 任务完成\n(拖入新视频可继续生成)")
        else:
            self.status_label.setStyleSheet("color: #ff3b30; font-weight: bold;")
            self.progress_bar.setValue(0)
            self.drop_label.setText("❌ 出现错误\n(请重试)")

if __name__ == "__main__":
    multiprocessing.freeze_support() # Fix PyInstaller duplicate window spawning bug
    app = QApplication(sys.argv)
    window = DragDropUI()
    window.show()
    sys.exit(app.exec())
