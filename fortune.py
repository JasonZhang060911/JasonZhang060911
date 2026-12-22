"""Casts a hexagram for one day and draws it turning into the program that reads it.

    python fortune.py                 today, Toronto time
    python fortune.py 2026-12-25      any other day

Method: number casting, after the Plum Blossom school (梅花易數), adapted so that
the lower trigram is always me and the upper trigram is the day.

    me    = my birth number        mod 8
    day   = year + month + day     mod 8   (lunar; the year counts by its branch)
    line  = both numbers together  mod 6   (the line that changes)

The reading compares the two trigrams' elements (wuxing), then adds what the
changing line itself says: good fortune lifts it one step, misfortune drops it two.
Needs: pip install lunar_python   (tzdata on Windows; fonttools only if you change the Chinese text)
"""
import hashlib
import json
import math
import random
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# ---- settings ----
BIRTH_NUMBER = 43                 # year branch + lunar month + lunar day + hour branch
INK = {"dark": "#ece8df", "light": "#1b1a18"}
TIMEZONE = "America/Toronto"
FONT = "C:/Windows/Fonts/NotoSerifSC-VF.ttf"
LATIN_FONTS = {"m": "C:/Windows/Fonts/CascadiaMono.ttf", "s": "C:/Windows/Fonts/NotoSansSC-VF.ttf"}   # code, English
# ------------------

# README.md is written from this on every run
README = """<picture>
  <source media="(prefers-color-scheme: dark) and (prefers-reduced-motion: reduce)" srcset="{dark-still}">
  <source media="(prefers-reduced-motion: reduce)" srcset="{light-still}">
  <source media="(prefers-color-scheme: dark)" srcset="{dark}">
  <img alt="Today's hexagram, written in ink, then turned into the six lines of code that read it" src="{light}" width="100%">
</picture>
"""

HERE = Path(__file__).parent
# number: name, bits from the bottom line up, image, element
TRIGRAMS = {1: ("乾", "111", "天", "金"), 2: ("兌", "110", "澤", "金"), 3: ("離", "101", "火", "火"), 4: ("震", "100", "雷", "木"),
            5: ("巽", "011", "風", "木"), 6: ("坎", "010", "水", "水"), 7: ("艮", "001", "山", "土"), 0: ("坤", "000", "地", "土")}
FEEDS = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
RULES = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

THEMES = {  # what the day's hexagram is about
    # when my trigram is 離, fire
    "同人": ("找对人，一起做更快。", "Find your people. It goes faster together."),
    "革": ("旧的该换了，等时机到就动手。", "Time to change the old thing. Wait for the moment, then move."),
    "離": ("心里亮着，别烧过头。", "Burn bright, but don't burn out."),
    "豐": ("正当最旺，趁亮把事办了。", "You are at full noon. Use the light."),
    "家人": ("先顾好身边的人和事。", "Look after what is close to home."),
    "既濟": ("事情成了，收尾别松劲。", "It is done. Don't slip at the finish."),
    "賁": ("可以讲究，别只剩好看。", "Make it beautiful, but make it real."),
    "明夷": ("光先收着，不必让人看见。", "Keep your light low for now. It is still lit."),
    # when it is 震, thunder
    "无妄": ("别抱侥幸，照实来。", "No shortcuts. Play it straight."),
    "隨": ("顺势而行，不必争先。", "Go with it. No need to lead."),
    "噬嗑": ("有块硬骨头，咬开就通了。", "Something hard is in the way. Bite through."),
    "震": ("会有点动静，惊一下就过去。", "A jolt first, then laughter."),
    "益": ("有人添力，见好就学。", "Help arrives. Learn from it."),
    "屯": ("开头难，先站稳再走。", "Beginnings are hard. Find your footing."),
    "頤": ("管好嘴，吃什么，说什么。", "Mind what goes into your mouth, and what comes out."),
    "復": ("走远的会回来，正好重新开始。", "What left comes back. A good day to begin again."),
}


LUCK = [  # from worst to best
    ("慎", "今天少硬碰，稳住就好。", "Hold steady today."),
    ("平", "今天付出多回报慢，留点力气。", "You give more than you get today."),
    ("小吉", "今天听你的，但要自己出力。", "The day gives way if you push."),
    ("吉", "今天顺手，照常往前。", "The day runs your way. Carry on."),
    ("大吉", "今天在帮你，想做的就去做。", "The day is on your side. Do the thing."),
]


def wuxing(me, day, line=""):
    """How the day's element treats mine, then moved by what the changing line says."""
    if FEEDS[day] == me:
        score, why = 4, f"{day}生{me}"
    elif day == me:
        score, why = 3, f"同{me}　比和"
    elif RULES[me] == day:
        score, why = 2, f"{me}克{day}"
    elif FEEDS[me] == day:
        score, why = 1, f"{me}生{day}"
    else:
        score, why = 0, f"{day}克{me}"
    good, bad = "吉" in line, "凶" in line
    if good != bad:
        score += 1 if good else -2
        why += "　爻吉" if good else "　爻凶"
    return LUCK[max(0, min(4, score))] + (why,)


def cast(when):
    from lunar_python import Solar
    lunar = Solar.fromYmd(when.year, when.month, when.day).getLunar()
    n = BRANCHES.index(lunar.getYearZhi()) + 1 + abs(lunar.getMonth()) + lunar.getDay()
    me, day = TRIGRAMS[BIRTH_NUMBER % 8], TRIGRAMS[n % 8]
    line = (n + BIRTH_NUMBER) % 6 or 6
    bits = me[1] + day[1]
    after = bits[:line-1] + str(1 - int(bits[line-1])) + bits[line:]
    texts = json.loads((HERE / "data" / "lines.json").read_text("utf-8"))
    names = json.loads((HERE / "data" / "hexagrams.json").read_text("utf-8"))
    assert int(me[1], 2) << 3 | int(day[1], 2) == int(bits, 2)                # the code in the picture is true
    assert int(bits, 2) ^ 1 << (6 - line) == int(after, 2)
    name = names[bits]
    luck, advice, advice_en, why = wuxing(me[3], day[3], texts[name][line-1])
    theme, theme_en = THEMES[name]
    return dict(name=name, bits=bits, line=line, after=after, after_name=names[after], me=me, day=day,
                text=texts[name][line-1], luck=luck, why=why, zh=theme + advice, en=f"{theme_en} {advice_en}",
                date=f"{lunar.getYearInGanZhi()}年{lunar.getMonthInChinese()}月{lunar.getDayInChinese()}", term=lunar.getJieQi())


# ---------- drawing ----------
W, H, N, TOTAL = 960, 372, 9, 12.0
ROW0, PITCH, GUTTER, CODE, NOTE = 44, 35, 46, 84, 420       # code rows
CHAR, CODE_SIZE = 11.4, 19.4                                # width of one code character, and its size
HALF_CYCLE = 9.0                                            # seconds between one change and the next
HEX_X, HEX_W = 340, 168                                     # where the hexagram is written
rng = random.Random(24)

def lerp_line(x1, y1, x2, y2):
    return [(x1 + (x2-x1)*i/(N-1), y1 + (y2-y1)*i/(N-1)) for i in range(N)]

def half_ring(cx, cy, side):
    a = [(-90 + 180*i/(N-1)) for i in range(N)]
    return [(cx + side*6.4*math.cos(math.radians(d)), cy + 9.6*math.sin(math.radians(d))) for d in a]

def tween(A, B, u):
    """Turn and bend from A to B, instead of sliding points straight across."""
    def parts(p):
        cx, cy = sum(x for x, _ in p)/N, sum(y for _, y in p)/N
        a = math.atan2(p[-1][1]-p[0][1], p[-1][0]-p[0][0])
        c, s = math.cos(-a), math.sin(-a)
        return cx, cy, a, [((x-cx)*c-(y-cy)*s, (x-cx)*s+(y-cy)*c) for x, y in p]
    (ax, ay, aa, al), (bx, by, ba, bl) = parts(A[0]), parts(B[0])
    ang = aa + ((ba-aa+math.pi) % (2*math.pi) - math.pi)*u
    cx, cy, c, s, k = ax+(bx-ax)*u, ay+(by-ay)*u, math.cos(ang), math.sin(ang), min(1, u)
    pts = []
    for (x1, y1), (x2, y2) in zip(al, bl):
        x, y = x1+(x2-x1)*k, y1+(y2-y1)*k
        pts.append((cx + x*c - y*s, cy + x*s + y*c))
    return pts, [a+(b-a)*k for a, b in zip(A[1], B[1])]

def outline(p):
    pts, w = p
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        (x0, y0), (x1, y1) = pts[max(0, i-1)], pts[min(N-1, i+1)]
        d = math.hypot(x1-x0, y1-y0) or 1
        nx, ny = -(y1-y0)/d*w[i]/2, (x1-x0)/d*w[i]/2
        left.append((x+nx, y+ny)); right.append((x-nx, y-ny))
    ring = left + right[::-1]                                # rounded: curve through the midpoints
    mids = [((x+u)/2, (y+v)/2) for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1])]
    return f"M{mids[-1][0]:.1f} {mids[-1][1]:.1f}" + "".join(
        f"Q{x:.1f} {y:.1f} {u:.1f} {v:.1f}" for (x, y), (u, v) in zip(ring, mids)) + "Z"

smooth = lambda u: u*u*(3-2*u)
glide = lambda u: u*u*u*(u*(6*u - 15) + 10)                 # starts and stops without a jolt

def brush(x1, x2, y):
    """One written stroke: pressed at the start, dragged, lifted dry at the end."""
    prof = [.7, 1.16, 1.04, .92, .87, .9, .98, 1.1, .5]
    tilt = rng.uniform(-1.6, .4)
    pts = lerp_line(x1, y - tilt, x2, y + tilt)
    return [(x, yy + rng.uniform(-.6, .6)) for x, yy in pts], [17*p*rng.uniform(.94, 1.06) for p in prof]

def animate(attr, frames, extra=""):
    frames = [(max(0, t), v) for t, v in frames]
    if frames[0][0] > 0:
        frames.insert(0, (0, frames[0][1]))
    frames.append((TOTAL, frames[-1][1]))
    return (f'<animate attributeName="{attr}" dur="{TOTAL}s" {extra}keyTimes="{";".join(f"{t/TOTAL:.4f}" for t, _ in frames)}" '
            f'values="{";".join(str(v) for _, v in frames)}"/>')

def breathe(before, after, row):
    """Forever after: digits fold back into lines, one line changes, lines unfold into digits.

    before and after are (digit, small line) for the cast hexagram and the changed one.
    """
    wait, frames, here, there = row*.13, [], after, before
    def move(t, dur, a, b):
        steps = 16 if a is not b else 1
        frames.extend((t + dur*k/steps, outline(tween(a, b, glide(k/steps)) if 0 < k < steps else (a, b)[k > 0])) for k in range(steps + 1))
    for t in (0, HALF_CYCLE):
        move(t + 1.2 + wait, 1.3, here[0], here[1])
        move(t + 4.1, .9, here[1], there[1])
        move(t + 6.0 + wait, 1.3, there[1], there[0])
        here, there = there, here
    loop = 2*HALF_CYCLE
    frames = [(0, frames[0][1])] + frames + [(loop, frames[-1][1])]
    return (f'<animate attributeName="d" begin="{TOTAL}s" dur="{loop}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{t/loop:.4f}" for t, _ in frames)}" values="{";".join(v for _, v in frames)}"/>')

def fade(body, at, dur=.7, moving=True):
    return f'<g>{animate("opacity", [(at, 0), (at + dur, 1)]) if moving else ""}{body}</g>'


class Glyphs:
    """Character outlines, stored so the picture looks the same on every device."""
    def __init__(self):
        self.file = HERE / "data" / "glyphs.json"
        self.known = json.loads(self.file.read_text("utf-8")) if self.file.exists() else {}
        self.latin_file = HERE / "data" / "latin.json"
        self.latin = json.loads(self.latin_file.read_text("utf-8")) if self.latin_file.exists() else self.learn_latin()
        self.used, self.used_latin = set(), set()

    def learn_latin(self):
        """Width and outline of every printable ASCII character, in 1000 units, on the baseline."""
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.ttLib import TTFont
        faces = {}
        for face, file in LATIN_FONTS.items():
            font = TTFont(file)
            glyphs, cmap, k = font.getGlyphSet(location={"wght": 400}), font.getBestCmap(), 1000 / font["head"].unitsPerEm
            faces[face] = {}
            for code in range(32, 127):
                pen, glyph = SVGPathPen(glyphs, ntos=lambda n: f"{n:.0f}"), glyphs[cmap[code]]
                glyph.draw(TransformPen(pen, (k, 0, 0, -k, 0, 0)))
                faces[face][chr(code)] = [round(glyph.width*k, 1), pen.getCommands()]
        self.latin_file.write_text(json.dumps(faces, sort_keys=True), "utf-8")
        return faces

    def width(self, face, text, size):
        return sum(self.latin[face][c][0] for c in text) * size / 1000

    def text(self, face, text, x, y, size, step=None):
        """Latin text on the baseline y. step forces one width per character."""
        out = []
        for c in text:
            if c != " ":
                self.used_latin.add((face, c))
                out.append(f'<use href="#{face}{ord(c):x}" transform="translate({x:.1f} {y}) scale({size/1000:.4f})"/>')
            x += step or self.latin[face][c][0] * size / 1000
        return "".join(out)

    def learn(self, chars):
        new = sorted(set(chars) - set(self.known) - set(" \u3000"))
        if not new:
            return
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.ttLib import TTFont
        font = TTFont(FONT)
        glyphs, cmap, k = font.getGlyphSet(location={"wght": 500}), font.getBestCmap(), 1000 / font["head"].unitsPerEm
        for ch in new:
            pen = SVGPathPen(glyphs, ntos=lambda n: f"{n:.0f}")
            glyphs[cmap[ord(ch)]].draw(TransformPen(pen, (k, 0, 0, -k, 0, 880)))
            self.known[ch] = pen.getCommands()
        self.file.write_text(json.dumps(self.known, ensure_ascii=False, sort_keys=True), "utf-8")

    def put(self, ch, x, y, size):
        """Top left corner of the character's square at x, y."""
        self.used.add(ch)
        return f'<use href="#g{ord(ch):x}" transform="translate({x:.1f} {y:.1f}) scale({size/1000:.4f})"/>'

    def across(self, text, x, y, size):
        return "".join(self.put(c, x + i*size*1.04, y, size) for i, c in enumerate(text) if c.strip())

    def down(self, text, x, y, size, step=1.16):
        return "".join(self.put(c, x, y + i*size*step, size) for i, c in enumerate(text) if c.strip())

    def defs(self):
        return "<defs>" + "".join(f'<path id="g{ord(c):x}" d="{self.known[c]}"/>' for c in sorted(self.used)) + "".join(
            f'<path id="{f}{ord(c):x}" d="{self.latin[f][c][1]}"/>' for f, c in sorted(self.used_latin)) + "</defs>"


def draw(r, ink, glyphs, moving):
    glyphs.used, glyphs.used_latin = set(), set()
    out, code_at = [], 6.7
    row_time = [code_at + i*.55 for i in range(6)]
    run_at = row_time[3] + .7                               # when the changing line flips

    # the old page: read from right to left
    old = glyphs.down(r["date"] + ("　" + r["term"] if r["term"] else ""), 918, 30, 17, 1.22)
    old = fade(old, .3, moving=moving)
    size = 76 if len(r["name"]) == 1 else 60
    old += fade(glyphs.down(r["name"], 822, 26, size, 1.06), 2.5, moving=moving)
    title, words = r["text"].split("：")
    words = [c for c in words.replace("。", " ").replace("，", " ").replace("；", " ").replace("、", " ").replace("？", " ").strip()]
    column, cols = list(title + " "), []
    for c in words:
        if len(column) >= 9:
            cols.append(column); column = []
        if c != " " or column:
            column.append(c)
    cols.append(column)
    old += fade("".join(glyphs.down("".join(c), 776 - i*33, 32, 21, 1.18) for i, c in enumerate(cols)), 3.1, moving=moving)

    # the six lines
    for i, bit in enumerate(r["bits"]):                      # i = 0 is the bottom line
        y, row = ROW0 + (5-i)*PITCH, 5-i
        x1, x2, gap = HEX_X - HEX_W/2, HEX_X + HEX_W/2, 17
        start, morph = .4 + i*.38, 4.2 + row*.16
        flips = i == r["line"] - 1
        one = (lerp_line(GUTTER, y-9.6, GUTTER, y+9.6), [2.6]*N)
        parts = [(brush(x1, x2, y), one, (half_ring(GUTTER, y, 0), [2.6]*N))] if bit == "1" else [
            (brush(x1, HEX_X-gap, y), (half_ring(GUTTER, y, -1), [2.6]*N), one),
            (brush(HEX_X+gap, x2, y), (half_ring(GUTTER, y, 1), [2.6]*N), one)]
        if bit == "1" and flips:                             # one line has to open into a ring
            parts = [(parts[0][0], one, (half_ring(GUTTER, y, s), [2.6]*N)) for s in (-1, 1)]
        thin = [4.6]*N                                       # the same line again, small enough for the margin
        whole = [(lerp_line(GUTTER-15, y, GUTTER+15, y), thin)]
        halved = [(lerp_line(GUTTER-15, y, GUTTER-4, y), thin), (lerp_line(GUTTER+4, y, GUTTER+15, y), thin)]
        joined = [(lerp_line(GUTTER-15, y, GUTTER+1, y), thin), (lerp_line(GUTTER-1, y, GUTTER+15, y), thin)]
        for j, (ink_line, digit, flipped) in enumerate(parts):
            final, frames = digit, []
            t0, d = start + (j*.26 if bit == "0" else 0), .56 if bit == "1" else .3
            pts, w = ink_line
            for k in range(13):                               # the brush travels left to right
                u = max(.03, smooth(k/12))
                frames.append((t0 + d*k/12, outline(([(pts[0][0]+(x-pts[0][0])*u, pts[0][1]+(yy-pts[0][1])*u) for x, yy in pts], [a*min(1, .3+u) for a in w]))))
            frames += [(morph + 1.5*k/36, outline(tween(ink_line, digit, glide(k/36)) if k else ink_line)) for k in range(37)]
            if flips:
                frames += [(run_at + .8*k/18, outline(tween(digit, flipped, glide(k/18)))) for k in range(19)]
                final = flipped
            anim = ""
            if moving:
                small = halved[j] if bit == "0" else (joined[j] if flips else whole[j])
                small_after = small if not flips else (joined[j] if bit == "0" else halved[j])
                same = (digit, small)
                anim = (animate("d", frames) + animate("opacity", [(t0, 0), (t0 + .01, 1)])
                        + breathe(same, (flipped, small_after) if flips else same, row))
            out.append(f'<path d="{outline(final)}">{anim}</path>')
        if flips and moving:                                 # the old mark for a line about to change
            mx = x2 + 26
            mark = f"M{mx-7} {y-7}l14 14m0-14l-14 14" if bit == "0" else f"M{mx-8} {y}a8 8 0 1 0 16 0a8 8 0 1 0-16 0"
            out.append(f'<path d="{mark}" fill="none" stroke-width="2.6" opacity="0">'
                       f'{animate("opacity", [(3.3, 0), (3.6, 1), (4.3, 1), (4.6, 0)])}</path>')

    # the new page: six lines, six statements
    lower, upper = r["bits"][:3], r["bits"][3:]
    shift = 6 - r["line"]
    code = [(f"day  = 0b{upper}", f"{r['day'][0]}　{r['day'][2]}"), (f"me   = 0b{lower}", f"{r['me'][0]}　{r['me'][2]}"),
            ("gua  = me << 3 | day", r["name"]), (f"gua ^= 1 << {shift}", f"{r['text'][:2]}動　之{r['after_name']}"),
            ("luck = wuxing(me, day, gua)", r["why"]), ("print(luck)", "")]
    for i, (text, note) in enumerate(code):
        y, t = ROW0 + i*PITCH, row_time[i]
        chars = len(text)
        body = glyphs.text("m", text, CODE, y+7, CODE_SIZE, CHAR)
        if note:
            body += f'<g opacity=".6">{glyphs.text("m", "#", NOTE, y+7, CODE_SIZE)}{glyphs.across(note, NOTE+22, y-11, 20)}</g>'
        if moving:
            steps = [(t, 0), (t + .7, CHAR*chars + 8), (t + 1.05, 600)]
            out.append(f'<clipPath id="c{i}"><rect x="{CODE-4}" y="{y-18}" width="600" height="36">{animate("width", steps)}</rect></clipPath>')
            body = f'<g clip-path="url(#c{i})">{body}</g>'
        out.append(body)

    # what the program prints
    done = row_time[5] + .9
    big = 50
    out.append(fade(glyphs.across(r["luck"], GUTTER-7, 276, big), done, .3, moving))
    tx = GUTTER - 7 + len(r["luck"])*big*1.04 + 22
    out.append(fade(glyphs.across(r["zh"], tx, 277, 22), done + .35, .5, moving))
    en_size = min(17, 17 * (W - tx - 40) / glyphs.width("s", r["en"], 17))
    out.append(fade(f'<g opacity=".7">{glyphs.text("s", r["en"], tx, 322, en_size)}</g>', done + .75, .5, moving))
    label = f"{r['name']}，{r['luck']}。{r['zh']} {r['en']}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img"><title>{label}</title>'
            "<style>use{stroke:none}</style>"
            f'{glyphs.defs()}<g fill="{ink}" stroke="{ink}" stroke-width=".7" stroke-linejoin="round" stroke-linecap="round">{old}{"".join(out)}</g></svg>')


def everything():
    """Every character any day could need, so the daily run never needs a font."""
    from lunar_python.util import LunarUtil
    text = (HERE / "data" / "lines.json").read_text("utf-8") + (HERE / "data" / "hexagrams.json").read_text("utf-8")
    text += "".join(zh for zh, _ in THEMES.values()) + "".join("".join(t) for t in TRIGRAMS.values())
    text += "".join("".join(t) for t in LUCK) + "生克同比和爻吉凶" + "甲乙丙丁戊己庚辛壬癸" + BRANCHES
    text += "".join(LunarUtil.MONTH) + "".join(LunarUtil.DAY) + "年月闰動之"
    text += "冬至小寒大寒立春雨水惊蛰春分清明谷雨立夏小满芒种夏至小暑大暑立秋处暑白露秋分寒露霜降立冬小雪大雪"
    return [c for c in text if ord(c) > 0x2fff]


def main():
    global rng
    when = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(ZoneInfo(TIMEZONE)).date()
    r = cast(when)
    glyphs = Glyphs()
    glyphs.learn(everything())
    files = {}
    for theme, ink in INK.items():
        for suffix, moving in (("", True), ("-still", False)):
            rng = random.Random(when.toordinal())
            svg = draw(r, ink, glyphs, moving)
            # the name changes with the picture, so no browser can show yesterday's
            files[theme + suffix] = (f"today-{theme}{suffix}-{hashlib.sha256(svg.encode()).hexdigest()[:8]}.svg", svg)
    assets = HERE / "assets"
    assets.mkdir(exist_ok=True)
    for old in assets.glob("today-*.svg"):
        old.unlink()
    for name, svg in files.values():
        (assets / name).write_text(svg, encoding="utf-8", newline="\n")
    page = README
    for key, (name, _) in files.items():
        page = page.replace("{" + key + "}", f"./assets/{name}")
    (HERE / "README.md").write_text(page, encoding="utf-8", newline="\n")
    print(when, r["date"], r["term"], r["name"], r["bits"], "line", r["line"], "->", r["after_name"], r["luck"], r["why"], r["text"], r["zh"], r["en"])

if __name__ == "__main__":
    main()
