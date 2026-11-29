# -*- coding: utf-8 -*-
"""
《汉书》全量排版生成器（2026-11-29，小布丁全权定稿）

底本：殆知阁《史藏·正史·汉书.txt》（简体现代标点白文，120 卷）
校勘：四库本《前汉书.txt》剥【】夹注、t2s 转简后作参照，仅用于造字求解，
      不替换正文（四库本为繁体连写无句读，重断句 74 万字风险太大）。
版式：完全复用《史记》定稿母本 五帝本纪.tex 导言 1..159 行
      （外粗内细双框／书口鱼尾／钤印／18pt sealbrown 居中书口字／源流明体）。

体例决策（愚大人授权小布丁定）：
  1. 标点 A —— 句读全归一「。」、引号 ﹁﹂、删书名号与括号，与《史记》定稿同规格
  2. 造字 —— 高置信度逐条回改正字；无把握的删标记保留部件，逐条出校勘表，绝不臆造
  3. 述赞 —— 不另加述赞页，班固「赞曰」随正文（《索隐述赞》为《史记》专属）
  4. 表卷 —— 保留表序，卷末补「表略。」；空正文卷只排「表略。」
  5. 分段 —— 超长行（>320 字）按「。」重切成 80~260 字段，末段用 \\par 收尾
"""
import io
import os
import re
import csv
import json
import collections

SRC = r"C:\git\daizhigev20\史藏\正史\汉书.txt"
MOTHER = r"C:\Users\Administrator\Desktop\LaTex\史记\史记定稿\五帝本纪.tex"
ROOT = r"C:\Users\Administrator\Desktop\LaTex\汉书"
OUT = os.path.join(ROOT, "汉书定稿")
BUILD = os.path.join(ROOT, "_build")

PARTS = [("纪", "十二纪"), ("表", "八表"), ("志", "十志"), ("传", "七十传")]
PART_OF = lambda t: ("纪" if "纪第" in t else "表" if "表第" in t
                     else "志" if "志第" in t else "传")

# ── 书口长篇名简称（chapter 框 9 字位；18pt 字串超过 9 字会压页码）──
SHORT = {
    "景武昭宣元成功臣表": "景武昭宣表",
    "严朱吾丘主父徐严终王贾传": "严朱吾丘传",
    "盖诸葛刘郑孙毋将何传": "盖诸葛刘传",
    "公孙刘田王杨蔡陈郑传": "公孙刘田传",
    "杜周传": "杜周传",
}

# ── 造字回改：高置信度映射（键 = 原文造字串，值 = 正字）──
# 说明：殆知阁用「+偏旁+部件」或「PUA偏旁+部件」描述合体字；下表按键长降序匹配。
FIX = {
    # PUA 偏旁 + 部件汉字 → 合体正字
    "\ue3fd分": "蚡",          # 田蚡（34 次）
    "\ue467止": "阯",          # 交阯（14 次）
    "\ue4bf末": "眜",          # 钟离眜（11 次）
    "\ue407奥": "燠",          # 寒燠（6 次）
    "\ue4b8曼": "嫚",          # 待加嫚
    "\ue404交": "駮",          # 获駮麃
    "\ue407爰": "暖",          # 立暖为泗水王
    "\ue3ab巳": "杞",          # 莒灭杞
    "\ue4be曷": "暍",          # 民多暍死
    "\ue4c0缘": "瑑",          # 不造雕瑑
    "\ue406夹": "唊",          # 将军王唊
    "\ue85d卢": "鸕",          # 箴疵鸕
    "\ue3ff岂": "磑",          # 磑磑即即
    "\ue3ab叟": "艘",          # 漕船五百艘
    "\ue467衣": "陭",          # 天陭（县名）
    "\ue467尻": "阸",          # 芮阸
    # 纯偏旁描述（无 PUA）
    "+钅句": "钩",             # 钩钤
    "+钅咸": "鍼",             # 鍼闻国无道
    "+亻及": "伋",             # 名伋，孔子孙
    "+亻平": "伻",             # 伻来以图
    "+纟昬": "缗",             # 东缗
    "+忄耎": "愞",             # 愞臣之徒
    "+氵隐": "㶏",             # 㶏强
    "+讠斤": "訢",             # 严訢
    "+阝梁": "邠",             # 邠梁之地（存疑，部件保留口径）
    # 单独 PUA（本身即一字，后面跟的是正文，不能吞）
    "\ue4b4": "兒",            # 御史大夫兒宽（21 次）
    "\ue844": "訢",            # 丞相訢 / 赵訢（22 次）
    "\ue54a": "勃",            # 子勃嗣立 / 徐勃
    "\ue837": "䌷",            # 䌷史记石室金鐀之书（《史记》定稿同口径）
    "\ue4b1": "",              # 然星事凶悍：后随「凶悍」为正文
    "\ue2bb": "", "\ue2ba": "", "\ue2c0": "",  # 卷题行尾标记（正文里若残留直接删）
    # 编号造字
    "B129": "惇",              # 举孝弟惇厚
    "B636": "抔",              # 长陵一抔土
    "B430": "刌",              # 分刌节度（四库本「分刌节度」确证；旧稿误作「寸」）
    "+B144": "緤",             # 系緤之
}
# 四库本/文献可直接确证的映射；其余为「据偏旁＋部件推定」，校勘清单分别标注
CONFIRMED = {
    "\ue3fd分", "\ue467止", "\ue4bf末", "\ue4b4", "\ue844", "\ue837",
    "\ue54a", "\ue3ab巳", "\ue4c0缘", "\ue4be曷", "\ue407奥",
    "+忄耎", "+钅咸", "B636", "B129", "B430", "+B144",
}

# 卷题行尾的 PUA 标记（整批删除，不进正文）
TITLE_MARK = set("\ue198\ue491\ue18d\ue195\ue1a9\ue1a5\ue187\ue433"
                 "\ue1a6\ue19f\ue1a2\ue432\ue438\ue1a0\ue19d\ue2bb"
                 "\ue2ba\ue2c0\ue1f0\ue18d")

PUA_RE = re.compile(r"[\ue000-\uf8ff]")
NUM_RE = re.compile(r"[+＋]?[BCF]\d{2,4}")


def parse_toc(lines):
    out = []
    for l in lines[4:124]:
        m = re.match(r"^(卷\S+?)\s+(.+)$", l.strip())
        if m:
            out.append((m.group(1), m.group(2).strip()))
    assert len(out) == 120, "目录条数异常 %d" % len(out)
    return out


def parse_volumes(lines, toc):
    heads = [i for i, l in enumerate(lines)
             if i >= 127 and re.match(r"^卷[一二三四五六七八九十百\d]+[上中下之]*", l.strip())]
    assert len(heads) == 120, "正文卷题数异常 %d" % len(heads)
    vols = []
    for k, h in enumerate(heads):
        end = heads[k + 1] if k + 1 < len(heads) else len(lines)
        juan, title = toc[k]
        raw = []
        for l in lines[h + 1:end]:
            s = l.strip()
            if not s:
                continue
            # 独立篇名行：短行 + 含「第X」+ 允许尾部卷题 PUA 标记
            tmp = "".join(c for c in s if c not in TITLE_MARK)
            if len(tmp) <= 30 and re.search(r"第[一二三四五六七八九十百]+[上中下之]*$", tmp):
                continue
            raw.append(s)
        vols.append({"no": k + 1, "juan": juan, "title": title,
                     "part": PART_OF(title), "raw": raw})
    return vols


def shukou_name(title):
    b = re.sub(r"第[一二三四五六七八九十百]+[上中下之]*$", "", title)
    if len(b) > 8:
        return SHORT.get(b, b[:7] + b[-1])
    return b


def juan_full(v):
    j = re.sub(r"[（(]表略[）)]", "", v["juan"])
    return "%s~%s" % (j, v["title"])


def clean(s, log, volno, paraidx):
    """造字回改 → 标点归一 A → TeX 安全；未定造字逐条登记"""
    for k in sorted(FIX, key=len, reverse=True):
        if k in s:
            n = s.count(k)
            s = s.replace(k, FIX[k])
            if FIX[k] == "":
                log.append([volno, paraidx, "卷题/偏旁标记", k, "（删）", n])
            else:
                cat = ("造字回改·四库确证" if k in CONFIRMED
                       else "造字回改·据部件推定")
                log.append([volno, paraidx, cat, repr(k), FIX[k], n])
    # 校补方括号：保留内容，删括号
    s = re.sub(r"[［\[]([^\]］]*)[］\]]", r"\1", s)
    # 残余编号造字（未定）：删标记，登记
    for m in list(NUM_RE.finditer(s))[::-1]:
        log.append([volno, paraidx, "编号造字未定", m.group(), "（删标记）", 1])
        s = s[:m.start()] + s[m.end():]
    # 残余 PUA / + 号：删标记，保留其后部件汉字（部件存真）
    for m in list(PUA_RE.finditer(s))[::-1]:
        c = m.group()
        log.append([volno, paraidx, "PUA 未定·保留部件", "U+%04X" % ord(c), "（删标记）", 1])
        s = s[:m.start()] + s[m.end():]
    if "+" in s or "＋" in s:
        log.append([volno, paraidx, "造字引导符", "+", "（删标记）", s.count("+") + s.count("＋")])
        s = s.replace("+", "").replace("＋", "")
    # 标点归一 A（《史记》定稿逐字同体例）
    s = s.replace("“", "﹁").replace("”", "﹂").replace("‘", "﹁").replace("’", "﹂")
    s = re.sub(r"[，、；：！？,;:!?]", "。", s)
    s = re.sub(r"[《》（）()〈〉【】\[\]]", "", s)
    s = s.replace("々", "")            # 重文号：删（上字已重出）
    s = re.sub(r"。{2,}", "。", s)
    # TeX 转义
    s = (s.replace("\\", r"\textbackslash{}").replace("%", r"\%")
          .replace("&", r"\&").replace("#", r"\#").replace("$", r"\$")
          .replace("_", r"\_"))
    return s.strip()


def split_para(s, target=200):
    """超长行按句号重切，避免整卷挤成一行"""
    if len(s) <= 320:
        return [s]
    units = [u for u in s.split("。") if u]
    out, buf = [], ""
    for u in units:
        t = buf + ("。" if buf else "") + u
        if buf and len(t) > target:
            out.append(buf + "。")
            buf = u
        else:
            buf = t
    if buf:
        out.append(buf + ("。" if not buf.endswith("。") else ""))
    return out


def make_tex(v, paras):
    L = io.open(MOTHER, encoding="utf-8").read().splitlines(True)
    head = "".join(L[:159])
    head = head.replace(r"\title{史记}[五帝本纪]",
                        r"\title{汉书}[" + shukou_name(v["title"]) + "]")
    head = head.replace(r"\author{汉·司马迁}", r"\author{汉·班固}")
    assert r"\title{汉书}" in head and r"\author{汉·班固}" in head
    body = ["\\maketitle\n", "\n", "% 单篇，无多卷目录，不渲染目录页\n", "\n",
            "\\juan{%s}{%s}\n" % (shukou_name(v["title"]), juan_full(v))]
    for i, t in enumerate(paras):
        tail = r"\par" if i == len(paras) - 1 else r"\\"
        body.append(r"\hspace*{2em}" + t + tail + "\n")
    body.append("\\end{document}\n")
    return head + "\n" + "".join(body)


def main():
    os.makedirs(OUT, exist_ok=True)
    lines = io.open(SRC, encoding="utf-8").read().splitlines()
    toc = parse_toc(lines)
    vols = parse_volumes(lines, toc)
    log = []
    meta = []
    for v in vols:
        paras, raw_han = [], 0
        for pi, s in enumerate(v["raw"]):
            raw_han += len(re.findall(r"[\u4e00-\u9fff]", s))
            c = clean(s, log, v["no"], pi + 1)
            if not c:
                continue
            for p in split_para(c):
                if p.strip():
                    paras.append(p.strip())
        if v["part"] == "表":
            paras.append("表略。")
        if not paras:
            paras = ["表略。"]
        # 零残留校验
        joined = "".join(paras)
        assert not PUA_RE.search(joined), "卷%d 残留 PUA" % v["no"]
        assert "+" not in joined, "卷%d 残留 + 号" % v["no"]
        fn = v["title"]
        io.open(os.path.join(OUT, fn + ".tex"), "w", encoding="utf-8", newline="").write(
            make_tex(v, paras))
        meta.append({"no": v["no"], "juan": v["juan"], "title": fn,
                     "part": v["part"], "shukou": shukou_name(fn),
                     "juan_full": juan_full(v), "file": fn,
                     "paras": len(paras), "han_raw": raw_han,
                     "han_out": len(re.findall(r"[\u4e00-\u9fff]", joined)),
                     "empty_body": len(v["raw"]) == 0})
    json.dump(meta, io.open(os.path.join(BUILD, "hanshu_meta.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    with io.open(os.path.join(BUILD, "汉书造字与校勘清单.csv"), "w",
                 encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["卷次", "段序", "类别", "原标记", "回改为", "次数"])
        w.writerows(log)
    print("生成 %d 份 tex → %s" % (len(meta), OUT))
    print("分部:", dict(collections.Counter(m["part"] for m in meta)))
    print("总段数 %d / 原始汉字 %d / 清洗后汉字 %d" %
          (sum(m["paras"] for m in meta), sum(m["han_raw"] for m in meta),
           sum(m["han_out"] for m in meta)))
    print("空正文卷:", [m["title"] for m in meta if m["empty_body"]])
    print("书口名 >8 字（应为空）:", [m["shukou"] for m in meta if len(m["shukou"]) > 8])
    print("校勘清单 %d 条；类别 %s" %
          (len(log), dict(collections.Counter(r[2] for r in log).most_common())))
    bad = [m for m in meta if m["han_out"] < m["han_raw"] * 0.97 and m["han_raw"] > 50]
    print("疑似丢字卷:", [(m["no"], m["title"], m["han_raw"], m["han_out"]) for m in bad[:8]])
    print("\n抽样:")
    for m in meta[:3] + meta[21:23] + meta[115:117]:
        print("  %3d %-8s %-28s 书口=%-8s 段%3d 字%6d" %
              (m["no"], m["part"], m["title"], m["shukou"], m["paras"], m["han_out"]))


if __name__ == "__main__":
    main()
