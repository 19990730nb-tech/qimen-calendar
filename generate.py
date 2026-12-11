# -*- coding: utf-8 -*-
"""
奇门日历壁纸生成器
==================
用 kinqimen 排时家奇门盘，Pillow 渲染成暗黑描金风格的 PNG。

用法:
    python generate.py                     # 按当前北京时间生成
    python generate.py --date 2027-01-01 --hour 8
    python generate.py --out docs          # 输出目录

输出:
    <out>/today.png         2400x2400 方形（Scriptable 大组件，2x retina）
    <out>/today_medium.png  2400x1200 横向（Scriptable 中组件，2x retina）
    <out>/today.json        元数据（日期、干支、局、值符值使等）
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

# ---- kinqimen 0.0.6.6 打包 bug：包内用了绝对导入 `import config`，
# ---- 需要把包目录加进 sys.path 才能 import。
import kinqimen as _kinqimen_pkg
sys.path.insert(0, os.path.dirname(_kinqimen_pkg.__file__))
from kinqimen import kinqimen  # noqa: E402

import sxtwl  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Asia/Shanghai")

# ---------------- 配色（暗黑描金） ----------------
BG        = (14, 12, 9)        # 近黑暖底
BG_CELL   = (22, 19, 13)       # 宫格底
GOLD      = (212, 175, 55)     # 主金
GOLD_HI   = (245, 225, 164)    # 亮金（吉门/值符）
GOLD_DIM  = (138, 116, 52)     # 暗金（次要信息）
LINE      = (107, 90, 42)      # 网格线
RED       = (176, 58, 46)      # 朱砂（凶门点缀/空亡）
TEXT      = (222, 205, 160)    # 正文

# 九宫顺序：上南下北，左东右西
GRID = [["巽", "離", "坤"],
        ["震", "中", "兌"],
        ["艮", "坎", "乾"]]
PALACE_NUM = {"坎": "一", "坤": "二", "震": "三", "巽": "四", "中": "五",
              "乾": "六", "兌": "七", "艮": "八", "離": "九"}
STAR_FULL = {"蓬": "天蓬", "芮": "天芮", "沖": "天沖", "輔": "天輔", "禽": "天禽",
             "心": "天心", "柱": "天柱", "任": "天任", "英": "天英"}
GOD_FULL = {"符": "值符", "蛇": "騰蛇", "陰": "太陰", "合": "六合",
            "虎": "白虎", "玄": "玄武", "地": "九地", "天": "九天"}
GATE_FULL = {"開": "開門", "休": "休門", "生": "生門", "傷": "傷門",
             "杜": "杜門", "景": "景門", "死": "死門", "驚": "驚門"}
JI_GATES = {"開", "休", "生"}  # 三吉门
BRANCH_PALACE = {"子": "坎", "丑": "艮", "寅": "艮", "卯": "震", "辰": "巽", "巳": "巽",
                 "午": "離", "未": "坤", "申": "坤", "酉": "兌", "戌": "乾", "亥": "乾"}
LUNAR_MONTH = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊"]
LUNAR_DAY = ["初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
             "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
             "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十"]
WEEKDAY = ["一", "二", "三", "四", "五", "六", "日"]


def load_font(name, size, weight=400):
    path = os.path.join(HERE, "fonts", name)
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def get_pan(dt):
    q = kinqimen.Qimen(dt.year, dt.month, dt.day, dt.hour, dt.minute)
    return q.pan(1)  # 1=拆补法


def lunar_text(dt, pan):
    d = sxtwl.fromSolar(dt.year, dt.month, dt.day)
    lm, ld = d.getLunarMonth(), d.getLunarDay()
    leap = "閏" if d.isLunarLeap() else ""
    gz_year = pan["干支"][:3]  # 如 "丙午年"
    return f"農曆{gz_year}{leap}{LUNAR_MONTH[lm-1]}月{LUNAR_DAY[ld-1]}"


def build_meta(dt, pan):
    zf = pan["值符值使"]
    return {
        "generated_at": dt.strftime("%Y-%m-%d %H:%M %Z"),
        "solar": dt.strftime("%Y年%m月%d日"),
        "weekday": "星期" + WEEKDAY[dt.weekday()],
        "lunar": lunar_text(dt, pan),
        "ganzhi": pan["干支"],
        "jieqi": pan["節氣"],
        "ju": pan["排局"],
        "zhifu": f"值符{STAR_FULL.get(zf['值符星宮'][0], zf['值符星宮'][0])}落{zf['值符星宮'][1]}宮",
        "zhishi": f"值使{GATE_FULL.get(zf['值使門宮'][0], zf['值使門宮'][0])}落{zf['值使門宮'][1]}宮",
        "xunkong": pan["旬空"],
        "pan": pan,
    }


def render(meta, width=1200, height=1200, top_pad=0, scale=1):
    # scale: 固定像素常量（字号/线宽/间距）的倍率；几何比例尺寸自动随 width/height
    s = scale
    pan = meta["pan"]
    img = Image.new("RGB", (width, height), BG)
    dr = ImageDraw.Draw(img)

    compact = height < width  # 中组件横向布局：左文字右盘
    pad = int(width * 0.04)

    # ---------- 九宫格几何 ----------
    if compact:
        side = height - 2 * pad
        gx = width - pad - side
        gy = pad
    else:
        side = None  # 方形版在头部之后计算
        gx = gy = None

    # ---------- 顶部/左侧信息 ----------
    if compact:
        left_w = gx - 2 * pad
        lines = [
            (f"{meta['solar']} {meta['weekday']}", load_font("NotoSerifSC.ttf", int(50 * s), 700), GOLD_HI, 64 * s),
            (meta["lunar"], load_font("NotoSerifSC.ttf", int(34 * s), 500), TEXT, 48 * s),
            (meta["ganzhi"], load_font("NotoSerifSC.ttf", int(34 * s), 500), GOLD, 52 * s),
            (f"{meta['jieqi']} · {meta['ju']}", load_font("NotoSerifSC.ttf", int(30 * s), 400), GOLD_DIM, 44 * s),
            (meta["zhifu"], load_font("NotoSerifSC.ttf", int(30 * s), 400), GOLD_DIM, 42 * s),
            (meta["zhishi"], load_font("NotoSerifSC.ttf", int(30 * s), 400), GOLD_DIM, 42 * s),
        ]
        total_h = sum(l[3] for l in lines)
        y = (height - total_h) / 2
        for text, font, color, lh in lines:
            dr.text((pad, y), text, font=font, fill=color)
            y += lh
        header_h = gy  # 未使用，占位
    else:
        f_date = load_font("NotoSerifSC.ttf", int(64 * s), 700)
        f_sub  = load_font("NotoSerifSC.ttf", int(40 * s), 500)
        f_info = load_font("NotoSerifSC.ttf", int(34 * s), 400)
        y = pad + top_pad
        date_line = f"{meta['solar']}  {meta['weekday']}"
        w = dr.textlength(date_line, font=f_date)
        dr.text(((width - w) / 2, y), date_line, font=f_date, fill=GOLD_HI)
        y += 84 * s
        w = dr.textlength(meta["lunar"], font=f_sub)
        dr.text(((width - w) / 2, y), meta["lunar"], font=f_sub, fill=TEXT)
        y += 56 * s
        gz = meta["ganzhi"]
        w = dr.textlength(gz, font=f_sub)
        dr.text(((width - w) / 2, y), gz, font=f_sub, fill=GOLD)
        y += 62 * s
        info = f"{meta['jieqi']} · {meta['ju']}"
        w = dr.textlength(info, font=f_info)
        dr.text(((width - w) / 2, y), info, font=f_info, fill=GOLD_DIM)
        y += 48 * s
        info2 = f"{meta['zhifu']}  {meta['zhishi']}"
        w = dr.textlength(info2, font=f_info)
        dr.text(((width - w) / 2, y), info2, font=f_info, fill=GOLD_DIM)
        header_h = y + 70 * s

    # ---------- 九宫格 ----------
    if not compact:
        footer_h = 60 * s
        side = min(width - 2 * pad, height - header_h - footer_h)
        gx = (width - side) / 2
        gy = header_h
    cell = side / 3

    zf_palace = pan["值符值使"]["值符星宮"][1]
    kong_palaces = {BRANCH_PALACE[b] for b in pan["旬空"]["時空"]}
    ma_palace = BRANCH_PALACE.get(pan["馬星"]["驛馬"])

    f_god   = load_font("NotoSerifSC.ttf", int(cell * 0.115), 500)
    f_star  = load_font("NotoSerifSC.ttf", int(cell * 0.115), 500)
    f_gate  = load_font("NotoSerifSC.ttf", int(cell * 0.24), 700)
    f_stem  = load_font("NotoSerifSC.ttf", int(cell * 0.17), 700)
    f_stem2 = load_font("NotoSerifSC.ttf", int(cell * 0.15), 500)
    f_pal   = load_font("NotoSerifSC.ttf", int(cell * 0.095), 400)
    f_mark  = load_font("NotoSerifSC.ttf", int(cell * 0.10), 700)

    for r in range(3):
        for c in range(3):
            p = GRID[r][c]
            x0, y0 = gx + c * cell, gy + r * cell
            # 宫底
            dr.rectangle([x0 + 2 * s, y0 + 2 * s, x0 + cell - 2 * s, y0 + cell - 2 * s], fill=BG_CELL)
            if p == zf_palace:  # 值符宫高亮描边
                dr.rectangle([x0 + 4 * s, y0 + 4 * s, x0 + cell - 4 * s, y0 + cell - 4 * s],
                             outline=GOLD, width=max(1, int(3 * s)))
            cx = x0 + cell / 2

            if p == "中":
                t = f"中{PALACE_NUM[p]}"
                dr.text((cx - dr.textlength(t, font=f_pal) / 2, y0 + cell * 0.08),
                        t, font=f_pal, fill=GOLD_DIM)
                t = pan["天盤"].get("中", "")
                dr.text((cx - dr.textlength(t, font=f_stem) / 2, y0 + cell * 0.34),
                        t, font=f_stem, fill=GOLD_DIM)
                t = "寄坤二宮"
                dr.text((cx - dr.textlength(t, font=f_pal) / 2, y0 + cell * 0.66),
                        t, font=f_pal, fill=GOLD_DIM)
                continue

            # 宫名（上中）
            t = f"{p}{PALACE_NUM[p]}"
            dr.text((cx - dr.textlength(t, font=f_pal) / 2, y0 + cell * 0.06),
                    t, font=f_pal, fill=GOLD_DIM)
            # 神（左上）
            god = GOD_FULL.get(pan["神"].get(p, ""), pan["神"].get(p, ""))
            dr.text((x0 + cell * 0.08, y0 + cell * 0.20), god, font=f_god,
                    fill=GOLD_HI if p == zf_palace else TEXT)
            # 星（右上）
            star = pan["星"].get(p, "")
            if p == zf_palace and pan["值符值使"]["值符星宮"][0] != star:
                star = pan["值符值使"]["值符星宮"][0] + star  # 禽芮同宫
            star = STAR_FULL.get(star, star)
            dr.text((x0 + cell * 0.92 - dr.textlength(star, font=f_star), y0 + cell * 0.20),
                    star, font=f_star, fill=TEXT)
            # 门（中央）
            gate = pan["門"].get(p, "")
            gt = GATE_FULL.get(gate, gate)
            color = GOLD_HI if gate in JI_GATES else (RED if gate in {"死", "驚"} else GOLD)
            dr.text((cx - dr.textlength(gt, font=f_gate) / 2, y0 + cell * 0.40),
                    gt, font=f_gate, fill=color)
            # 天盘干（右下）地盘干（左下）
            tg = pan["天盤"].get(p, "")
            dg = pan["地盤"].get(p, "")
            dr.text((x0 + cell * 0.72 - dr.textlength(tg, font=f_stem) / 2, y0 + cell * 0.72),
                    tg, font=f_stem, fill=GOLD_HI)
            dr.text((x0 + cell * 0.28 - dr.textlength(dg, font=f_stem2) / 2, y0 + cell * 0.73),
                    dg, font=f_stem2, fill=GOLD_DIM)
            # 空亡 / 马星标记
            marks = []
            if p in kong_palaces:
                marks.append(("空", RED))
            if p == ma_palace:
                marks.append(("馬", GOLD))
            mx = x0 + cell * 0.08
            for mt, mc in marks:
                dr.text((mx, y0 + cell * 0.86), mt, font=f_mark, fill=mc)
                mx += cell * 0.14

    # 外框与网格线
    dr.rectangle([gx, gy, gx + side, gy + side], outline=GOLD, width=max(1, int(3 * s)))
    for i in (1, 2):
        dr.line([gx + i * cell, gy, gx + i * cell, gy + side], fill=LINE, width=max(1, int(2 * s)))
        dr.line([gx, gy + i * cell, gx + side, gy + i * cell], fill=LINE, width=max(1, int(2 * s)))

    # ---------- 底部 ----------
    if not compact:
        f_foot = load_font("NotoSerifSC.ttf", int(26 * s), 400)
        foot = f"旬空 {pan['旬空']['日空']}（日）{pan['旬空']['時空']}（時） · 驛馬 {pan['馬星']['驛馬']} · 拆補法"
        fy = gy + side + 14 * s
        dr.text(((width - dr.textlength(foot, font=f_foot)) / 2, fy), foot, font=f_foot, fill=GOLD_DIM)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD，默认今天（北京时间）")
    ap.add_argument("--hour", type=int, default=None)
    ap.add_argument("--minute", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(HERE, "docs"))
    args = ap.parse_args()

    now = datetime.now(TZ)
    if args.date:
        y, m, d = map(int, args.date.split("-"))
        dt = now.replace(year=y, month=m, day=d,
                         hour=args.hour if args.hour is not None else now.hour,
                         minute=args.minute, second=0, microsecond=0)
    else:
        dt = now.replace(hour=args.hour if args.hour is not None else now.hour,
                         minute=args.minute, second=0, microsecond=0)

    pan = get_pan(dt)
    meta = build_meta(dt, pan)
    os.makedirs(args.out, exist_ok=True)
    render(meta, 2400, 2400, scale=2).save(os.path.join(args.out, "today.png"))
    render(meta, 2400, 1200, scale=2).save(os.path.join(args.out, "today_medium.png"))
    with open(os.path.join(args.out, "today.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f"OK {dt:%Y-%m-%d %H:%M} {pan['干支']} {pan['排局']} -> {args.out}")


if __name__ == "__main__":
    main()
