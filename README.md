# Video Subtitle Generator (本地视频双语字幕生成器)

![Python Version](https://img.shields.io/badge/Python-3.9%2B-blue)
![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

[English](#english-documentation) | [中文说明](#中文文档)

---

## 🇺🇸 English Documentation

A privacy-focused, 100% offline, and native desktop application that generates perfectly-synced bilingual `.srt` subtitles for any video file. It leverages the power of **Whisper** for Voice Activity Detection (VAD) and Automatic Speech Recognition (ASR), and **Ollama** for seamless multi-language to local translation.

### ✨ Features
* **100% Offline & Private**: All audio extraction, transcription, and translation happen entirely on your local machine. No APIs, no data leaks.
* **Auto Language Detection**: Drag in a Japanese anime, a French movie, or an English podcast. Whisper detects the source language automatically.
* **Elegant Native GUI**: Built with PyQt6 featuring a minimalist, dark-mode (IINA-inspired) Drag & Drop interface.
* **Smart Bilingual Output**: Generates a standard `.srt` file right next to your video, perfectly matching the original source timestamp.
* **Dynamic Hardware Scaling**: Built-in Settings Panel allowing you to choose between different Whisper models (`tiny` to `large-v3`) and local Ollama-based LLMs (e.g., `qwen2.5`) depending on your machine's capabilities.

### 🚀 Getting Started

#### Prerequisites
1. **[FFmpeg](https://ffmpeg.org/)** must be installed on your system.
   * macOS: `brew install ffmpeg`
2. **[Ollama](https://ollama.com/)** must be installed and running locally with at least one translation-capable model pulled (e.g., `ollama run qwen2.5:3b`).

#### Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/your-username/video-subtitle-generator.git
cd video-subtitle-generator
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### Usage
Simply run the application:
```bash
python app.py
```
Or, if you are on macOS, you can build a native `.dmg` drag-to-install bundle:
```bash
pip install pyinstaller
pyinstaller --name VideoSubtitleGenerator --windowed app.py
```

---

## 🇨🇳 中文文档

一个主打**隐私安全、100% 离线运行**的原生桌面端应用。它能为您电脑上的任意本地视频自动生成完美音画同步的 `.srt` 双语外挂字幕。底层的音频提取与识别依赖于本地部署的 **faster-whisper**，而多语种翻译则无缝接入您本地的 **Ollama** 引擎。

### ✨ 核心亮点
* **绝对安全与离线**：无需配置各大厂 API Key，所有视频提取、语音转文字和文本翻译都在您的本地显卡/CPU上计算，无惧隐私泄露。
* **全语种自动嗅探**：不管是日语番剧、法语电影还是英语新闻，直接拖入软件，引擎会自动识别原音类别。
* **极简的美学 UI**：基于 PyQt6 打造的现代化、暗黑系极简美学窗口。支持文件拖拽交互。
* **免打扰外挂字幕**：生成标准的 `.srt` 工业格式字幕，与视频同名保存在同一目录。配合 IINA 等播放器享受丝滑的挂载体验。
* **灵活调配本地算力**：自带隐藏式“高级设置”面板（点击右上角齿轮⚙️拉出）。无论是渣机还是顶配机，都可以自由组合 Whisper 的识别精度（`tiny` 到 `large`）与 Ollama 里的任意本地模型（如 `qwen2.5`）。

### 🚀 如何使用

#### 前置环境
1. 您的系统必须安装有 **FFmpeg**:
   * macOS 用户打开终端执行：`brew install ffmpeg`
2. 您的系统必须正在运行后台的 **[Ollama](https://ollama.com/)**，并且至少下载好了一个用于翻译的大语言模型：
   * 推荐执行：`ollama run qwen2.5:3b`

#### 开发者运行
克隆此仓库并安装对应环境：
```bash
git clone https://github.com/your-username/video-subtitle-generator.git
cd video-subtitle-generator
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### 启动
在虚拟环境下运行：
```bash
python app.py
```
> macOS 用户可通过我们集成的 PyInstaller 逻辑一键打包成原生的 `.app` 和拖拽式 `.dmg` 独立安装包，从此告别终端！

---

### 📝 TODO / Future Roadmap
- [ ] Add batch processing for entire TV show seasons.
- [ ] Support custom font and layout styling for embedded hard-sub exports.
