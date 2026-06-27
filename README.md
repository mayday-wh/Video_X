# Video_X 视音频处理工具

Video_X 是一个面向 Windows 桌面的轻量级视音频批处理工具。项目使用 Python、Tkinter 和 `tkinterdnd2` 实现界面，依赖 ffmpeg / ffprobe / metaflac 完成媒体处理，并通过 uv 管理依赖、通过 PyInstaller 打包为单文件程序。

当前版本：`3.0.0`

## 功能概览

- 视频拼接：按拖入顺序拼接多个视频文件，输出单个 `.mp4`。
- 视频截取：通过视频帧条添加多条可拖动时间线，将视频切割成多个段落后，可复选截取段或删除段并导出。
- 音视频分离：批量从视频中分离第一条音轨，并同时导出无声 MP4 视频。
- 视频转 GIF：批量将无声视频转换为 4fps GIF，适合快速预览或嵌入说明文档。
- 音视频合成：扫描文件夹，按时长自动匹配分离的视频与音频，并批量合成为 `.mp4`。
- M3U 列表：拖入文件或扫描文件夹，生成 `.m3u` / `.m3u8` 播放列表。
- FLAC 封面：为 FLAC 音乐批量随机写入 jpg/jpeg/png 封面，并生成 `_cover_map.csv` 映射表。
- 音频转 WAV：批量将 mp3/m4a/aac/flac/ogg/opus/wav/wma 转换为单片机播放友好的 WAV / 16-bit PCM / 44100Hz / Stereo。
- 文件清理：扫描目标文件夹，按视频长短、视频大小两个独立复选条件筛选并删除音视频文件。

## 项目结构

```text
.
├─ main.py                  # 应用入口和业务逻辑
├─ pyproject.toml           # 项目元数据、依赖和命令入口
├─ uv.lock                  # uv 锁定文件
├─ 运行.bat                 # 本地启动脚本
├─ 打包.bat                 # PyInstaller 打包脚本
├─ BUILD.md                 # 构建、验证和发布说明
├─ logo/                    # 打包图标
└─ UI_STYLE_REFERENCE.md    # UI 风格参考
```

## 环境要求

- Windows 10/11
- uv
- Python 3.13
- ffmpeg / ffprobe
- metaflac，只有使用 FLAC 封面功能时需要

外部媒体工具支持三种查找方式：

| 工具 | 优先环境变量 | 默认路径 | 兜底方式 |
| --- | --- | --- | --- |
| ffmpeg | `VIDEO_X_FFMPEG` 或 `FFMPEG` | `C:\Green-Clean\ffmpeg\bin\ffmpeg.exe` | 系统 `PATH` |
| ffprobe | `VIDEO_X_FFPROBE` 或 `FFPROBE` | `C:\Green-Clean\ffmpeg\bin\ffprobe.exe` | 系统 `PATH` |
| metaflac | `VIDEO_X_METAFLAC` 或 `METAFLAC` | `C:\Green-Clean\flac\bin\metaflac.exe` | 系统 `PATH` |

## 安装依赖

在项目根目录执行：

```powershell
uv sync
```

## 运行

双击：

```text
运行.bat
```

或在项目目录运行：

```powershell
uv run python main.py
```

项目也声明了命令入口，可以使用：

```powershell
uv run video-x
```

关闭窗口时，应用会把常用输入项保存到 `settings.json`，下次启动自动恢复。该文件是本机运行配置，不需要提交到版本库。

## 打包

先确认 `logo` 目录里存在 `.ico` 图标，然后双击：

```text
打包.bat
```

打包成功后会生成：

```text
dist\Video_X.exe
v3.0\Video_X.exe
```

更完整的验证、打包和发布流程见 [BUILD.md](BUILD.md)。

## 常见输出

- 视频拼接：默认在第一个视频所在目录生成用户指定的输出文件。
- 视频截取：默认在源视频所在目录输出所选段落，截取段使用 `_segXX` 后缀，删除段输出 `_removed` 后缀。
- 音视频分离：默认在第一个视频所在目录下生成 `audio_result` 文件夹，包含单独音频和 `_video.mp4`。
- 视频转 GIF：默认在第一个视频所在目录下生成 `gif_result` 文件夹，输出 4fps GIF。
- 音视频合成：默认在扫描目录下生成 `merged_result` 文件夹。
- M3U 列表：默认在列表中第一个媒体文件所在目录生成播放列表。
- FLAC 封面：在 FLAC 文件夹下生成 `_cover_map.csv` 映射表。
- 音频转 WAV：默认在第一个音频文件所在目录下生成 `wav_44100_pcm` 文件夹。
- 文件清理：可分别勾选按时长或按文件大小筛选，命中任一条件后需要二次确认才会永久删除。

## 开发验证

提交或打包前建议执行：

```powershell
uv run python -m compileall main.py
uv lock --check
```

## 版本记录

### v3.0.0

- 新增音频转 WAV 页签，支持输出 WAV / 16-bit PCM / 44100Hz / Stereo。
- 新增视频转 GIF 页签，支持将无声视频批量转换为 4fps GIF。
- 视频截取页改为帧条式段落处理，支持多条可拖动时间线、段落复选截取和段落复选删除。
- 日志区域增加拖入框，支持拖入音视频文件或文件夹，并对不支持的文件给出提示。
- 新增文件清理页签，支持按时长或文件大小扫描并二次确认删除。
- 界面改为大页布局，4K 显示器目标窗口尺寸为 1800 x 1200。
- 顶部功能切换改为“视频相关 / 音频相关”两个分组下拉框。
- 文件清理扫描支持中停。

### v2.1.0

- 完善项目元数据、运行说明、构建说明和忽略规则。
- 保留新版 Python UI 与 `运行.bat` / `打包.bat` 入口。

### v2.0.0

- 新增 FLAC 封面页签。
- 支持选择 FLAC 文件夹和封面图片文件夹。
- 支持批量随机写入 jpg/jpeg/png 封面。
- 支持封面不复用或允许复用。
- 处理后生成 `_cover_map.csv` 映射表。

### v1.3

- 新增 M3U 列表页签。
- 支持拖入音视频文件或扫描文件夹。
- 支持排序、移除、清空后生成 `.m3u` / `.m3u8`。
- 默认使用相对路径，方便播放列表和媒体文件一起移动。

### v1.2

- 删除旧版遗留脚本，仅保留新版 Python UI 和 `运行.bat` 入口。
- 增加可见状态栏和音视频合成日志框。
- 删除源文件改为默认关闭，勾选后会二次确认。
- ffmpeg / ffprobe 支持自动发现。

### v1.1

- UI 改为 600x800 竖向小工具布局。
- 启用高 DPI 适配，解决 2K/高缩放屏幕字体发糊。
- 使用低饱和绿灰配色。
- 按钮改为扁平圆角色块按钮。
- 输入框改为圆角输入框。
- 底部改为自绘视频主题进度条。
- 精简音视频合成页布局。
