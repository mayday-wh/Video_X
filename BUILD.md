# 构建与发布说明

本文档记录 Video_X 的本地验证、打包和发布流程。项目业务入口是 `main.py`，Windows 用户通常通过 `运行.bat` 启动，通过 `打包.bat` 生成单文件可执行程序。

## 环境要求

- Windows 10/11
- uv
- Python 3.13，版本由 `.python-version` 固定
- ffmpeg / ffprobe：用于视频拼接、视频截取、音视频分离、音视频合成和文件清理时长筛选
- ffmpeg：用于音频转 WAV，输出格式固定为 WAV / 16-bit PCM / 44100Hz / Stereo
- ffmpeg：用于视频转 GIF，输出格式固定为 4fps GIF 且不包含音频
- metaflac：用于 FLAC 封面写入
- `logo` 目录中至少一个 `.ico` 图标文件

外部工具的查找顺序：

| 工具 | 环境变量 | 默认路径 | 兜底 |
| --- | --- | --- | --- |
| ffmpeg | `VIDEO_X_FFMPEG` 或 `FFMPEG` | `C:\Green-Clean\ffmpeg\bin\ffmpeg.exe` | 系统 `PATH` |
| ffprobe | `VIDEO_X_FFPROBE` 或 `FFPROBE` | `C:\Green-Clean\ffmpeg\bin\ffprobe.exe` | 系统 `PATH` |
| metaflac | `VIDEO_X_METAFLAC` 或 `METAFLAC` | `C:\Green-Clean\flac\bin\metaflac.exe` | 系统 `PATH` |

## 首次准备

在项目根目录执行：

```powershell
uv sync
```

如果只需要运行应用，默认依赖即可。打包时脚本会通过 `uv run --extra build` 自动使用构建依赖。

## 本地运行

推荐双击：

```text
运行.bat
```

或在项目根目录执行：

```powershell
uv run python main.py
```

安装为项目脚本后也可以执行：

```powershell
uv run video-x
```

应用会在程序目录写入 `settings.json` 保存常用输入项。该文件属于本机运行状态，不进入版本库。

## 验证命令

提交或打包前至少执行：

```powershell
uv run python -m compileall main.py
uv lock --check
```

第一条用于检查 Python 语法和导入层面的基础问题；第二条用于确认 `uv.lock` 与 `pyproject.toml` 一致。

## 打包

确认 `logo` 目录存在 `.ico` 图标后，双击：

```text
打包.bat
```

脚本会执行以下操作：

1. 检查入口文件和图标。
2. 清理上一次的 `build` 目录和 `Video_X.spec`。
3. 使用 PyInstaller 生成 `dist\Video_X.exe`。
4. 将可执行文件复制到 `v3.0\Video_X.exe`，作为当前发布目录。

等价命令如下：

```powershell
uv run --extra build python -m PyInstaller --clean --noconsole --onefile --icon="logo\Square_0034.ico" --name "Video_X" "main.py"
```

## 构建产物

以下内容均为本地生成，不进入版本库：

- `.venv/`
- `.uv-build-cache/`
- `.uv-python/`
- `build/`
- `dist/`
- `*.spec`
- `v*/`
- `settings.json`
- `merged_result/`
- `audio_result/`
- `wav_44100_pcm/`
- `gif_result/`
- `_cover_map.csv`
- 测试目录下的合成输出

## 发布前检查清单

1. 确认 `README.md` 中的功能说明和版本号正确。
2. 执行验证命令并确认通过。
3. 运行 `打包.bat` 并确认生成 `v3.0\Video_X.exe`。
4. 在一组小文件上手动验证视频拼接、音视频合成、M3U 生成和 FLAC 封面写入。
5. 发布时只分发可执行文件和必要说明，不携带 `.venv`、缓存、测试媒体和本机设置。
