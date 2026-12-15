<div align="center">

# 原片板书复习 PDF

**保留老师写下的公式和题目，把例题跳过的步骤补回来。**

[安装](#安装) · [跟着做一讲](#跟着做一讲) · [手动运行](#手动运行) · [常见问题](#常见问题)

</div>

![求导例题示意图。保留幂函数求导公式与题目，在解答区补出指数代入和化简过程。](assets/readme/board.svg)

`video-review-pdf` 是一个给 **Codex** 使用的 Skill。把课程视频或已有截图交给 Codex，它会按授课顺序选取板书，整理例题，输出带章节书签的横版 PDF。适合一边看课一边跟算，也方便考前按题型回看。

上图是流程示意。实际制作时，公式和题干直接取自原始截图。即使图像模型重画了整页，合成时也只取指定的解答区。

## 跟着做一讲

[安装完成](#安装)后，在 Codex 中打开存放视频的文件夹，发送这一段。

> 用 $video-review-pdf 整理「第 01 讲.mp4」。按老师讲解顺序，保留公式、图形、圈注和例题原题。解答里遇到跳步的地方，补上用到的公式和代入过程。先做一页给我看，确认后再生成整讲横版 PDF。

**有些页不必改。** 比如一整屏求导公式，直接选老师写完最后一笔、还没擦掉第一行的画面。遇到一道题分三屏讲完，就按顺序保留关键步骤，避免把三屏内容挤成小字。

| 你手里的材料 | 可以这样用 |
| --- | --- |
| 本地视频或录屏 | 粗看全讲，再回到关键时刻提取原尺寸 PNG |
| 已按顺序命名的截图 | 跳过抽帧，直接划分保留区和解答区 |
| 课程链接 | 先核对分集与可访问范围。若无法取得画面，需提供本地视频或截图 |

<details>
<summary><strong>更多提示词 · 整门课分册、只留原图、修订错题</strong></summary>

**考前分册**

> 用 $video-review-pdf 整理课程文件夹，按分集顺序做成六个分册和一本合订本。排除微分方程。保留老师讲过的不同解法，用章节书签导航，页面上不加时间戳。

**只保留课堂原貌**

> 用 $video-review-pdf 整理这些截图。保留原笔迹，去掉重复画面，不重写解答。每个知识点选内容完整的一帧，推导跨页时保留中间过程。

**只修一道题**

> 用 $video-review-pdf 检查这道积分题。先对答案求导验算，再核对原题的上下限和符号。保留原题，只重写解答区。若老师后面有更正，优先选更正后的画面。

</details>

## 安装

需要能使用本地 Skill 的 Codex、Git、Python 3.10+ 和 PyMuPDF。从视频抽帧还需要 [FFmpeg](https://ffmpeg.org/download.html)。只处理现成 PNG 时可以跳过 FFmpeg。

下方命令使用 Codex 默认个人技能目录。如果设置过 `CODEX_HOME`，把目标路径换成该目录下的 `skills/video-review-pdf`。如果已安装同名 Skill，先检查本地改动，避免覆盖。

### Windows · PowerShell

```powershell
git clone https://github.com/liangjie78/video-review-pdf.git "$HOME/.codex/skills/video-review-pdf"
python -m pip install --upgrade PyMuPDF
python -c "import pymupdf; print(pymupdf.__version__)"
ffmpeg -version
```

### macOS / Linux

在项目虚拟环境中安装 Python 依赖。后续运行脚本时使用同一个环境。

```bash
git clone https://github.com/liangjie78/video-review-pdf.git "$HOME/.codex/skills/video-review-pdf"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade PyMuPDF
python -c "import pymupdf; print(pymupdf.__version__)"
ffmpeg -version
```

重新打开 Codex 会话，输入 `$video-review-pdf` 选择技能。第一次可以先让它查看一个视频并提取三张候选图，确认能看清板书后再处理整门课。

## 手动运行

想精确控制取帧时间和替换位置，可以直接调用两个脚本。下面的 PowerShell 示例在**课程目录**执行，假设目录里已有 `lecture.mp4`。每次运行请指定新的输出目录。

### 1. 从预览定位原帧

```powershell
$skill = Join-Path $HOME '.codex/skills/video-review-pdf'
python "$skill/scripts/frames.py" lecture.mp4 previews --every 5
python "$skill/scripts/frames.py" lecture.mp4 frames --at 12 24.5 38
```

第一条脚本命令每隔约 5 秒生成一张预览图。第二条按指定秒数提取原尺寸 PNG。在 `frames/index.json` 中可以核对文件名和实际帧时间。把示例秒数换成课程中板书完整的时刻。

### 2. 用一页原图试排

在课程目录新建 UTF-8 编码的 `pages.json`，填入第一张原帧的路径。数组顺序就是 PDF 页序。

```json
{
  "pages": [
    {
      "part": "第一讲",
      "title": "幂函数求导",
      "frame": "frames/0001_12000ms.png"
    }
  ]
}
```

```powershell
python "$skill/scripts/build.py" pages.json output --parts
```

打开 `output/review.pdf` 查看成品。只需要合订本时去掉 `--parts`。

### 3. 换入核对过的解答

图像编辑由 Codex 配合可用的图像工具完成，也可以自行准备修订图。脚本只读取本地文件。原帧和修订图都使用不透明 RGB PNG。

以 **1280 × 720** 的原帧为例，若上方 435 行是题干和公式，下面是解答，可以把清单中的页面对象换成下面这一项。先准备好只含解答的 `answer.png`。

```json
{
  "part": "第一讲",
  "title": "幂函数求导",
  "frame": "frames/0001_12000ms.png",
  "keep": [[0, 0, 1280, 435]],
  "edits": [
    { "image": "answer.png", "to": [0, 435, 1280, 720] }
  ]
}
```

坐标按 `[左, 上, 右, 下]` 填写，从左上角起算，右边界和下边界不包含在区域内。`keep` 保护原帧像素，`to` 指定替换位置。若修订图也含题干，用 `crop` 只取解答。再运行组装命令，输出目录改为 `output-v2`。

[查看多区域裁切、分册规则和勘误扩页示例 →](references/workflow.md)

## 输出与核对

| 文件 | 用途 |
| --- | --- |
| `review.pdf` | 横版合订本，每页一张图片，带书签 |
| `part-01.pdf` 等 | 开启 `--parts` 后，按清单中连续的同名分组导出 |
| `proofs/` | 逐页检查笔画、接缝和公式的 PNG |
| `verified.json` | 追溯原帧、保护区域和页面哈希 |

组装脚本会拒绝越界、选区重叠和完全重复的页面，逐行比对保护区像素，再重新打开 PDF 核对页序、书签和渲染结果。

> [!IMPORTANT]
> **像素一致不代表公式正确。** 交付前仍要对照原题读一遍修订图，尤其注意负号、上下标、积分限和单位。能反向验算的题，先验算再入册。

## 常见问题

**能直接下载网课吗？**
抽帧脚本只接受本地视频。链接能否取得原画面取决于访问权限和可用工具。只有字幕时，无法复原老师的真实笔迹。

**为什么不能在 PDF 里搜索公式？**
正文是整页图片，保留了手写笔迹和图形位置。可以从书签跳转到对应知识点，正文没有 OCR 文本层。

**重跑时提示目录已存在怎么办？**
把输出目录换成新名字，例如 `output-v3`。确认新版本正确后再处理旧目录。

---

[技能指令](SKILL.md) · [制作指南](references/workflow.md) · [抽帧脚本](scripts/frames.py) · [组装脚本](scripts/build.py)
