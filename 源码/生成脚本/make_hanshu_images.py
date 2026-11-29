# -*- coding: utf-8 -*-
"""《汉书》成果图：四部代表书影 + 全书书口统一验收图。"""
import io
import os
import json
import pymupdf
from PIL import Image, ImageDraw, ImageFont

BASE = r"C:\Users\Administrator\Desktop\LaTex\汉书"
SINGLE = os.path.join(BASE, "汉书定稿")
FOUR = os.path.join(BASE, "汉书四部")
SEAL = 0x874434
F = lambda s: ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", s)
ft, fs, fm = F(23), F(16), F(19)


def spans(pg):
    r = []
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                x0, y0, x1, y1 = s["bbox"]
                r.append((x0, y0, x1, y1, s["text"].strip(), s["size"], s["color"]))
    return r


def band(pg):
    """storage 书口带 → 显示方向竖条（顺时针 90）"""
    pg.set_rotation(0)
    px = pg.get_pixmap(matrix=pymupdf.Matrix(3, 3),
                       clip=pymupdf.Rect(350, 520, 810, 568), alpha=False)
    im = Image.frombytes("RGB", [px.width, px.height], px.samples).rotate(-90, expand=True)
    pg.set_rotation(90)
    return im


PICKS = [
    # pno 须跳过各部的目录页（纪 1／表 1／志 2／传 5），否则取到目录页
    ("纪", "汉书·十二纪.pdf", 3, "高帝纪第一上"),
    ("表", "汉书·八表.pdf", 3, "诸侯王表第二"),
    ("志", "汉书·十志.pdf", 4, "律历志第一上"),
    ("传", "汉书·七十传.pdf", 8, "陈胜项籍传第一"),
]


def main():
    # 图 1：四部代表书影
    imgs = []
    for part, pdf, pno, label in PICKS:
        d = pymupdf.open(os.path.join(FOUR, pdf))
        pg = d[pno]
        px = pg.get_pixmap(matrix=pymupdf.Matrix(0.66, 0.66), alpha=False)
        im = Image.frombytes("RGB", [px.width, px.height], px.samples)
        imgs.append((part, label, im))
        d.close()
    W = imgs[0][2].width + 16
    H = imgs[0][2].height
    TOP = 150
    can = Image.new("RGB", (W * 4 + 24, TOP + H + 20), (248, 246, 241))
    dr = ImageDraw.Draw(can)
    dr.text((16, 10), "《汉书》四部合订本 · 代表书影（纪／表／志／传）", font=ft, fill=(60, 45, 35))
    dr.text((16, 42), "版式逐项沿用《史记》定稿：外粗内细双框／书口鱼尾／钤印／18pt 棕色居中书口字／源流明体", font=fs, fill=(110, 95, 80))
    dr.text((16, 68), "120 卷全量排版 · 标点 A 体例（句读归一「。」）· 赞曰随正文 · 表卷补「表略。」", font=fs, fill=(110, 95, 80))
    for i, (part, label, im) in enumerate(imgs):
        x = 16 + i * W
        dr.text((x, 100), "汉书·" + part, font=fm, fill=(35, 90, 60))
        dr.text((x, 126), label, font=fs, fill=(110, 95, 80))
        can.paste(im, (x, TOP))
    out1 = os.path.join(FOUR, "汉书四部书影总览.png")
    can.save(out1)
    print(out1, can.size)

    # 图 2：四部 + 总目书口统一验收
    picks = [("十二纪", "汉书·十二纪.pdf", 3), ("八表", "汉书·八表.pdf", 3),
             ("十志", "汉书·十志.pdf", 4), ("七十传", "汉书·七十传.pdf", 8),
             ("全书总目", "汉书全书总目_一百二十卷.pdf", 2)]
    data = []
    for lab, pdf, pno in picks:
        d = pymupdf.open(os.path.join(FOUR, pdf))
        pg = d[pno]
        # 按字号分类（七十传 8 字位后页码起点左移到 x=568.2，不能用固定 x≥590）
        sm = [s for s in spans(pg) if 330 < s[0] < 830 and 520 < s[1] < 570 and s[4] and s[5] < 25]
        num = [s for s in spans(pg) if 330 < s[0] < 830 and 520 < s[1] < 570 and s[4] and s[5] > 25]
        txt = "".join(s[4] for s in sorted(sm))
        gap = min((s[0] for s in num), default=float("nan")) - max((s[2] for s in sm), default=0)
        data.append((lab, txt, gap, band(pg)))
        d.close()
    W2 = 210
    BH = data[0][3].height
    TOP2 = 150
    can2 = Image.new("RGB", (W2 * 5 + 24, TOP2 + BH + 60), (248, 246, 241))
    d2 = ImageDraw.Draw(can2)
    d2.text((16, 10), "《汉书》全书书口（版心）统一验收 · 129 份 PDF", font=ft, fill=(60, 45, 35))
    d2.text((16, 42), "书口字 18pt（七十传 16pt：1449 页需 8 字位页码框）、棕色 #874434、居中不压页码；零缺字", font=fs, fill=(110, 95, 80))
    d2.text((16, 68), "四类试点 + 全书总目各取一页；正文／页码／钤印／界行与《史记》母本同规格", font=fs, fill=(110, 95, 80))
    for i, (lab, txt, gap, im) in enumerate(data):
        x = 16 + i * W2
        d2.text((x, 100), lab, font=fm, fill=(35, 90, 60))
        d2.text((x, 126), "留白 %.0fpt" % gap, font=fs, fill=(110, 95, 80))
        can2.paste(im, (x, TOP2))
        d2.text((x, TOP2 + BH + 10), txt[:10], font=fs, fill=(80, 70, 60))
    out2 = os.path.join(FOUR, "汉书全书书口统一验收图.png")
    can2.save(out2)
    print(out2, can2.size)


if __name__ == "__main__":
    main()
