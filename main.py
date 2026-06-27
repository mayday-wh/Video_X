from __future__ import annotations

import ctypes
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
from tkinter import BooleanVar, StringVar, filedialog, messagebox, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD


DEFAULT_FFMPEG = Path(r"C:\Green-Clean\ffmpeg\bin\ffmpeg.exe")
DEFAULT_FFPROBE = Path(r"C:\Green-Clean\ffmpeg\bin\ffprobe.exe")
DEFAULT_METAFLAC = Path(r"C:\Green-Clean\flac\bin\metaflac.exe")
FFMPEG_ENV_NAMES = ("VIDEO_X_FFMPEG", "FFMPEG")
FFPROBE_ENV_NAMES = ("VIDEO_X_FFPROBE", "FFPROBE")
METAFLAC_ENV_NAMES = ("VIDEO_X_METAFLAC", "METAFLAC")
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
VIDEO_PROCESS_EXTENSIONS = VIDEO_EXTENSIONS | {".m2ts", ".m4v", ".mpeg", ".mpg", ".ts"}
JOIN_SCAN_EXTENSIONS = {".mp4", ".m4s", ".m4a", ".aac", ".mp3", ".flac", ".wav"}
FLAC_EXTENSIONS = {".flac"}
COVER_EXTENSIONS = {".jpg", ".jpeg", ".png"}
AUDIO_TO_WAV_EXTENSIONS = {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav", ".wma"}
GIF_FPS = 4
M3U_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
    ".m4s",
    ".m4a",
    ".aac",
    ".mp3",
    ".flac",
    ".wav",
    ".ogg",
    ".opus",
    ".wma",
}
CLEANUP_EXTENSIONS = M3U_EXTENSIONS | {".m2ts", ".m4v", ".mpeg", ".mpg", ".ts"}
MEDIA_DROP_EXTENSIONS = CLEANUP_EXTENSIONS

APP_TITLE = "\u89c6\u97f3\u9891\u5904\u7406\u5de5\u5177 v3.0"
TAB_CONCAT = "\u89c6\u9891\u62fc\u63a5"
TAB_JOIN = "\u97f3\u89c6\u9891\u5408\u6210"
TAB_M3U = "M3U\u5217\u8868"
TAB_COVER = "FLAC\u5c01\u9762"
TAB_MP3_WAV = "\u97f3\u9891\u8f6cWAV"
TAB_CLEANUP = "\u6587\u4ef6\u6e05\u7406"
TAB_CLIP = "\u89c6\u9891\u622a\u53d6"
TAB_AUDIO_EXTRACT = "\u97f3\u89c6\u9891\u5206\u79bb"
TAB_GIF = "\u89c6\u9891\u8f6cGIF"
NAV_VIDEO_PLACEHOLDER = "\u9009\u62e9\u89c6\u9891\u529f\u80fd"
NAV_AUDIO_PLACEHOLDER = "\u9009\u62e9\u97f3\u9891\u529f\u80fd"
VIDEO_NAV_ITEMS = (
    (TAB_CONCAT, "concat"),
    (TAB_CLIP, "clip"),
    (TAB_GIF, "gif"),
    (TAB_AUDIO_EXTRACT, "audio_extract"),
    (TAB_JOIN, "join"),
    (TAB_CLEANUP, "cleanup"),
)
AUDIO_NAV_ITEMS = (
    (TAB_MP3_WAV, "mp3_wav"),
    (TAB_COVER, "cover"),
    (TAB_M3U, "m3u"),
)

BG = "#e6e8dd"
BAR = "#cfd8c6"
TAB_ACTIVE = "#6f8068"
TAB_IDLE = "#edf0e6"
PANEL = "#f0f1e8"
FIELD = "#fbfbf4"
TEXT = "#263025"
MUTED = "#66705f"
BUTTON_TEXT = "#fff8ef"
GREEN = "#6d8263"
BROWN = "#8a7a62"
BLUE = "#6e8490"
RED = "#9a5f58"
LINE = "#9aa28f"
FONT_FAMILY = "Microsoft YaHei UI"
MONO_FAMILY = "Consolas"
BUTTON_PAD_X = 14
BUTTON_PAD_Y = 6
TAB_PAD_X = 18
TAB_PAD_Y = 8
TAB_MIN_WIDTH = 136
TAB_RADIUS = 13
BUTTON_MIN_WIDTH = 90
QUEUE_BUTTON_WIDTH = 104
PRIMARY_ACTION_WIDTH = 118
BUTTON_RADIUS = 13
FIELD_RADIUS = 13
ENTRY_WIDTH_SHORT = 16
ENTRY_WIDTH_PATH = 22
ENTRY_WIDTH_OUTPUT = 22

APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
SETTINGS_FILE = APP_DIR / "settings.json"


def enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def find_media_tool(tool_name: str, default_path: Path, env_names: tuple[str, ...]) -> Path | None:
    for env_name in env_names:
        env_value = os.environ.get(env_name)
        if env_value:
            env_path = Path(env_value).expanduser()
            if env_path.is_file():
                return env_path.resolve()

    if default_path.is_file():
        return default_path.resolve()

    for command_name in (tool_name, f"{tool_name}.exe"):
        path_value = shutil.which(command_name)
        if path_value:
            return Path(path_value).resolve()

    return None


FFMPEG = find_media_tool("ffmpeg", DEFAULT_FFMPEG, FFMPEG_ENV_NAMES)
FFPROBE = find_media_tool("ffprobe", DEFAULT_FFPROBE, FFPROBE_ENV_NAMES)
METAFLAC = find_media_tool("metaflac", DEFAULT_METAFLAC, METAFLAC_ENV_NAMES)


def require_media_tool(path: Path | None, tool_name: str) -> Path:
    if path is None:
        raise RuntimeError(f"{tool_name} is not available.")
    return path


def load_settings() -> dict:
    if not SETTINGS_FILE.is_file():
        return {}
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def setting_str(settings: dict, key: str, default: str) -> str:
    value = settings.get(key)
    return value if isinstance(value, str) else default


def setting_bool(settings: dict, key: str, default: bool) -> bool:
    value = settings.get(key)
    return value if isinstance(value, bool) else default


@dataclass
class MediaInfo:
    path: Path
    duration: float
    has_video: bool
    has_audio: bool


class RoundButton(tk.Canvas):
    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg_color: str,
        font: tuple,
        pad_x: int,
        pad_y: int,
        radius: int,
        min_width: int,
        fg: str = "white",
    ) -> None:
        self.text = text
        self.command = command
        self.bg_color = bg_color
        self.fg = fg
        self.radius = radius
        self.pad_x = pad_x
        self.pad_y = pad_y
        self.font = font
        self.enabled = True

        measured_font = tkfont.Font(parent, font=font)
        width = max(min_width, measured_font.measure(text) + pad_x * 2)
        height = measured_font.metrics("linespace") + pad_y * 2

        super().__init__(parent, width=width, height=height, bg=parent.cget("bg"), highlightthickness=0, bd=0, cursor="hand2")
        self.configure(width=width, height=height)
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda event: self.configure(cursor="hand2"))
        self.bind("<Configure>", lambda event: self.draw())
        self.draw()

    def draw(self) -> None:
        self.delete("all")
        width = max(1, self.winfo_width())
        height = max(1, self.winfo_height())
        radius = min(self.radius, max(1, (height - 2) // 2), max(1, (width - 2) // 2))
        fill = self.bg_color if self.enabled else "#9d958a"
        text_fill = self.fg if self.enabled else "#efe8de"
        self.create_round_rect(1, 1, width - 1, height - 1, radius, fill=fill, outline=fill)
        self.create_text(width / 2, height / 2, text=self.text, fill=text_fill, font=self.font)

    def create_round_rect(self, x1: int, y1: int, x2: int, y2: int, radius: int, **kwargs) -> None:
        points = [
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        self.create_polygon(points, smooth=True, **kwargs)

    def _click(self, _event) -> None:
        if self.enabled and self.command:
            self.command()

    def configure(self, cnf=None, **kwargs):  # type: ignore[override]
        state = kwargs.pop("state", None)
        if state is not None:
            self.enabled = state != tk.DISABLED
            self.draw()
        return super().configure(cnf, **kwargs)

    config = configure


class RoundEntry(tk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        variable: StringVar,
        font: tuple,
        width: int | None,
        radius: int,
        bg_color: str,
        border_color: str,
    ) -> None:
        super().__init__(parent, bg=parent.cget("bg"), highlightthickness=0, bd=0)
        self.radius = radius
        self.bg_color = bg_color
        self.border_color = border_color
        self.pad_x = 7
        self.pad_y = 4

        self.canvas = tk.Canvas(self, bg=parent.cget("bg"), highlightthickness=0, bd=0)
        self.entry = tk.Entry(
            self.canvas,
            textvariable=variable,
            bg=bg_color,
            fg=TEXT,
            relief=tk.FLAT,
            bd=0,
            font=font,
            insertbackground=TEXT,
            width=width or 20,
        )
        self.window_id = self.canvas.create_window(self.pad_x, self.pad_y, window=self.entry, anchor="nw")
        self.canvas.pack(fill="both", expand=True)

        self.update_idletasks()
        self.canvas.configure(
            width=self.entry.winfo_reqwidth() + self.pad_x * 2,
            height=self.entry.winfo_reqheight() + self.pad_y * 2,
        )
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.draw()

    def draw(self) -> None:
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        radius = min(self.radius, max(1, (height - 2) // 2), max(1, (width - 2) // 2))
        self.canvas.delete("bg")
        self.create_round_rect(1, 1, width - 1, height - 1, radius, fill=self.bg_color, outline=self.border_color, tags="bg")
        self.canvas.tag_lower("bg")
        self.canvas.coords(self.window_id, self.pad_x, self.pad_y)
        self.canvas.itemconfigure(self.window_id, width=max(1, width - self.pad_x * 2), height=max(1, height - self.pad_y * 2))

    def create_round_rect(self, x1: int, y1: int, x2: int, y2: int, radius: int, **kwargs) -> None:
        points = [
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        self.canvas.create_polygon(points, smooth=True, **kwargs)

    def configure(self, cnf=None, **kwargs):  # type: ignore[override]
        state = kwargs.pop("state", None)
        if state is not None:
            self.entry.configure(state=state)
        return super().configure(cnf, **kwargs)

    config = configure


class TogglePill(RoundButton):
    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        variable: BooleanVar,
        font: tuple,
        pad_x: int,
        pad_y: int,
        radius: int,
        min_width: int,
        on_color: str = GREEN,
        off_color: str = FIELD,
        on_fg: str = "white",
        off_fg: str = TEXT,
    ) -> None:
        self.variable = variable
        self.on_color = on_color
        self.off_color = off_color
        self.on_fg = on_fg
        self.off_fg = off_fg
        self._trace_name = variable.trace_add("write", lambda *_args: self.draw())
        super().__init__(
            parent=parent,
            text=text,
            command=self.toggle,
            bg_color=off_color,
            font=font,
            pad_x=pad_x,
            pad_y=pad_y,
            radius=radius,
            min_width=min_width,
            fg=off_fg,
        )

    def draw(self) -> None:
        self.bg_color = self.on_color if self.variable.get() else self.off_color
        self.fg = self.on_fg if self.variable.get() else self.off_fg
        super().draw()

    def toggle(self) -> None:
        self.variable.set(not self.variable.get())


def run_process(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def make_concat_line(path: Path) -> str:
    ffmpeg_path = path.resolve().as_posix().replace("'", r"'\''")
    return f"file '{ffmpeg_path}'"


def validate_output_name(name: str) -> str:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("\u8bf7\u8f93\u5165\u8f93\u51fa\u540d\u79f0\u3002")

    invalid_chars = set('<>:"/\\|?*')
    if any(char in invalid_chars for char in clean_name):
        raise ValueError("\u540d\u79f0\u91cc\u5305\u542b Windows \u4e0d\u5141\u8bb8\u7684\u5b57\u7b26\u3002")

    if Path(clean_name).suffix == "":
        clean_name += ".mp4"
    return clean_name


def validate_playlist_name(name: str) -> str:
    clean_name = validate_output_name(name)
    suffix = Path(clean_name).suffix.lower()
    if suffix not in {".m3u", ".m3u8"}:
        clean_name = str(Path(clean_name).with_suffix(".m3u"))
    return clean_name


def validate_file_name(name: str, default_suffix: str) -> str:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("\u8bf7\u8f93\u5165\u8f93\u51fa\u540d\u79f0\u3002")

    invalid_chars = set('<>:"/\\|?*')
    if any(char in invalid_chars for char in clean_name):
        raise ValueError("\u540d\u79f0\u91cc\u5305\u542b Windows \u4e0d\u5141\u8bb8\u7684\u5b57\u7b26\u3002")

    path = Path(clean_name)
    if not path.suffix:
        clean_name = f"{clean_name}{default_suffix}"
    return clean_name


def parse_time_to_seconds(text: str) -> float:
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("\u8bf7\u8f93\u5165\u65f6\u95f4\u3002")

    parts = clean_text.split(":")
    if len(parts) > 3:
        raise ValueError("\u65f6\u95f4\u683c\u5f0f\u4e0d\u6b63\u786e\u3002\u53ef\u7528\u79d2\u3001\u5206:\u79d2\u6216\u65f6:\u5206:\u79d2\u3002")

    try:
        values = [float(part) for part in parts]
    except ValueError as error:
        raise ValueError("\u65f6\u95f4\u53ea\u80fd\u5305\u542b\u6570\u5b57\u548c\u5192\u53f7\u3002") from error

    if any(value < 0 for value in values):
        raise ValueError("\u65f6\u95f4\u4e0d\u80fd\u4e3a\u8d1f\u6570\u3002")

    if len(values) == 1:
        seconds = values[0]
    elif len(values) == 2:
        minutes, seconds_part = values
        seconds = minutes * 60 + seconds_part
    else:
        hours, minutes, seconds_part = values
        seconds = hours * 3600 + minutes * 60 + seconds_part

    if seconds < 0:
        raise ValueError("\u65f6\u95f4\u4e0d\u80fd\u4e3a\u8d1f\u6570\u3002")
    return seconds


def format_ffmpeg_seconds(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


def audio_extension_for_codec(codec_name: str | None) -> str:
    codec = (codec_name or "").lower()
    if codec == "aac":
        return ".m4a"
    if codec in {"mp3", "mp2"}:
        return ".mp3"
    if codec == "flac":
        return ".flac"
    if codec in {"opus"}:
        return ".opus"
    if codec in {"vorbis"}:
        return ".ogg"
    if codec.startswith("pcm_"):
        return ".wav"
    return ".mka"


def make_m3u_entry(path: Path, base_folder: Path, use_relative: bool) -> str:
    if use_relative:
        try:
            return os.path.relpath(path, start=base_folder)
        except ValueError:
            return str(path)
    return str(path)


def probe_media(path: Path) -> MediaInfo | None:
    ffprobe = require_media_tool(FFPROBE, "ffprobe")
    duration_result = run_process(
        [
            str(ffprobe),
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    if duration_result.returncode != 0:
        return None

    try:
        duration = float(duration_result.stdout.strip())
    except ValueError:
        return None

    streams_result = run_process(
        [
            str(ffprobe),
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    if streams_result.returncode != 0:
        return None

    stream_types = {line.strip().lower() for line in streams_result.stdout.splitlines()}
    return MediaInfo(
        path=path,
        duration=duration,
        has_video="video" in stream_types,
        has_audio="audio" in stream_types,
    )


def probe_audio_codec(path: Path) -> str | None:
    ffprobe = require_media_tool(FFPROBE, "ffprobe")
    result = run_process(
        [
            str(ffprobe),
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    if result.returncode != 0:
        return None
    codec = result.stdout.strip().splitlines()
    return codec[0].strip() if codec else None


class VideoMergeApp(TkinterDnD.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.configure(bg=BG)
        self.ui_scale = self.get_ui_scale()
        self.font_scale = self.get_font_scale()
        self.set_initial_geometry()
        self.settings = load_settings()

        self.files: list[Path] = []
        self.output_name = StringVar(value=setting_str(self.settings, "output_name", "merged.mp4"))
        self.concat_status = StringVar(value="\u5c31\u7eea")

        self.join_folder = StringVar(value=setting_str(self.settings, "join_folder", str(Path.cwd())))
        self.join_tolerance = StringVar(value=setting_str(self.settings, "join_tolerance", "8"))
        self.join_output_dir = StringVar(value=setting_str(self.settings, "join_output_dir", "merged_result"))
        self.join_prefix = StringVar(value=setting_str(self.settings, "join_prefix", "Bilibili"))
        self.join_delete_source = BooleanVar(value=setting_bool(self.settings, "join_delete_source", False))
        self.join_status = StringVar(value="\u5c31\u7eea")

        self.m3u_files: list[Path] = []
        self.m3u_output_name = StringVar(value=setting_str(self.settings, "m3u_output_name", "playlist.m3u"))
        self.m3u_use_relative = BooleanVar(value=setting_bool(self.settings, "m3u_use_relative", True))
        self.m3u_status = StringVar(value="\u5c31\u7eea")

        self.cover_music_folder = StringVar(value=setting_str(self.settings, "cover_music_folder", str(Path.cwd())))
        self.cover_images_folder = StringVar(value=setting_str(self.settings, "cover_images_folder", str(Path.cwd() / "Covers")))
        self.cover_allow_reuse = BooleanVar(value=setting_bool(self.settings, "cover_allow_reuse", False))
        self.cover_status = StringVar(value="\u5c31\u7eea")

        self.mp3_files: list[Path] = []
        self.mp3_wav_duration_cache: dict[Path, float | None] = {}
        self.mp3_wav_output_dir = StringVar(value=setting_str(self.settings, "mp3_wav_output_dir", "wav_44100_pcm"))
        self.mp3_wav_overwrite = BooleanVar(value=setting_bool(self.settings, "mp3_wav_overwrite", False))
        self.mp3_wav_status = StringVar(value="\u5c31\u7eea")

        self.cleanup_folder = StringVar(value=setting_str(self.settings, "cleanup_folder", str(Path.cwd())))
        self.cleanup_folder_2 = StringVar(value=setting_str(self.settings, "cleanup_folder_2", ""))
        self.cleanup_folder_3 = StringVar(value=setting_str(self.settings, "cleanup_folder_3", ""))
        self.cleanup_threshold = StringVar(value=setting_str(self.settings, "cleanup_threshold", "3"))
        self.cleanup_size_mb = StringVar(value=setting_str(self.settings, "cleanup_size_mb", "10"))
        self.cleanup_use_duration = BooleanVar(value=setting_bool(self.settings, "cleanup_use_duration", True))
        self.cleanup_use_size = BooleanVar(value=setting_bool(self.settings, "cleanup_use_size", False))
        self.cleanup_recursive = BooleanVar(value=setting_bool(self.settings, "cleanup_recursive", False))
        self.cleanup_status = StringVar(value="\u5c31\u7eea")
        self.cleanup_stop_event = threading.Event()

        self.clip_source = StringVar(value=setting_str(self.settings, "clip_source", ""))
        self.clip_output_dir = StringVar(value=setting_str(self.settings, "clip_output_dir", ""))
        self.clip_output_name = StringVar(value=setting_str(self.settings, "clip_output_name", ""))
        self.clip_start = StringVar(value=setting_str(self.settings, "clip_start", "0"))
        self.clip_end = StringVar(value=setting_str(self.settings, "clip_end", "10"))
        self.clip_status = StringVar(value="\u5c31\u7eea")
        self.clip_preview_images: list[tk.PhotoImage] = []
        self.clip_preview_files: list[Path] = []
        self.clip_timeline_images: list[tk.PhotoImage] = []
        self.clip_markers: list[float] = []
        self.clip_duration_seconds = 0.0
        self.clip_selected_marker_index: int | None = None
        self.clip_preview_after_id: str | None = None
        self.clip_preview_request_id = 0
        self.clip_marker_time = StringVar(value=setting_str(self.settings, "clip_marker_time", "5"))
        self.clip_segment_extract_vars: list[BooleanVar] = []
        self.clip_segment_delete_vars: list[BooleanVar] = []

        self.audio_extract_files: list[Path] = []
        self.audio_extract_duration_cache: dict[Path, float | None] = {}
        self.audio_extract_output_dir = StringVar(value=setting_str(self.settings, "audio_extract_output_dir", "audio_result"))
        self.audio_extract_status = StringVar(value="\u5c31\u7eea")

        self.gif_files: list[Path] = []
        self.gif_duration_cache: dict[Path, float | None] = {}
        self.gif_output_dir = StringVar(value=setting_str(self.settings, "gif_output_dir", "gif_result"))
        self.gif_overwrite = BooleanVar(value=setting_bool(self.settings, "gif_overwrite", False))
        self.gif_status = StringVar(value="\u5c31\u7eea")
        self.gif_stop_event = threading.Event()
        self.gif_resume_state: tuple[list[Path], Path, bool, int, int, int, set[Path]] | None = None

        self.current_tab = StringVar(value="concat")
        self.video_nav_selection = StringVar(value=NAV_VIDEO_PLACEHOLDER)
        self.audio_nav_selection = StringVar(value=NAV_AUDIO_PLACEHOLDER)
        self.current_feature_text = StringVar(value="")
        self.nav_updating = False
        self.is_busy = False
        self.busy_controls: list[tk.Widget | ttk.Widget] = []

        self._configure_styles()
        self._build_ui()
        self.show_page("concat")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_movie_progress(self, parent: tk.Widget) -> tk.Canvas:
        canvas = tk.Canvas(parent, height=self.s(24), bg=PANEL, highlightthickness=0, bd=0)
        canvas.bind("<Configure>", lambda event, c=canvas: self.draw_movie_progress(c))
        canvas.progress_value = 0
        canvas.progress_job = None
        return canvas

    def collect_settings(self) -> dict:
        return {
            "output_name": self.output_name.get(),
            "join_folder": self.join_folder.get(),
            "join_tolerance": self.join_tolerance.get(),
            "join_output_dir": self.join_output_dir.get(),
            "join_prefix": self.join_prefix.get(),
            "join_delete_source": self.join_delete_source.get(),
            "m3u_output_name": self.m3u_output_name.get(),
            "m3u_use_relative": self.m3u_use_relative.get(),
            "cover_music_folder": self.cover_music_folder.get(),
            "cover_images_folder": self.cover_images_folder.get(),
            "cover_allow_reuse": self.cover_allow_reuse.get(),
            "mp3_wav_output_dir": self.mp3_wav_output_dir.get(),
            "mp3_wav_overwrite": self.mp3_wav_overwrite.get(),
            "cleanup_folder": self.cleanup_folder.get(),
            "cleanup_folder_2": self.cleanup_folder_2.get(),
            "cleanup_folder_3": self.cleanup_folder_3.get(),
            "cleanup_threshold": self.cleanup_threshold.get(),
            "cleanup_size_mb": self.cleanup_size_mb.get(),
            "cleanup_use_duration": self.cleanup_use_duration.get(),
            "cleanup_use_size": self.cleanup_use_size.get(),
            "cleanup_recursive": self.cleanup_recursive.get(),
            "clip_source": self.clip_source.get(),
            "clip_output_dir": self.clip_output_dir.get(),
            "clip_output_name": self.clip_output_name.get(),
            "clip_start": self.clip_start.get(),
            "clip_end": self.clip_end.get(),
            "clip_marker_time": self.clip_marker_time.get(),
            "audio_extract_output_dir": self.audio_extract_output_dir.get(),
            "gif_output_dir": self.gif_output_dir.get(),
            "gif_overwrite": self.gif_overwrite.get(),
        }

    def save_settings(self) -> None:
        SETTINGS_FILE.write_text(
            json.dumps(self.collect_settings(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def on_close(self) -> None:
        try:
            self.save_settings()
        except Exception as error:
            messagebox.showwarning("\u8bbe\u7f6e\u4fdd\u5b58\u5931\u8d25", str(error), parent=self)
        self.cleanup_clip_preview_files()
        self.destroy()

    def draw_movie_progress(self, canvas: tk.Canvas, value: float | None = None) -> None:
        if value is not None:
            canvas.progress_value = max(0, min(100, value))

        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        pad = self.s(2)
        track_x0 = pad
        track_y0 = self.s(7)
        track_x1 = width - pad
        track_y1 = height - self.s(5)
        fill_x = track_x0 + (track_x1 - track_x0) * canvas.progress_value / 100

        canvas.delete("all")
        canvas.create_rectangle(track_x0, track_y0, track_x1, track_y1, fill="#d8cbb8", outline="#9a8c7d")
        canvas.create_rectangle(track_x0, track_y0, fill_x, track_y1, fill=GREEN, outline="")
        canvas.create_text(
            min(max(fill_x, track_x0 + self.s(10)), track_x1 - self.s(10)),
            (track_y0 + track_y1) / 2,
            text="\U0001f3ac",
            fill=TEXT,
            font=self.body_font(11),
        )

    def animate_movie_progress(self, canvas: tk.Canvas) -> None:
        next_value = canvas.progress_value + 2.8
        if next_value > 96:
            next_value = 18
        self.draw_movie_progress(canvas, next_value)
        canvas.progress_job = self.after(90, lambda: self.animate_movie_progress(canvas))

    def start_movie_progress(self, canvas: tk.Canvas) -> None:
        self.stop_movie_progress(canvas, reset=False)
        self.draw_movie_progress(canvas, 6)
        self.animate_movie_progress(canvas)

    def stop_movie_progress(self, canvas: tk.Canvas, complete: bool = False, reset: bool = True) -> None:
        job = getattr(canvas, "progress_job", None)
        if job is not None:
            self.after_cancel(job)
            canvas.progress_job = None
        if complete:
            self.draw_movie_progress(canvas, 100)
        elif reset:
            self.draw_movie_progress(canvas, 0)

    def get_ui_scale(self) -> float:
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        scale = min(screen_w / 1366, screen_h / 768, 1.0)
        return max(0.82, scale)

    def get_font_scale(self) -> float:
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        scale = min(screen_w / 1366, screen_h / 768)
        return max(1.08, min(1.28, scale))

    def get_dpi_scale(self) -> float:
        try:
            hdc = ctypes.windll.user32.GetDC(0)
            desktop_w = ctypes.windll.gdi32.GetDeviceCaps(hdc, 118)
            desktop_h = ctypes.windll.gdi32.GetDeviceCaps(hdc, 117)
            ctypes.windll.user32.ReleaseDC(0, hdc)
            logical_w = max(1, self.winfo_screenwidth())
            logical_h = max(1, self.winfo_screenheight())
            scale = min(desktop_w / logical_w, desktop_h / logical_h)
            if scale >= 1:
                return scale
        except Exception:
            pass
        try:
            dpi = ctypes.windll.user32.GetDpiForWindow(self.winfo_id())
            return max(1.0, dpi / 96)
        except Exception:
            return 1.0

    def s(self, value: int) -> int:
        return max(1, round(value * self.ui_scale))

    def font(self, size: int, weight: str | None = None, family: str = FONT_FAMILY) -> tuple:
        scaled = max(8, round(size * self.font_scale))
        if weight:
            return (family, scaled, weight)
        return (family, scaled)

    def body_font(self, size: int, weight: str | None = None, family: str = FONT_FAMILY) -> tuple:
        return self.font(size - 2, weight, family)

    def set_initial_geometry(self) -> None:
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()

        target_w = 1800
        target_h = 1200
        min_target_w = 1200
        min_target_h = 800

        width = min(target_w, round(screen_w * 0.9))
        height = min(target_h, round(screen_h * 0.9))
        min_width = min(min_target_w, round(screen_w * 0.82))
        min_height = min(min_target_h, round(screen_h * 0.78))

        width = max(min_width, width)
        height = max(min_height, height)
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2)

        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(min_width, min_height)

    def _configure_styles(self) -> None:
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure(".", font=self.body_font(10), background=BG, foreground=TEXT)
        self.style.configure(
            "Nav.TCombobox",
            fieldbackground=FIELD,
            background=FIELD,
            foreground=TEXT,
            arrowcolor=TEXT,
            bordercolor=LINE,
            lightcolor=LINE,
            darkcolor=LINE,
            padding=(self.s(8), self.s(5)),
        )
        self.style.map("Nav.TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)])

    def _build_ui(self) -> None:
        self.tab_bar = tk.Frame(self, bg=BG, height=self.s(66))
        self.tab_bar.pack(fill="x", padx=self.s(10), pady=(self.s(10), self.s(4)))
        self.tab_bar.columnconfigure(5, weight=1)

        tk.Label(self.tab_bar, text="\u89c6\u9891\u76f8\u5173\uff1a", bg=BG, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(self.s(4), self.s(6)),
            pady=self.s(8),
        )
        self.video_nav_combo = self.make_nav_dropdown(
            self.tab_bar,
            self.video_nav_selection,
            [NAV_VIDEO_PLACEHOLDER, *(label for label, _page in VIDEO_NAV_ITEMS)],
        )
        self.video_nav_combo.grid(row=0, column=1, sticky="w", padx=(0, self.s(22)), pady=self.s(8), ipady=self.s(2))
        self.video_nav_combo.bind("<<ComboboxSelected>>", lambda _event: self.on_nav_selected("video"))

        tk.Label(self.tab_bar, text="\u97f3\u9891\u76f8\u5173\uff1a", bg=BG, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=2,
            sticky="w",
            padx=(0, self.s(6)),
            pady=self.s(8),
        )
        self.audio_nav_combo = self.make_nav_dropdown(
            self.tab_bar,
            self.audio_nav_selection,
            [NAV_AUDIO_PLACEHOLDER, *(label for label, _page in AUDIO_NAV_ITEMS)],
        )
        self.audio_nav_combo.grid(row=0, column=3, sticky="w", padx=(0, self.s(22)), pady=self.s(8), ipady=self.s(2))
        self.audio_nav_combo.bind("<<ComboboxSelected>>", lambda _event: self.on_nav_selected("audio"))

        self.current_feature_label = tk.Label(
            self.tab_bar,
            textvariable=self.current_feature_text,
            bg=BG,
            fg=MUTED,
            anchor="w",
            font=self.body_font(10),
        )
        self.current_feature_label.grid(row=0, column=4, sticky="w", padx=(0, self.s(8)), pady=self.s(8))

        self.content = tk.Frame(self, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        self.content.pack(fill="both", expand=True, padx=self.s(10), pady=(0, self.s(10)))

        self.concat_page = tk.Frame(self.content, bg=PANEL)
        self.join_page = tk.Frame(self.content, bg=PANEL)
        self.m3u_page = tk.Frame(self.content, bg=PANEL)
        self.cover_page = tk.Frame(self.content, bg=PANEL)
        self.mp3_wav_page = tk.Frame(self.content, bg=PANEL)
        self.cleanup_page = tk.Frame(self.content, bg=PANEL)
        self.clip_page = tk.Frame(self.content, bg=PANEL)
        self.audio_extract_page = tk.Frame(self.content, bg=PANEL)
        self.gif_page = tk.Frame(self.content, bg=PANEL)
        self._build_concat_page(self.concat_page)
        self._build_join_page(self.join_page)
        self._build_m3u_page(self.m3u_page)
        self._build_cover_page(self.cover_page)
        self._build_mp3_wav_page(self.mp3_wav_page)
        self._build_cleanup_page(self.cleanup_page)
        self._build_clip_page(self.clip_page)
        self._build_audio_extract_page(self.audio_extract_page)
        self._build_gif_page(self.gif_page)

    def make_tab_button(self, parent: tk.Widget, text: str, command) -> RoundButton:
        return RoundButton(
            parent,
            text=text,
            command=command,
            bg_color=TAB_IDLE,
            fg=TEXT,
            font=self.font(11, "bold"),
            pad_x=self.s(TAB_PAD_X),
            pad_y=self.s(TAB_PAD_Y),
            radius=self.s(TAB_RADIUS),
            min_width=self.s(TAB_MIN_WIDTH),
        )

    def make_nav_dropdown(self, parent: tk.Widget, variable: StringVar, values: list[str]) -> ttk.Combobox:
        return ttk.Combobox(
            parent,
            textvariable=variable,
            values=values,
            state="readonly",
            width=20,
            font=self.body_font(10),
            style="Nav.TCombobox",
        )

    def on_nav_selected(self, group: str) -> None:
        if self.nav_updating:
            return

        if group == "video":
            selection = self.video_nav_selection.get()
            page_map = dict(VIDEO_NAV_ITEMS)
        else:
            selection = self.audio_nav_selection.get()
            page_map = dict(AUDIO_NAV_ITEMS)

        page = page_map.get(selection)
        if page:
            self.show_page(page)

    def update_nav_selection(self, page: str) -> None:
        video_page_map = {page_name: label for label, page_name in VIDEO_NAV_ITEMS}
        audio_page_map = {page_name: label for label, page_name in AUDIO_NAV_ITEMS}

        self.nav_updating = True
        try:
            if page in video_page_map:
                label = video_page_map[page]
                self.video_nav_selection.set(label)
                self.audio_nav_selection.set(NAV_AUDIO_PLACEHOLDER)
            elif page in audio_page_map:
                label = audio_page_map[page]
                self.video_nav_selection.set(NAV_VIDEO_PLACEHOLDER)
                self.audio_nav_selection.set(label)
            else:
                label = ""
                self.video_nav_selection.set(NAV_VIDEO_PLACEHOLDER)
                self.audio_nav_selection.set(NAV_AUDIO_PLACEHOLDER)
            self.current_feature_text.set(f"\u5f53\u524d\uff1a{label}" if label else "")
        finally:
            self.nav_updating = False

    def make_button(self, parent: tk.Widget, text: str, command, color: str = GREEN, min_width: int = BUTTON_MIN_WIDTH) -> RoundButton:
        return RoundButton(
            parent,
            text=text,
            command=command,
            bg_color=color,
            font=self.body_font(10, "bold"),
            pad_x=self.s(BUTTON_PAD_X),
            pad_y=self.s(BUTTON_PAD_Y),
            radius=self.s(BUTTON_RADIUS),
            min_width=self.s(min_width),
        )

    def make_toggle(
        self,
        parent: tk.Widget,
        text: str,
        variable: BooleanVar,
        color: str = GREEN,
        min_width: int = 132,
    ) -> TogglePill:
        return TogglePill(
            parent=parent,
            text=text,
            variable=variable,
            font=self.body_font(10, "bold"),
            pad_x=self.s(BUTTON_PAD_X),
            pad_y=self.s(BUTTON_PAD_Y),
            radius=self.s(BUTTON_RADIUS),
            min_width=self.s(min_width),
            on_color=color,
        )

    def make_field(self, parent: tk.Widget, variable: StringVar, width: int | None = None) -> RoundEntry:
        return RoundEntry(
            parent,
            variable=variable,
            font=self.body_font(10),
            width=width,
            radius=self.s(FIELD_RADIUS),
            bg_color=FIELD,
            border_color=LINE,
        )

    def make_group(self, parent: tk.Widget, text: str) -> tk.LabelFrame:
        return tk.LabelFrame(
            parent,
            text=text,
            bg=PANEL,
            fg=TEXT,
            bd=1,
            relief="solid",
            labelanchor="nw",
            font=self.body_font(11, "bold"),
            padx=self.s(8),
            pady=self.s(8),
        )

    def make_drop_box(self, parent: tk.Widget, text: str, handler, height: int = 3) -> tk.Label:
        drop_box = tk.Label(
            parent,
            text=text,
            bg="#f5f2ec",
            fg=MUTED,
            relief="solid",
            bd=1,
            height=height,
            anchor="center",
            justify="center",
            font=self.body_font(9, "bold"),
        )
        drop_box.drop_target_register(DND_FILES)
        drop_box.dnd_bind("<<Drop>>", handler)
        return drop_box

    @staticmethod
    def bind_vertical_mousewheel(widget: tk.Widget) -> None:
        def on_mousewheel(event) -> str:
            delta = event.delta
            if delta:
                widget.yview_scroll(-int(delta / 120), "units")
            return "break"

        def on_button_4(_event) -> str:
            widget.yview_scroll(-3, "units")
            return "break"

        def on_button_5(_event) -> str:
            widget.yview_scroll(3, "units")
            return "break"

        def bind_wheel(_event) -> None:
            widget.bind_all("<MouseWheel>", on_mousewheel)
            widget.bind_all("<Button-4>", on_button_4)
            widget.bind_all("<Button-5>", on_button_5)

        def unbind_wheel(_event) -> None:
            widget.unbind_all("<MouseWheel>")
            widget.unbind_all("<Button-4>")
            widget.unbind_all("<Button-5>")

        widget.bind("<Enter>", bind_wheel)
        widget.bind("<Leave>", unbind_wheel)

    def paths_from_drop_event(self, event) -> list[Path]:
        return [Path(value) for value in self.tk.splitlist(event.data)]

    @staticmethod
    def collect_media_drop_paths(paths: list[Path], extensions: set[str]) -> tuple[list[Path], list[Path]]:
        accepted: list[Path] = []
        rejected: list[Path] = []
        for path in paths:
            candidate = Path(path)
            if candidate.is_file():
                if candidate.suffix.lower() in extensions:
                    accepted.append(candidate.resolve())
                else:
                    rejected.append(candidate)
            elif candidate.is_dir():
                children = sorted(
                    (
                        child
                        for child in candidate.rglob("*")
                        if child.is_file() and child.suffix.lower() in extensions
                    ),
                    key=lambda child: str(child).lower(),
                )
                if children:
                    accepted.extend(child.resolve() for child in children)
                else:
                    rejected.append(candidate)
            else:
                rejected.append(candidate)
        return accepted, rejected

    @staticmethod
    def drop_reject_message(rejected: list[Path]) -> str:
        names = ", ".join(path.name or str(path) for path in rejected[:3])
        if len(rejected) > 3:
            names += f" ... \u5171 {len(rejected)} \u9879"
        return f"\u672a\u627e\u5230\u53ef\u7528\u7684\u97f3\u89c6\u9891\u6587\u4ef6: {names}"

    def report_drop_result(self, status_var: StringVar, log_func, accepted_count: int, rejected: list[Path]) -> None:
        if accepted_count:
            message = f"\u5df2\u4ece\u62d6\u5165\u9879\u6dfb\u52a0 {accepted_count} \u4e2a\u53ef\u7528\u6587\u4ef6"
            status_var.set(message)
            if log_func is not None:
                log_func(f"[DROP] {message}")
        if rejected:
            message = self.drop_reject_message(rejected)
            status_var.set(message)
            if log_func is not None:
                log_func(f"[DROP-FAIL] {message}")

    def resolve_drop_media_folder(self, paths: list[Path], extensions: set[str]) -> tuple[Path | None, list[Path]]:
        rejected: list[Path] = []
        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in extensions:
                return candidate.resolve().parent, rejected
            if candidate.is_dir():
                has_media = any(child.is_file() and child.suffix.lower() in extensions for child in candidate.rglob("*"))
                if has_media:
                    return candidate.resolve(), rejected
                rejected.append(candidate)
            else:
                rejected.append(candidate)
        return None, rejected

    def show_page(self, page: str) -> None:
        self.concat_page.pack_forget()
        self.join_page.pack_forget()
        self.m3u_page.pack_forget()
        self.cover_page.pack_forget()
        self.mp3_wav_page.pack_forget()
        self.cleanup_page.pack_forget()
        self.clip_page.pack_forget()
        self.audio_extract_page.pack_forget()
        self.gif_page.pack_forget()

        if page == "concat":
            self.concat_page.pack(fill="both", expand=True)
        elif page == "join":
            self.join_page.pack(fill="both", expand=True)
        elif page == "m3u":
            self.m3u_page.pack(fill="both", expand=True)
        elif page == "cover":
            self.cover_page.pack(fill="both", expand=True)
        elif page == "mp3_wav":
            self.mp3_wav_page.pack(fill="both", expand=True)
        elif page == "cleanup":
            self.cleanup_page.pack(fill="both", expand=True)
        elif page == "clip":
            self.clip_page.pack(fill="both", expand=True)
        elif page == "audio_extract":
            self.audio_extract_page.pack(fill="both", expand=True)
        else:
            self.gif_page.pack(fill="both", expand=True)

        self.current_tab.set(page)
        self.update_nav_selection(page)

    def set_tab_state(self, button: RoundButton, active: bool) -> None:
        button.bg_color = TAB_ACTIVE if active else TAB_IDLE
        button.fg = BUTTON_TEXT if active else MUTED
        button.draw()

    def _build_concat_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(2, weight=1)

        tk.Label(toolbar, text="\u8f93\u51fa\u540d\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0, column=0, padx=(self.s(12), self.s(4))
        )
        self.output_entry = self.make_field(toolbar, self.output_name, width=ENTRY_WIDTH_OUTPUT)
        self.output_entry.grid(row=0, column=1, padx=self.s(4), ipady=self.s(5))
        self.merge_button = self.make_button(toolbar, "\u5f00\u59cb\u62fc\u63a5", self.start_concat_merge, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.merge_button.grid(row=0, column=2, padx=(self.s(10), self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        list_group = tk.Frame(main, bg=PANEL)
        list_group.grid(row=0, column=0, sticky="nsew")
        list_group.columnconfigure(0, weight=1)
        list_group.columnconfigure(1, weight=0)
        list_group.rowconfigure(2, weight=1)

        concat_button_width = 148
        concat_button_height = self.s(52)
        concat_top_height = concat_button_height * 3 + self.s(12)
        concat_drop_frame = tk.Frame(list_group, bg=PANEL, height=concat_top_height)
        concat_drop_frame.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(10)), pady=(0, self.s(8)))
        concat_drop_frame.grid_propagate(False)
        concat_drop_frame.columnconfigure(0, weight=1)
        concat_drop_frame.rowconfigure(0, weight=1)
        self.concat_drop_box = self.make_drop_box(
            concat_drop_frame,
            "\u62d6\u5165\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939",
            self._on_concat_drop,
            height=1,
        )
        self.concat_drop_box.grid(row=0, column=0, sticky="nsew")

        queue_buttons = tk.Frame(list_group, bg=PANEL)
        queue_buttons.grid(row=0, column=1, sticky="nsew")
        concat_side_width = self.s(concat_button_width * 2 + 12)
        queue_buttons.configure(width=concat_side_width, height=concat_top_height)
        queue_buttons.grid_propagate(False)
        queue_buttons.columnconfigure(0, weight=1, minsize=self.s(concat_button_width))
        queue_buttons.columnconfigure(1, weight=1, minsize=self.s(concat_button_width))

        self.add_button = self.make_button(queue_buttons, "\u6dfb\u52a0", self.add_files_dialog, BROWN, min_width=concat_button_width)
        self.folder_button = self.make_button(queue_buttons, "\u626b\u63cf\u6587\u4ef6", self.add_folder_dialog, BROWN, min_width=concat_button_width)
        self.up_button = self.make_button(queue_buttons, "\u4e0a\u79fb", lambda: self.move_selected(-1), GREEN, min_width=concat_button_width)
        self.down_button = self.make_button(queue_buttons, "\u4e0b\u79fb", lambda: self.move_selected(1), GREEN, min_width=concat_button_width)
        self.remove_button = self.make_button(queue_buttons, "\u79fb\u9664", self.remove_selected, RED, min_width=concat_button_width)
        self.clear_button = self.make_button(queue_buttons, "\u6e05\u7a7a\u5217\u8868", self.clear_files, RED, min_width=concat_button_width)
        for button in (self.add_button, self.folder_button, self.up_button, self.down_button, self.remove_button, self.clear_button):
            button.configure(height=concat_button_height)
        self.add_button.grid(row=0, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.folder_button.grid(row=0, column=1, sticky="ew", pady=(0, self.s(6)))
        self.up_button.grid(row=1, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.down_button.grid(row=1, column=1, sticky="ew", pady=(0, self.s(6)))
        self.remove_button.grid(row=2, column=0, sticky="ew", padx=(0, self.s(6)))
        self.clear_button.grid(row=2, column=1, sticky="ew")

        self.concat_queue_title = tk.Label(
            list_group,
            text="\u89c6\u9891\u961f\u5217",
            bg=PANEL,
            fg=TEXT,
            anchor="w",
            font=self.body_font(11, "bold"),
        )
        self.concat_queue_title.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, self.s(4)))

        self.listbox = tk.Listbox(
            list_group,
            selectmode="browse",
            activestyle="none",
            font=self.body_font(10, family=MONO_FAMILY),
            bg="#f5f2ec",
            fg=TEXT,
            selectbackground=TAB_ACTIVE,
            selectforeground="white",
            relief="solid",
            bd=1,
        )
        self.listbox.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.listbox.drop_target_register(DND_FILES)
        self.listbox.dnd_bind("<<Drop>>", self._on_concat_drop)
        self.bind_vertical_mousewheel(self.listbox)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.concat_progress = self.create_movie_progress(footer)
        self.concat_progress.grid(row=0, column=0, sticky="ew")
        self.concat_status_label = tk.Label(
            footer,
            textvariable=self.concat_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.concat_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.add_button,
                self.folder_button,
                self.up_button,
                self.down_button,
                self.remove_button,
                self.clear_button,
                self.concat_drop_box,
                self.output_entry,
                self.merge_button,
            ]
        )

    def _build_join_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(4, weight=1)
        tolerance_group = tk.Frame(toolbar, bg=BAR)
        tolerance_group.grid(row=0, column=0, sticky="w", padx=(self.s(12), self.s(12)), pady=self.s(14))
        tk.Label(tolerance_group, text="\u8bef\u5dee(s)\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).pack(side="left")
        self.tolerance_spinbox = self.make_field(tolerance_group, self.join_tolerance, width=8)
        self.tolerance_spinbox.pack(side="left", padx=(self.s(4), 0), ipady=self.s(5))
        self.delete_check = self.make_toggle(
            toolbar,
            text="\u6210\u529f\u540e\u5220\u9664\u6e90\u6587\u4ef6",
            variable=self.join_delete_source,
            color=RED,
            min_width=170,
        )
        self.delete_check.grid(row=0, column=1, sticky="w", padx=(0, self.s(10)), pady=self.s(14))
        self.join_button = self.make_button(toolbar, "\u626b\u63cf\u5e76\u5408\u6210", self.start_audio_video_join, GREEN)
        self.join_button.grid(row=0, column=2, padx=(0, self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        settings = self.make_group(main, "\u8bbe\u7f6e")
        settings.grid(row=0, column=0, sticky="nsew")
        settings.columnconfigure(0, weight=2)
        settings.columnconfigure(1, weight=5)
        settings.rowconfigure(2, weight=1)

        self.join_drop_box = self.make_drop_box(
            settings,
            "\u62d6\u5165\u97f3\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939\uff0c\u81ea\u52a8\u4f5c\u4e3a\u626b\u63cf\u76ee\u6807",
            self._on_join_drop,
            height=3,
        )
        self.join_drop_box.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(14)), pady=(0, self.s(8)), ipady=self.s(4))

        settings_panel = tk.Frame(settings, bg=PANEL)
        settings_panel.grid(row=0, column=1, sticky="nsew", pady=(0, self.s(8)))
        settings_panel.columnconfigure(1, weight=1)

        tk.Label(settings_panel, text="\u626b\u63cf\u6587\u4ef6\u5939\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
            pady=(0, self.s(8)),
        )
        self.join_folder_entry = self.make_field(settings_panel, self.join_folder, width=ENTRY_WIDTH_PATH)
        self.join_folder_entry.grid(row=0, column=1, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        self.join_browse_button = self.make_button(settings_panel, "\u9009\u62e9", self.browse_join_folder, BROWN)
        self.join_browse_button.grid(row=0, column=2, sticky="w", padx=(self.s(8), 0), pady=(0, self.s(8)))

        tk.Label(settings_panel, text="\u8f93\u51fa\u6587\u4ef6\u5939\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
            pady=(0, self.s(8)),
        )
        self.output_dir_entry = self.make_field(settings_panel, self.join_output_dir, width=ENTRY_WIDTH_SHORT)
        self.output_dir_entry.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))

        tk.Label(settings_panel, text="\u6587\u4ef6\u540d\u524d\u7f00\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=2,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
        )
        self.prefix_entry = self.make_field(settings_panel, self.join_prefix, width=ENTRY_WIDTH_SHORT)
        self.prefix_entry.grid(row=2, column=1, columnspan=2, sticky="ew", ipady=self.s(4))

        tk.Label(settings, text="\u65e5\u5fd7\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="nw",
            pady=(0, self.s(4)),
        )
        log_frame = tk.Frame(settings, bg=PANEL)
        log_frame.grid(row=2, column=0, columnspan=2, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.join_log = tk.Text(
            log_frame,
            height=8,
            wrap="word",
            bg="#f5f2ec",
            fg=TEXT,
            relief="solid",
            bd=1,
            font=self.body_font(9, family=MONO_FAMILY),
            state=tk.DISABLED,
        )
        self.join_log.grid(row=0, column=0, sticky="nsew")
        self.bind_vertical_mousewheel(self.join_log)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.join_progress = self.create_movie_progress(footer)
        self.join_progress.grid(row=0, column=0, sticky="ew")
        self.join_status_label = tk.Label(
            footer,
            textvariable=self.join_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.join_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.join_folder_entry,
                self.join_browse_button,
                self.tolerance_spinbox,
                self.output_dir_entry,
                self.prefix_entry,
                self.delete_check,
                self.join_button,
                self.join_drop_box,
            ]
        )

    def _build_m3u_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(2, weight=1)

        tk.Label(toolbar, text="\u5217\u8868\u540d\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            padx=(self.s(12), self.s(4)),
        )
        self.m3u_output_entry = self.make_field(toolbar, self.m3u_output_name, width=ENTRY_WIDTH_OUTPUT)
        self.m3u_output_entry.grid(row=0, column=1, padx=self.s(4), ipady=self.s(5))
        self.m3u_generate_button = self.make_button(toolbar, "\u751f\u6210M3U", self.start_m3u_generate, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.m3u_generate_button.grid(row=0, column=2, padx=(self.s(10), self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        list_group = tk.Frame(main, bg=PANEL)
        list_group.grid(row=0, column=0, sticky="nsew")
        list_group.columnconfigure(0, weight=1)
        list_group.columnconfigure(1, weight=0)
        list_group.rowconfigure(2, weight=1)

        m3u_button_width = 148
        m3u_button_height = self.s(52)
        m3u_top_height = m3u_button_height * 3 + self.s(12)
        m3u_drop_frame = tk.Frame(list_group, bg=PANEL, height=m3u_top_height)
        m3u_drop_frame.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(10)), pady=(0, self.s(8)))
        m3u_drop_frame.grid_propagate(False)
        m3u_drop_frame.columnconfigure(0, weight=1)
        m3u_drop_frame.rowconfigure(0, weight=1)
        self.m3u_drop_box = self.make_drop_box(
            m3u_drop_frame,
            "\u62d6\u5165\u97f3\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939",
            self._on_m3u_drop,
            height=1,
        )
        self.m3u_drop_box.grid(row=0, column=0, sticky="nsew")

        queue_buttons = tk.Frame(list_group, bg=PANEL)
        queue_buttons.grid(row=0, column=1, sticky="nsew")
        m3u_side_width = self.s(m3u_button_width * 2 + 12)
        queue_buttons.configure(width=m3u_side_width, height=m3u_top_height)
        queue_buttons.grid_propagate(False)
        queue_buttons.columnconfigure(0, weight=1, minsize=self.s(m3u_button_width))
        queue_buttons.columnconfigure(1, weight=1, minsize=self.s(m3u_button_width))

        self.m3u_add_button = self.make_button(queue_buttons, "\u6dfb\u52a0", self.add_m3u_files_dialog, BROWN, min_width=m3u_button_width)
        self.m3u_folder_button = self.make_button(queue_buttons, "\u626b\u63cf\u6587\u4ef6", self.add_m3u_folder_dialog, BROWN, min_width=m3u_button_width)
        self.m3u_up_button = self.make_button(queue_buttons, "\u4e0a\u79fb", lambda: self.move_m3u_selected(-1), GREEN, min_width=m3u_button_width)
        self.m3u_down_button = self.make_button(queue_buttons, "\u4e0b\u79fb", lambda: self.move_m3u_selected(1), GREEN, min_width=m3u_button_width)
        self.m3u_remove_button = self.make_button(queue_buttons, "\u79fb\u9664", self.remove_m3u_selected, RED, min_width=m3u_button_width)
        self.m3u_clear_button = self.make_button(queue_buttons, "\u6e05\u7a7a\u5217\u8868", self.clear_m3u_files, RED, min_width=m3u_button_width)
        for button in (
            self.m3u_add_button,
            self.m3u_folder_button,
            self.m3u_up_button,
            self.m3u_down_button,
            self.m3u_remove_button,
            self.m3u_clear_button,
        ):
            button.configure(height=m3u_button_height)
        self.m3u_add_button.grid(row=0, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.m3u_folder_button.grid(row=0, column=1, sticky="ew", pady=(0, self.s(6)))
        self.m3u_up_button.grid(row=1, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.m3u_down_button.grid(row=1, column=1, sticky="ew", pady=(0, self.s(6)))
        self.m3u_remove_button.grid(row=2, column=0, sticky="ew", padx=(0, self.s(6)))
        self.m3u_clear_button.grid(row=2, column=1, sticky="ew")

        self.m3u_queue_title = tk.Label(
            list_group,
            text="\u64ad\u653e\u961f\u5217",
            bg=PANEL,
            fg=TEXT,
            anchor="w",
            font=self.body_font(11, "bold"),
        )
        self.m3u_queue_title.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, self.s(4)))

        self.m3u_listbox = tk.Listbox(
            list_group,
            selectmode="browse",
            activestyle="none",
            font=self.body_font(10, family=MONO_FAMILY),
            bg="#f5f2ec",
            fg=TEXT,
            selectbackground=TAB_ACTIVE,
            selectforeground="white",
            relief="solid",
            bd=1,
        )
        self.m3u_listbox.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.m3u_listbox.drop_target_register(DND_FILES)
        self.m3u_listbox.dnd_bind("<<Drop>>", self._on_m3u_drop)
        self.bind_vertical_mousewheel(self.m3u_listbox)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(1, weight=1)
        self.m3u_relative_check = self.make_toggle(
            footer,
            text="\u76f8\u5bf9\u8def\u5f84",
            variable=self.m3u_use_relative,
            color=GREEN,
            min_width=96,
        )
        self.m3u_relative_check.grid(row=0, column=0, sticky="w", padx=(0, self.s(10)))
        self.m3u_status_label = tk.Label(
            footer,
            textvariable=self.m3u_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.m3u_status_label.grid(row=0, column=1, sticky="ew")

        self.busy_controls.extend(
            [
                self.m3u_output_entry,
                self.m3u_relative_check,
                self.m3u_generate_button,
                self.m3u_add_button,
                self.m3u_folder_button,
                self.m3u_up_button,
                self.m3u_down_button,
                self.m3u_remove_button,
                self.m3u_clear_button,
                self.m3u_drop_box,
            ]
        )

    def _build_cover_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(2, weight=1)
        self.cover_reuse_check = self.make_toggle(
            toolbar,
            text="\u5141\u8bb8\u590d\u7528\u5c01\u9762",
            variable=self.cover_allow_reuse,
            color=GREEN,
            min_width=128,
        )
        self.cover_reuse_check.grid(row=0, column=0, sticky="w", padx=(self.s(12), self.s(10)), pady=self.s(14))
        self.cover_button = self.make_button(toolbar, "\u968f\u673a\u66f4\u6362\u5c01\u9762", self.start_cover_replace, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.cover_button.grid(row=0, column=1, padx=(0, self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        settings = self.make_group(main, "\u5c01\u9762\u8bbe\u7f6e")
        settings.grid(row=0, column=0, sticky="nsew")
        settings.columnconfigure(0, weight=1)
        settings.columnconfigure(1, weight=1)
        settings.rowconfigure(2, weight=1)

        flac_panel = tk.Frame(settings, bg=PANEL)
        flac_panel.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(8)), pady=(0, self.s(8)))
        flac_panel.columnconfigure(1, weight=1)
        self.cover_drop_box = self.make_drop_box(
            flac_panel,
            "\u62d6\u5165 FLAC \u97f3\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939",
            self._on_cover_drop,
            height=6,
        )
        self.cover_drop_box.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        tk.Label(flac_panel, text="FLAC\u6587\u4ef6\u5939\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
        )
        self.cover_music_entry = self.make_field(flac_panel, self.cover_music_folder, width=ENTRY_WIDTH_PATH)
        self.cover_music_entry.grid(row=1, column=1, sticky="ew", ipady=self.s(4))
        self.cover_music_browse = self.make_button(flac_panel, "\u9009\u62e9", self.browse_cover_music_folder, BROWN)
        self.cover_music_browse.grid(row=1, column=2, sticky="w", padx=(self.s(8), 0))

        cover_panel = tk.Frame(settings, bg=PANEL)
        cover_panel.grid(row=0, column=1, sticky="nsew", padx=(self.s(8), 0), pady=(0, self.s(8)))
        cover_panel.columnconfigure(1, weight=1)
        self.cover_image_drop_box = self.make_drop_box(
            cover_panel,
            "\u62d6\u5165\u5c01\u9762\u56fe\u7247\u6216\u6587\u4ef6\u5939",
            self._on_cover_image_drop,
            height=6,
        )
        self.cover_image_drop_box.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        tk.Label(cover_panel, text="\u5c01\u9762\u6587\u4ef6\u5939\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
        )
        self.cover_images_entry = self.make_field(cover_panel, self.cover_images_folder, width=ENTRY_WIDTH_PATH)
        self.cover_images_entry.grid(row=1, column=1, sticky="ew", ipady=self.s(4))
        self.cover_images_browse = self.make_button(cover_panel, "\u9009\u62e9", self.browse_cover_images_folder, BROWN)
        self.cover_images_browse.grid(row=1, column=2, sticky="w", padx=(self.s(8), 0))

        tk.Label(settings, text="\u65e5\u5fd7\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="nw",
            pady=(0, self.s(4)),
        )
        log_frame = tk.Frame(settings, bg=PANEL)
        log_frame.grid(row=2, column=0, columnspan=2, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.cover_log = tk.Text(
            log_frame,
            height=10,
            wrap="word",
            bg="#f5f2ec",
            fg=TEXT,
            relief="solid",
            bd=1,
            font=self.body_font(9, family=MONO_FAMILY),
            state=tk.DISABLED,
        )
        self.cover_log.grid(row=0, column=0, sticky="nsew")
        self.bind_vertical_mousewheel(self.cover_log)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.cover_progress = self.create_movie_progress(footer)
        self.cover_progress.grid(row=0, column=0, sticky="ew")
        self.cover_status_label = tk.Label(
            footer,
            textvariable=self.cover_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.cover_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.cover_reuse_check,
                self.cover_button,
                self.cover_music_entry,
                self.cover_music_browse,
                self.cover_images_entry,
                self.cover_images_browse,
                self.cover_drop_box,
                self.cover_image_drop_box,
            ]
        )

    def _build_mp3_wav_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        tk.Label(toolbar, text="\u8f93\u51fa\u6587\u4ef6\u5939\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            padx=(self.s(12), self.s(4)),
        )
        self.mp3_wav_output_entry = self.make_field(toolbar, self.mp3_wav_output_dir, width=ENTRY_WIDTH_OUTPUT)
        self.mp3_wav_output_entry.grid(row=0, column=1, sticky="ew", padx=self.s(4), ipady=self.s(5))
        self.mp3_wav_browse_output_button = self.make_button(toolbar, "\u9009\u62e9", self.browse_mp3_wav_output_folder, BROWN)
        self.mp3_wav_browse_output_button.grid(row=0, column=2, padx=(self.s(6), self.s(8)), pady=self.s(14))
        self.mp3_wav_overwrite_check = self.make_toggle(
            toolbar,
            text="\u8986\u76d6\u540c\u540dWAV",
            variable=self.mp3_wav_overwrite,
            color=RED,
            min_width=126,
        )
        self.mp3_wav_overwrite_check.grid(row=0, column=3, sticky="w", padx=(0, self.s(8)), pady=self.s(14))
        self.mp3_wav_convert_button = self.make_button(toolbar, "\u8f6c\u6362WAV", self.start_mp3_wav_convert, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.mp3_wav_convert_button.grid(row=0, column=4, padx=(0, self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        list_group = tk.Frame(main, bg=PANEL)
        list_group.grid(row=0, column=0, sticky="nsew")
        list_group.columnconfigure(0, weight=1)
        list_group.columnconfigure(1, weight=0)
        list_group.rowconfigure(2, weight=1)

        audio_button_width = 148
        audio_button_height = self.s(52)
        audio_top_height = audio_button_height * 2 + self.s(6)
        drop_frame = tk.Frame(list_group, bg=PANEL, height=audio_top_height)
        drop_frame.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(10)), pady=(0, self.s(8)))
        drop_frame.grid_propagate(False)
        drop_frame.columnconfigure(0, weight=1)
        drop_frame.rowconfigure(0, weight=1)
        self.mp3_wav_drop_box = self.make_drop_box(
            drop_frame,
            "\u62d6\u5165\u97f3\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939",
            self._on_mp3_wav_drop,
            height=1,
        )
        self.mp3_wav_drop_box.grid(row=0, column=0, sticky="nsew")

        side = tk.Frame(list_group, bg=PANEL)
        side.grid(row=0, column=1, sticky="nsew")
        audio_side_width = self.s(audio_button_width * 2 + 12)
        side.configure(width=audio_side_width, height=audio_top_height)
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1, minsize=self.s(audio_button_width))
        side.columnconfigure(1, weight=1, minsize=self.s(audio_button_width))

        self.mp3_wav_add_button = self.make_button(side, "\u6dfb\u52a0\u97f3\u9891", self.add_mp3_wav_files_dialog, BROWN, min_width=audio_button_width)
        self.mp3_wav_folder_button = self.make_button(side, "\u626b\u63cf\u6587\u4ef6", self.add_mp3_wav_folder_dialog, BROWN, min_width=audio_button_width)
        self.mp3_wav_remove_button = self.make_button(side, "\u79fb\u9664", self.remove_mp3_wav_selected, RED, min_width=audio_button_width)
        self.mp3_wav_clear_button = self.make_button(side, "\u6e05\u7a7a\u5217\u8868", self.clear_mp3_wav_files, RED, min_width=audio_button_width)
        for button in (
            self.mp3_wav_add_button,
            self.mp3_wav_folder_button,
            self.mp3_wav_remove_button,
            self.mp3_wav_clear_button,
        ):
            button.configure(height=audio_button_height)
        self.mp3_wav_add_button.grid(row=0, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.mp3_wav_folder_button.grid(row=0, column=1, sticky="ew", pady=(0, self.s(6)))
        self.mp3_wav_remove_button.grid(row=1, column=0, sticky="ew", padx=(0, self.s(6)))
        self.mp3_wav_clear_button.grid(row=1, column=1, sticky="ew")

        self.mp3_wav_queue_title = tk.Label(
            list_group,
            text="\u97f3\u9891\u961f\u5217",
            bg=PANEL,
            fg=TEXT,
            anchor="w",
            font=self.body_font(11, "bold"),
        )
        self.mp3_wav_queue_title.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, self.s(4)))

        self.mp3_wav_listbox = tk.Listbox(
            list_group,
            selectmode="browse",
            activestyle="none",
            font=self.body_font(10, family=MONO_FAMILY),
            bg="#f5f2ec",
            fg=TEXT,
            selectbackground=TAB_ACTIVE,
            selectforeground="white",
            relief="solid",
            bd=1,
        )
        self.mp3_wav_listbox.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.mp3_wav_listbox.drop_target_register(DND_FILES)
        self.mp3_wav_listbox.dnd_bind("<<Drop>>", self._on_mp3_wav_drop)
        self.bind_vertical_mousewheel(self.mp3_wav_listbox)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.mp3_wav_progress = self.create_movie_progress(footer)
        self.mp3_wav_progress.grid(row=0, column=0, sticky="ew")
        self.mp3_wav_status_label = tk.Label(
            footer,
            textvariable=self.mp3_wav_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.mp3_wav_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.mp3_wav_output_entry,
                self.mp3_wav_browse_output_button,
                self.mp3_wav_overwrite_check,
                self.mp3_wav_convert_button,
                self.mp3_wav_add_button,
                self.mp3_wav_folder_button,
                self.mp3_wav_remove_button,
                self.mp3_wav_clear_button,
                self.mp3_wav_drop_box,
            ]
        )

    def _build_cleanup_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(7, weight=1)

        self.cleanup_duration_check = self.make_toggle(
            toolbar,
            text="\u6309\u89c6\u9891\u957f\u77ed",
            variable=self.cleanup_use_duration,
            color=BLUE,
            min_width=126,
        )
        self.cleanup_duration_check.grid(row=0, column=0, sticky="w", padx=(self.s(12), self.s(10)), pady=self.s(14))
        threshold_group = tk.Frame(toolbar, bg=BAR)
        threshold_group.grid(row=0, column=1, sticky="w", padx=(0, self.s(12)), pady=self.s(14))
        tk.Label(threshold_group, text="\u5c0f\u4e8e(s)\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).pack(side="left")
        self.cleanup_threshold_entry = self.make_field(threshold_group, self.cleanup_threshold, width=8)
        self.cleanup_threshold_entry.pack(side="left", padx=(self.s(4), 0), ipady=self.s(5))

        self.cleanup_size_check = self.make_toggle(
            toolbar,
            text="\u6309\u89c6\u9891\u5927\u5c0f",
            variable=self.cleanup_use_size,
            color=BLUE,
            min_width=118,
        )
        self.cleanup_size_check.grid(row=0, column=2, sticky="w", padx=(0, self.s(10)), pady=self.s(14))

        size_group = tk.Frame(toolbar, bg=BAR)
        size_group.grid(row=0, column=3, sticky="w", padx=(0, self.s(12)), pady=self.s(14))
        tk.Label(size_group, text="\u5c0f\u4e8e(MB)\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).pack(side="left")
        self.cleanup_size_entry = self.make_field(size_group, self.cleanup_size_mb, width=8)
        self.cleanup_size_entry.pack(side="left", padx=(self.s(4), 0), ipady=self.s(5))

        self.cleanup_recursive_check = self.make_toggle(
            toolbar,
            text="\u5305\u542b\u5b50\u6587\u4ef6\u5939",
            variable=self.cleanup_recursive,
            color=GREEN,
            min_width=132,
        )
        self.cleanup_recursive_check.grid(row=0, column=4, sticky="w", padx=(0, self.s(10)), pady=self.s(14))
        self.cleanup_button = self.make_button(toolbar, "\u626b\u63cf\u5e76\u5220\u9664", self.start_short_file_cleanup, RED, min_width=PRIMARY_ACTION_WIDTH)
        self.cleanup_button.grid(row=0, column=5, padx=(0, self.s(12)), pady=self.s(14), sticky="w")
        self.cleanup_stop_button = self.make_button(toolbar, "\u4e2d\u505c", self.request_short_file_cleanup_stop, BROWN, min_width=90)
        self.cleanup_stop_button.grid(row=0, column=6, padx=(0, self.s(12)), pady=self.s(14), sticky="w")
        self.cleanup_stop_button.configure(state=tk.DISABLED)

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        settings = self.make_group(main, "\u6587\u4ef6\u7b5b\u9009")
        settings.grid(row=0, column=0, sticky="nsew")
        settings.columnconfigure(0, weight=2)
        settings.columnconfigure(1, weight=5)
        settings.rowconfigure(2, weight=1)

        self.cleanup_drop_box = self.make_drop_box(
            settings,
            "\u62d6\u5165\u97f3\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939\uff0c\u81ea\u52a8\u8bbe\u4e3a\u76ee\u6807\u6587\u4ef6\u5939",
            self._on_cleanup_drop,
            height=3,
        )
        self.cleanup_drop_box.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(14)), pady=(0, self.s(8)), ipady=self.s(4))

        folders_panel = tk.Frame(settings, bg=PANEL)
        folders_panel.grid(row=0, column=1, sticky="nsew", pady=(0, self.s(8)))
        folders_panel.columnconfigure(1, weight=1)

        self.cleanup_folder_entry = self.make_field(folders_panel, self.cleanup_folder, width=ENTRY_WIDTH_PATH)
        self.cleanup_folder_entry_2 = self.make_field(folders_panel, self.cleanup_folder_2, width=ENTRY_WIDTH_PATH)
        self.cleanup_folder_entry_3 = self.make_field(folders_panel, self.cleanup_folder_3, width=ENTRY_WIDTH_PATH)
        self.cleanup_browse_button = self.make_button(folders_panel, "\u9009\u62e9", lambda: self.browse_cleanup_folder(0), BROWN)
        self.cleanup_browse_button_2 = self.make_button(folders_panel, "\u9009\u62e9", lambda: self.browse_cleanup_folder(1), BROWN)
        self.cleanup_browse_button_3 = self.make_button(folders_panel, "\u9009\u62e9", lambda: self.browse_cleanup_folder(2), BROWN)
        cleanup_folder_rows = (
            ("\u76ee\u6807\u6587\u4ef6\u59391\uff1a", self.cleanup_folder_entry, self.cleanup_browse_button),
            ("\u76ee\u6807\u6587\u4ef6\u59392\uff1a", self.cleanup_folder_entry_2, self.cleanup_browse_button_2),
            ("\u76ee\u6807\u6587\u4ef6\u59393\uff1a", self.cleanup_folder_entry_3, self.cleanup_browse_button_3),
        )
        for row_index, (label_text, entry, button) in enumerate(cleanup_folder_rows):
            tk.Label(folders_panel, text=label_text, bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
                row=row_index,
                column=0,
                sticky="w",
                padx=(0, self.s(8)),
                pady=(0, self.s(8)) if row_index < 2 else 0,
            )
            entry.grid(row=row_index, column=1, sticky="ew", pady=(0, self.s(8)) if row_index < 2 else 0, ipady=self.s(4))
            button.grid(row=row_index, column=2, sticky="w", padx=(self.s(8), 0), pady=(0, self.s(8)) if row_index < 2 else 0)

        tk.Label(settings, text="\u65e5\u5fd7\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="nw",
            pady=(0, self.s(4)),
        )
        log_frame = tk.Frame(settings, bg=PANEL)
        log_frame.grid(row=2, column=0, columnspan=2, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.cleanup_log = tk.Text(
            log_frame,
            height=12,
            wrap="word",
            bg="#f5f2ec",
            fg=TEXT,
            relief="solid",
            bd=1,
            font=self.body_font(9, family=MONO_FAMILY),
            state=tk.DISABLED,
        )
        self.cleanup_log.grid(row=0, column=0, sticky="nsew")
        self.bind_vertical_mousewheel(self.cleanup_log)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.cleanup_progress = self.create_movie_progress(footer)
        self.cleanup_progress.grid(row=0, column=0, sticky="ew")
        self.cleanup_status_label = tk.Label(
            footer,
            textvariable=self.cleanup_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.cleanup_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.cleanup_threshold_entry,
                self.cleanup_duration_check,
                self.cleanup_size_check,
                self.cleanup_size_entry,
                self.cleanup_recursive_check,
                self.cleanup_button,
                self.cleanup_folder_entry,
                self.cleanup_browse_button,
                self.cleanup_folder_entry_2,
                self.cleanup_browse_button_2,
                self.cleanup_folder_entry_3,
                self.cleanup_browse_button_3,
                self.cleanup_drop_box,
            ]
        )
        self.update_cleanup_drop_box()

    def _build_clip_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(7, weight=1)

        tk.Label(toolbar, text="\u5f00\u59cb\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            padx=(self.s(12), self.s(4)),
        )
        self.clip_start_entry = self.make_field(toolbar, self.clip_start, width=10)
        self.clip_start_entry.grid(row=0, column=1, sticky="w", padx=(0, self.s(10)), ipady=self.s(5))
        tk.Label(toolbar, text="\u7ed3\u675f\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=2,
            padx=(0, self.s(4)),
        )
        self.clip_end_entry = self.make_field(toolbar, self.clip_end, width=10)
        self.clip_end_entry.grid(row=0, column=3, sticky="w", padx=(0, self.s(12)), ipady=self.s(5))
        self.clip_preview_button = self.make_button(toolbar, "\u9884\u89c8\u5e27", self.start_clip_preview, BROWN, min_width=100)
        self.clip_preview_button.grid(row=0, column=4, padx=(0, self.s(10)), pady=self.s(14), sticky="w")
        self.clip_button = self.make_button(toolbar, "\u622a\u53d6\u6bb5\u843d", self.start_clip_extract, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.clip_button.grid(row=0, column=5, padx=(0, self.s(10)), pady=self.s(14), sticky="w")
        self.clip_delete_button = self.make_button(toolbar, "\u5220\u9664\u6bb5\u843d", self.start_clip_delete, RED, min_width=PRIMARY_ACTION_WIDTH)
        self.clip_delete_button.grid(row=0, column=6, padx=(0, self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        settings = self.make_group(main, "\u89c6\u9891\u6bb5\u843d\u5904\u7406")
        settings.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(12)))
        settings.columnconfigure(0, weight=0)
        settings.columnconfigure(1, weight=1)
        settings.columnconfigure(2, weight=0)
        settings.rowconfigure(1, weight=0)
        settings.rowconfigure(5, weight=1)

        tk.Label(settings, text="\u62d6\u5165\u89c6\u9891\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=0,
            column=0,
            sticky="nw",
            padx=(0, self.s(12)),
            pady=(0, self.s(8)),
        )
        self.clip_drop_box = tk.Label(
            settings,
            text="\u5c06\u5355\u4e2a\u89c6\u9891\u62d6\u5230\u8fd9\u91cc",
            bg="#f5f2ec",
            fg=MUTED,
            relief="solid",
            bd=1,
            height=4,
            anchor="center",
            justify="center",
            font=self.body_font(10, "bold"),
        )
        self.clip_drop_box.grid(row=0, column=1, columnspan=2, sticky="ew", pady=(0, self.s(8)), ipady=self.s(10))
        self.clip_drop_box.drop_target_register(DND_FILES)
        self.clip_drop_box.dnd_bind("<<Drop>>", self._on_clip_drop)

        tk.Label(settings, text="\u6e90\u89c6\u9891\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, self.s(12)),
            pady=(0, self.s(8)),
        )
        self.clip_source_entry = self.make_field(settings, self.clip_source, width=ENTRY_WIDTH_PATH)
        self.clip_source_entry.grid(row=1, column=1, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        self.clip_source_browse = self.make_button(settings, "\u9009\u62e9", self.browse_clip_source, BROWN)
        self.clip_source_browse.grid(row=1, column=2, sticky="w", padx=(self.s(8), 0), pady=(0, self.s(8)))

        tk.Label(settings, text="\u8f93\u51fa\u6587\u4ef6\u5939\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=2,
            column=0,
            sticky="w",
            padx=(0, self.s(12)),
            pady=(0, self.s(8)),
        )
        self.clip_output_dir_entry = self.make_field(settings, self.clip_output_dir, width=ENTRY_WIDTH_PATH)
        self.clip_output_dir_entry.grid(row=2, column=1, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        self.clip_output_browse = self.make_button(settings, "\u9009\u62e9", self.browse_clip_output_folder, BROWN)
        self.clip_output_browse.grid(row=2, column=2, sticky="w", padx=(self.s(8), 0), pady=(0, self.s(8)))

        tk.Label(settings, text="\u8f93\u51fa\u540d\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=3,
            column=0,
            sticky="w",
            padx=(0, self.s(12)),
            pady=(0, self.s(8)),
        )
        self.clip_output_name_entry = self.make_field(settings, self.clip_output_name, width=ENTRY_WIDTH_OUTPUT)
        self.clip_output_name_entry.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))

        tk.Label(settings, text="\u65e5\u5fd7\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=4,
            column=0,
            sticky="nw",
            padx=(0, self.s(12)),
            pady=(0, self.s(4)),
        )

        self.clip_log = tk.Text(
            settings,
            height=10,
            wrap="word",
            bg="#f5f2ec",
            fg=TEXT,
            relief="solid",
            bd=1,
            font=self.body_font(9, family=MONO_FAMILY),
            state=tk.DISABLED,
        )
        self.clip_log.grid(row=5, column=0, columnspan=3, sticky="nsew")
        self.bind_vertical_mousewheel(self.clip_log)

        preview_group = self.make_group(main, "\u9009\u53d6\u6bb5\u843d\u5e27\u9884\u89c8")
        preview_group.grid(row=0, column=1, sticky="nsew")
        preview_group.columnconfigure(0, weight=1)
        preview_group.columnconfigure(1, weight=1)
        preview_group.rowconfigure(1, weight=1)

        tk.Label(preview_group, text="\u8d77\u59cb\u5e27", bg=PANEL, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
            pady=(0, self.s(6)),
        )
        tk.Label(preview_group, text="\u7ed3\u675f\u5e27", bg=PANEL, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=1,
            sticky="w",
            padx=(self.s(8), 0),
            pady=(0, self.s(6)),
        )
        self.clip_start_preview_label = tk.Label(
            preview_group,
            text="\u5c1a\u672a\u9884\u89c8",
            bg="#f5f2ec",
            fg=MUTED,
            relief="solid",
            bd=1,
            anchor="center",
            font=self.body_font(10),
        )
        self.clip_start_preview_label.grid(row=1, column=0, sticky="nsew", padx=(0, self.s(8)))
        self.clip_end_preview_label = tk.Label(
            preview_group,
            text="\u5c1a\u672a\u9884\u89c8",
            bg="#f5f2ec",
            fg=MUTED,
            relief="solid",
            bd=1,
            anchor="center",
            font=self.body_font(10),
        )
        self.clip_end_preview_label.grid(row=1, column=1, sticky="nsew", padx=(self.s(8), 0))
        self.clip_preview_info = tk.Label(
            preview_group,
            text="\u8bbe\u7f6e\u5f00\u59cb\u548c\u7ed3\u675f\u65f6\u95f4\u540e\u70b9\u51fb\u201c\u9884\u89c8\u5e27\u201d",
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.clip_preview_info.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(self.s(8), 0))

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.clip_progress = self.create_movie_progress(footer)
        self.clip_progress.grid(row=0, column=0, sticky="ew")
        self.clip_status_label = tk.Label(
            footer,
            textvariable=self.clip_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.clip_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.clip_start_entry,
                self.clip_end_entry,
                self.clip_preview_button,
                self.clip_button,
                self.clip_delete_button,
                self.clip_drop_box,
                self.clip_source_entry,
                self.clip_source_browse,
                self.clip_output_dir_entry,
                self.clip_output_browse,
                self.clip_output_name_entry,
            ]
        )

    def _build_audio_extract_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        tk.Label(toolbar, text="\u8f93\u51fa\u6587\u4ef6\u5939\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            padx=(self.s(12), self.s(4)),
        )
        self.audio_extract_output_entry = self.make_field(toolbar, self.audio_extract_output_dir, width=ENTRY_WIDTH_OUTPUT)
        self.audio_extract_output_entry.grid(row=0, column=1, sticky="ew", padx=self.s(4), ipady=self.s(5))
        self.audio_extract_output_browse = self.make_button(toolbar, "\u9009\u62e9", self.browse_audio_extract_output_folder, BROWN)
        self.audio_extract_output_browse.grid(row=0, column=2, padx=(self.s(6), self.s(8)), pady=self.s(14))
        self.audio_extract_button = self.make_button(toolbar, "\u5206\u79bb\u97f3\u89c6", self.start_audio_extract, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.audio_extract_button.grid(row=0, column=3, padx=(0, self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        list_group = tk.Frame(main, bg=PANEL)
        list_group.grid(row=0, column=0, sticky="nsew")
        list_group.columnconfigure(0, weight=1)
        list_group.columnconfigure(1, weight=0)
        list_group.rowconfigure(2, weight=1)

        extract_button_width = 148
        extract_button_height = self.s(52)
        extract_top_height = extract_button_height * 2 + self.s(6)
        drop_frame = tk.Frame(list_group, bg=PANEL, height=extract_top_height)
        drop_frame.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(10)), pady=(0, self.s(8)))
        drop_frame.grid_propagate(False)
        drop_frame.columnconfigure(0, weight=1)
        drop_frame.rowconfigure(0, weight=1)
        self.audio_extract_drop_box = self.make_drop_box(
            drop_frame,
            "\u62d6\u5165\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939",
            self._on_audio_extract_drop,
            height=1,
        )
        self.audio_extract_drop_box.grid(row=0, column=0, sticky="nsew")

        side = tk.Frame(list_group, bg=PANEL)
        side.grid(row=0, column=1, sticky="nsew")
        extract_side_width = self.s(extract_button_width * 2 + 12)
        side.configure(width=extract_side_width, height=extract_top_height)
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1, minsize=self.s(extract_button_width))
        side.columnconfigure(1, weight=1, minsize=self.s(extract_button_width))

        self.audio_extract_add_button = self.make_button(side, "\u6dfb\u52a0\u89c6\u9891", self.add_audio_extract_files_dialog, BROWN, min_width=extract_button_width)
        self.audio_extract_folder_button = self.make_button(side, "\u626b\u63cf\u6587\u4ef6", self.add_audio_extract_folder_dialog, BROWN, min_width=extract_button_width)
        self.audio_extract_remove_button = self.make_button(side, "\u79fb\u9664", self.remove_audio_extract_selected, RED, min_width=extract_button_width)
        self.audio_extract_clear_button = self.make_button(side, "\u6e05\u7a7a\u5217\u8868", self.clear_audio_extract_files, RED, min_width=extract_button_width)
        for button in (
            self.audio_extract_add_button,
            self.audio_extract_folder_button,
            self.audio_extract_remove_button,
            self.audio_extract_clear_button,
        ):
            button.configure(height=extract_button_height)
        self.audio_extract_add_button.grid(row=0, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.audio_extract_folder_button.grid(row=0, column=1, sticky="ew", pady=(0, self.s(6)))
        self.audio_extract_remove_button.grid(row=1, column=0, sticky="ew", padx=(0, self.s(6)))
        self.audio_extract_clear_button.grid(row=1, column=1, sticky="ew")

        self.audio_extract_queue_title = tk.Label(
            list_group,
            text="\u89c6\u9891\u961f\u5217",
            bg=PANEL,
            fg=TEXT,
            anchor="w",
            font=self.body_font(11, "bold"),
        )
        self.audio_extract_queue_title.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, self.s(4)))

        self.audio_extract_listbox = tk.Listbox(
            list_group,
            selectmode="browse",
            activestyle="none",
            font=self.body_font(10, family=MONO_FAMILY),
            bg="#f5f2ec",
            fg=TEXT,
            selectbackground=TAB_ACTIVE,
            selectforeground="white",
            relief="solid",
            bd=1,
        )
        self.audio_extract_listbox.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.audio_extract_listbox.drop_target_register(DND_FILES)
        self.audio_extract_listbox.dnd_bind("<<Drop>>", self._on_audio_extract_drop)
        self.bind_vertical_mousewheel(self.audio_extract_listbox)

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.audio_extract_progress = self.create_movie_progress(footer)
        self.audio_extract_progress.grid(row=0, column=0, sticky="ew")
        self.audio_extract_status_label = tk.Label(
            footer,
            textvariable=self.audio_extract_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.audio_extract_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.audio_extract_output_entry,
                self.audio_extract_output_browse,
                self.audio_extract_button,
                self.audio_extract_add_button,
                self.audio_extract_folder_button,
                self.audio_extract_remove_button,
                self.audio_extract_clear_button,
                self.audio_extract_drop_box,
            ]
        )

    def _build_gif_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        toolbar = tk.Frame(root, bg=BAR, height=70)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        tk.Label(toolbar, text="\u8f93\u51fa\u6587\u4ef6\u5939\uff1a", bg=BAR, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            padx=(self.s(12), self.s(4)),
        )
        self.gif_output_entry = self.make_field(toolbar, self.gif_output_dir, width=ENTRY_WIDTH_OUTPUT)
        self.gif_output_entry.grid(row=0, column=1, sticky="ew", padx=self.s(4), ipady=self.s(5))
        self.gif_output_browse = self.make_button(toolbar, "\u9009\u62e9", self.browse_gif_output_folder, BROWN)
        self.gif_output_browse.grid(row=0, column=2, padx=(self.s(6), self.s(8)), pady=self.s(14))
        self.gif_overwrite_check = self.make_toggle(
            toolbar,
            text="\u8986\u76d6\u540c\u540dGIF",
            variable=self.gif_overwrite,
            color=RED,
            min_width=126,
        )
        self.gif_overwrite_check.grid(row=0, column=3, sticky="w", padx=(0, self.s(8)), pady=self.s(14))
        self.gif_convert_button = self.make_button(toolbar, "\u8f6c\u6362GIF", self.start_gif_convert, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.gif_convert_button.grid(row=0, column=4, padx=(0, self.s(12)), pady=self.s(14), sticky="w")

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=1, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)

        list_group = tk.Frame(main, bg=PANEL)
        list_group.grid(row=0, column=0, sticky="nsew")
        list_group.columnconfigure(0, weight=1)
        list_group.columnconfigure(1, weight=0)
        list_group.rowconfigure(2, weight=1)

        gif_button_width = 148
        gif_button_height = self.s(52)
        gif_top_height = gif_button_height * 3 + self.s(12)
        drop_frame = tk.Frame(list_group, bg=PANEL, height=gif_top_height)
        drop_frame.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(10)), pady=(0, self.s(8)))
        drop_frame.grid_propagate(False)
        drop_frame.columnconfigure(0, weight=1)
        drop_frame.rowconfigure(0, weight=1)
        self.gif_drop_box = self.make_drop_box(
            drop_frame,
            "\u62d6\u5165\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939",
            self._on_gif_drop,
            height=1,
        )
        self.gif_drop_box.grid(row=0, column=0, sticky="nsew")

        self.gif_queue_title = tk.Label(
            list_group,
            text="\u89c6\u9891\u961f\u5217",
            bg=PANEL,
            fg=TEXT,
            anchor="w",
            font=self.body_font(11, "bold"),
        )
        self.gif_queue_title.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, self.s(4)))

        self.gif_listbox = tk.Listbox(
            list_group,
            selectmode="browse",
            activestyle="none",
            font=self.body_font(10, family=MONO_FAMILY),
            bg="#f5f2ec",
            fg=TEXT,
            selectbackground=TAB_ACTIVE,
            selectforeground="white",
            relief="solid",
            bd=1,
        )
        self.gif_listbox.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.gif_listbox.drop_target_register(DND_FILES)
        self.gif_listbox.dnd_bind("<<Drop>>", self._on_gif_drop)
        self.bind_vertical_mousewheel(self.gif_listbox)

        side = tk.Frame(list_group, bg=PANEL)
        side.grid(row=0, column=1, sticky="nsew")
        gif_side_width = self.s(gif_button_width * 2 + 12)
        side.configure(width=gif_side_width, height=gif_top_height)
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1, minsize=self.s(gif_button_width))
        side.columnconfigure(1, weight=1, minsize=self.s(gif_button_width))

        self.gif_add_button = self.make_button(side, "\u6dfb\u52a0\u89c6\u9891", self.add_gif_files_dialog, BROWN, min_width=gif_button_width)
        self.gif_folder_button = self.make_button(side, "\u626b\u63cf\u6587\u4ef6", self.add_gif_folder_dialog, BROWN, min_width=gif_button_width)
        self.gif_remove_button = self.make_button(side, "\u79fb\u9664", self.remove_gif_selected, RED, min_width=gif_button_width)
        self.gif_clear_button = self.make_button(side, "\u6e05\u7a7a\u5217\u8868", self.clear_gif_files, RED, min_width=gif_button_width)
        self.gif_stop_button = self.make_button(side, "\u4e2d\u505c", self.handle_gif_stop_continue, GREEN, min_width=gif_button_width)
        for button in (
            self.gif_add_button,
            self.gif_folder_button,
            self.gif_remove_button,
            self.gif_clear_button,
            self.gif_stop_button,
        ):
            button.configure(height=gif_button_height)
        self.gif_add_button.grid(row=0, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.gif_folder_button.grid(row=0, column=1, sticky="ew", pady=(0, self.s(6)))
        self.gif_remove_button.grid(row=1, column=0, sticky="ew", padx=(0, self.s(6)), pady=(0, self.s(6)))
        self.gif_clear_button.grid(row=1, column=1, sticky="ew", pady=(0, self.s(6)))
        self.gif_stop_button.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.set_gif_stop_button_state("idle")

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=2, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.gif_progress = self.create_movie_progress(footer)
        self.gif_progress.grid(row=0, column=0, sticky="ew")
        self.gif_status_label = tk.Label(
            footer,
            textvariable=self.gif_status,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            justify="left",
            font=self.body_font(9),
        )
        self.gif_status_label.grid(row=1, column=0, sticky="ew", pady=(self.s(4), 0))

        self.busy_controls.extend(
            [
                self.gif_output_entry,
                self.gif_output_browse,
                self.gif_overwrite_check,
                self.gif_convert_button,
                self.gif_add_button,
                self.gif_folder_button,
                self.gif_remove_button,
                self.gif_clear_button,
                self.gif_drop_box,
            ]
        )

    def _on_concat_drop(self, event) -> None:
        accepted, rejected = self.collect_media_drop_paths(self.paths_from_drop_event(event), VIDEO_EXTENSIONS)
        before = len(self.files)
        self.add_files(accepted)
        self.report_drop_result(self.concat_status, None, len(self.files) - before, rejected)

    def add_files_dialog(self) -> None:
        selected = filedialog.askopenfilenames(
            title="\u9009\u62e9\u89c6\u9891",
            filetypes=[("\u89c6\u9891\u6587\u4ef6", "*.mp4 *.mov *.mkv *.avi *.webm"), ("\u6240\u6709\u6587\u4ef6", "*.*")],
        )
        self.add_files(Path(path) for path in selected)

    def add_folder_dialog(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8981\u626b\u63cf\u7684\u89c6\u9891\u6587\u4ef6\u5939")
        if folder:
            self.add_files_from_folder(Path(folder))

    def add_files_from_folder(self, folder: Path) -> None:
        paths = sorted(
            (path for path in folder.rglob("*") if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS),
            key=lambda path: str(path).lower(),
        )
        self.add_files(paths)

    def add_files(self, paths) -> None:
        known = {path.resolve() for path in self.files}
        added = 0
        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in VIDEO_EXTENSIONS:
                resolved = candidate.resolve()
                if resolved not in known:
                    self.files.append(resolved)
                    known.add(resolved)
                    added += 1

        if added:
            self.refresh_concat_list()
            self.concat_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.files)} \u4e2a\u89c6\u9891")

    def refresh_concat_list(self) -> None:
        selected = self.listbox.curselection()
        selected_index = selected[0] if selected else None
        self.listbox.delete(0, tk.END)
        for index, path in enumerate(self.files, start=1):
            self.listbox.insert(tk.END, f"{index:02d}. {path.name}    ({path.parent})")
        if selected_index is not None and self.files:
            self.listbox.selection_set(min(selected_index, len(self.files) - 1))

    def move_selected(self, offset: int) -> None:
        selected = self.listbox.curselection()
        if not selected:
            return
        index = selected[0]
        new_index = index + offset
        if 0 <= new_index < len(self.files):
            self.files[index], self.files[new_index] = self.files[new_index], self.files[index]
            self.refresh_concat_list()
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(new_index)
            self.listbox.activate(new_index)

    def remove_selected(self) -> None:
        selected = self.listbox.curselection()
        if selected:
            index = selected[0]
            del self.files[index]
            self.refresh_concat_list()
            if self.files:
                self.listbox.selection_set(min(index, len(self.files) - 1))
            self.concat_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.files)} \u4e2a\u89c6\u9891")

    def clear_files(self) -> None:
        self.files.clear()
        self.refresh_concat_list()
        self.concat_status.set("\u5c31\u7eea")

    def _on_m3u_drop(self, event) -> None:
        accepted, rejected = self.collect_media_drop_paths(self.paths_from_drop_event(event), M3U_EXTENSIONS)
        before = len(self.m3u_files)
        self.add_m3u_files(accepted)
        self.report_drop_result(self.m3u_status, None, len(self.m3u_files) - before, rejected)

    def add_m3u_files_dialog(self) -> None:
        selected = filedialog.askopenfilenames(
            title="\u9009\u62e9\u97f3\u89c6\u9891",
            filetypes=[
                ("\u97f3\u89c6\u9891\u6587\u4ef6", "*.mp4 *.mov *.mkv *.avi *.webm *.mp3 *.flac *.wav *.m4a *.aac *.ogg *.opus *.wma"),
                ("\u6240\u6709\u6587\u4ef6", "*.*"),
            ],
        )
        self.add_m3u_files(Path(path) for path in selected)

    def add_m3u_folder_dialog(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8981\u626b\u63cf\u7684\u6587\u4ef6\u5939")
        if folder:
            self.add_m3u_files([Path(folder)], scan_dirs=True)

    def add_m3u_files(self, paths, scan_dirs: bool = False) -> None:
        known = {path.resolve() for path in self.m3u_files}
        candidates: list[Path] = []

        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in M3U_EXTENSIONS:
                candidates.append(candidate)
            elif scan_dirs and candidate.is_dir():
                candidates.extend(
                    sorted(
                        (
                            child
                            for child in candidate.rglob("*")
                            if child.is_file() and child.suffix.lower() in M3U_EXTENSIONS
                        ),
                        key=lambda child: str(child).lower(),
                    )
                )

        added = 0
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved not in known:
                self.m3u_files.append(resolved)
                known.add(resolved)
                added += 1

        if added:
            self.refresh_m3u_list()
            self.m3u_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.m3u_files)} \u4e2a\u5a92\u4f53\u6587\u4ef6")
        else:
            self.m3u_status.set("\u6ca1\u6709\u6dfb\u52a0\u65b0\u7684\u53ef\u7528\u5a92\u4f53\u6587\u4ef6")

    def refresh_m3u_list(self) -> None:
        selected = self.m3u_listbox.curselection()
        selected_index = selected[0] if selected else None
        self.m3u_listbox.delete(0, tk.END)
        for index, path in enumerate(self.m3u_files, start=1):
            self.m3u_listbox.insert(tk.END, f"{index:02d}. {path.name}    ({path.parent})")
        if selected_index is not None and self.m3u_files:
            self.m3u_listbox.selection_set(min(selected_index, len(self.m3u_files) - 1))

    def move_m3u_selected(self, offset: int) -> None:
        selected = self.m3u_listbox.curselection()
        if not selected:
            return
        index = selected[0]
        new_index = index + offset
        if 0 <= new_index < len(self.m3u_files):
            self.m3u_files[index], self.m3u_files[new_index] = self.m3u_files[new_index], self.m3u_files[index]
            self.refresh_m3u_list()
            self.m3u_listbox.selection_clear(0, tk.END)
            self.m3u_listbox.selection_set(new_index)
            self.m3u_listbox.activate(new_index)

    def remove_m3u_selected(self) -> None:
        selected = self.m3u_listbox.curselection()
        if selected:
            index = selected[0]
            del self.m3u_files[index]
            self.refresh_m3u_list()
            if self.m3u_files:
                self.m3u_listbox.selection_set(min(index, len(self.m3u_files) - 1))
            self.m3u_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.m3u_files)} \u4e2a\u5a92\u4f53\u6587\u4ef6")

    def clear_m3u_files(self) -> None:
        self.m3u_files.clear()
        self.refresh_m3u_list()
        self.m3u_status.set("\u5c31\u7eea")

    def start_m3u_generate(self) -> None:
        try:
            if not self.m3u_files:
                raise ValueError("\u8bf7\u5148\u6dfb\u52a0\u8981\u5199\u5165\u64ad\u653e\u5217\u8868\u7684\u97f3\u89c6\u9891\u6587\u4ef6\u3002")
            output_name = validate_playlist_name(self.m3u_output_name.get())
            output_path = self.m3u_files[0].parent / output_name
            if output_path.resolve() in {path.resolve() for path in self.m3u_files}:
                raise ValueError("\u64ad\u653e\u5217\u8868\u6587\u4ef6\u4e0d\u80fd\u540c\u65f6\u4f5c\u4e3a\u5a92\u4f53\u6587\u4ef6\u3002")
            if output_path.exists():
                confirmed = messagebox.askyesno(
                    "\u8986\u76d6M3U",
                    f"\u6587\u4ef6\u5df2\u5b58\u5728\uff1a\n{output_path}\n\n\u8981\u8986\u76d6\u5417\uff1f",
                    parent=self,
                )
                if not confirmed:
                    self.m3u_status.set("\u5df2\u53d6\u6d88")
                    return

            base_folder = output_path.parent
            lines = ["#EXTM3U"]
            lines.extend(make_m3u_entry(path, base_folder, self.m3u_use_relative.get()) for path in self.m3u_files)
            output_path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")

            self.m3u_status.set(f"\u5b8c\u6210: {output_path}")
            messagebox.showinfo("M3U\u5217\u8868", f"\u5b8c\u6210:\n{output_path}", parent=self)
        except ValueError as error:
            messagebox.showerror("M3U\u751f\u6210\u9519\u8bef", str(error), parent=self)

    def _on_mp3_wav_drop(self, event) -> None:
        accepted, rejected = self.collect_media_drop_paths(self.paths_from_drop_event(event), AUDIO_TO_WAV_EXTENSIONS)
        before = len(self.mp3_files)
        self.add_mp3_wav_files(accepted)
        self.report_drop_result(self.mp3_wav_status, self.log_mp3_wav, len(self.mp3_files) - before, rejected)

    def add_mp3_wav_files_dialog(self) -> None:
        selected = filedialog.askopenfilenames(
            title="\u9009\u62e9\u97f3\u9891\u6587\u4ef6",
            filetypes=[("\u97f3\u9891\u6587\u4ef6", "*.mp3 *.m4a *.aac *.flac *.wav *.ogg *.opus *.wma"), ("\u6240\u6709\u6587\u4ef6", "*.*")],
        )
        self.add_mp3_wav_files(Path(path) for path in selected)

    def add_mp3_wav_folder_dialog(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8981\u626b\u63cf\u7684\u97f3\u9891\u6587\u4ef6\u5939")
        if folder:
            self.add_mp3_wav_files([Path(folder)], scan_dirs=True)

    def add_mp3_wav_files(self, paths, scan_dirs: bool = False) -> None:
        known = {path.resolve() for path in self.mp3_files}
        candidates: list[Path] = []

        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in AUDIO_TO_WAV_EXTENSIONS:
                candidates.append(candidate)
            elif scan_dirs and candidate.is_dir():
                candidates.extend(
                    sorted(
                        (
                            child
                            for child in candidate.rglob("*")
                            if child.is_file() and child.suffix.lower() in AUDIO_TO_WAV_EXTENSIONS
                        ),
                        key=lambda child: str(child).lower(),
                    )
                )

        added = 0
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved not in known:
                self.mp3_files.append(resolved)
                known.add(resolved)
                added += 1

        if added:
            self.refresh_mp3_wav_list()
            self.mp3_wav_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.mp3_files)} \u4e2a\u97f3\u9891\u6587\u4ef6")
        else:
            self.mp3_wav_status.set("\u6ca1\u6709\u6dfb\u52a0\u65b0\u7684\u97f3\u9891\u6587\u4ef6")

    def refresh_mp3_wav_list(self) -> None:
        selected = self.mp3_wav_listbox.curselection()
        selected_index = selected[0] if selected else None
        self.mp3_wav_listbox.delete(0, tk.END)
        for index, path in enumerate(self.mp3_files, start=1):
            duration = self.mp3_wav_duration_text(path)
            self.mp3_wav_listbox.insert(tk.END, f"{index:02d}. {path.name}    \u65f6\u957f {duration}    ({path.parent})")
        if selected_index is not None and self.mp3_files:
            self.mp3_wav_listbox.selection_set(min(selected_index, len(self.mp3_files) - 1))

    def mp3_wav_duration_text(self, path: Path) -> str:
        resolved = path.resolve()
        if resolved not in self.mp3_wav_duration_cache:
            try:
                info = probe_media(resolved)
                self.mp3_wav_duration_cache[resolved] = info.duration if info is not None else None
            except Exception:
                self.mp3_wav_duration_cache[resolved] = None
        duration = self.mp3_wav_duration_cache[resolved]
        return self.format_clip_time(duration) if duration is not None else "--:--"

    def remove_mp3_wav_selected(self) -> None:
        selected = self.mp3_wav_listbox.curselection()
        if selected:
            index = selected[0]
            removed = self.mp3_files[index]
            self.mp3_wav_duration_cache.pop(removed.resolve(), None)
            del self.mp3_files[index]
            self.refresh_mp3_wav_list()
            if self.mp3_files:
                self.mp3_wav_listbox.selection_set(min(index, len(self.mp3_files) - 1))
            self.mp3_wav_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.mp3_files)} \u4e2a\u97f3\u9891\u6587\u4ef6")

    def clear_mp3_wav_files(self) -> None:
        self.mp3_files.clear()
        self.mp3_wav_duration_cache.clear()
        self.refresh_mp3_wav_list()
        self.mp3_wav_status.set("\u5c31\u7eea")

    def browse_mp3_wav_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9 WAV \u8f93\u51fa\u6587\u4ef6\u5939")
        if folder:
            self.mp3_wav_output_dir.set(folder)

    def clear_mp3_wav_log(self) -> None:
        if not hasattr(self, "mp3_wav_log"):
            return
        self.mp3_wav_log.configure(state=tk.NORMAL)
        self.mp3_wav_log.delete("1.0", tk.END)
        self.mp3_wav_log.configure(state=tk.DISABLED)

    def log_mp3_wav(self, message: str) -> None:
        if not hasattr(self, "mp3_wav_log"):
            return
        self.mp3_wav_log.configure(state=tk.NORMAL)
        self.mp3_wav_log.insert(tk.END, message + "\n")
        self.mp3_wav_log.see(tk.END)
        self.mp3_wav_log.configure(state=tk.DISABLED)

    def resolve_mp3_wav_output_dir(self) -> Path:
        if not self.mp3_files:
            raise ValueError("\u8bf7\u5148\u6dfb\u52a0\u8981\u8f6c\u6362\u7684\u97f3\u9891\u6587\u4ef6\u3002")

        output_text = self.mp3_wav_output_dir.get().strip()
        if not output_text:
            raise ValueError("\u8bf7\u8f93\u5165 WAV \u8f93\u51fa\u6587\u4ef6\u5939\u3002")

        output_dir = Path(output_text).expanduser()
        if not output_dir.is_absolute():
            output_dir = self.mp3_files[0].parent / output_dir
        return output_dir.resolve()

    def start_mp3_wav_convert(self) -> None:
        if self.is_busy:
            return

        try:
            self.ensure_ffmpeg()
            output_dir = self.resolve_mp3_wav_output_dir()
            overwrite = self.mp3_wav_overwrite.get()
        except ValueError as error:
            messagebox.showerror("\u97f3\u9891\u8f6cWAV\u9519\u8bef", str(error), parent=self)
            return

        self.clear_mp3_wav_log()
        self.start_busy(self.mp3_wav_progress)
        self.mp3_wav_status.set("\u6b63\u5728\u8f6c\u6362\u97f3\u9891...")
        threading.Thread(target=self.mp3_wav_worker, args=(list(self.mp3_files), output_dir, overwrite), daemon=True).start()

    def mp3_wav_worker(self, files: list[Path], output_dir: Path, overwrite: bool) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            output_dir.mkdir(parents=True, exist_ok=True)
            self.after(0, self.log_mp3_wav, f"ffmpeg: {ffmpeg}")
            self.after(0, self.log_mp3_wav, f"Output: {output_dir}")
            self.after(0, self.log_mp3_wav, "Format: WAV / 16-bit PCM / 44100Hz / Stereo")

            converted_count = 0
            failed_count = 0
            used_outputs: set[Path] = set()

            for index, audio_path in enumerate(files, start=1):
                output_path = self.make_wav_output_path(output_dir, audio_path.stem, overwrite, used_outputs)
                used_outputs.add(output_path.resolve())
                self.after(0, self.mp3_wav_status.set, f"\u6b63\u5728\u8f6c\u6362 {index}/{len(files)}: {audio_path.name}")
                self.after(0, self.log_mp3_wav, f"[{index}/{len(files)}] {audio_path.name} -> {output_path.name}")

                result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y" if overwrite else "-n",
                        "-i",
                        str(audio_path),
                        "-vn",
                        "-map_metadata",
                        "-1",
                        "-acodec",
                        "pcm_s16le",
                        "-ar",
                        "44100",
                        "-ac",
                        "2",
                        str(output_path),
                    ]
                )

                if result.returncode == 0 and output_path.exists():
                    converted_count += 1
                    self.after(0, self.log_mp3_wav, f"[OK] {output_path}")
                else:
                    failed_count += 1
                    message = (result.stderr or "\u8f6c\u6362\u5931\u8d25\u3002").strip()
                    self.after(0, self.log_mp3_wav, f"[FAIL] {audio_path.name}: {message}")

            self.after(0, self.mp3_wav_done, converted_count, failed_count, output_dir)
        except Exception as error:
            self.after(0, self.operation_failed, "\u97f3\u9891\u8f6cWAV\u9519\u8bef", str(error), self.mp3_wav_status)

    def _on_clip_drop(self, event) -> None:
        paths = self.paths_from_drop_event(event)
        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in VIDEO_PROCESS_EXTENSIONS:
                self.set_clip_source(candidate.resolve())
                return
            if candidate.is_dir():
                accepted, _rejected = self.collect_media_drop_paths([candidate], VIDEO_PROCESS_EXTENSIONS)
                if accepted:
                    self.set_clip_source(accepted[0])
                    return
        self.clip_status.set("\u672a\u627e\u5230\u53ef\u7528\u7684\u89c6\u9891\u6587\u4ef6")
        self.log_clip("[DROP-FAIL] \u672a\u627e\u5230\u53ef\u7528\u7684\u89c6\u9891\u6587\u4ef6")

    def set_clip_source(self, path: Path) -> None:
        self.clip_source.set(str(path))
        self.clip_drop_box.configure(text=f"{path.name}\n{path.parent}", fg=TEXT)
        if not self.clip_output_dir.get().strip():
            self.clip_output_dir.set(str(path.parent))
        if not self.clip_output_name.get().strip():
            self.clip_output_name.set(f"{path.stem}_clip.mp4")
        self.clear_clip_marker_preview()
        self.clip_status.set(f"\u5df2\u9009\u62e9: {path.name}")

    def clear_clip_preview(self) -> None:
        self.clip_preview_images.clear()
        if hasattr(self, "clip_start_preview_label"):
            self.clip_start_preview_label.configure(image="", text="\u5c1a\u672a\u9884\u89c8")
            self.clip_end_preview_label.configure(image="", text="\u5c1a\u672a\u9884\u89c8")
            self.clip_preview_info.configure(text="\u8bbe\u7f6e\u5f00\u59cb\u548c\u7ed3\u675f\u65f6\u95f4\u540e\u70b9\u51fb\u201c\u9884\u89c8\u5e27\u201d")
        self.cleanup_clip_preview_files()

    def cleanup_clip_preview_files(self) -> None:
        for path in self.clip_preview_files:
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass
        self.clip_preview_files.clear()

    def browse_clip_source(self) -> None:
        selected = filedialog.askopenfilename(
            title="\u9009\u62e9\u8981\u622a\u53d6\u7684\u89c6\u9891",
            filetypes=[("\u89c6\u9891\u6587\u4ef6", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.ts *.m2ts *.mpg *.mpeg"), ("\u6240\u6709\u6587\u4ef6", "*.*")],
        )
        if selected:
            self.set_clip_source(Path(selected).resolve())

    def browse_clip_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u622a\u53d6\u8f93\u51fa\u6587\u4ef6\u5939")
        if folder:
            self.clip_output_dir.set(folder)

    def clear_clip_log(self) -> None:
        self.clip_log.configure(state=tk.NORMAL)
        self.clip_log.delete("1.0", tk.END)
        self.clip_log.configure(state=tk.DISABLED)

    def log_clip(self, message: str) -> None:
        self.clip_log.configure(state=tk.NORMAL)
        self.clip_log.insert(tk.END, message + "\n")
        self.clip_log.see(tk.END)
        self.clip_log.configure(state=tk.DISABLED)

    def resolve_clip_request(self, mode: str) -> tuple[Path, Path, float, float, MediaInfo | None]:
        self.ensure_ffmpeg()
        source = Path(self.clip_source.get()).expanduser().resolve()
        if not source.is_file():
            raise ValueError("\u8bf7\u9009\u62e9\u6709\u6548\u7684\u6e90\u89c6\u9891\u6587\u4ef6\u3002")
        start_seconds = parse_time_to_seconds(self.clip_start.get())
        end_seconds = parse_time_to_seconds(self.clip_end.get())
        if end_seconds <= start_seconds:
            raise ValueError("\u7ed3\u675f\u65f6\u95f4\u5fc5\u987b\u5927\u4e8e\u5f00\u59cb\u65f6\u95f4\u3002")

        info = None
        if mode == "delete":
            self.ensure_ffprobe()
            info = probe_media(source)
            if info is None or not info.has_video:
                raise ValueError("\u65e0\u6cd5\u8bfb\u53d6\u8be5\u89c6\u9891\u7684\u65f6\u957f\u4fe1\u606f\u3002")
            if start_seconds <= 0 and end_seconds >= info.duration:
                raise ValueError("\u5220\u9664\u6bb5\u843d\u4e0d\u80fd\u8986\u76d6\u6574\u4e2a\u89c6\u9891\u3002")
            end_seconds = min(end_seconds, info.duration)

        output_dir_text = self.clip_output_dir.get().strip()
        output_dir = Path(output_dir_text).expanduser().resolve() if output_dir_text else source.parent
        default_name = f"{source.stem}_clip.mp4" if mode == "extract" else f"{source.stem}_removed.mp4"
        output_text = self.clip_output_name.get().strip()
        if mode == "delete" and output_text == f"{source.stem}_clip.mp4":
            output_text = ""
        output_name = validate_file_name(output_text or default_name, ".mp4")
        output_path = output_dir / output_name
        if output_path.resolve() == source.resolve():
            raise ValueError("\u8f93\u51fa\u6587\u4ef6\u4e0d\u80fd\u8986\u76d6\u6e90\u89c6\u9891\u3002")
        return source, output_path, start_seconds, end_seconds, info

    def start_clip_preview(self) -> None:
        if self.is_busy:
            return

        try:
            self.ensure_ffmpeg()
            source = Path(self.clip_source.get()).expanduser().resolve()
            if not source.is_file():
                raise ValueError("\u8bf7\u9009\u62e9\u6709\u6548\u7684\u6e90\u89c6\u9891\u6587\u4ef6\u3002")
            start_seconds = parse_time_to_seconds(self.clip_start.get())
            end_seconds = parse_time_to_seconds(self.clip_end.get())
            if end_seconds <= start_seconds:
                raise ValueError("\u7ed3\u675f\u65f6\u95f4\u5fc5\u987b\u5927\u4e8e\u5f00\u59cb\u65f6\u95f4\u3002")
        except ValueError as error:
            messagebox.showerror("\u5e27\u9884\u89c8\u9519\u8bef", str(error), parent=self)
            return

        self.clear_clip_log()
        self.start_busy(self.clip_progress)
        self.clip_status.set("\u6b63\u5728\u751f\u6210\u9884\u89c8\u5e27...")
        threading.Thread(target=self.clip_preview_worker, args=(source, start_seconds, end_seconds), daemon=True).start()

    def clip_preview_worker(self, source: Path, start_seconds: float, end_seconds: float) -> None:
        start_path = None
        end_path = None
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            start_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            end_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            start_file.close()
            end_file.close()
            start_path = Path(start_file.name)
            end_path = Path(end_file.name)
            preview_end = max(start_seconds, end_seconds - 0.001)

            self.after(0, self.log_clip, f"Preview source: {source}")
            self.after(0, self.log_clip, f"Start frame: {format_ffmpeg_seconds(start_seconds)}s")
            self.after(0, self.log_clip, f"End frame: {format_ffmpeg_seconds(preview_end)}s")

            for seconds, output_path in ((start_seconds, start_path), (preview_end, end_path)):
                result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-ss",
                        format_ffmpeg_seconds(seconds),
                        "-i",
                        str(source),
                        "-frames:v",
                        "1",
                        "-vf",
                        "scale=520:-2",
                        "-update",
                        "1",
                        str(output_path),
                    ]
                )
                if result.returncode != 0 or not output_path.exists():
                    raise RuntimeError((result.stderr or "\u9884\u89c8\u5e27\u751f\u6210\u5931\u8d25\u3002").strip())

            self.after(0, self.clip_preview_done, start_path, end_path, start_seconds, preview_end)
        except Exception as error:
            for path in (start_path, end_path):
                if path is not None:
                    try:
                        path.unlink(missing_ok=True)
                    except Exception:
                        pass
            self.after(0, self.operation_failed, "\u5e27\u9884\u89c8\u9519\u8bef", str(error), self.clip_status)

    def clip_preview_done(self, start_path: Path, end_path: Path, start_seconds: float, end_seconds: float) -> None:
        try:
            start_image = tk.PhotoImage(file=str(start_path))
            end_image = tk.PhotoImage(file=str(end_path))
        except Exception as error:
            self.stop_busy()
            self.clip_status.set("\u9884\u89c8\u5931\u8d25")
            messagebox.showerror("\u5e27\u9884\u89c8\u9519\u8bef", str(error), parent=self)
            return

        self.cleanup_clip_preview_files()
        self.clip_preview_files.extend([start_path, end_path])
        self.clip_preview_images = [start_image, end_image]
        self.clip_start_preview_label.configure(image=start_image, text="")
        self.clip_end_preview_label.configure(image=end_image, text="")
        self.clip_preview_info.configure(
            text=f"\u8d77\u59cb: {format_ffmpeg_seconds(start_seconds)}s    \u7ed3\u675f: {format_ffmpeg_seconds(end_seconds)}s"
        )
        self.stop_busy(self.clip_progress)
        self.clip_status.set("\u9884\u89c8\u5e27\u5df2\u751f\u6210")
        self.log_clip("Preview frames ready.")

    def start_clip_extract(self) -> None:
        if self.is_busy:
            return

        try:
            source, output_path, start_seconds, end_seconds, _info = self.resolve_clip_request("extract")
            duration_seconds = end_seconds - start_seconds
        except ValueError as error:
            messagebox.showerror("\u89c6\u9891\u622a\u53d6\u9519\u8bef", str(error), parent=self)
            return

        self.clear_clip_log()
        self.start_busy(self.clip_progress)
        self.clip_status.set("\u6b63\u5728\u622a\u53d6\u89c6\u9891...")
        threading.Thread(
            target=self.clip_extract_worker,
            args=(source, output_path, start_seconds, duration_seconds),
            daemon=True,
        ).start()

    def clip_extract_worker(self, source: Path, output_path: Path, start_seconds: float, duration_seconds: float) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            self.after(0, self.log_clip, f"Source: {source}")
            self.after(0, self.log_clip, f"Output: {output_path}")
            self.after(0, self.log_clip, f"Start: {format_ffmpeg_seconds(start_seconds)}s")
            self.after(0, self.log_clip, f"Duration: {format_ffmpeg_seconds(duration_seconds)}s")
            self.after(0, self.log_clip, "Accurate clip: re-encode video and audio.")

            encode_result = run_process(
                [
                    str(ffmpeg),
                    "-hide_banner",
                    "-y",
                    "-i",
                    str(source),
                    "-ss",
                    format_ffmpeg_seconds(start_seconds),
                    "-t",
                    format_ffmpeg_seconds(duration_seconds),
                    "-c:v",
                    "libx264",
                    "-crf",
                    "18",
                    "-preset",
                    "veryfast",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    str(output_path),
                ]
            )
            if encode_result.returncode != 0:
                raise RuntimeError((encode_result.stderr or "\u89c6\u9891\u622a\u53d6\u5931\u8d25\u3002").strip())

            if not output_path.exists():
                raise RuntimeError("\u89c6\u9891\u622a\u53d6\u5931\u8d25\uff0c\u6ca1\u6709\u751f\u6210\u8f93\u51fa\u6587\u4ef6\u3002")
            self.after(0, self.clip_done, output_path)
        except Exception as error:
            self.after(0, self.operation_failed, "\u89c6\u9891\u622a\u53d6\u9519\u8bef", str(error), self.clip_status)

    def start_clip_delete(self) -> None:
        if self.is_busy:
            return

        try:
            source, output_path, start_seconds, end_seconds, info = self.resolve_clip_request("delete")
            if info is None:
                raise ValueError("\u65e0\u6cd5\u8bfb\u53d6\u8be5\u89c6\u9891\u7684\u65f6\u957f\u4fe1\u606f\u3002")
        except ValueError as error:
            messagebox.showerror("\u5220\u9664\u6bb5\u843d\u9519\u8bef", str(error), parent=self)
            return

        self.clear_clip_log()
        self.start_busy(self.clip_progress)
        self.clip_status.set("\u6b63\u5728\u5220\u9664\u9009\u53d6\u6bb5\u843d...")
        threading.Thread(
            target=self.clip_delete_worker,
            args=(source, output_path, start_seconds, end_seconds, info.duration, info.has_audio),
            daemon=True,
        ).start()

    def clip_delete_worker(
        self,
        source: Path,
        output_path: Path,
        start_seconds: float,
        end_seconds: float,
        source_duration: float,
        has_audio: bool,
    ) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            start_text = format_ffmpeg_seconds(start_seconds)
            end_text = format_ffmpeg_seconds(end_seconds)
            self.after(0, self.log_clip, f"Source: {source}")
            self.after(0, self.log_clip, f"Output: {output_path}")
            self.after(0, self.log_clip, f"Remove: {start_text}s -> {end_text}s")

            if start_seconds <= 0:
                args = [
                    str(ffmpeg),
                    "-hide_banner",
                    "-y",
                    "-ss",
                    end_text,
                    "-i",
                    str(source),
                    "-c:v",
                    "libx264",
                    "-crf",
                    "18",
                    "-preset",
                    "veryfast",
                ]
                if has_audio:
                    args.extend(["-c:a", "aac", "-b:a", "192k"])
                else:
                    args.append("-an")
                args.append(str(output_path))
            elif end_seconds >= source_duration:
                args = [
                    str(ffmpeg),
                    "-hide_banner",
                    "-y",
                    "-i",
                    str(source),
                    "-t",
                    start_text,
                    "-c:v",
                    "libx264",
                    "-crf",
                    "18",
                    "-preset",
                    "veryfast",
                ]
                if has_audio:
                    args.extend(["-c:a", "aac", "-b:a", "192k"])
                else:
                    args.append("-an")
                args.append(str(output_path))
            else:
                if has_audio:
                    filter_graph = (
                        f"[0:v]trim=start=0:end={start_text},setpts=PTS-STARTPTS[v0];"
                        f"[0:a]atrim=start=0:end={start_text},asetpts=PTS-STARTPTS[a0];"
                        f"[0:v]trim=start={end_text},setpts=PTS-STARTPTS[v1];"
                        f"[0:a]atrim=start={end_text},asetpts=PTS-STARTPTS[a1];"
                        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
                    )
                    args = [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-i",
                        str(source),
                        "-filter_complex",
                        filter_graph,
                        "-map",
                        "[v]",
                        "-map",
                        "[a]",
                        "-c:v",
                        "libx264",
                        "-crf",
                        "18",
                        "-preset",
                        "veryfast",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "192k",
                        str(output_path),
                    ]
                else:
                    filter_graph = (
                        f"[0:v]trim=start=0:end={start_text},setpts=PTS-STARTPTS[v0];"
                        f"[0:v]trim=start={end_text},setpts=PTS-STARTPTS[v1];"
                        "[v0][v1]concat=n=2:v=1:a=0[v]"
                    )
                    args = [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-i",
                        str(source),
                        "-filter_complex",
                        filter_graph,
                        "-map",
                        "[v]",
                        "-an",
                        "-c:v",
                        "libx264",
                        "-crf",
                        "18",
                        "-preset",
                        "veryfast",
                        str(output_path),
                    ]

            result = run_process(args)
            if result.returncode != 0:
                raise RuntimeError((result.stderr or "\u5220\u9664\u6bb5\u843d\u5931\u8d25\u3002").strip())
            if not output_path.exists():
                raise RuntimeError("\u5220\u9664\u6bb5\u843d\u5931\u8d25\uff0c\u6ca1\u6709\u751f\u6210\u8f93\u51fa\u6587\u4ef6\u3002")
            self.after(0, self.clip_delete_done, output_path)
        except Exception as error:
            self.after(0, self.operation_failed, "\u5220\u9664\u6bb5\u843d\u9519\u8bef", str(error), self.clip_status)

    def _on_audio_extract_drop(self, event) -> None:
        accepted, rejected = self.collect_media_drop_paths(self.paths_from_drop_event(event), VIDEO_PROCESS_EXTENSIONS)
        before = len(self.audio_extract_files)
        self.add_audio_extract_files(accepted)
        self.report_drop_result(self.audio_extract_status, self.log_audio_extract, len(self.audio_extract_files) - before, rejected)

    def add_audio_extract_files_dialog(self) -> None:
        selected = filedialog.askopenfilenames(
            title="\u9009\u62e9\u8981\u5206\u79bb\u97f3\u9891\u7684\u89c6\u9891",
            filetypes=[("\u89c6\u9891\u6587\u4ef6", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.ts *.m2ts *.mpg *.mpeg"), ("\u6240\u6709\u6587\u4ef6", "*.*")],
        )
        self.add_audio_extract_files(Path(path) for path in selected)

    def add_audio_extract_folder_dialog(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8981\u626b\u63cf\u7684\u89c6\u9891\u6587\u4ef6\u5939")
        if folder:
            self.add_audio_extract_files([Path(folder)], scan_dirs=True)

    def add_audio_extract_files(self, paths, scan_dirs: bool = False) -> None:
        known = {path.resolve() for path in self.audio_extract_files}
        candidates: list[Path] = []
        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in VIDEO_PROCESS_EXTENSIONS:
                candidates.append(candidate)
            elif scan_dirs and candidate.is_dir():
                candidates.extend(
                    sorted(
                        (
                            child
                            for child in candidate.rglob("*")
                            if child.is_file() and child.suffix.lower() in VIDEO_PROCESS_EXTENSIONS
                        ),
                        key=lambda child: str(child).lower(),
                    )
                )

        added = 0
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved not in known:
                self.audio_extract_files.append(resolved)
                known.add(resolved)
                added += 1

        if added:
            self.refresh_audio_extract_list()
            self.audio_extract_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.audio_extract_files)} \u4e2a\u89c6\u9891\u6587\u4ef6")
        else:
            self.audio_extract_status.set("\u6ca1\u6709\u6dfb\u52a0\u65b0\u7684\u89c6\u9891\u6587\u4ef6")

    def refresh_audio_extract_list(self) -> None:
        selected = self.audio_extract_listbox.curselection()
        selected_index = selected[0] if selected else None
        self.audio_extract_listbox.delete(0, tk.END)
        for index, path in enumerate(self.audio_extract_files, start=1):
            duration = self.audio_extract_duration_text(path)
            self.audio_extract_listbox.insert(tk.END, f"{index:02d}. {path.name}    \u65f6\u957f {duration}    ({path.parent})")
        if selected_index is not None and self.audio_extract_files:
            self.audio_extract_listbox.selection_set(min(selected_index, len(self.audio_extract_files) - 1))

    def audio_extract_duration_text(self, path: Path) -> str:
        resolved = path.resolve()
        if resolved not in self.audio_extract_duration_cache:
            try:
                info = probe_media(resolved)
                self.audio_extract_duration_cache[resolved] = info.duration if info is not None else None
            except Exception:
                self.audio_extract_duration_cache[resolved] = None
        duration = self.audio_extract_duration_cache[resolved]
        return self.format_clip_time(duration) if duration is not None else "--:--"

    def remove_audio_extract_selected(self) -> None:
        selected = self.audio_extract_listbox.curselection()
        if selected:
            index = selected[0]
            removed = self.audio_extract_files[index]
            self.audio_extract_duration_cache.pop(removed.resolve(), None)
            del self.audio_extract_files[index]
            self.refresh_audio_extract_list()
            if self.audio_extract_files:
                self.audio_extract_listbox.selection_set(min(index, len(self.audio_extract_files) - 1))
            self.audio_extract_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.audio_extract_files)} \u4e2a\u89c6\u9891\u6587\u4ef6")

    def clear_audio_extract_files(self) -> None:
        self.audio_extract_files.clear()
        self.audio_extract_duration_cache.clear()
        self.refresh_audio_extract_list()
        self.audio_extract_status.set("\u5c31\u7eea")

    def browse_audio_extract_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u97f3\u9891\u8f93\u51fa\u6587\u4ef6\u5939")
        if folder:
            self.audio_extract_output_dir.set(folder)

    def clear_audio_extract_log(self) -> None:
        if not hasattr(self, "audio_extract_log"):
            return
        self.audio_extract_log.configure(state=tk.NORMAL)
        self.audio_extract_log.delete("1.0", tk.END)
        self.audio_extract_log.configure(state=tk.DISABLED)

    def log_audio_extract(self, message: str) -> None:
        if not hasattr(self, "audio_extract_log"):
            return
        self.audio_extract_log.configure(state=tk.NORMAL)
        self.audio_extract_log.insert(tk.END, message + "\n")
        self.audio_extract_log.see(tk.END)
        self.audio_extract_log.configure(state=tk.DISABLED)

    def start_audio_extract(self) -> None:
        if self.is_busy:
            return

        try:
            self.ensure_ffmpeg()
            self.ensure_ffprobe()
            if not self.audio_extract_files:
                raise ValueError("\u8bf7\u5148\u6dfb\u52a0\u8981\u5206\u79bb\u97f3\u9891\u7684\u89c6\u9891\u6587\u4ef6\u3002")
            output_text = self.audio_extract_output_dir.get().strip()
            if not output_text:
                raise ValueError("\u8bf7\u8f93\u5165\u97f3\u9891\u8f93\u51fa\u6587\u4ef6\u5939\u3002")
            output_dir = Path(output_text).expanduser()
            if not output_dir.is_absolute():
                output_dir = self.audio_extract_files[0].parent / output_dir
            output_dir = output_dir.resolve()
        except ValueError as error:
            messagebox.showerror("\u97f3\u89c6\u5206\u79bb\u9519\u8bef", str(error), parent=self)
            return

        self.clear_audio_extract_log()
        self.start_busy(self.audio_extract_progress)
        self.audio_extract_status.set("\u6b63\u5728\u5206\u79bb\u97f3\u89c6...")
        threading.Thread(target=self.audio_extract_worker, args=(list(self.audio_extract_files), output_dir), daemon=True).start()

    def audio_extract_worker(self, files: list[Path], output_dir: Path) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            output_dir.mkdir(parents=True, exist_ok=True)
            self.after(0, self.log_audio_extract, f"ffmpeg: {ffmpeg}")
            self.after(0, self.log_audio_extract, f"Output: {output_dir}")
            extracted_count = 0
            failed_count = 0
            used_outputs: set[Path] = set()

            for index, video_path in enumerate(files, start=1):
                self.after(0, self.audio_extract_status.set, f"\u6b63\u5728\u5206\u79bb {index}/{len(files)}: {video_path.name}")
                codec = probe_audio_codec(video_path)
                if codec is None:
                    failed_count += 1
                    self.after(0, self.log_audio_extract, f"[SKIP] no audio stream: {video_path.name}")
                    continue

                suffix = audio_extension_for_codec(codec)
                output_path = self.make_unique_output_path(output_dir, video_path.stem, suffix, used_outputs)
                video_output_path = self.make_unique_output_path(output_dir, f"{video_path.stem}_video", ".mp4", used_outputs)
                used_outputs.add(output_path.resolve())
                used_outputs.add(video_output_path.resolve())
                self.after(0, self.log_audio_extract, f"[{index}/{len(files)}] {video_path.name}  codec={codec}")
                self.after(0, self.log_audio_extract, f"  audio -> {output_path.name}")
                self.after(0, self.log_audio_extract, f"  video -> {video_output_path.name}")

                result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-i",
                        str(video_path),
                        "-vn",
                        "-map",
                        "0:a:0",
                        "-c:a",
                        "copy",
                        str(output_path),
                    ]
                )

                if result.returncode != 0 or not output_path.exists():
                    wav_path = self.make_unique_output_path(output_dir, f"{video_path.stem}_audio", ".wav", used_outputs)
                    used_outputs.add(wav_path.resolve())
                    self.after(0, self.log_audio_extract, f"[WARN] copy failed, fallback WAV: {wav_path.name}")
                    result = run_process(
                        [
                            str(ffmpeg),
                            "-hide_banner",
                            "-y",
                            "-i",
                            str(video_path),
                            "-vn",
                            "-map",
                            "0:a:0",
                            "-acodec",
                            "pcm_s16le",
                            "-ar",
                            "44100",
                            "-ac",
                            "2",
                            str(wav_path),
                        ]
                    )
                    output_path = wav_path

                if result.returncode == 0 and output_path.exists():
                    video_result = run_process(
                        [
                            str(ffmpeg),
                            "-hide_banner",
                            "-y",
                            "-i",
                            str(video_path),
                            "-map",
                            "0:v:0",
                            "-an",
                            "-c:v",
                            "copy",
                            str(video_output_path),
                        ]
                    )
                    if video_result.returncode != 0 or not video_output_path.exists():
                        self.after(0, self.log_audio_extract, f"[WARN] video copy failed, re-encode MP4: {video_output_path.name}")
                        video_result = run_process(
                            [
                                str(ffmpeg),
                                "-hide_banner",
                                "-y",
                                "-i",
                                str(video_path),
                                "-map",
                                "0:v:0",
                                "-an",
                                "-c:v",
                                "libx264",
                                "-crf",
                                "18",
                                "-preset",
                                "veryfast",
                                str(video_output_path),
                            ]
                        )

                    if video_result.returncode == 0 and video_output_path.exists():
                        extracted_count += 1
                        self.after(0, self.log_audio_extract, f"[OK] audio: {output_path}")
                        self.after(0, self.log_audio_extract, f"[OK] video: {video_output_path}")
                    else:
                        failed_count += 1
                        self.after(0, self.log_audio_extract, f"[FAIL] video export {video_path.name}: {(video_result.stderr or '').strip()}")
                else:
                    failed_count += 1
                    self.after(0, self.log_audio_extract, f"[FAIL] audio export {video_path.name}: {(result.stderr or '').strip()}")

            self.after(0, self.audio_extract_done, extracted_count, failed_count, output_dir)
        except Exception as error:
            self.after(0, self.operation_failed, "\u97f3\u89c6\u5206\u79bb\u9519\u8bef", str(error), self.audio_extract_status)

    def _on_gif_drop(self, event) -> None:
        accepted, rejected = self.collect_media_drop_paths(self.paths_from_drop_event(event), VIDEO_PROCESS_EXTENSIONS)
        before = len(self.gif_files)
        self.add_gif_files(accepted)
        self.report_drop_result(self.gif_status, self.log_gif, len(self.gif_files) - before, rejected)

    def add_gif_files_dialog(self) -> None:
        selected = filedialog.askopenfilenames(
            title="\u9009\u62e9\u8981\u8f6c\u6362\u4e3a GIF \u7684\u89c6\u9891",
            filetypes=[("\u89c6\u9891\u6587\u4ef6", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.ts *.m2ts *.mpg *.mpeg"), ("\u6240\u6709\u6587\u4ef6", "*.*")],
        )
        self.add_gif_files(Path(path) for path in selected)

    def add_gif_folder_dialog(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8981\u626b\u63cf\u7684\u89c6\u9891\u6587\u4ef6\u5939")
        if folder:
            self.add_gif_files([Path(folder)], scan_dirs=True)

    def add_gif_files(self, paths, scan_dirs: bool = False) -> None:
        known = {path.resolve() for path in self.gif_files}
        candidates: list[Path] = []
        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in VIDEO_PROCESS_EXTENSIONS:
                candidates.append(candidate)
            elif scan_dirs and candidate.is_dir():
                candidates.extend(
                    sorted(
                        (
                            child
                            for child in candidate.rglob("*")
                            if child.is_file() and child.suffix.lower() in VIDEO_PROCESS_EXTENSIONS
                        ),
                        key=lambda child: str(child).lower(),
                    )
                )

        added = 0
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved not in known:
                self.gif_files.append(resolved)
                known.add(resolved)
                added += 1

        if added:
            self.refresh_gif_list()
            self.gif_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.gif_files)} \u4e2a\u89c6\u9891\u6587\u4ef6")
        else:
            self.gif_status.set("\u6ca1\u6709\u6dfb\u52a0\u65b0\u7684\u89c6\u9891\u6587\u4ef6")

    def refresh_gif_list(self) -> None:
        selected = self.gif_listbox.curselection()
        selected_index = selected[0] if selected else None
        self.gif_listbox.delete(0, tk.END)
        for index, path in enumerate(self.gif_files, start=1):
            duration = self.gif_duration_text(path)
            self.gif_listbox.insert(tk.END, f"{index:02d}. {path.name}    \u65f6\u957f {duration}    ({path.parent})")
        if selected_index is not None and self.gif_files:
            self.gif_listbox.selection_set(min(selected_index, len(self.gif_files) - 1))

    def gif_duration_text(self, path: Path) -> str:
        resolved = path.resolve()
        if resolved not in self.gif_duration_cache:
            try:
                info = probe_media(resolved)
                self.gif_duration_cache[resolved] = info.duration if info is not None else None
            except Exception:
                self.gif_duration_cache[resolved] = None
        duration = self.gif_duration_cache[resolved]
        return self.format_clip_time(duration) if duration is not None else "--:--"

    def remove_gif_selected(self) -> None:
        selected = self.gif_listbox.curselection()
        if selected:
            index = selected[0]
            removed = self.gif_files[index]
            self.gif_duration_cache.pop(removed.resolve(), None)
            del self.gif_files[index]
            self.refresh_gif_list()
            if self.gif_files:
                self.gif_listbox.selection_set(min(index, len(self.gif_files) - 1))
            self.gif_status.set(f"\u5217\u8868\u4e2d\u6709 {len(self.gif_files)} \u4e2a\u89c6\u9891\u6587\u4ef6")

    def clear_gif_files(self) -> None:
        self.gif_files.clear()
        self.gif_duration_cache.clear()
        self.refresh_gif_list()
        self.gif_status.set("\u5c31\u7eea")

    def browse_gif_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9 GIF \u8f93\u51fa\u6587\u4ef6\u5939")
        if folder:
            self.gif_output_dir.set(folder)

    def clear_gif_log(self) -> None:
        if not hasattr(self, "gif_log"):
            return
        self.gif_log.configure(state=tk.NORMAL)
        self.gif_log.delete("1.0", tk.END)
        self.gif_log.configure(state=tk.DISABLED)

    def log_gif(self, message: str) -> None:
        if not hasattr(self, "gif_log"):
            return
        self.gif_log.configure(state=tk.NORMAL)
        self.gif_log.insert(tk.END, message + "\n")
        self.gif_log.see(tk.END)
        self.gif_log.configure(state=tk.DISABLED)

    def set_gif_stop_button_state(self, mode: str) -> None:
        if not hasattr(self, "gif_stop_button"):
            return
        if mode == "running":
            self.gif_stop_button.text = "\u4e2d\u505c"
            self.gif_stop_button.configure(state=tk.NORMAL)
        elif mode == "stopped":
            self.gif_stop_button.text = "\u7ee7\u7eed"
            self.gif_stop_button.configure(state=tk.NORMAL)
        elif mode == "stopping":
            self.gif_stop_button.text = "\u4e2d\u505c\u4e2d..."
            self.gif_stop_button.configure(state=tk.DISABLED)
        else:
            self.gif_stop_button.text = "\u4e2d\u505c"
            self.gif_stop_button.configure(state=tk.DISABLED)
        self.gif_stop_button.draw()

    def handle_gif_stop_continue(self) -> None:
        if self.is_busy:
            self.gif_stop_event.set()
            self.set_gif_stop_button_state("stopping")
            self.gif_status.set("\u5df2\u8bf7\u6c42\u4e2d\u505c\uff0c\u5f53\u524d\u89c6\u9891\u5b8c\u6210\u540e\u505c\u6b62\u3002")
            self.log_gif("Stop requested. Waiting for current video to finish.")
            return
        if self.gif_resume_state is not None:
            self.resume_gif_convert()

    def resolve_gif_output_dir(self) -> Path:
        if not self.gif_files:
            raise ValueError("\u8bf7\u5148\u6dfb\u52a0\u8981\u8f6c\u6362\u7684\u89c6\u9891\u6587\u4ef6\u3002")

        output_text = self.gif_output_dir.get().strip()
        if not output_text:
            raise ValueError("\u8bf7\u8f93\u5165 GIF \u8f93\u51fa\u6587\u4ef6\u5939\u3002")

        output_dir = Path(output_text).expanduser()
        if not output_dir.is_absolute():
            output_dir = self.gif_files[0].parent / output_dir
        return output_dir.resolve()

    def start_gif_convert(self) -> None:
        if self.is_busy:
            return
        self.gif_resume_state = None
        self.gif_stop_event.clear()

        try:
            self.ensure_ffmpeg()
            output_dir = self.resolve_gif_output_dir()
            overwrite = self.gif_overwrite.get()
        except ValueError as error:
            messagebox.showerror("\u89c6\u9891\u8f6cGIF\u9519\u8bef", str(error), parent=self)
            return

        self.clear_gif_log()
        self.start_busy(self.gif_progress)
        self.set_gif_stop_button_state("running")
        self.gif_status.set("\u6b63\u5728\u8f6c\u6362 GIF...")
        threading.Thread(target=self.gif_convert_worker, args=(list(self.gif_files), output_dir, overwrite, 0, 0, 0, set()), daemon=True).start()

    def resume_gif_convert(self) -> None:
        if self.is_busy or self.gif_resume_state is None:
            return
        try:
            self.ensure_ffmpeg()
        except ValueError as error:
            messagebox.showerror("\u89c6\u9891\u8f6cGIF\u9519\u8bef", str(error), parent=self)
            return
        files, output_dir, overwrite, start_index, converted_count, failed_count, used_outputs = self.gif_resume_state
        self.gif_resume_state = None
        self.gif_stop_event.clear()
        self.start_busy(self.gif_progress)
        self.set_gif_stop_button_state("running")
        self.gif_status.set(f"\u7ee7\u7eed\u8f6c\u6362 GIF\uff0c\u4ece {start_index + 1}/{len(files)} \u5f00\u59cb...")
        threading.Thread(
            target=self.gif_convert_worker,
            args=(files, output_dir, overwrite, start_index, converted_count, failed_count, used_outputs),
            daemon=True,
        ).start()

    def gif_convert_worker(
        self,
        files: list[Path],
        output_dir: Path,
        overwrite: bool,
        start_index: int,
        converted_count: int,
        failed_count: int,
        used_outputs: set[Path],
    ) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            output_dir.mkdir(parents=True, exist_ok=True)
            if start_index == 0:
                self.after(0, self.log_gif, f"ffmpeg: {ffmpeg}")
                self.after(0, self.log_gif, f"Output: {output_dir}")
                self.after(0, self.log_gif, f"Format: GIF / {GIF_FPS}fps / no audio")

            for zero_index, video_path in enumerate(files[start_index:], start=start_index):
                index = zero_index + 1
                output_path = self.make_gif_output_path(output_dir, video_path.stem, overwrite, used_outputs)
                used_outputs.add(output_path.resolve())
                self.after(0, self.gif_status.set, f"\u6b63\u5728\u8f6c\u6362 {index}/{len(files)}: {video_path.name}")
                self.after(0, self.log_gif, f"[{index}/{len(files)}] {video_path.name} -> {output_path.name}")

                filter_graph = (
                    f"[0:v]fps={GIF_FPS},split[s0][s1];"
                    "[s0]palettegen=max_colors=256[p];"
                    "[s1][p]paletteuse=dither=sierra2_4a[gif]"
                )
                result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y" if overwrite else "-n",
                        "-i",
                        str(video_path),
                        "-an",
                        "-filter_complex",
                        filter_graph,
                        "-map",
                        "[gif]",
                        "-loop",
                        "0",
                        str(output_path),
                    ]
                )

                if result.returncode == 0 and output_path.exists():
                    converted_count += 1
                    self.after(0, self.log_gif, f"[OK] {output_path}")
                else:
                    failed_count += 1
                    message = (result.stderr or "\u8f6c\u6362\u5931\u8d25\u3002").strip()
                    self.after(0, self.log_gif, f"[FAIL] {video_path.name}: {message}")

                if self.gif_stop_event.is_set() and index < len(files):
                    self.after(
                        0,
                        self.gif_stopped,
                        files,
                        output_dir,
                        overwrite,
                        index,
                        converted_count,
                        failed_count,
                        used_outputs,
                    )
                    return

            self.after(0, self.gif_done, converted_count, failed_count, output_dir)
        except Exception as error:
            self.after(0, self.gif_failed, str(error))

    def _on_cleanup_drop(self, event) -> None:
        folder, rejected = self.resolve_drop_media_folder(self.paths_from_drop_event(event), CLEANUP_EXTENSIONS)
        if folder is not None:
            index = self.set_cleanup_folder_value(folder)
            self.update_cleanup_drop_box()
            message = f"\u5df2\u8bbe\u4e3a\u76ee\u6807\u6587\u4ef6\u5939{index + 1}: {folder}"
            self.cleanup_status.set(message)
            self.log_cleanup(f"[DROP] {message}")
        if rejected:
            self.report_drop_result(self.cleanup_status, self.log_cleanup, 0, rejected)

    def cleanup_folder_vars(self) -> tuple[StringVar, StringVar, StringVar]:
        return (self.cleanup_folder, self.cleanup_folder_2, self.cleanup_folder_3)

    def set_cleanup_folder_value(self, folder: Path, index: int | None = None) -> int:
        variables = self.cleanup_folder_vars()
        if index is None:
            normalized = str(folder)
            for variable_index, variable in enumerate(variables):
                if variable.get().strip() == normalized:
                    return variable_index
            for variable_index, variable in enumerate(variables):
                if not variable.get().strip():
                    variable.set(normalized)
                    return variable_index
            index = 0
        variables[index].set(str(folder))
        return index

    def cleanup_target_folders(self) -> list[Path]:
        folders: list[Path] = []
        seen: set[Path] = set()
        for variable in self.cleanup_folder_vars():
            text = variable.get().strip()
            if not text:
                continue
            folder = Path(text).expanduser().resolve()
            if folder in seen:
                continue
            seen.add(folder)
            folders.append(folder)
        return folders

    def update_cleanup_drop_box(self) -> None:
        if not hasattr(self, "cleanup_drop_box"):
            return
        folders = self.cleanup_target_folders()
        if not folders:
            self.cleanup_drop_box.configure(
                text="\u62d6\u5165\u97f3\u89c6\u9891\u6587\u4ef6\u6216\u6587\u4ef6\u5939\uff0c\u81ea\u52a8\u8bbe\u4e3a\u76ee\u6807\u6587\u4ef6\u5939",
                fg=MUTED,
            )
            return
        text = "\n".join(f"{index + 1}. {folder.name}" for index, folder in enumerate(folders[:3]))
        self.cleanup_drop_box.configure(text=text, fg=TEXT)

    def browse_cleanup_folder(self, index: int = 0) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8981\u7b5b\u9009\u7684\u6587\u4ef6\u5939")
        if folder:
            self.set_cleanup_folder_value(Path(folder), index)
            self.update_cleanup_drop_box()

    def clear_cleanup_log(self) -> None:
        self.cleanup_log.configure(state=tk.NORMAL)
        self.cleanup_log.delete("1.0", tk.END)
        self.cleanup_log.configure(state=tk.DISABLED)

    def log_cleanup(self, message: str) -> None:
        self.cleanup_log.configure(state=tk.NORMAL)
        self.cleanup_log.insert(tk.END, message + "\n")
        self.cleanup_log.see(tk.END)
        self.cleanup_log.configure(state=tk.DISABLED)

    def set_cleanup_stop_enabled(self, enabled: bool) -> None:
        if hasattr(self, "cleanup_stop_button"):
            self.cleanup_stop_button.configure(state=tk.NORMAL if enabled else tk.DISABLED)

    def request_short_file_cleanup_stop(self) -> None:
        self.cleanup_stop_event.set()
        self.set_cleanup_stop_enabled(False)
        self.cleanup_status.set("\u6b63\u5728\u4e2d\u505c\u626b\u63cf...")
        self.log_cleanup("Stop requested. Waiting for current file check to finish.")

    @staticmethod
    def file_size_mb(path: Path) -> float:
        return path.stat().st_size / (1024 * 1024)

    @staticmethod
    def cleanup_rule_summary(use_duration: bool, duration_threshold: float, use_size: bool, size_threshold: float) -> str:
        rules = []
        if use_duration:
            rules.append(f"\u65f6\u957f < {duration_threshold:g}s")
        if use_size:
            rules.append(f"\u5927\u5c0f < {size_threshold:g}MB")
        return " \u6216 ".join(rules)

    def start_short_file_cleanup(self) -> None:
        if self.is_busy:
            return

        try:
            folders = self.cleanup_target_folders()
            if not folders:
                raise ValueError("\u8bf7\u81f3\u5c11\u9009\u62e9\u4e00\u4e2a\u6709\u6548\u7684\u76ee\u6807\u6587\u4ef6\u5939\u3002")
            invalid_folders = [folder for folder in folders if not folder.is_dir()]
            if invalid_folders:
                raise ValueError(f"\u76ee\u6807\u6587\u4ef6\u5939\u65e0\u6548\uff1a{invalid_folders[0]}")
            use_duration = self.cleanup_use_duration.get()
            use_size = self.cleanup_use_size.get()
            if not use_duration and not use_size:
                raise ValueError("\u8bf7\u81f3\u5c11\u52fe\u9009\u4e00\u4e2a\u7b5b\u9009\u6761\u4ef6\u3002")

            duration_threshold = 0.0
            size_threshold = 0.0
            if use_duration:
                self.ensure_ffprobe()
                duration_threshold = float(self.cleanup_threshold.get())
                if duration_threshold <= 0:
                    raise ValueError("\u65f6\u957f\u9608\u503c\u5fc5\u987b\u5927\u4e8e 0 \u79d2\u3002")
            if use_size:
                threshold = float(self.cleanup_size_mb.get())
                if threshold <= 0:
                    raise ValueError("\u5927\u5c0f\u9608\u503c\u5fc5\u987b\u5927\u4e8e 0 MB\u3002")
                size_threshold = threshold
            recursive = self.cleanup_recursive.get()
        except ValueError as error:
            messagebox.showerror("\u6587\u4ef6\u6e05\u7406\u9519\u8bef", str(error), parent=self)
            return

        self.clear_cleanup_log()
        self.cleanup_stop_event.clear()
        self.start_busy(self.cleanup_progress)
        self.set_cleanup_stop_enabled(True)
        self.cleanup_status.set("\u6b63\u5728\u626b\u63cf\u6587\u4ef6...")
        threading.Thread(
            target=self.short_file_scan_worker,
            args=(folders, duration_threshold, size_threshold, use_duration, use_size, recursive),
            daemon=True,
        ).start()

    def short_file_scan_worker(
        self,
        folders: list[Path],
        duration_threshold: float,
        size_threshold: float,
        use_duration: bool,
        use_size: bool,
        recursive: bool,
    ) -> None:
        try:
            rule_summary = self.cleanup_rule_summary(use_duration, duration_threshold, use_size, size_threshold)
            all_files: list[Path] = []
            seen_files: set[Path] = set()
            for folder in folders:
                iterator = folder.rglob("*") if recursive else folder.iterdir()
                files = sorted(
                    [path for path in iterator if path.is_file() and path.suffix.lower() in CLEANUP_EXTENSIONS],
                    key=lambda path: str(path).lower(),
                )
                unique_files = []
                for path in files:
                    resolved = path.resolve()
                    if resolved in seen_files:
                        continue
                    seen_files.add(resolved)
                    unique_files.append(path)
                all_files.extend(unique_files)
                self.after(0, self.log_cleanup, f"Scan: {folder}")
                self.after(0, self.log_cleanup, f"Found {len(unique_files)} media file(s).")

            self.after(0, self.log_cleanup, f"Rules: {rule_summary}")
            self.after(0, self.log_cleanup, f"Recursive: {'yes' if recursive else 'no'}")
            self.after(0, self.log_cleanup, f"Total: {len(all_files)} media file(s) in {len(folders)} folder(s).")

            matched: list[tuple[Path, str]] = []
            unreadable_count = 0
            for index, path in enumerate(all_files, start=1):
                if self.cleanup_stop_event.is_set():
                    self.after(0, self.cleanup_scan_stopped, matched, unreadable_count, folders, rule_summary)
                    return

                reasons: list[str] = []
                if use_size:
                    size_mb = self.file_size_mb(path)
                    if size_mb < size_threshold:
                        reasons.append(f"\u5927\u5c0f {size_mb:.2f}MB")

                if use_duration:
                    self.after(0, self.cleanup_status.set, f"\u6b63\u5728\u68c0\u67e5\u65f6\u957f {index}/{len(all_files)}: {path.name}")
                    info = probe_media(path)
                    if self.cleanup_stop_event.is_set():
                        self.after(0, self.cleanup_scan_stopped, matched, unreadable_count, folders, rule_summary)
                        return
                    if info is None:
                        unreadable_count += 1
                        self.after(0, self.log_cleanup, f"[SKIP] unreadable: {path.name}")
                    elif info.duration < duration_threshold:
                        reasons.append(f"\u65f6\u957f {info.duration:.2f}s")
                elif use_size:
                    self.after(0, self.cleanup_status.set, f"\u6b63\u5728\u68c0\u67e5\u5927\u5c0f {index}/{len(all_files)}: {path.name}")

                if reasons:
                    reason_text = "; ".join(reasons)
                    matched.append((path, reason_text))
                    self.after(0, self.log_cleanup, f"[HIT] {path.name}  {reason_text}")

            self.after(0, self.cleanup_scan_done, matched, unreadable_count, folders, rule_summary)
        except Exception as error:
            self.after(0, self.operation_failed, "\u6587\u4ef6\u6e05\u7406\u9519\u8bef", str(error), self.cleanup_status)

    def cleanup_scan_stopped(self, matched: list[tuple[Path, str]], unreadable_count: int, folders: list[Path], rule_summary: str) -> None:
        self.cleanup_stop_event.clear()
        self.set_cleanup_stop_enabled(False)
        self.stop_busy()
        self.cleanup_status.set("\u5df2\u4e2d\u505c\u3002\u672a\u5220\u9664\u4efb\u4f55\u6587\u4ef6\u3002")
        self.log_cleanup(
            f"Stopped. Matched before stop: {len(matched)}, unreadable: {unreadable_count}, rules: {rule_summary}."
        )
        self.log_cleanup("No files were deleted. Folders: " + " | ".join(str(folder) for folder in folders))

    def cleanup_scan_done(self, matched: list[tuple[Path, str]], unreadable_count: int, folders: list[Path], rule_summary: str) -> None:
        self.set_cleanup_stop_enabled(False)
        self.cleanup_stop_event.clear()
        if not matched:
            self.stop_busy(self.cleanup_progress)
            self.cleanup_status.set("\u5b8c\u6210\u3002\u672a\u627e\u5230\u547d\u4e2d\u6587\u4ef6\u3002")
            self.log_cleanup(f"Done. Matched: 0, unreadable: {unreadable_count}.")
            messagebox.showinfo(
                "\u6587\u4ef6\u6e05\u7406",
                f"\u672a\u627e\u5230\u547d\u4e2d\u6587\u4ef6\u3002\n\n\u6761\u4ef6:\n{rule_summary}",
                parent=self,
            )
            return

        preview = "\n".join(f"- {path.name} ({reason})" for path, reason in matched[:8])
        if len(matched) > 8:
            preview += f"\n... \u5171 {len(matched)} \u4e2a\u6587\u4ef6"

        confirmed = messagebox.askyesno(
            "\u786e\u8ba4\u5220\u9664\u6587\u4ef6",
            f"\u76ee\u6807\u6587\u4ef6\u5939:\n" + "\n".join(str(folder) for folder in folders) + "\n\n"
            f"\u7b5b\u9009\u6761\u4ef6:\n{rule_summary}\n\n"
            f"\u5c06\u6c38\u4e45\u5220\u9664 {len(matched)} \u4e2a\u547d\u4e2d\u6587\u4ef6:\n{preview}\n\n"
            "\u6b64\u64cd\u4f5c\u4e0d\u4f1a\u8fdb\u5165\u56de\u6536\u7ad9\u3002\u786e\u5b9a\u7ee7\u7eed\u5417\uff1f",
            parent=self,
        )
        if not confirmed:
            self.stop_busy()
            self.cleanup_status.set("\u5df2\u53d6\u6d88")
            self.log_cleanup("Canceled. No files were deleted.")
            return

        self.cleanup_status.set("\u6b63\u5728\u5220\u9664\u547d\u4e2d\u6587\u4ef6...")
        threading.Thread(target=self.short_file_delete_worker, args=(matched, folders), daemon=True).start()

    def short_file_delete_worker(self, matched: list[tuple[Path, str]], folders: list[Path]) -> None:
        deleted_count = 0
        failed_count = 0
        for path, reason in matched:
            try:
                path.unlink()
                deleted_count += 1
                self.after(0, self.log_cleanup, f"[DELETE] {path.name}  {reason}")
            except Exception as error:
                failed_count += 1
                self.after(0, self.log_cleanup, f"[FAIL] {path.name}: {error}")
        self.after(0, self.cleanup_delete_done, deleted_count, failed_count, folders)

    def _on_cover_drop(self, event) -> None:
        folder, rejected = self.resolve_drop_media_folder(self.paths_from_drop_event(event), FLAC_EXTENSIONS)
        if folder is not None:
            self.cover_music_folder.set(str(folder))
            if hasattr(self, "cover_drop_box"):
                self.cover_drop_box.configure(text=f"{folder.name}\n{folder}", fg=TEXT)
            default_covers = folder / "Covers"
            if default_covers.is_dir():
                self.cover_images_folder.set(str(default_covers))
                if hasattr(self, "cover_image_drop_box"):
                    self.cover_image_drop_box.configure(text=f"{default_covers.name}\n{default_covers}", fg=TEXT)
            message = f"\u5df2\u8bbe\u4e3a FLAC \u6587\u4ef6\u5939: {folder}"
            self.cover_status.set(message)
            self.log_cover(f"[DROP] {message}")
        if rejected:
            self.report_drop_result(self.cover_status, self.log_cover, 0, rejected)

    def _on_cover_image_drop(self, event) -> None:
        folder, rejected = self.resolve_drop_media_folder(self.paths_from_drop_event(event), COVER_EXTENSIONS)
        if folder is not None:
            self.cover_images_folder.set(str(folder))
            if hasattr(self, "cover_image_drop_box"):
                self.cover_image_drop_box.configure(text=f"{folder.name}\n{folder}", fg=TEXT)
            message = f"\u5df2\u8bbe\u4e3a\u5c01\u9762\u6587\u4ef6\u5939: {folder}"
            self.cover_status.set(message)
            self.log_cover(f"[DROP] {message}")
        if rejected:
            self.report_drop_result(self.cover_status, self.log_cover, 0, rejected)

    def browse_cover_music_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9 FLAC \u6587\u4ef6\u5939")
        if folder:
            self.cover_music_folder.set(folder)
            if hasattr(self, "cover_drop_box"):
                path = Path(folder)
                self.cover_drop_box.configure(text=f"{path.name}\n{path}", fg=TEXT)
            default_covers = Path(folder) / "Covers"
            if default_covers.is_dir():
                self.cover_images_folder.set(str(default_covers))
                if hasattr(self, "cover_image_drop_box"):
                    self.cover_image_drop_box.configure(text=f"{default_covers.name}\n{default_covers}", fg=TEXT)

    def browse_cover_images_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u5c01\u9762\u56fe\u7247\u6587\u4ef6\u5939")
        if folder:
            self.cover_images_folder.set(folder)
            if hasattr(self, "cover_image_drop_box"):
                path = Path(folder)
                self.cover_image_drop_box.configure(text=f"{path.name}\n{path}", fg=TEXT)

    def clear_cover_log(self) -> None:
        self.cover_log.configure(state=tk.NORMAL)
        self.cover_log.delete("1.0", tk.END)
        self.cover_log.configure(state=tk.DISABLED)

    def log_cover(self, message: str) -> None:
        self.cover_log.configure(state=tk.NORMAL)
        self.cover_log.insert(tk.END, message + "\n")
        self.cover_log.see(tk.END)
        self.cover_log.configure(state=tk.DISABLED)

    def start_cover_replace(self) -> None:
        if self.is_busy:
            return

        try:
            self.ensure_metaflac()
            music_folder = Path(self.cover_music_folder.get()).expanduser().resolve()
            covers_folder = Path(self.cover_images_folder.get()).expanduser().resolve()
            if not music_folder.is_dir():
                raise ValueError("\u8bf7\u9009\u62e9\u6709\u6548\u7684 FLAC \u6587\u4ef6\u5939\u3002")
            if not covers_folder.is_dir():
                raise ValueError("\u8bf7\u9009\u62e9\u6709\u6548\u7684\u5c01\u9762\u56fe\u7247\u6587\u4ef6\u5939\u3002")
            allow_reuse = self.cover_allow_reuse.get()
        except ValueError as error:
            messagebox.showerror("FLAC\u5c01\u9762\u9519\u8bef", str(error), parent=self)
            return

        confirmed = messagebox.askyesno(
            "\u786e\u8ba4\u66f4\u6362\u5c01\u9762",
            "\u8fd9\u4f1a\u6279\u91cf\u5220\u9664 FLAC \u6587\u4ef6\u91cc\u7684\u65e7\u5c01\u9762\uff0c\u5e76\u5199\u5165\u968f\u673a\u65b0\u5c01\u9762\u3002\n\n"
            "\u5efa\u8bae\u5148\u786e\u8ba4\u97f3\u4e50\u6587\u4ef6\u5df2\u5907\u4efd\u3002\u786e\u5b9a\u7ee7\u7eed\u5417\uff1f",
            parent=self,
        )
        if not confirmed:
            self.cover_status.set("\u5df2\u53d6\u6d88")
            return

        self.clear_cover_log()
        self.start_busy(self.cover_progress)
        self.cover_status.set("\u6b63\u5728\u626b\u63cf FLAC \u548c\u5c01\u9762\u56fe...")
        threading.Thread(
            target=self.cover_replace_worker,
            args=(music_folder, covers_folder, allow_reuse),
            daemon=True,
        ).start()

    def cover_replace_worker(self, music_folder: Path, covers_folder: Path, allow_reuse: bool) -> None:
        try:
            metaflac = require_media_tool(METAFLAC, "metaflac")
            self.after(0, self.log_cover, f"metaflac: {metaflac}")
            self.after(0, self.log_cover, f"FLAC folder: {music_folder}")
            self.after(0, self.log_cover, f"Cover folder: {covers_folder}")

            flacs = sorted(
                (path for path in music_folder.iterdir() if path.is_file() and path.suffix.lower() in FLAC_EXTENSIONS),
                key=lambda path: path.name.lower(),
            )
            covers = sorted(
                (path for path in covers_folder.iterdir() if path.is_file() and path.suffix.lower() in COVER_EXTENSIONS),
                key=lambda path: path.name.lower(),
            )

            if not flacs:
                raise RuntimeError("\u6ca1\u6709\u627e\u5230 FLAC \u6587\u4ef6\u3002")
            if not covers:
                raise RuntimeError("\u6ca1\u6709\u627e\u5230 jpg/jpeg/png \u5c01\u9762\u56fe\u7247\u3002")
            if not allow_reuse and len(covers) < len(flacs):
                raise RuntimeError(
                    f"\u5c01\u9762\u56fe\u7247\u4e0d\u591f\uff1a{len(covers)} \u5f20\u5c01\u9762\uff0c{len(flacs)} \u4e2a FLAC\u3002"
                    "\u53ef\u52fe\u9009\u201c\u5141\u8bb8\u590d\u7528\u5c01\u9762\u201d\u540e\u518d\u8bd5\u3002"
                )

            chosen = random.choices(covers, k=len(flacs)) if allow_reuse else random.sample(covers, len(flacs))
            map_path = music_folder / "_cover_map.csv"
            rows: list[dict[str, str | int]] = []
            failed_count = 0

            self.after(0, self.cover_status.set, "\u6b63\u5728\u5199\u5165\u968f\u673a\u5c01\u9762...")
            self.after(0, self.log_cover, f"Found {len(flacs)} FLAC file(s), {len(covers)} cover image(s).")

            for index, (flac_path, cover_path) in enumerate(zip(flacs, chosen), start=1):
                self.after(0, self.log_cover, f"[{index}/{len(flacs)}] {flac_path.name} <- {cover_path.name}")

                remove_result = run_process(
                    [
                        str(metaflac),
                        "--preserve-modtime",
                        "--remove",
                        "--block-type=PICTURE",
                        "--",
                        str(flac_path),
                    ]
                )
                if remove_result.returncode != 0:
                    failed_count += 1
                    self.after(0, self.log_cover, f"[FAIL] remove old cover: {(remove_result.stderr or '').strip()}")
                    continue

                import_result = run_process(
                    [
                        str(metaflac),
                        "--preserve-modtime",
                        f"--import-picture-from={cover_path}",
                        "--",
                        str(flac_path),
                    ]
                )
                if import_result.returncode != 0:
                    failed_count += 1
                    self.after(0, self.log_cover, f"[FAIL] import cover: {(import_result.stderr or '').strip()}")
                    continue

                rows.append(
                    {
                        "Flac": flac_path.name,
                        "Cover": cover_path.name,
                        "CoverPath": str(cover_path),
                        "CoverBytes": cover_path.stat().st_size,
                    }
                )

            with map_path.open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=["Flac", "Cover", "CoverPath", "CoverBytes"])
                writer.writeheader()
                writer.writerows(rows)

            self.after(0, self.cover_done, len(rows), failed_count, map_path)
        except Exception as error:
            self.after(0, self.operation_failed, "FLAC\u5c01\u9762\u9519\u8bef", str(error), self.cover_status)

    def _on_join_drop(self, event) -> None:
        folder, rejected = self.resolve_drop_media_folder(self.paths_from_drop_event(event), JOIN_SCAN_EXTENSIONS)
        if folder is not None:
            self.join_folder.set(str(folder))
            self.update_join_drop_box(folder)
            message = f"\u5df2\u8bbe\u4e3a\u626b\u63cf\u6587\u4ef6\u5939: {folder}"
            self.join_status.set(message)
            self.log_join(f"[DROP] {message}")
        if rejected:
            self.report_drop_result(self.join_status, self.log_join, 0, rejected)

    def update_join_drop_box(self, folder: Path) -> None:
        if hasattr(self, "join_drop_box"):
            self.join_drop_box.configure(text=f"{folder.name}\n{folder}", fg=TEXT)

    def browse_join_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u626b\u63cf\u6587\u4ef6\u5939")
        if folder:
            self.join_folder.set(folder)
            self.update_join_drop_box(Path(folder))

    def clear_join_log(self) -> None:
        self.join_log.configure(state=tk.NORMAL)
        self.join_log.delete("1.0", tk.END)
        self.join_log.configure(state=tk.DISABLED)

    def log_join(self, message: str) -> None:
        self.join_log.configure(state=tk.NORMAL)
        self.join_log.insert(tk.END, message + "\n")
        self.join_log.see(tk.END)
        self.join_log.configure(state=tk.DISABLED)

    def set_controls_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        for widget in self.busy_controls:
            widget.configure(state=state)

    def start_concat_merge(self) -> None:
        if self.is_busy:
            return

        try:
            self.ensure_ffmpeg()
            if len(self.files) < 2:
                raise ValueError("\u8bf7\u81f3\u5c11\u6dfb\u52a0\u4e24\u4e2a\u89c6\u9891\u3002")
            output_name = validate_output_name(self.output_name.get())
            output_path = self.files[0].parent / output_name
            if output_path.resolve() in {path.resolve() for path in self.files}:
                raise ValueError("\u8f93\u51fa\u6587\u4ef6\u4e0d\u80fd\u540c\u65f6\u4f5c\u4e3a\u8f93\u5165\u6587\u4ef6\u3002")
        except ValueError as error:
            messagebox.showerror("\u89c6\u9891\u62fc\u63a5\u9519\u8bef", str(error), parent=self)
            return

        self.start_busy(self.concat_progress)
        self.concat_status.set("\u6b63\u5728\u5c1d\u8bd5\u65e0\u635f\u62fc\u63a5...")
        threading.Thread(target=self.concat_worker, args=(output_path,), daemon=True).start()

    def concat_worker(self, output_path: Path) -> None:
        list_path = None
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as file:
                list_path = Path(file.name)
                for video in self.files:
                    file.write(make_concat_line(video) + "\n")

            fast_result = run_process(
                [
                    str(ffmpeg),
                    "-hide_banner",
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(list_path),
                    "-c",
                    "copy",
                    str(output_path),
                ]
            )

            if fast_result.returncode != 0:
                self.after(0, self.concat_status.set, "\u65e0\u635f\u62fc\u63a5\u5931\u8d25\uff0c\u6b63\u5728\u91cd\u65b0\u7f16\u7801...")
                encode_result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-f",
                        "concat",
                        "-safe",
                        "0",
                        "-i",
                        str(list_path),
                        "-c:v",
                        "libx264",
                        "-crf",
                        "18",
                        "-preset",
                        "veryfast",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "192k",
                        str(output_path),
                    ]
                )
                if encode_result.returncode != 0:
                    raise RuntimeError((encode_result.stderr or "\u62fc\u63a5\u5931\u8d25\u3002").strip())

            if not output_path.exists():
                raise RuntimeError("\u62fc\u63a5\u5931\u8d25\uff0c\u6ca1\u6709\u751f\u6210\u8f93\u51fa\u6587\u4ef6\u3002")
            self.after(0, self.concat_done, output_path)
        except Exception as error:
            self.after(0, self.operation_failed, "\u89c6\u9891\u62fc\u63a5\u9519\u8bef", str(error), self.concat_status)
        finally:
            if list_path is not None:
                list_path.unlink(missing_ok=True)

    def start_audio_video_join(self) -> None:
        if self.is_busy:
            return

        try:
            self.ensure_ffmpeg()
            self.ensure_ffprobe()
            folder = Path(self.join_folder.get()).expanduser().resolve()
            if not folder.is_dir():
                raise ValueError("\u8bf7\u9009\u62e9\u6709\u6548\u7684\u6587\u4ef6\u5939\u3002")
            tolerance = int(self.join_tolerance.get())
            if tolerance < 0:
                raise ValueError("\u5141\u8bb8\u8bef\u5dee\u5fc5\u987b\u5927\u4e8e\u7b49\u4e8e 0\u3002")
            output_dir_name = validate_output_name(self.join_output_dir.get()).removesuffix(".mp4")
            prefix = validate_output_name(self.join_prefix.get()).removesuffix(".mp4")
            delete_source = self.join_delete_source.get()
        except ValueError as error:
            messagebox.showerror("\u97f3\u89c6\u5408\u6210\u9519\u8bef", str(error), parent=self)
            return

        if delete_source:
            confirmed = messagebox.askyesno(
                "\u786e\u8ba4\u5220\u9664\u6e90\u6587\u4ef6",
                "\u5df2\u52fe\u9009\u201c\u6210\u529f\u540e\u5220\u9664\u6e90\u6587\u4ef6\u201d\u3002\n\n"
                "\u5408\u6210\u6210\u529f\u540e\uff0c\u5df2\u5339\u914d\u7684\u89c6\u9891\u548c\u97f3\u9891\u6e90\u6587\u4ef6\u4f1a\u88ab\u5220\u9664\u3002\u786e\u5b9a\u7ee7\u7eed\u5417\uff1f",
                parent=self,
            )
            if not confirmed:
                self.join_status.set("\u5df2\u53d6\u6d88")
                return

        self.clear_join_log()
        self.start_busy(self.join_progress)
        self.join_status.set("\u6b63\u5728\u626b\u63cf\u5a92\u4f53\u6587\u4ef6...")
        threading.Thread(
            target=self.audio_video_join_worker,
            args=(folder, tolerance, output_dir_name, prefix, delete_source),
            daemon=True,
        ).start()

    def audio_video_join_worker(
        self,
        folder: Path,
        tolerance: int,
        output_dir_name: str,
        prefix: str,
        delete_source: bool,
    ) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            self.after(0, self.log_join, f"[1/3] Scan: {folder}")
            self.after(0, self.log_join, f"ffmpeg: {ffmpeg}")
            self.after(0, self.log_join, f"ffprobe: {require_media_tool(FFPROBE, 'ffprobe')}")
            media_files = sorted(
                [path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in JOIN_SCAN_EXTENSIONS],
                key=lambda path: path.name.lower(),
            )

            videos: list[MediaInfo] = []
            audios: list[MediaInfo] = []
            for path in media_files:
                info = probe_media(path)
                if info is None:
                    continue
                if info.has_video:
                    videos.append(info)
                    self.after(0, self.log_join, f"[V] {path.name}  {info.duration:.0f}s")
                elif info.has_audio:
                    audios.append(info)
                    self.after(0, self.log_join, f"[A] {path.name}  {info.duration:.0f}s")

            self.after(0, self.log_join, f"Found {len(videos)} video file(s), {len(audios)} audio file(s).")
            if not videos:
                raise RuntimeError("\u6ca1\u6709\u627e\u5230\u89c6\u9891\u6587\u4ef6\u3002")
            if not audios:
                raise RuntimeError("\u6ca1\u6709\u627e\u5230\u97f3\u9891\u6587\u4ef6\u3002")

            output_dir = folder / output_dir_name
            output_dir.mkdir(exist_ok=True)
            next_index = self.next_output_index(output_dir, prefix)

            used_audio: set[Path] = set()
            merged_count = 0
            skipped_count = 0

            self.after(0, self.join_status.set, "\u6b63\u5728\u6309\u65f6\u957f\u5339\u914d...")
            self.after(0, self.log_join, f"[2/3] Match by nearest duration, tolerance: {tolerance}s")

            for video in videos:
                available_audio = [audio for audio in audios if audio.path not in used_audio]
                best_audio = min(available_audio, key=lambda audio: abs(video.duration - audio.duration), default=None)

                if best_audio is None:
                    skipped_count += 1
                    self.after(0, self.log_join, f"[SKIP] {video.path.name} has no available audio file.")
                    continue

                diff = abs(video.duration - best_audio.duration)
                if diff > tolerance:
                    skipped_count += 1
                    self.after(0, self.log_join, f"[SKIP] {video.path.name} closest diff: {diff:.0f}s.")
                    continue

                used_audio.add(best_audio.path)
                output_path, next_index = self.make_numbered_output(output_dir, prefix, next_index)
                self.after(0, self.join_status.set, "\u6b63\u5728\u5408\u6210\u5339\u914d\u6587\u4ef6...")
                self.after(0, self.log_join, f"[3/3] {video.path.name} + {best_audio.path.name} -> {output_path.name}  diff={diff:.0f}s")

                result = run_process(
                    [
                        str(ffmpeg),
                        "-n",
                        "-i",
                        str(video.path),
                        "-i",
                        str(best_audio.path),
                        "-map",
                        "0:v:0",
                        "-map",
                        "1:a:0",
                        "-c",
                        "copy",
                        "-shortest",
                        "-movflags",
                        "+faststart",
                        str(output_path),
                    ]
                )

                if result.returncode == 0 and output_path.exists():
                    merged_count += 1
                    self.after(0, self.log_join, f"[OK] {output_path}")
                    if delete_source:
                        video.path.unlink(missing_ok=True)
                        best_audio.path.unlink(missing_ok=True)
                        self.after(0, self.log_join, "[CLEAN] Deleted source video and audio files.")
                else:
                    skipped_count += 1
                    self.after(0, self.log_join, f"[FAIL] {video.path.name}: {(result.stderr or '').strip()}")

            self.after(0, self.join_done, merged_count, skipped_count, output_dir)
        except Exception as error:
            self.after(0, self.operation_failed, "\u97f3\u89c6\u5408\u6210\u9519\u8bef", str(error), self.join_status)

    def ensure_ffmpeg(self) -> None:
        if FFMPEG is None:
            raise ValueError(
                "\u627e\u4e0d\u5230 ffmpeg\u3002\n"
                f"\u8bf7\u5c06 ffmpeg \u653e\u5230 {DEFAULT_FFMPEG.parent}\uff0c"
                "\u6216\u6dfb\u52a0\u5230 PATH\uff0c\u4e5f\u53ef\u4ee5\u8bbe\u7f6e VIDEO_X_FFMPEG \u73af\u5883\u53d8\u91cf\u3002"
            )

    def ensure_ffprobe(self) -> None:
        if FFPROBE is None:
            raise ValueError(
                "\u627e\u4e0d\u5230 ffprobe\u3002\n"
                f"\u8bf7\u5c06 ffprobe \u653e\u5230 {DEFAULT_FFPROBE.parent}\uff0c"
                "\u6216\u6dfb\u52a0\u5230 PATH\uff0c\u4e5f\u53ef\u4ee5\u8bbe\u7f6e VIDEO_X_FFPROBE \u73af\u5883\u53d8\u91cf\u3002"
            )

    def ensure_metaflac(self) -> None:
        if METAFLAC is None:
            raise ValueError(
                "\u627e\u4e0d\u5230 metaflac\u3002\n"
                f"\u8bf7\u5c06 metaflac \u653e\u5230 {DEFAULT_METAFLAC.parent}\uff0c"
                "\u6216\u6dfb\u52a0\u5230 PATH\uff0c\u4e5f\u53ef\u4ee5\u8bbe\u7f6e VIDEO_X_METAFLAC \u73af\u5883\u53d8\u91cf\u3002"
            )

    def start_busy(self, progress: tk.Canvas | None = None) -> None:
        self.is_busy = True
        self.set_controls_enabled(False)
        if progress is not None:
            self.start_movie_progress(progress)

    def stop_busy(self, complete_progress: tk.Canvas | None = None) -> None:
        self.is_busy = False
        self.set_controls_enabled(True)
        self.set_cleanup_stop_enabled(False)
        for progress_name in (
            "concat_progress",
            "join_progress",
            "cover_progress",
            "mp3_wav_progress",
            "cleanup_progress",
            "clip_progress",
            "audio_extract_progress",
            "gif_progress",
        ):
            progress = getattr(self, progress_name, None)
            if progress is not None:
                self.stop_movie_progress(progress, complete=progress is complete_progress)

    def concat_done(self, output_path: Path) -> None:
        self.stop_busy(self.concat_progress)
        self.concat_status.set(f"\u5b8c\u6210: {output_path}")
        messagebox.showinfo("\u89c6\u9891\u62fc\u63a5", f"\u5b8c\u6210:\n{output_path}", parent=self)

    def join_done(self, merged_count: int, skipped_count: int, output_dir: Path) -> None:
        self.stop_busy(self.join_progress)
        self.join_status.set(f"\u5b8c\u6210\u3002\u5408\u6210: {merged_count}\uff0c\u8df3\u8fc7/\u5931\u8d25: {skipped_count}\u3002")
        self.log_join(f"Done. Merged: {merged_count}, skipped/failed: {skipped_count}.")
        self.log_join(f"Output folder: {output_dir}")
        messagebox.showinfo(
            "\u97f3\u89c6\u5408\u6210",
            f"\u5b8c\u6210\u3002\n\u5408\u6210: {merged_count}\n\u8df3\u8fc7/\u5931\u8d25: {skipped_count}\n\u8f93\u51fa\u6587\u4ef6\u5939:\n{output_dir}",
            parent=self,
        )

    def cover_done(self, changed_count: int, failed_count: int, map_path: Path) -> None:
        self.stop_busy(self.cover_progress)
        self.cover_status.set(f"\u5b8c\u6210\u3002\u66f4\u6362: {changed_count}\uff0c\u5931\u8d25: {failed_count}\u3002")
        self.log_cover(f"Done. Changed: {changed_count}, failed: {failed_count}.")
        self.log_cover(f"Cover map: {map_path}")
        messagebox.showinfo(
            "FLAC\u5c01\u9762",
            f"\u5b8c\u6210\u3002\n\u66f4\u6362: {changed_count}\n\u5931\u8d25: {failed_count}\n\u6620\u5c04\u8868:\n{map_path}",
            parent=self,
        )

    def mp3_wav_done(self, converted_count: int, failed_count: int, output_dir: Path) -> None:
        self.stop_busy(self.mp3_wav_progress)
        self.mp3_wav_status.set(f"\u5b8c\u6210\u3002\u8f6c\u6362: {converted_count}\uff0c\u5931\u8d25: {failed_count}\u3002")
        self.log_mp3_wav(f"Done. Converted: {converted_count}, failed: {failed_count}.")
        self.log_mp3_wav(f"Output folder: {output_dir}")
        messagebox.showinfo(
            "\u97f3\u9891\u8f6cWAV",
            f"\u5b8c\u6210\u3002\n\u8f6c\u6362: {converted_count}\n\u5931\u8d25: {failed_count}\n\u8f93\u51fa\u6587\u4ef6\u5939:\n{output_dir}",
            parent=self,
        )

    def cleanup_delete_done(self, deleted_count: int, failed_count: int, folders: list[Path]) -> None:
        self.stop_busy(self.cleanup_progress)
        self.cleanup_status.set(f"\u5b8c\u6210\u3002\u5220\u9664: {deleted_count}\uff0c\u5931\u8d25: {failed_count}\u3002")
        self.log_cleanup(f"Done. Deleted: {deleted_count}, failed: {failed_count}.")
        messagebox.showinfo(
            "\u6587\u4ef6\u6e05\u7406",
            f"\u5b8c\u6210\u3002\n\u5220\u9664: {deleted_count}\n\u5931\u8d25: {failed_count}\n\u76ee\u6807\u6587\u4ef6\u5939:\n"
            + "\n".join(str(folder) for folder in folders),
            parent=self,
        )

    def clip_done(self, output_path: Path) -> None:
        self.stop_busy(self.clip_progress)
        self.clip_status.set(f"\u5b8c\u6210: {output_path}")
        self.log_clip(f"Done. Output: {output_path}")
        messagebox.showinfo("\u89c6\u9891\u622a\u53d6", f"\u5b8c\u6210:\n{output_path}", parent=self)

    def clip_delete_done(self, output_path: Path) -> None:
        self.stop_busy(self.clip_progress)
        self.clip_status.set(f"\u5b8c\u6210: {output_path}")
        self.log_clip(f"Done. Output: {output_path}")
        messagebox.showinfo("\u5220\u9664\u6bb5\u843d", f"\u5b8c\u6210:\n{output_path}", parent=self)

    def audio_extract_done(self, extracted_count: int, failed_count: int, output_dir: Path) -> None:
        self.stop_busy(self.audio_extract_progress)
        self.audio_extract_status.set(f"\u5b8c\u6210\u3002\u5206\u79bb: {extracted_count}\uff0c\u5931\u8d25: {failed_count}\u3002")
        self.log_audio_extract(f"Done. Extracted: {extracted_count}, failed: {failed_count}.")
        self.log_audio_extract(f"Output folder: {output_dir}")
        messagebox.showinfo(
            "\u97f3\u89c6\u5206\u79bb",
            f"\u5b8c\u6210\u3002\n\u5206\u79bb: {extracted_count}\n\u5931\u8d25: {failed_count}\n\u8f93\u51fa\u6587\u4ef6\u5939:\n{output_dir}",
            parent=self,
        )

    def gif_done(self, converted_count: int, failed_count: int, output_dir: Path) -> None:
        self.stop_busy(self.gif_progress)
        self.gif_stop_event.clear()
        self.gif_resume_state = None
        self.set_gif_stop_button_state("idle")
        self.gif_status.set(f"\u5b8c\u6210\u3002\u8f6c\u6362: {converted_count}\uff0c\u5931\u8d25: {failed_count}\u3002")
        self.log_gif(f"Done. Converted: {converted_count}, failed: {failed_count}.")
        self.log_gif(f"Output folder: {output_dir}")
        messagebox.showinfo(
            "\u89c6\u9891\u8f6cGIF",
            f"\u5b8c\u6210\u3002\n\u8f6c\u6362: {converted_count}\n\u5931\u8d25: {failed_count}\n\u8f93\u51fa\u6587\u4ef6\u5939:\n{output_dir}",
            parent=self,
        )

    def gif_stopped(
        self,
        files: list[Path],
        output_dir: Path,
        overwrite: bool,
        next_index: int,
        converted_count: int,
        failed_count: int,
        used_outputs: set[Path],
    ) -> None:
        self.stop_busy(self.gif_progress)
        self.gif_stop_event.clear()
        self.gif_resume_state = (files, output_dir, overwrite, next_index, converted_count, failed_count, used_outputs)
        self.set_gif_stop_button_state("stopped")
        remaining_count = max(0, len(files) - next_index)
        self.gif_status.set(
            f"\u5df2\u4e2d\u505c\u3002\u5df2\u8f6c\u6362 {converted_count}\uff0c\u5931\u8d25 {failed_count}\uff0c\u5269\u4f59 {remaining_count}\u3002"
        )
        self.log_gif(f"Stopped after current video. Remaining: {remaining_count}.")

    def gif_failed(self, message: str) -> None:
        self.gif_stop_event.clear()
        self.gif_resume_state = None
        self.set_gif_stop_button_state("idle")
        self.operation_failed("\u89c6\u9891\u8f6cGIF\u9519\u8bef", message, self.gif_status)

    def _build_clip_page(self, root: tk.Frame) -> None:
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        main = tk.Frame(root, bg=PANEL)
        main.grid(row=0, column=0, sticky="nsew", padx=self.s(14), pady=self.s(14))
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        settings = self.make_group(main, "\u6e90\u89c6\u9891\u4e0e\u8f93\u51fa")
        settings.grid(row=0, column=0, sticky="ew")
        settings.columnconfigure(0, weight=2)
        settings.columnconfigure(1, weight=5)

        self.clip_drop_box = self.make_drop_box(settings, "\u5c06\u5355\u4e2a\u89c6\u9891\u6216\u6587\u4ef6\u5939\u62d6\u5230\u8fd9\u91cc", self._on_clip_drop, height=3)
        self.clip_drop_box.grid(row=0, column=0, sticky="nsew", padx=(0, self.s(14)), pady=(0, self.s(8)), ipady=self.s(4))

        output_panel = tk.Frame(settings, bg=PANEL)
        output_panel.grid(row=0, column=1, sticky="nsew", pady=(0, self.s(8)))
        output_panel.columnconfigure(1, weight=1)
        tk.Label(output_panel, text="\u6e90\u89c6\u9891\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
            pady=(0, self.s(8)),
        )
        self.clip_source_entry = self.make_field(output_panel, self.clip_source, width=ENTRY_WIDTH_PATH)
        self.clip_source_entry.grid(row=0, column=1, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        self.clip_source_browse = self.make_button(output_panel, "\u9009\u62e9", self.browse_clip_source, BROWN)
        self.clip_source_browse.grid(row=0, column=2, sticky="w", padx=(self.s(8), 0), pady=(0, self.s(8)))

        tk.Label(output_panel, text="\u8f93\u51fa\u6587\u4ef6\u5939\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
            pady=(0, self.s(8)),
        )
        self.clip_output_dir_entry = self.make_field(output_panel, self.clip_output_dir, width=ENTRY_WIDTH_PATH)
        self.clip_output_dir_entry.grid(row=1, column=1, sticky="ew", pady=(0, self.s(8)), ipady=self.s(4))
        self.clip_output_browse = self.make_button(output_panel, "\u9009\u62e9", self.browse_clip_output_folder, BROWN)
        self.clip_output_browse.grid(row=1, column=2, sticky="w", padx=(self.s(8), 0), pady=(0, self.s(8)))

        tk.Label(output_panel, text="\u8f93\u51fa\u540d\u79f0\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10)).grid(
            row=2,
            column=0,
            sticky="w",
            padx=(0, self.s(8)),
        )
        self.clip_output_name_entry = self.make_field(output_panel, self.clip_output_name, width=ENTRY_WIDTH_OUTPUT)
        self.clip_output_name_entry.grid(row=2, column=1, columnspan=2, sticky="ew", ipady=self.s(4))

        editor = tk.Frame(main, bg=PANEL)
        editor.grid(row=1, column=0, sticky="nsew", pady=(self.s(12), 0))
        editor.columnconfigure(0, weight=3)
        editor.columnconfigure(1, weight=2)
        editor.rowconfigure(1, weight=1)

        timeline_group = self.make_group(editor, "\u89c6\u9891\u5e27\u6761")
        timeline_group.grid(row=0, column=0, columnspan=2, sticky="ew")
        timeline_group.columnconfigure(0, weight=1)

        timeline_tools = tk.Frame(timeline_group, bg=PANEL)
        timeline_tools.grid(row=0, column=0, sticky="ew", pady=(0, self.s(8)))
        timeline_tools.columnconfigure(7, weight=1)
        tk.Label(timeline_tools, text="\u65f6\u95f4\u7ebf(s)\uff1a", bg=PANEL, fg=TEXT, font=self.body_font(10, "bold")).grid(
            row=0,
            column=0,
            padx=(0, self.s(4)),
        )
        self.clip_marker_entry = self.make_field(timeline_tools, self.clip_marker_time, width=10)
        self.clip_marker_entry.grid(row=0, column=1, sticky="w", padx=(0, self.s(8)), ipady=self.s(5))
        self.clip_add_marker_button = self.make_button(timeline_tools, "\u6dfb\u52a0\u7ebf", self.add_clip_marker_from_entry, BROWN, min_width=88)
        self.clip_add_marker_button.grid(row=0, column=2, padx=(0, self.s(8)), sticky="w")
        self.clip_move_left_button = self.make_button(timeline_tools, "\u5de6\u79fb", lambda: self.move_selected_clip_marker(-0.1), GREEN, min_width=78)
        self.clip_move_left_button.grid(row=0, column=3, padx=(0, self.s(6)), sticky="w")
        self.clip_move_right_button = self.make_button(timeline_tools, "\u53f3\u79fb", lambda: self.move_selected_clip_marker(0.1), GREEN, min_width=78)
        self.clip_move_right_button.grid(row=0, column=4, padx=(0, self.s(8)), sticky="w")
        self.clip_remove_marker_button = self.make_button(timeline_tools, "\u5220\u7ebf", self.remove_selected_clip_marker, RED, min_width=78)
        self.clip_remove_marker_button.grid(row=0, column=5, padx=(0, self.s(10)), sticky="w")
        self.clip_apply_button = self.make_button(timeline_tools, "\u6267\u884c\u6240\u9009\u6bb5", self.start_clip_apply_selected, BLUE, min_width=PRIMARY_ACTION_WIDTH)
        self.clip_apply_button.grid(row=0, column=6, sticky="w")

        self.clip_timeline_canvas = tk.Canvas(timeline_group, height=self.s(210), bg="#f5f2ec", highlightthickness=1, highlightbackground=LINE, bd=0)
        self.clip_timeline_canvas.grid(row=1, column=0, sticky="ew")
        self.clip_timeline_canvas.bind("<Configure>", lambda _event: self.draw_clip_timeline())
        self.clip_timeline_canvas.bind("<Button-1>", self.on_clip_timeline_press)
        self.clip_timeline_canvas.bind("<B1-Motion>", self.on_clip_timeline_drag)
        self.clip_timeline_canvas.bind("<ButtonRelease-1>", self.on_clip_timeline_release)

        segment_area = self.make_group(editor, "\u7247\u6bb5\u9009\u62e9")
        segment_area.grid(row=1, column=0, sticky="nsew", padx=(0, self.s(12)), pady=(self.s(12), 0))
        segment_area.columnconfigure(0, weight=1)
        segment_area.rowconfigure(0, weight=1)
        self.clip_segments_frame = tk.Frame(segment_area, bg=PANEL)
        self.clip_segments_frame.grid(row=0, column=0, sticky="nsew")

        preview_group = self.make_group(editor, "\u5f53\u524d\u65f6\u95f4\u7ebf\u9884\u89c8")
        preview_group.grid(row=1, column=1, sticky="nsew", pady=(self.s(12), 0))
        preview_group.columnconfigure(0, weight=1)
        preview_group.rowconfigure(1, weight=1)
        self.clip_marker_preview_label = tk.Label(preview_group, text="\u5c1a\u672a\u9884\u89c8", bg="#f5f2ec", fg=MUTED, relief="solid", bd=1, anchor="center", font=self.body_font(10))
        self.clip_marker_preview_label.grid(row=1, column=0, sticky="nsew")
        self.clip_preview_info = tk.Label(preview_group, text="\u9009\u4e2d\u4e00\u6761\u65f6\u95f4\u7ebf\u540e\u9884\u89c8", bg=PANEL, fg=MUTED, anchor="w", justify="left", font=self.body_font(9))
        self.clip_preview_info.grid(row=2, column=0, sticky="ew", pady=(self.s(8), 0))

        footer = tk.Frame(root, bg=PANEL)
        footer.grid(row=1, column=0, sticky="ew", padx=self.s(14), pady=(0, self.s(12)))
        footer.columnconfigure(0, weight=1)
        self.clip_status_label = tk.Label(footer, textvariable=self.clip_status, bg=PANEL, fg=MUTED, anchor="w", justify="left", font=self.body_font(9))
        self.clip_status_label.grid(row=0, column=0, sticky="ew")

        self.busy_controls.extend(
            [
                self.clip_marker_entry,
                self.clip_add_marker_button,
                self.clip_move_left_button,
                self.clip_move_right_button,
                self.clip_remove_marker_button,
                self.clip_apply_button,
                self.clip_drop_box,
                self.clip_source_entry,
                self.clip_source_browse,
                self.clip_output_dir_entry,
                self.clip_output_browse,
                self.clip_output_name_entry,
            ]
        )
        self.refresh_clip_segments()
        self.draw_clip_timeline()

    @staticmethod
    def format_clip_time(value: float) -> str:
        value = max(0.0, value)
        minutes, seconds = divmod(value, 60)
        hours, minutes = divmod(int(minutes), 60)
        if hours:
            return f"{hours:d}:{minutes:02d}:{seconds:05.2f}"
        return f"{minutes:02d}:{seconds:05.2f}"

    def clip_timeline_bounds(self) -> tuple[int, int, int, int]:
        width = max(1, self.clip_timeline_canvas.winfo_width())
        height = max(1, self.clip_timeline_canvas.winfo_height())
        return self.s(18), self.s(32), width - self.s(18), height - self.s(34)

    def clip_time_to_x(self, value: float) -> float:
        x0, _y0, x1, _y1 = self.clip_timeline_bounds()
        if self.clip_duration_seconds <= 0:
            return x0
        return x0 + (x1 - x0) * max(0.0, min(self.clip_duration_seconds, value)) / self.clip_duration_seconds

    def clip_x_to_time(self, x: float) -> float:
        x0, _y0, x1, _y1 = self.clip_timeline_bounds()
        if self.clip_duration_seconds <= 0 or x1 <= x0:
            return 0.0
        ratio = max(0.0, min(1.0, (x - x0) / (x1 - x0)))
        return ratio * self.clip_duration_seconds

    def clip_boundaries(self) -> list[float]:
        markers = sorted(marker for marker in self.clip_markers if 0 < marker < self.clip_duration_seconds)
        if self.clip_duration_seconds <= 0:
            return [0.0, 0.0]
        return [0.0, *markers, self.clip_duration_seconds]

    def clip_segments(self) -> list[tuple[float, float]]:
        boundaries = self.clip_boundaries()
        return [(boundaries[index], boundaries[index + 1]) for index in range(len(boundaries) - 1) if boundaries[index + 1] - boundaries[index] > 0.01]

    def draw_clip_timeline(self) -> None:
        if not hasattr(self, "clip_timeline_canvas"):
            return
        canvas = self.clip_timeline_canvas
        canvas.delete("all")
        x0, y0, x1, y1 = self.clip_timeline_bounds()
        canvas.create_rectangle(x0, y0, x1, y1, fill="#ede8dc", outline="#9aa28f")
        if self.clip_duration_seconds <= 0:
            canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="\u5148\u9009\u62e9\u89c6\u9891\uff0c\u7136\u540e\u751f\u6210\u5e27\u6761", fill=MUTED, font=self.body_font(11, "bold"))
            return

        segments = self.clip_segments()
        for index, (start, end) in enumerate(segments):
            sx = self.clip_time_to_x(start)
            ex = self.clip_time_to_x(end)
            fill = "#e7eadf" if index % 2 == 0 else "#ddd8ca"
            canvas.create_rectangle(sx, y0, ex, y1, fill=fill, outline="")
            canvas.create_text((sx + ex) / 2, y0 + self.s(14), text=f"{index + 1}", fill=MUTED, font=self.body_font(9, "bold"))

        if self.clip_timeline_images:
            count = len(self.clip_timeline_images)
            slot_width = (x1 - x0) / max(1, count)
            for index, image in enumerate(self.clip_timeline_images):
                image_x = x0 + slot_width * (index + 0.5)
                canvas.create_image(image_x, (y0 + y1) / 2, image=image)

        canvas.create_line(x0, y1 + self.s(8), x1, y1 + self.s(8), fill="#9a8c7d", width=2)
        canvas.create_text(x0, y1 + self.s(20), text="0", fill=MUTED, anchor="w", font=self.body_font(8))
        canvas.create_text(x1, y1 + self.s(20), text=self.format_clip_time(self.clip_duration_seconds), fill=MUTED, anchor="e", font=self.body_font(8))

        for index, marker in enumerate(sorted(self.clip_markers)):
            mx = self.clip_time_to_x(marker)
            selected = index == self.clip_selected_marker_index
            color = RED if index == self.clip_selected_marker_index else "#2f4f62"
            canvas.create_line(mx, y0 - self.s(8), mx, y1 + self.s(12), fill=color, width=3)
            cy = y0 - self.s(8)
            radius = self.s(8)
            canvas.create_polygon(
                mx,
                cy - radius,
                mx + radius,
                cy,
                mx,
                cy + radius,
                mx - radius,
                cy,
                fill=color if selected else "#f5f2ec",
                outline=color,
                width=2,
            )
            canvas.create_text(mx, y1 + self.s(22), text=self.format_clip_time(marker), fill=color, font=self.body_font(8))

    def refresh_clip_segments(self) -> None:
        if not hasattr(self, "clip_segments_frame"):
            return
        for child in self.clip_segments_frame.winfo_children():
            child.destroy()
        self.clip_segment_extract_vars = []
        self.clip_segment_delete_vars = []
        self.clip_segment_action_canvases = []

        segments = self.clip_segments()
        if not segments:
            tk.Label(self.clip_segments_frame, text="\u6682\u65e0\u6bb5\u843d", bg=PANEL, fg=MUTED, font=self.body_font(10)).grid(row=0, column=0, sticky="w")
            return

        for index, (start, end) in enumerate(segments):
            extract_var = BooleanVar(value=False)
            delete_var = BooleanVar(value=False)
            self.clip_segment_extract_vars.append(extract_var)
            self.clip_segment_delete_vars.append(delete_var)
            row = tk.Frame(self.clip_segments_frame, bg=PANEL)
            row.grid(row=index, column=0, sticky="ew", pady=(0, self.s(6)))
            row.columnconfigure(0, weight=1)
            label = tk.Label(
                row,
                text=f"\u6bb5 {index + 1:02d}    {self.format_clip_time(start)}  -  {self.format_clip_time(end)}",
                bg="#f5f2ec",
                fg=TEXT,
                relief="solid",
                bd=1,
                anchor="w",
                padx=self.s(8),
                font=self.body_font(9),
            )
            label.grid(row=0, column=0, sticky="ew", padx=(0, self.s(8)))
            label.bind("<Button-1>", lambda _event, i=index: self.select_clip_segment(i))
            button_size = self.s(40)
            action_canvas = tk.Canvas(row, width=button_size, height=button_size, bg=PANEL, highlightthickness=0, bd=0, cursor="hand2")
            action_canvas.grid(row=0, column=1)
            action_canvas.bind("<Button-1>", lambda _event, i=index: self.toggle_clip_segment_action(i))
            self.clip_segment_action_canvases.append(action_canvas)
            self.draw_clip_action_button(action_canvas, "none")

    def draw_clip_action_button(self, canvas: tk.Canvas, action: str) -> None:
        canvas.delete("all")
        size = int(float(canvas.cget("width")))
        pad = self.s(4)
        fill = "#6f8e73" if action == "extract" else "#a65e58" if action == "delete" else "#f5f2ec"
        outline = fill if action in {"extract", "delete"} else "#9aa28f"
        icon = "#fffaf0" if action in {"extract", "delete"} else "#6c715f"
        canvas.create_rectangle(pad, pad, size - pad, size - pad, fill=fill, outline=outline, width=2)
        if action == "extract":
            canvas.create_line(
                self.s(12),
                self.s(22),
                self.s(18),
                self.s(28),
                self.s(30),
                self.s(13),
                fill=icon,
                width=3,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )
        elif action == "delete":
            canvas.create_line(self.s(13), self.s(13), self.s(29), self.s(29), fill=icon, width=3, capstyle=tk.ROUND)
            canvas.create_line(self.s(29), self.s(13), self.s(13), self.s(29), fill=icon, width=3, capstyle=tk.ROUND)

    def clip_segment_action(self, index: int) -> str:
        if self.clip_segment_extract_vars[index].get():
            return "extract"
        if self.clip_segment_delete_vars[index].get():
            return "delete"
        return "none"

    def toggle_clip_segment_action(self, index: int) -> None:
        if not (0 <= index < len(self.clip_segment_extract_vars)) or not (0 <= index < len(self.clip_segment_delete_vars)):
            return
        current_action = self.clip_segment_action(index)
        next_action = "extract" if current_action == "none" else "delete" if current_action == "extract" else "none"
        self.clip_segment_extract_vars[index].set(next_action == "extract")
        self.clip_segment_delete_vars[index].set(next_action == "delete")
        if index < len(getattr(self, "clip_segment_action_canvases", [])):
            self.draw_clip_action_button(self.clip_segment_action_canvases[index], next_action)
        label = "\u622a\u53d6" if next_action == "extract" else "\u5220\u9664" if next_action == "delete" else "\u672a\u9009"
        self.clip_status.set(f"\u6bb5 {index + 1:02d}: {label}")

    def select_clip_segment(self, index: int) -> None:
        segments = self.clip_segments()
        if not (0 <= index < len(segments)):
            return
        start, end = segments[index]
        self.clip_start.set(format_ffmpeg_seconds(start))
        self.clip_end.set(format_ffmpeg_seconds(end))
        self.clip_marker_time.set(format_ffmpeg_seconds(start))
        self.clip_status.set(f"\u5df2\u9009\u4e2d\u6bb5 {index + 1}: {self.format_clip_time(start)} - {self.format_clip_time(end)}")

    def nearest_clip_marker_index(self, x: float) -> int | None:
        if not self.clip_markers:
            return None
        distances = [(abs(self.clip_time_to_x(marker) - x), index) for index, marker in enumerate(sorted(self.clip_markers))]
        distance, index = min(distances)
        return index if distance <= self.s(14) else None

    def on_clip_timeline_press(self, event) -> None:
        index = self.nearest_clip_marker_index(event.x)
        self.clip_selected_marker_index = index
        if index is not None:
            marker = sorted(self.clip_markers)[index]
            self.clip_marker_time.set(format_ffmpeg_seconds(marker))
            self.schedule_clip_marker_preview(120)
        self.draw_clip_timeline()

    def on_clip_timeline_drag(self, event) -> None:
        if self.clip_selected_marker_index is None or self.clip_duration_seconds <= 0:
            return
        markers = sorted(self.clip_markers)
        index = self.clip_selected_marker_index
        if not (0 <= index < len(markers)):
            return
        min_gap = min(0.05, max(0.001, self.clip_duration_seconds / 1000))
        left_limit = markers[index - 1] + min_gap if index > 0 else min_gap
        right_limit = markers[index + 1] - min_gap if index < len(markers) - 1 else self.clip_duration_seconds - min_gap
        new_time = max(left_limit, min(right_limit, self.clip_x_to_time(event.x)))
        markers[index] = new_time
        self.clip_markers = markers
        self.clip_marker_time.set(format_ffmpeg_seconds(new_time))
        self.draw_clip_timeline()
        self.schedule_clip_marker_preview(420)

    def on_clip_timeline_release(self, _event) -> None:
        self.refresh_clip_segments()
        self.schedule_clip_marker_preview(80)

    def add_clip_marker_from_entry(self) -> None:
        if self.clip_duration_seconds <= 0:
            messagebox.showerror("\u6dfb\u52a0\u65f6\u95f4\u7ebf", "\u8bf7\u5148\u9009\u62e9\u89c6\u9891\u3002", parent=self)
            return
        try:
            marker = parse_time_to_seconds(self.clip_marker_time.get())
        except ValueError as error:
            messagebox.showerror("\u6dfb\u52a0\u65f6\u95f4\u7ebf", str(error), parent=self)
            return
        if marker <= 0 or marker >= self.clip_duration_seconds:
            messagebox.showerror("\u6dfb\u52a0\u65f6\u95f4\u7ebf", "\u65f6\u95f4\u7ebf\u5fc5\u987b\u5728\u89c6\u9891\u8d77\u70b9\u548c\u7ec8\u70b9\u4e4b\u95f4\u3002", parent=self)
            return
        self.clip_markers.append(marker)
        self.clip_markers = sorted(set(round(value, 3) for value in self.clip_markers))
        self.clip_selected_marker_index = self.clip_markers.index(round(marker, 3))
        self.refresh_clip_segments()
        self.draw_clip_timeline()
        self.clip_status.set(f"\u5df2\u6dfb\u52a0\u65f6\u95f4\u7ebf: {self.format_clip_time(marker)}")
        self.schedule_clip_marker_preview(80)

    def move_selected_clip_marker(self, offset: float) -> None:
        if self.clip_selected_marker_index is None or not self.clip_markers:
            self.clip_status.set("\u8bf7\u5148\u5728\u5e27\u6761\u4e0a\u9009\u4e2d\u4e00\u6761\u65f6\u95f4\u7ebf")
            return
        markers = sorted(self.clip_markers)
        index = self.clip_selected_marker_index
        if not (0 <= index < len(markers)):
            return
        markers[index] = max(0.01, min(self.clip_duration_seconds - 0.01, markers[index] + offset))
        markers = sorted(set(round(value, 3) for value in markers if 0 < value < self.clip_duration_seconds))
        self.clip_markers = markers
        self.clip_selected_marker_index = min(index, len(markers) - 1) if markers else None
        if self.clip_selected_marker_index is not None:
            self.clip_marker_time.set(format_ffmpeg_seconds(markers[self.clip_selected_marker_index]))
        self.refresh_clip_segments()
        self.draw_clip_timeline()
        self.schedule_clip_marker_preview(80)

    def remove_selected_clip_marker(self) -> None:
        if self.clip_selected_marker_index is None or not self.clip_markers:
            self.clip_status.set("\u8bf7\u5148\u5728\u5e27\u6761\u4e0a\u9009\u4e2d\u4e00\u6761\u65f6\u95f4\u7ebf")
            return
        markers = sorted(self.clip_markers)
        del markers[self.clip_selected_marker_index]
        self.clip_markers = markers
        self.clip_selected_marker_index = None
        self.refresh_clip_segments()
        self.draw_clip_timeline()
        self.clear_clip_marker_preview()

    def _on_clip_drop(self, event) -> None:
        paths = self.paths_from_drop_event(event)
        for path in paths:
            candidate = Path(path)
            if candidate.is_file() and candidate.suffix.lower() in VIDEO_PROCESS_EXTENSIONS:
                self.set_clip_source(candidate.resolve())
                return
            if candidate.is_dir():
                accepted, _rejected = self.collect_media_drop_paths([candidate], VIDEO_PROCESS_EXTENSIONS)
                if accepted:
                    self.set_clip_source(accepted[0])
                    return
        self.clip_status.set("\u672a\u627e\u5230\u53ef\u7528\u7684\u89c6\u9891\u6587\u4ef6")

    def set_clip_source(self, path: Path) -> None:
        self.clip_source.set(str(path))
        self.clip_drop_box.configure(text=f"{path.name}\n{path.parent}", fg=TEXT)
        if not self.clip_output_dir.get().strip():
            self.clip_output_dir.set(str(path.parent))
        default_prefix = f"{path.stem}.mp4"
        if not self.clip_output_name.get().strip():
            self.clip_output_name.set(default_prefix)
        self.clear_clip_preview()
        self.clip_markers = []
        self.clip_selected_marker_index = None
        try:
            self.ensure_ffprobe()
            info = probe_media(path)
            if info is None or not info.has_video:
                raise ValueError("\u65e0\u6cd5\u8bfb\u53d6\u8be5\u89c6\u9891\u7684\u65f6\u957f\u4fe1\u606f\u3002")
            self.clip_duration_seconds = info.duration
            if self.clip_duration_seconds > 1:
                self.clip_marker_time.set(format_ffmpeg_seconds(min(5, self.clip_duration_seconds / 2)))
            self.clip_status.set(f"\u5df2\u9009\u62e9: {path.name}    \u65f6\u957f {self.format_clip_time(self.clip_duration_seconds)}")
        except Exception as error:
            self.clip_duration_seconds = 0.0
            self.clip_status.set(str(error))
        self.refresh_clip_segments()
        self.draw_clip_timeline()
        if self.clip_duration_seconds > 0:
            self.start_clip_frame_strip()

    def clear_clip_marker_preview(self) -> None:
        if self.clip_preview_after_id is not None:
            try:
                self.after_cancel(self.clip_preview_after_id)
            except Exception:
                pass
            self.clip_preview_after_id = None
        self.clip_preview_request_id += 1
        self.clip_preview_images.clear()
        if hasattr(self, "clip_marker_preview_label"):
            self.clip_marker_preview_label.configure(image="", text="\u5c1a\u672a\u9884\u89c8")
            self.clip_preview_info.configure(text="\u9009\u4e2d\u4e00\u6761\u65f6\u95f4\u7ebf\u540e\u9884\u89c8")
        self.cleanup_clip_preview_files()

    def clear_clip_preview(self) -> None:
        self.clear_clip_marker_preview()
        self.clip_timeline_images.clear()

    def clear_clip_log(self) -> None:
        return

    def log_clip(self, message: str) -> None:
        self.clip_status.set(message)

    def browse_clip_source(self) -> None:
        selected = filedialog.askopenfilename(
            title="\u9009\u62e9\u8981\u5904\u7406\u7684\u89c6\u9891",
            filetypes=[("\u89c6\u9891\u6587\u4ef6", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.ts *.m2ts *.mpg *.mpeg"), ("\u6240\u6709\u6587\u4ef6", "*.*")],
        )
        if selected:
            self.set_clip_source(Path(selected).resolve())

    def browse_clip_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="\u9009\u62e9\u8f93\u51fa\u6587\u4ef6\u5939")
        if folder:
            self.clip_output_dir.set(folder)

    def start_clip_frame_strip(self) -> None:
        if self.is_busy:
            return
        try:
            self.ensure_ffmpeg()
            source = Path(self.clip_source.get()).expanduser().resolve()
            if not source.is_file() or self.clip_duration_seconds <= 0:
                raise ValueError("\u8bf7\u5148\u9009\u62e9\u6709\u6548\u7684\u89c6\u9891\u3002")
        except ValueError as error:
            messagebox.showerror("\u751f\u6210\u5e27\u6761", str(error), parent=self)
            return
        self.start_busy()
        self.clip_status.set("\u6b63\u5728\u751f\u6210\u89c6\u9891\u5e27\u6761...")
        threading.Thread(target=self.clip_frame_strip_worker, args=(source, self.clip_duration_seconds), daemon=True).start()

    def clip_frame_strip_worker(self, source: Path, duration: float) -> None:
        files: list[Path] = []
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            frame_count = 10
            for index in range(frame_count):
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                temp_file.close()
                output_path = Path(temp_file.name)
                files.append(output_path)
                seconds = duration * (index + 0.5) / frame_count
                result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-ss",
                        format_ffmpeg_seconds(seconds),
                        "-i",
                        str(source),
                        "-frames:v",
                        "1",
                        "-vf",
                        "scale=150:-2",
                        "-update",
                        "1",
                        str(output_path),
                    ]
                )
                if result.returncode != 0 or not output_path.exists():
                    raise RuntimeError((result.stderr or "\u5e27\u6761\u751f\u6210\u5931\u8d25\u3002").strip())
            self.after(0, self.clip_frame_strip_done, files)
        except Exception as error:
            for path in files:
                path.unlink(missing_ok=True)
            self.after(0, self.operation_failed, "\u751f\u6210\u5e27\u6761\u9519\u8bef", str(error), self.clip_status)

    def clip_frame_strip_done(self, files: list[Path]) -> None:
        try:
            images = [tk.PhotoImage(file=str(path)) for path in files]
        except Exception as error:
            for path in files:
                path.unlink(missing_ok=True)
            self.stop_busy()
            self.clip_status.set("\u5e27\u6761\u751f\u6210\u5931\u8d25")
            messagebox.showerror("\u751f\u6210\u5e27\u6761\u9519\u8bef", str(error), parent=self)
            return
        self.cleanup_clip_preview_files()
        self.clip_preview_files.extend(files)
        self.clip_timeline_images = images
        self.stop_busy()
        self.draw_clip_timeline()
        self.clip_status.set("\u5e27\u6761\u5df2\u751f\u6210\uff0c\u53ef\u6dfb\u52a0\u6216\u62d6\u52a8\u65f6\u95f4\u7ebf")

    def selected_clip_segment_index(self) -> int:
        for index, variable in enumerate([*self.clip_segment_extract_vars, *self.clip_segment_delete_vars]):
            if variable.get():
                return index % max(1, len(self.clip_segments()))
        return 0

    def selected_clip_marker_time(self) -> float | None:
        markers = sorted(self.clip_markers)
        if self.clip_selected_marker_index is not None and 0 <= self.clip_selected_marker_index < len(markers):
            return markers[self.clip_selected_marker_index]
        if not markers:
            return None
        try:
            marker = parse_time_to_seconds(self.clip_marker_time.get())
        except ValueError:
            marker = markers[0]
        closest = min(markers, key=lambda value: abs(value - marker))
        self.clip_selected_marker_index = markers.index(closest)
        self.clip_marker_time.set(format_ffmpeg_seconds(closest))
        self.draw_clip_timeline()
        return closest

    def schedule_clip_marker_preview(self, delay_ms: int = 260) -> None:
        if not hasattr(self, "clip_marker_preview_label"):
            return
        if self.clip_preview_after_id is not None:
            try:
                self.after_cancel(self.clip_preview_after_id)
            except Exception:
                pass
        self.clip_preview_after_id = self.after(delay_ms, lambda: self.start_clip_marker_preview(manual=False))

    def start_clip_marker_preview(self, manual: bool = False) -> None:
        self.clip_preview_after_id = None
        if self.is_busy:
            if manual:
                self.clip_status.set("\u5f53\u524d\u4efb\u52a1\u8fd8\u5728\u6267\u884c\uff0c\u7a0d\u540e\u518d\u9884\u89c8\u3002")
            return
        marker_time = self.selected_clip_marker_time()
        if marker_time is None:
            if manual:
                messagebox.showerror("\u9884\u89c8\u65f6\u95f4\u7ebf", "\u8bf7\u5148\u6dfb\u52a0\u6216\u9009\u4e2d\u4e00\u6761\u65f6\u95f4\u7ebf\u3002", parent=self)
            return
        try:
            self.ensure_ffmpeg()
            source = Path(self.clip_source.get()).expanduser().resolve()
            if not source.is_file():
                raise ValueError("\u8bf7\u5148\u9009\u62e9\u89c6\u9891\u3002")
        except ValueError as error:
            if manual:
                messagebox.showerror("\u9884\u89c8\u65f6\u95f4\u7ebf", str(error), parent=self)
            else:
                self.clip_status.set(str(error))
            return
        self.clip_preview_request_id += 1
        request_id = self.clip_preview_request_id
        self.clip_preview_info.configure(text=f"\u6b63\u5728\u9884\u89c8\uff1a{self.format_clip_time(marker_time)}")
        threading.Thread(target=self.clip_marker_preview_worker, args=(request_id, source, marker_time), daemon=True).start()

    def clip_marker_preview_worker(self, request_id: int, source: Path, marker_time: float) -> None:
        output_path = None
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            temp_file.close()
            output_path = Path(temp_file.name)
            result = run_process(
                [
                    str(ffmpeg),
                    "-hide_banner",
                    "-y",
                    "-ss",
                    format_ffmpeg_seconds(marker_time),
                    "-i",
                    str(source),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=520:-2",
                    "-update",
                    "1",
                    str(output_path),
                ]
            )
            if result.returncode != 0 or not output_path.exists():
                raise RuntimeError((result.stderr or "\u65f6\u95f4\u7ebf\u9884\u89c8\u751f\u6210\u5931\u8d25\u3002").strip())
            self.after(0, self.clip_marker_preview_done, request_id, output_path, marker_time)
        except Exception as error:
            if output_path is not None:
                output_path.unlink(missing_ok=True)
            self.after(0, self.clip_marker_preview_failed, request_id, str(error))

    def clip_marker_preview_done(self, request_id: int, image_path: Path, marker_time: float) -> None:
        if request_id != self.clip_preview_request_id:
            image_path.unlink(missing_ok=True)
            return
        try:
            image = tk.PhotoImage(file=str(image_path))
        except Exception as error:
            image_path.unlink(missing_ok=True)
            self.clip_preview_info.configure(text="\u9884\u89c8\u5931\u8d25")
            self.clip_status.set(str(error))
            return
        self.cleanup_clip_preview_files()
        self.clip_preview_files.append(image_path)
        self.clip_preview_images = [image]
        self.clip_marker_preview_label.configure(image=image, text="")
        self.clip_preview_info.configure(text=f"\u5f53\u524d\u65f6\u95f4\u7ebf\uff1a{self.format_clip_time(marker_time)}")
        self.clip_status.set("\u65f6\u95f4\u7ebf\u9884\u89c8\u5df2\u66f4\u65b0")

    def clip_marker_preview_failed(self, request_id: int, message: str) -> None:
        if request_id != self.clip_preview_request_id:
            return
        self.clip_preview_info.configure(text="\u9884\u89c8\u5931\u8d25")
        self.clip_status.set(message)

    def start_clip_preview(self) -> None:
        self.start_clip_marker_preview(manual=True)

    def clip_preview_done(self, start_path: Path, end_path: Path, start_seconds: float, end_seconds: float) -> None:
        try:
            start_image = tk.PhotoImage(file=str(start_path))
        except Exception as error:
            self.stop_busy()
            self.clip_status.set("\u9884\u89c8\u5931\u8d25")
            messagebox.showerror("\u9884\u89c8\u65f6\u95f4\u7ebf", str(error), parent=self)
            return
        self.cleanup_clip_preview_files()
        self.clip_preview_files.extend([start_path, end_path])
        self.clip_preview_images = [start_image]
        self.clip_marker_preview_label.configure(image=start_image, text="")
        self.clip_preview_info.configure(text=f"\u5f53\u524d\u65f6\u95f4\u7ebf\uff1a{self.format_clip_time(start_seconds)}")
        self.stop_busy()
        self.clip_status.set("\u65f6\u95f4\u7ebf\u9884\u89c8\u5df2\u751f\u6210")

    def clip_output_base(self, source: Path) -> str:
        text = self.clip_output_name.get().strip()
        if not text:
            return source.stem
        return Path(validate_file_name(text, ".mp4")).stem

    def resolve_clip_output_dir(self, source: Path) -> Path:
        output_text = self.clip_output_dir.get().strip()
        output_dir = Path(output_text).expanduser().resolve() if output_text else source.parent
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def start_clip_apply_selected(self) -> None:
        if self.is_busy:
            return
        segments = self.clip_segments()
        extract_segments = [segments[index] for index, variable in enumerate(self.clip_segment_extract_vars) if variable.get()]
        delete_segments = [segments[index] for index, variable in enumerate(self.clip_segment_delete_vars) if variable.get()]
        if not extract_segments and not delete_segments:
            messagebox.showerror("\u6267\u884c\u6240\u9009\u6bb5", "\u8bf7\u5148\u52fe\u9009\u8981\u622a\u53d6\u6216\u5220\u9664\u7684\u6bb5\u843d\u3002", parent=self)
            return
        try:
            self.ensure_ffmpeg()
            self.ensure_ffprobe()
            source = Path(self.clip_source.get()).expanduser().resolve()
            if not source.is_file():
                raise ValueError("\u8bf7\u5148\u9009\u62e9\u89c6\u9891\u3002")
            info = probe_media(source)
            if info is None or not info.has_video:
                raise ValueError("\u65e0\u6cd5\u8bfb\u53d6\u8be5\u89c6\u9891\u7684\u65f6\u957f\u4fe1\u606f\u3002")
            output_dir = self.resolve_clip_output_dir(source)
            base = self.clip_output_base(source)
        except ValueError as error:
            messagebox.showerror("\u6267\u884c\u6240\u9009\u6bb5", str(error), parent=self)
            return
        self.start_busy()
        self.clip_status.set("\u6b63\u5728\u5904\u7406\u6240\u9009\u6bb5\u843d...")
        threading.Thread(
            target=self.clip_apply_worker,
            args=(source, output_dir, base, extract_segments, delete_segments, info.duration, info.has_audio),
            daemon=True,
        ).start()

    def clip_apply_worker(
        self,
        source: Path,
        output_dir: Path,
        base: str,
        extract_segments: list[tuple[float, float]],
        delete_segments: list[tuple[float, float]],
        source_duration: float,
        has_audio: bool,
    ) -> None:
        try:
            ffmpeg = require_media_tool(FFMPEG, "ffmpeg")
            outputs: list[Path] = []
            failed = 0
            used_outputs: set[Path] = set()
            for index, (start, end) in enumerate(extract_segments, start=1):
                output_path = self.make_unique_output_path(output_dir, f"{base}_seg{index:02d}", ".mp4", used_outputs)
                used_outputs.add(output_path.resolve())
                result = run_process(
                    [
                        str(ffmpeg),
                        "-hide_banner",
                        "-y",
                        "-i",
                        str(source),
                        "-ss",
                        format_ffmpeg_seconds(start),
                        "-t",
                        format_ffmpeg_seconds(end - start),
                        "-c:v",
                        "libx264",
                        "-crf",
                        "18",
                        "-preset",
                        "veryfast",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "192k",
                        str(output_path),
                    ]
                )
                if result.returncode == 0 and output_path.exists():
                    outputs.append(output_path)
                else:
                    failed += 1

            if delete_segments:
                keep_ranges = self.keep_ranges_after_deleting(delete_segments, source_duration)
                if keep_ranges:
                    output_path = self.make_unique_output_path(output_dir, f"{base}_removed", ".mp4", used_outputs)
                    args = self.build_clip_delete_args(ffmpeg, source, output_path, keep_ranges, has_audio)
                    result = run_process(args)
                    if result.returncode == 0 and output_path.exists():
                        outputs.append(output_path)
                    else:
                        failed += 1
                else:
                    failed += 1

            self.after(0, self.clip_apply_done, outputs, failed)
        except Exception as error:
            self.after(0, self.operation_failed, "\u6267\u884c\u6240\u9009\u6bb5\u9519\u8bef", str(error), self.clip_status)

    @staticmethod
    def keep_ranges_after_deleting(delete_segments: list[tuple[float, float]], duration: float) -> list[tuple[float, float]]:
        merged: list[tuple[float, float]] = []
        for start, end in sorted(delete_segments):
            start = max(0.0, min(duration, start))
            end = max(0.0, min(duration, end))
            if end <= start:
                continue
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))

        keep: list[tuple[float, float]] = []
        cursor = 0.0
        for start, end in merged:
            if start > cursor:
                keep.append((cursor, start))
            cursor = max(cursor, end)
        if cursor < duration:
            keep.append((cursor, duration))
        return [(start, end) for start, end in keep if end - start > 0.01]

    def build_clip_delete_args(self, ffmpeg: Path, source: Path, output_path: Path, keep_ranges: list[tuple[float, float]], has_audio: bool) -> list[str]:
        filter_parts: list[str] = []
        concat_inputs: list[str] = []
        for index, (start, end) in enumerate(keep_ranges):
            start_text = format_ffmpeg_seconds(start)
            end_text = format_ffmpeg_seconds(end)
            filter_parts.append(f"[0:v]trim=start={start_text}:end={end_text},setpts=PTS-STARTPTS[v{index}]")
            concat_inputs.append(f"[v{index}]")
            if has_audio:
                filter_parts.append(f"[0:a]atrim=start={start_text}:end={end_text},asetpts=PTS-STARTPTS[a{index}]")
                concat_inputs.append(f"[a{index}]")
        if has_audio:
            filter_parts.append("".join(concat_inputs) + f"concat=n={len(keep_ranges)}:v=1:a=1[v][a]")
            maps = ["-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        else:
            filter_parts.append("".join(concat_inputs) + f"concat=n={len(keep_ranges)}:v=1:a=0[v]")
            maps = ["-map", "[v]", "-an"]
        return [
            str(ffmpeg),
            "-hide_banner",
            "-y",
            "-i",
            str(source),
            "-filter_complex",
            ";".join(filter_parts),
            *maps,
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "veryfast",
            str(output_path),
        ]

    def clip_apply_done(self, outputs: list[Path], failed: int) -> None:
        self.stop_busy()
        self.clip_status.set(f"\u5b8c\u6210\u3002\u8f93\u51fa: {len(outputs)}\uff0c\u5931\u8d25: {failed}\u3002")
        preview = "\n".join(str(path) for path in outputs[:6])
        if len(outputs) > 6:
            preview += f"\n... \u5171 {len(outputs)} \u4e2a\u6587\u4ef6"
        messagebox.showinfo("\u6267\u884c\u6240\u9009\u6bb5", f"\u5b8c\u6210\u3002\n\u8f93\u51fa: {len(outputs)}\n\u5931\u8d25: {failed}\n\n{preview}", parent=self)

    def start_clip_extract(self) -> None:
        self.start_clip_apply_selected()

    def start_clip_delete(self) -> None:
        self.start_clip_apply_selected()

    def clip_done(self, output_path: Path) -> None:
        self.stop_busy()
        self.clip_status.set(f"\u5b8c\u6210: {output_path}")
        messagebox.showinfo("\u89c6\u9891\u622a\u53d6", f"\u5b8c\u6210:\n{output_path}", parent=self)

    def clip_delete_done(self, output_path: Path) -> None:
        self.stop_busy()
        self.clip_status.set(f"\u5b8c\u6210: {output_path}")
        messagebox.showinfo("\u5220\u9664\u6bb5\u843d", f"\u5b8c\u6210:\n{output_path}", parent=self)

    def operation_failed(self, title: str, message: str, status_var: StringVar) -> None:
        self.stop_busy()
        status_var.set("\u5931\u8d25")
        messagebox.showerror(title, message, parent=self)

    @staticmethod
    def next_output_index(output_dir: Path, prefix: str) -> int:
        max_index = 0
        for path in output_dir.glob(f"{prefix}_*.mp4"):
            suffix = path.stem.removeprefix(f"{prefix}_")
            if suffix.isdigit():
                max_index = max(max_index, int(suffix))
        return max_index + 1

    @staticmethod
    def make_numbered_output(output_dir: Path, prefix: str, index: int) -> tuple[Path, int]:
        while True:
            serial = f"{index:04d}" if index < 10000 else str(index)
            output_path = output_dir / f"{prefix}_{serial}.mp4"
            index += 1
            if not output_path.exists():
                return output_path, index

    @staticmethod
    def make_wav_output_path(output_dir: Path, stem: str, overwrite: bool, used_outputs: set[Path]) -> Path:
        output_path = output_dir / f"{stem}.wav"
        if overwrite and output_path.resolve() not in used_outputs:
            return output_path
        if not output_path.exists() and output_path.resolve() not in used_outputs:
            return output_path

        index = 2
        while True:
            candidate = output_dir / f"{stem}_{index:02d}.wav"
            if not candidate.exists() and candidate.resolve() not in used_outputs:
                return candidate
            index += 1

    @staticmethod
    def make_gif_output_path(output_dir: Path, stem: str, overwrite: bool, used_outputs: set[Path]) -> Path:
        output_path = output_dir / f"{stem}.gif"
        if overwrite and output_path.resolve() not in used_outputs:
            return output_path
        if not output_path.exists() and output_path.resolve() not in used_outputs:
            return output_path

        index = 2
        while True:
            candidate = output_dir / f"{stem}_{index:02d}.gif"
            if not candidate.exists() and candidate.resolve() not in used_outputs:
                return candidate
            index += 1

    @staticmethod
    def make_unique_output_path(output_dir: Path, stem: str, suffix: str, used_outputs: set[Path]) -> Path:
        output_path = output_dir / f"{stem}{suffix}"
        if not output_path.exists() and output_path.resolve() not in used_outputs:
            return output_path

        index = 2
        while True:
            candidate = output_dir / f"{stem}_{index:02d}{suffix}"
            if not candidate.exists() and candidate.resolve() not in used_outputs:
                return candidate
            index += 1


def main() -> None:
    enable_dpi_awareness()
    app = VideoMergeApp()
    app.mainloop()


if __name__ == "__main__":
    main()
