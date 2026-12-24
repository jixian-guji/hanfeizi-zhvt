# -*- coding: utf-8 -*-
r"""《韓非子》竖排雕版 2 册 + 独立总目 生成器（2026-12-24）。

与《淮南子》《戰國策》《莊子》《列子》同套定稿：
  · 主干 zhvt-5ju-2lie：每段只写一行 \hspace*{2em}…\\，折列全交 class；末段 \par 收尾。
  · 外观：宫墙红 #9A2E2E 版框 + class 原生 title 框钤印（鱼尾上方）+ 书口 18pt/16pt \hfil 居中。
  · 底本：C:/git/core-books/子书/韓非子.txt（UTF-8，20 卷 55 篇 106,625 汉字，已繁体）。
  · 底本缺「卷第十一」标题行（内容不缺）：据通行卷次于「外儲說左上第三十二」前补题，
    补后卷第十二～第二十与底本完全对齐，逐条记入 清洗清单.txt。
  · 7 处 〈...〉 部件组合字去括号留部件连写，不臆造正字；2 处 ︰ 视同冒号。
  · 字体全覆盖，0 缺字；标点 → 圆圈句读（\ju 圆圈 / \dou 顿点）。
  · 分册：上冊 卷一～卷十，下冊 卷十一～卷二十；总目汇编两册卷/篇两级目录。
  · 目录页码：正文 PDF 回查写回 .toc（规避页末篇题取页码时机偏移）。
"""
import collections
import pathlib
import re
import shutil
import subprocess
import sys

FONT_PATH = "C:/Users/Administrator/Desktop/LaTex/fonts/"
MAIN_FONT_PATH = "C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/"
FONT_FILE = pathlib.Path(MAIN_FONT_PATH) / "GenRyuMin2TW-SB.otf"
XIELATEX = "xelatex"
BOX = "□"

BASE = pathlib.Path(__file__).resolve().parent
ROOT = BASE.parent
OUT = ROOT / "源码"
SRC = pathlib.Path("C:/git/core-books/子书/韓非子.txt")
SEAL = ROOT / "模板" / "yshs.png"
UPPER_LAST = 10  # 上冊止于卷十

CN = "一二三四五六七八九十"
CN_DIGIT = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
            "六": 6, "七": 7, "八": 8, "九": 9}


def cn2int(s):
    """汉字数字 → 整数（1..999，用于篇次连续性判定）。"""
    s = s.replace("零", "").replace("〇", "")
    total = 0
    if "百" in s:
        a, b = s.split("百", 1)
        total += (CN_DIGIT.get(a, 1) if a else 1) * 100
        s = b
    if "十" in s:
        a, b = s.split("十", 1)
        total += (CN_DIGIT.get(a, 1) if a else 1) * 10
        s = b
    if s:
        total += CN_DIGIT.get(s, 0)
    return total


def int2cn(n):
    r"""页码整数 → 汉字数字（≤999），与 class \zhnum 一致。"""
    digits = "零一二三四五六七八九"
    if n < 10:
        return digits[n]
    if n < 20:
        return "十" + (digits[n % 10] if n % 10 else "")
    if n < 100:
        return digits[n // 10] + "十" + (digits[n % 10] if n % 10 else "")
    h, rem = n // 100, n % 100
    if rem == 0:
        return digits[h] + "百"
    if rem < 10:
        return digits[h] + "百零" + digits[rem]
    if rem < 20:
        return digits[h] + "百一十" + (digits[rem % 10] if rem % 10 else "")
    return digits[h] + "百" + digits[rem // 10] + "十" + (digits[rem % 10] if rem % 10 else "")


def vol_cn(n):
    if n <= 10:
        return "第" + CN[n - 1]
    if n < 20:
        return "第十" + CN[n - 11]
    if n == 20:
        return "第二十"
    return "第" + CN[n // 10 - 1] + "十" + (CN[n % 10 - 1] if n % 10 else "")


# ────────────────────── 导言模板 ──────────────────────
PREAMBLE = r"""\documentclass{zhvt-classic}
\usepackage{xcolor}
\usepackage{graphicx}
\definecolor{gongqianghong}{HTML}{9A2E2E}
\ExplSyntaxOn
\color_set:nnn { gongqianghong } { HTML } { 9A2E2E }
\ExplSyntaxOff
\zhvtset{
  grid color       = gongqianghong,
  main font        = GenRyuMin2TW-SB,
  main font path   = @MAIN_FONTPATH@,
  jiazhu font      = GenRyuMin2TW-M,
  jiazhu font path = @MAIN_FONTPATH@,
  shukou page number chars = 5,
  shukou title chars = 4,
}

\newCJKfontfamily{\qijifont}[Path=@FONTPATH@, Extension=.ttf, RawFeature={vertical:+vert:+vhal}]{qiji-combo}

\title{韓非子}[@DISPLAY@][2.2]
\author{戰國·韓非　撰}
\maker{闲叟漫记·重製}

\ExplSyntaxOn
\AtBeginDocument{
  \dim_set:Nn \l__zhvt_shukou_chapter_title_start_dim
    { \l__zhvt_shukou_title_height_dim + \l__zhvt_font_size_dim * 2 }
  \dim_set:Nn \l__zhvt_shukou_page_number_start_dim
    { \l__zhvt_shukou_chapter_title_start_dim + \l__zhvt_shukou_chapter_title_height_dim }
}
\NewDocumentCommand { \smartclear } { } {
  \int_compare:nNnTF { \value{thisframe} } = { 2 }
    { \newpage\newpage }
    { \clearpage }
}
% 卷题命令：#1=书口卷名（「卷一」），#2=卷端题；卷标目入目录（独立一列）
\NewDocumentCommand { \juan } { mm } {
  \smartclear
  \tl_set:Nn \l__zhvt_chapter_title_tl { #1 }
  \tl_set:Nn \l_tmpa_tl { #2 }
  \addtocontents { toc } { \par \hspace { 2em } \fontsize{27.2pt}{14.4mm}\selectfont #1 }
  \skip_horizontal:n { \l__zhvt_font_size_dim * 4 }
  \l_tmpa_tl
  \par
  \thispagestyle { empty }
}
% 篇题命令：#1=篇名（含「第N」），#2=预留目录字号前缀
% 目录条目＝「篇名补至 10 字位 + 1em + 汉字页码」，沿用 class 27.2pt 与 14.4mm 列距
\NewDocumentCommand { \pian } { mm } {
  \par
  \skip_horizontal:n { \l__zhvt_font_size_dim * 2 }
  { \color{gongqianghong}\fontsize{21pt}{27.2pt}\selectfont #1 }
  \par
  \tl_set:Nn \l_tmpc_tl { #1 }
  \int_step_inline:nn { 10 - \str_count:n { #1 } }
    { \tl_put_right:Nn \l_tmpc_tl { 　 } }
  \tl_set:Nx \l_tmpb_tl { \zhnum { page } }
  \tl_put_left:Nn \l_tmpb_tl { \hspace { 1em } }
  \tl_put_left:Nn \l_tmpb_tl { \l_tmpc_tl }
  \tl_put_left:Nn \l_tmpb_tl { \par \hspace { 0.5em } \fontsize{27.2pt}{14.4mm}\selectfont #2 }
  \addtocontents { toc } { \l_tmpb_tl }
}
\ExplSyntaxOff

\begin{document}
\xeCJKDeclareCharClass{CJK}{"25A1}

\ExplSyntaxOn
\cs_set_protected:Npn \__zhvt_set_shukou_content: {
  % ★ 钤印：class 原生 title 框（鱼尾上方），古文觀止定稿方案
  \setstaticcontents * { title } {
    \vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
      \vskip 14.2pt
      \hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
        \hfil
        \rotatebox [ origin = c ] { 90 } {
          \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png }
        }
        \hfil
      }
    }
  }
  \setdynamiccontents * { chapter }
  { \color{gongqianghong} \vbox { \vskip 8.2pt \hbox to \l__zhvt_shukou_chapter_title_height_dim
      { \hfil \fontsize{18pt}{18pt}\selectfont \l__zhvt_title_str \quad \l__zhvt_chapter_title_tl \hfil } } }
  \setdynamiccontents * { page~number }
  { \color{gongqianghong} \vbox { \vskip 9.2pt \hbox to \l__zhvt_shukou_page_number_height_dim
      { \hfil \fontsize{16pt}{16pt}\selectfont \zhnum { page } \hfil } } }
}
\__zhvt_set_shukou_content:
\ExplSyntaxOff

\maketitle
\tableofcontents
"""

TOC_PREAMBLE_EXTRA = r"""
\RenewDocumentCommand \tableofcontents { } {
  \clearpage
  總目
  \input{mulu.toc}
  \clearpage
}
"""


def head(display):
    return (PREAMBLE.replace("@FONTPATH@", FONT_PATH)
                    .replace("@MAIN_FONTPATH@", MAIN_FONT_PATH)
                    .replace("@DISPLAY@", display))


# ────────────────────── 清洗与句读 ──────────────────────
VOL_RE = re.compile(r"^卷(第[一二三四五六七八九十]+)$")
PIAN_RE = re.compile(r"^(.+?)(第?)([一二三四五六七八九十百]+)$")
GRP_RE = re.compile(r"〈([^〈〉]{1,12})〉")


def load_cmap():
    from fontTools.ttLib import TTFont
    return TTFont(str(FONT_FILE)).getBestCmap()


def is_han(c):
    o = ord(c)
    return (0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0x20000 <= o <= 0x323AF)


def check_glyphs(s, cmap, log, where):
    bad = sorted({c for c in s if is_han(c) and ord(c) not in cmap})
    if not bad:
        return s
    log.append((where, " ".join("%s(U+%04X)" % (c, ord(c)) for c in bad),
                "字体缺字形→□", s[:90]))
    for c in bad:
        s = s.replace(c, BOX)
    return s


def clean_groups(s, log, where):
    """〈...〉 部件组合字：去括号保留部件连写，不臆造合体字。"""
    def r(m):
        log.append((where, m.group(), "组合字去括号留部件「%s」" % m.group(1), s[:90]))
        return m.group(1)
    return GRP_RE.sub(r, s)


def to_judu(s):
    """现代标点 → 传统圆圈句读（同前几书）。"""
    for ch in "“”‘’「」『』《》（）()…—〔〕〈〉":
        s = s.replace(ch, "")
    s = s.replace("︰", "：")
    s = s.replace("：", "。").replace("！", "。").replace("？", "。")
    s = s.replace("；", "、").replace("，", "、")
    s = s.replace(":", "。").replace("!", "。").replace("?", "。")
    s = s.replace(",", "、").replace(".", "。")
    s = s.replace("、、", "、").replace("。。", "。").replace("、。", "。").replace("。、", "。")
    return s


def han_count(s):
    return sum(1 for c in s if "\u4e00" <= c <= "\u9fff")


# ────────────────────── 底本解析 ──────────────────────
def parse():
    lines = open(SRC, encoding="utf-8").read().splitlines()
    cmap = load_cmap()
    vols = []
    clean_log = []
    glyph_log = []
    cur = None
    curp = None
    expected = 1  # 篇次序号 1..55 连续性判定
    for lineno, l in enumerate(lines, 1):
        t = l.strip().replace("\ufeff", "")
        if not t or t == "韓非子":
            continue
        m = VOL_RE.match(t)
        if m:
            vnum = cn2int(m.group(1).replace("第", ""))
            # 底本缺「卷第十一」标题行：于「外儲說左上第三十二」之前补题
            if cur and cur["num"] == 10 and vnum == 12:
                fixed = {"num": 11, "title": "卷第十一", "pians": [], "fixed": True}
                vols.append(fixed)
                cur = fixed
                curp = None
                clean_log.append(("卷第十一", "底本 L%d" % lineno,
                                  "补「卷第十一」标题行", "据通行卷次补题，补后卷第十二～第二十与底本对齐"))
            cur = {"num": vnum, "title": t, "pians": [], "fixed": False}
            vols.append(cur)
            curp = None
            continue
        m = PIAN_RE.match(t)
        if m and len(t) < 18 and cn2int(m.group(3)) == expected:
            expected += 1
            curp = {"title": t, "paras": []}
            cur["pians"].append(curp)
            continue
        if cur is None or curp is None:
            clean_log.append(("卷？", "L%d" % lineno, "孤立文本已跳过", t[:60]))
            continue
        where = "%s／%s" % (cur["title"], curp["title"])
        s = clean_groups(t, clean_log, where)
        s = check_glyphs(s, cmap, glyph_log, where)
        s = to_judu(s)
        if s:
            curp["paras"].append(s)
    return vols, clean_log, glyph_log


def body_lines(vols):
    out = []
    npara = nchar = 0
    for v in vols:
        name = "卷%s" % vol_cn(v["num"])
        out.append("\\juan{%s}{%s}" % (name, name))
        for p in v["pians"]:
            out.append("\\pian{%s}{}" % p["title"])
            nz = [x for x in p["paras"] if x]
            for k, para in enumerate(nz):
                out.append("\\hspace*{2em}%s%s" % (para, "\\\\" if k < len(nz) - 1 else "\\par"))
                npara += 1
                nchar += han_count(para)
    return out, npara, nchar


def compile_tex(tex_path, jobname):
    cwd = str(tex_path.parent)
    log = ""
    for _ in range(2):
        r = subprocess.run([XIELATEX, "-interaction=nonstopmode", "-jobname", jobname,
                            "-output-directory", cwd, str(tex_path)],
                           capture_output=True, cwd=cwd)
        log = r.stdout.decode("utf-8", "ignore") + r.stderr.decode("utf-8", "ignore")
    pdf = pathlib.Path(cwd) / (jobname + ".pdf")
    if pdf.exists():
        try:
            import pymupdf
            with pymupdf.open(str(pdf)) as d:
                pages = len(d)
        except Exception:
            pages = -1
    else:
        pages = -1
    return pages, log


def fix_toc_pages(pdf_path, toc_path, skip_pages=3):
    """从正文 PDF 回查每篇篇题实际所在物理页，写回 .toc（卷级条目不动）。"""
    import pymupdf
    with pymupdf.open(str(pdf_path)) as d:
        texts = ["".join(p.get_text().split()) for p in d]
    lines = toc_path.read_text(encoding="utf-8").splitlines()
    out, fixed = [], 0
    for line in lines:
        m = re.match(r"^(.*\\selectfont\s*)(.+?)(\s*\\hspace\s*\{1em\})(\S+)$", line)
        if not m:
            out.append(line)
            continue
        title = "".join(m.group(2).split())
        hits = [i for i, t in enumerate(texts, 1) if i > skip_pages and title in t]
        correct = int2cn(hits[0]) if hits else m.group(4)
        if correct != m.group(4):
            fixed += 1
        out.append(m.group(1) + m.group(2) + m.group(3) + correct)
    toc_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return fixed


def write_report(path, title, log, note):
    lines = [title, "底本：C:/git/core-books/子书/韓非子.txt", note,
             "共 %d 处记录。" % len(log), "=" * 72, ""]
    c = collections.Counter(x[2].split(" ")[0] for x in log)
    for k, v in c.most_common():
        lines.append("  %s：%d 处" % (k, v))
    lines += ["", "-" * 72, ""]
    for i, (where, token, action, ctx) in enumerate(log, 1):
        lines.append("%3d. [%s] %s → %s" % (i, where, token, action))
        lines.append("     上下文/位置：%s" % ctx)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    sample = None
    if len(sys.argv) > 2 and sys.argv[1] == "--sample":
        sample = int(sys.argv[2])
    vols, clean_log, glyph_log = parse()
    n_pian = sum(len(v["pians"]) for v in vols)
    n_para = sum(len(p["paras"]) for v in vols for p in v["pians"])
    print("卷数 = %d | 篇数 = %d | 正文段 = %d | 清洗记录 = %d | 缺字形 = %d"
          % (len(vols), n_pian, n_para, len(clean_log), len(glyph_log)))
    write_report(BASE / "清洗清单.txt", "《韓非子》底本清洗与补题清单",
                 clean_log, "含卷第十一补题及 〈...〉 部件组合字去括号留部件处理。")
    write_report(BASE / "缺字清单.txt", "《韓非子》字体缺字形清单",
                 glyph_log, "GenRyuMin2TW-SB 无字形的字统一替换为 □（底本实测为零）。")

    shutil.copyfile(SEAL, OUT / "yshs.png")

    if sample:
        small = [dict(vols[0])]
        small[0]["pians"] = [dict(p) for p in small[0]["pians"][:1]]
        small[0]["pians"][0]["paras"] = small[0]["pians"][0]["paras"][:sample]
        body, npara, nchar = body_lines(small)
        tex = head("韓非子　樣張") + "\n" + "\n".join(body) + "\n\\end{document}\n"
        out = OUT / "样张.tex"
        out.write_text(tex, encoding="utf-8")
        pages, lg = compile_tex(out, "hfz_sample")
        print("样张 → %s（%d 段 %d 汉字，%d 页）" % (out.name, npara, nchar, pages))
        return

    all_entries = []
    for idx, part in enumerate([vols[:UPPER_LAST], vols[UPPER_LAST:]], 1):
        label = "冊一" if idx == 1 else "冊二"
        job = "hfz%d" % idx
        body, npara, nchar = body_lines(part)
        tex = head("韓非子　" + label) + "\n" + "\n".join(body) + "\n\\end{document}\n"
        out = OUT / ("韓非子_%s.tex" % label)
        out.write_text(tex, encoding="utf-8")
        pages, lg = compile_tex(out, job)
        over = len(re.findall("Overfull", lg))
        missing = len(re.findall("Missing character", lg))
        err = len(re.findall(r"^!", lg, re.M))
        print("%s: %d 卷 %d 篇 %d 段 %d 汉字 → %d 页 (Overfull %d / Missing %d / Error %d)"
              % (label, len(part), sum(len(v["pians"]) for v in part), npara, nchar,
                 pages, over, missing, err))
        toc_path = OUT / (job + ".toc")
        if toc_path.exists():
            fixed = fix_toc_pages(OUT / (job + ".pdf"), toc_path, skip_pages=3)
            print("  %s 目录页码回查修正 %d 处" % (label, fixed))
            all_entries += toc_path.read_text(encoding="utf-8").splitlines()

    (OUT / "mulu.toc").write_text("\n".join(all_entries) + "\n", encoding="utf-8")
    mulu = (head("韓非子　總目")
            .replace("\n\\tableofcontents\n", "\n" + TOC_PREAMBLE_EXTRA + "\n\\tableofcontents\n")
            + "\n" + r"\end{document}" + "\n")
    mulu_path = OUT / "韓非子_總目.tex"
    mulu_path.write_text(mulu, encoding="utf-8")
    pages, lg = compile_tex(mulu_path, "hfz_mulu")
    print("總目: %d 条 → %d 页 (Overfull %d / Error %d)"
          % (len(all_entries), pages, len(re.findall("Overfull", lg)),
             len(re.findall(r"^!", lg, re.M))))


if __name__ == "__main__":
    main()
