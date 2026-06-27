# Tkinter 小工具 UI 风格参考

这份文档用于后续制作 Windows 桌面小工具界面。目标不是网页风，而是偏 Win32 工作台式工具：紧凑、清楚、功能块明确，适合自动化、图片处理、文件处理、题库、PCB/工艺记录等常用工具。

## 总体原则

- 使用低饱和浅色背景，避免大面积纯白刺眼。
- 使用清楚的线条做分区边框，保留“工具面板”的感觉。
- 顶部优先放功能标签页和高频操作，主体留给真正的内容。
- 按钮做成色块，少用系统默认凸起边框。
- 设置项尽量紧凑，但不要挤到文字裁切。
- 不做网页式大卡片堆叠，不做大面积渐变。
- 所有颜色、字体、尺寸、圆角、间距都集中成常量或函数。
- 自绘 Canvas 控件要按字体测量宽高，避免高 DPI 下文字被裁。

推荐基础结构：

```text
顶部标签页
顶部工具条：筛选 / 主操作 / 设置
主体区域：左侧列表或设置区 + 右侧预览/内容区
底部状态栏或进度条，可选
```

## 推荐配色

通用小工具默认推荐低饱和绿灰，适合长期阅读、批处理、文本处理类界面：

```python
BG = "#e6e8dd"          # 主背景，低饱和绿灰
BAR = "#cfd8c6"         # 顶部工具条
TAB_ACTIVE = "#6f8068"  # 当前标签
TAB_IDLE = "#d8dfd1"    # 未选标签
PANEL = "#f0f1e8"       # 内容面板
FIELD = "#fbfbf4"       # 输入框/滚动区
CARD = "#fffdf8"        # 列表条目
TEXT = "#263025"        # 正文
MUTED = "#66705f"       # 次要文字
GREEN = "#6d8263"       # 主操作
BROWN = "#8a7a62"       # 次操作
BLUE = "#6e8490"        # 强调操作
RED = "#9a5f58"         # 危险操作
LINE = "#9aa28f"        # 边框
BUTTON_TEXT = "#fff8ef"
```

PCB、手工、工艺、材料感较强的小工具，可以使用偏棕米色配色。它比绿灰更温暖，适合“工作台 / 样品记录 / 工艺调色”气质的界面：

```python
BG = "#ece4d8"          # 主背景，浅米灰
BAR = "#d8c7b3"         # 顶部工具条，浅棕
PANEL = "#efe8de"       # 内容面板
FIELD = "#f8f4ed"       # 输入框/滚动区
CARD = "#fffdf8"        # 列表条目/色卡条目
PREVIEW = "#f4efe7"     # 图片预览背景
TEXT = "#352a24"        # 正文，深咖灰
MUTED = "#6f6259"       # 次要文字
BROWN = "#7b5e4b"       # 主操作/材料感按钮
GREEN = "#5f756d"       # 次操作
BLUE = "#6f7f91"        # 强调操作
SUCCESS = "#6c8b5e"     # 成功/导出
RED = "#b45c4e"         # 危险操作
TAB_ACTIVE = "#8d6e63"  # 当前标签/选中态
TAB_IDLE = "#e3d4c2"    # 未选标签
LINE = "#c8b6a2"        # 边框
BUTTON_TEXT = "#fff8ef"
```

经验：一次只选一套作为主主题。绿灰适合通用自动化和阅读工具；棕米色适合 PCB、图像调色、材料记录、手工工艺类工具。

## DPI 与窗口

Windows 高 DPI 必须在创建窗口前启用，否则 2K/4K 屏幕上字体容易发糊。

```python
def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
```

入口处先调用 DPI，再创建主窗口：

```python
if __name__ == "__main__":
    enable_dpi_awareness()
    root = tk.Tk()
    app = App(root)
    root.mainloop()
```

窗口尺寸建议优先采用 3:2 作为默认初始比例，再根据工具复杂度选择大、中、小三档：

- 小页：960 x 640，适合单页、少量设置、轻量批处理工具。
- 中页：1200 x 800，适合多页签文件处理、视频处理、音乐管理等常规工具。
- 大页：1800 x 1200，适合复杂图像处理、预览区较大、参数较多的工具。
- 需要双图并排预览、宽画布对比、时间线编辑的工具，可以使用更宽的 5:3 或接近 16:10 比例。
- 如果能采用滑块叠加对比，可以优先回到 3:2，必要时再提供双图并排模式。
- 不要只按 Tk 逻辑尺寸猜，要按真实屏幕像素和 DPI 观察。
- 4K 或 200% 缩放时，不要把窗口简单翻倍；尽量保持占屏比例舒服。
- 窗口仍应按屏幕可用区域自动收缩，例如不超过屏幕宽高的 88%-92%。

固定像素要统一走缩放函数：

```python
UI_SCALE = 1.0

def sx(value):
    scaled = int(round(value * UI_SCALE))
    if value > 0:
        return max(1, scaled)
    if value < 0:
        return min(-1, scaled)
    return 0

def sp(values):
    return tuple(sx(v) for v in values)
```

## 字体

推荐统一封装字体函数，少在各处散写字号。已有项目如果先用全局字体常量，也要集中放在文件顶部。

```python
FONT_UI = ("微软雅黑", 12)
FONT_UI_BOLD = ("微软雅黑", 12, "bold")
FONT_SMALL = ("微软雅黑", 11)
FONT_SMALL_BOLD = ("微软雅黑", 11, "bold")
FONT_SECTION = ("微软雅黑", 13, "bold")
FONT_PREVIEW = ("微软雅黑", 15, "bold")
FONT_TAB = ("微软雅黑", 17, "bold")
FONT_MONO = ("Consolas", 11)
FONT_MONO_BOLD = ("Consolas", 11, "bold")
```

经验：

- 顶部大标签页可以单独用更大字号。
- 普通按钮、标签、输入框字号保持统一。
- HEX、编号、层名适合用等宽字体。
- 不要频繁手动调用 `tk scaling`，容易和 Windows DPI 缩放叠加。

## 自绘圆角基础

Tkinter 原生控件不支持真正圆角。需要统一圆角按钮、标签页、色块复选时，用 `Canvas + create_polygon(..., smooth=True)`。

```python
def rounded_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)
```

注意：

- 圆角不要超过高度的一半。
- 选中态不要改变控件宽高、padding、字体、边框粗细。
- Canvas 控件要 `highlightthickness=0`，背景设为父容器背景。
- 文本按钮宽度应使用 `tkinter.font.Font(...).measure(text)` 计算。

## 标签页

默认推荐 Canvas 自绘圆角标签栏，而不是 `ttk.Notebook`。Windows 主题下 `ttk.Notebook` 选中标签容易出现边框或 padding 视觉变化。

规范：

- 2-4 个主功能页面适合自绘标签页。
- 标签栏本身不重建，只切换内容页。
- 选中页使用 `TAB_ACTIVE` 和白字，未选页使用 `TAB_IDLE` 和深色文字。
- 标签之间保留 8px 左右间距。
- 大型工具可以使用更大的标签页，小型工具则相应收小；标签尺寸要按页面数量、窗口宽度和文字长度调整。

切换逻辑：

```python
class TabbedPageHost(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG)
        self.tabs = []
        self.pages = []
        self.active_index = None
        self.tab_bar = tk.Frame(self, bg=BG)
        self.tab_bar.pack(side=tk.TOP, fill=tk.X, pady=(0, sx(8)))
        self.content = tk.Frame(self, bg=BG)
        self.content.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    def add(self, page, text):
        index = len(self.pages)
        tab = RoundedTab(self.tab_bar, text, lambda idx=index: self.select(idx))
        tab.pack(side=tk.LEFT, padx=(0, sx(8)))
        self.tabs.append(tab)
        self.pages.append(page)
        if self.active_index is None:
            self.select(index)

    def select(self, index):
        if self.active_index is not None:
            self.pages[self.active_index].pack_forget()
            self.tabs[self.active_index].set_selected(False)
        self.active_index = index
        self.tabs[index].set_selected(True)
        self.pages[index].pack(fill=tk.BOTH, expand=True)
```

## 按钮

主要功能按钮推荐用圆角色块按钮。按钮颜色按语义分配：

- 主操作：棕色或绿色。
- 次操作：深绿、棕色。
- 强调/预览：蓝灰色。
- 成功/导出：绿色。
- 危险：红棕色。

尺寸经验：

- 顶部主要按钮：`padx=16-18`、`pady=8`、`radius=13`。
- 小按钮：`padx=9-12`、`pady=4-5`、`radius=9-10`。
- 两字按钮不要过窄，要有足够横向 padding。
- 轻量文字操作如“取消”“删除”可以保留扁平文本按钮，避免列表太重。

## 色块复选

承担“模式开关”或“层选择”的复选项，优先用色块复选，而不是原生小 Checkbutton。选中时只变色即可，紧凑工具里不一定要加勾号。

适用场景：

- `导出降噪`
- `左上 / 右上 / 左下 / 右下`
- `TS / TM / TL / FR4 / BL / BM / BS`
- 护眼模式、夜间模式、自动提交、随机模式等

推荐尺寸：

- 两字中文小色块：`58 x 40`。
- 两三位英文层名：`54 x 40`。
- 较长模式项：`132 x 42`。
- 选中填充用 `SUCCESS` 或主色，未选中用 `FIELD`。

行为：

- 点击切换 `IntVar`。
- 选中只变色，保持文字不变。
- 不改变宽高，不增加勾号导致文字跳动。

## 色卡和颜色预览

颜色预览不要用 `Label(width=5, height=2)` 这类字符尺寸，容易随字体变化。推荐用固定像素 Canvas 色块。

```python
def color_swatch(parent, color, bg=CARD, width=32, height=32, outline=LINE):
    canvas = tk.Canvas(
        parent,
        width=sx(width),
        height=sx(height),
        bg=bg,
        bd=0,
        highlightthickness=0,
    )
    canvas.create_rectangle(
        sx(1),
        sx(1),
        sx(width) - sx(1),
        sx(height) - sx(1),
        fill=color,
        outline=outline,
        width=sx(1),
    )
    return canvas
```

经验：

- 色卡列表和映射列表统一使用 `32 x 32`，和一行高度更协调。
- 未映射状态可以显示一个浅色占位色块，保证每行对齐。
- HEX 文本建议用等宽字体，宽度 `8` 足够显示 `#RRGGBB`。

## 列表行布局

列表行不要让左右控件用 `side=tk.RIGHT` 拉出大空洞，除非确实需要右对齐。映射类行更适合从左到右连续排列。

PCB 色彩映射行推荐：

```text
目标色块  #目标色  [映射]  映射色块  #映射色/未映射  取消
```

经验：

- 每一行 `pady=6` 左右即可。
- 行内色块 `32 x 32`。
- `映射` 使用小圆角按钮。
- `取消` 使用红棕色文字按钮。
- 未映射文字用 `MUTED`，已映射用 `TEXT`。
- 如果取消不需要右对齐，左侧栏宽度可以明显收窄。

## 布局

顶部工具条要按功能分组，而不是把所有控件连续塞进一个 frame。

```python
toolbar = tk.Frame(root, bg=BAR)
filter_group = tk.Frame(toolbar, bg=BAR)
action_group = tk.Frame(toolbar, bg=BAR)
settings_group = tk.Frame(toolbar, bg=BAR)
```

经验：

- 高频操作放第一行。
- 设置项可以放在同一条工具栏后侧。
- 工具条复杂时支持自动换行，把设置组换到第二行。
- 设置项短文案优先，如 `原点设定`、`边长(px)`。
- 用半角括号 `()`，比全角括号更省横向空间。
- 设置项采用“标签在左、控件在右”，不要上下堆得太高。

双栏工具建议：

- 左侧栏用于列表、映射、批处理队列。
- 右侧主体用于图片预览、文本阅读、结果展示。
- 左侧栏通常用受约束的宽度，右侧自适应。
- 当列表项收紧后，左侧栏可逐步收窄。
- 左侧栏宽度不要写成固定规范。先按列表内容需要给足，再逐步收紧，直到文字、按钮、色块都不挤压为止。

## 输入框

- 输入框背景用接近白色的 `FIELD`。
- 常规设置项输入框宽度用 `width=6` 到 `width=18`。
- 数值框放在标签后面，例如 `边长(px) [ 6 ]`。
- 文件夹路径可以更宽，并在右侧放“选择”按钮。
- 圆角输入框可以后续用 Canvas 外框包装；简单工具先保持原生 Entry 即可。

## 滚动区

复杂列表推荐 `Canvas + inner Frame`：

- `Canvas` 负责滚动。
- `inner Frame` 放真实列表项。
- 绑定 `<Configure>` 更新 `scrollregion`。
- `create_window(..., anchor="nw")`。
- Canvas 宽度变化时同步 inner frame 宽度。

这种方式比 `Listbox` 更适合包含色块、按钮、HEX 文本、层条等复杂行。

## 预览区

图片工具的预览区应给足空间：

- 左侧栏越紧凑，右侧预览越舒服。
- 预览背景用 `PREVIEW`，不要纯白。
- 单图预览可以占满右侧。
- 双图预览可以左右各 `48%`，中间留细缝。
- 图片缩放用 `min(container_w / img_w, container_h / img_h)` 保持比例。
- 绑定 `<Configure>` 后延迟刷新，避免拖动窗口时频繁重绘。

## 进度和状态

如果任务耗时明显，底部加状态栏或进度条：

- 能算百分比就显示百分比。
- 不能算百分比就显示运行中状态。
- 完成、失败、跳过都要给简短文字反馈。
- 不要使用和整体风格冲突的系统默认 indeterminate 进度条。

## 设置持久化

常用工具建议保存用户最近一次输入的路径和选项，下次启动自动恢复，减少重复选择。

推荐做法：

- 使用程序目录下的 `settings.json` 保存轻量配置。
- 保存内容包括：输入/输出路径、文件名前缀、误差值、模式开关、最近使用目录等。
- 关闭窗口时自动保存，不需要额外“保存设置”按钮。
- 配置读取失败时静默回退默认值，不阻断程序启动。
- 打包程序建议将 `settings.json` 放在 exe 同目录，方便便携使用。
- `settings.json` 应加入 `.gitignore`，避免本机路径进入源码。

## 场景建议

PCB / 工艺 / 图像调色工具：

- 推荐棕米色主题。
- 左侧固定列表，右侧大预览。
- 色块统一 32 x 32。
- 层选择、原点角点、降噪等用色块复选。
- 映射行连续排列，不做松散右对齐。

文件批处理 / 视频 / 文档转换工具：

- 推荐绿灰主题。
- 顶部选择输入输出，中间日志或队列，底部状态。
- 设置项放进分组区域，路径输入框可以更长。
- 主操作按钮放右侧或顶部明显位置。

刷题 / 阅读 / 文本工具：

- 主体阅读面积优先。
- 不一定保留侧栏；题库少时可用顶部下拉框。
- 模式项用色块开关放在主体上方。
- 底部只保留上一题、提交、下一题等导航操作。

## 默认检查清单

1. 是否先启用 DPI awareness，再创建窗口。
2. 颜色、字体、尺寸是否集中定义。
3. 顶部标签页是否选中不跳动。
4. 工具条是否按功能分组。
5. 高频按钮是否足够明显，危险操作是否用红棕色。
6. 复选模式是否适合改成色块状态按钮。
7. 列表行是否紧凑但不裁文字。
8. 右侧主内容是否获得足够空间。
9. 文本是否使用半角括号等节省空间的写法。
10. 窗口缩放、列表刷新、预览刷新是否验证过。
11. 常用路径、输出名、模式开关是否在关闭时保存，并在下次启动恢复。
