"""Draw the 5 December 2026 late edition: one broadsheet page that
sums up the day in 28 numbered stories. Every block is measured
before it is drawn; a block that cannot fit its zone stops the run
instead of overflowing onto its neighbour.
"""

import hashlib
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STORIES = os.path.join(HERE, "headlines.json")
OUT = os.path.join(HERE, "entry.png")

PAGE = (1024, 1024)
PAPER = (252, 250, 245)
INK = (24, 23, 22)
SOFT = (112, 105, 97)
ACCENT = (156, 42, 36)
LEFT = 40
RIGHT = 1024 - LEFT
MID = 512

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load(path, size):
    return ImageFont.truetype(path, size)


def width_of(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def height_of(draw, text, font):
    box = draw.textbbox((0, 0), text, font=font)
    return box[3] - box[1]


def fit(draw, text, path, size, limit):
    while size > 8:
        font = load(path, size)
        if width_of(draw, text, font) <= limit:
            return font
        size -= 1
    raise SystemExit("cannot fit text: " + text)


def wrap_lines(draw, text, font, limit):
    lines = []
    current = ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if width_of(draw, trial, font) <= limit:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def put_lines(draw, x, y, lines, font, fill, leading):
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += leading
    return y


def need(condition, message):
    if not condition:
        raise SystemExit("layout overflow: " + message)


def centred(draw, y, text, font, fill):
    w = width_of(draw, text, font)
    draw.text(((1024 - w) / 2, y), text, font=font, fill=fill)


def rule(draw, y, weight=2):
    draw.line([(LEFT, y), (RIGHT, y)], fill=INK, width=weight)


def masthead(draw, data):
    title = load(SERIF, 42)
    centred(draw, 20, data["title"].upper(), title, INK)
    sub = load(SANS, 18)
    line = data["date"].upper() + "  ·  " + data["edition"].upper()
    centred(draw, 72, line, sub, SOFT)
    rule(draw, 102, 3)
    rule(draw, 108, 1)


def hero(draw, story):
    kicker = load(SANS_BOLD, 19)
    draw.text((LEFT, 122), story["kicker"], font=kicker, fill=ACCENT)
    number = fit(draw, story["number"], SANS_BOLD, 118, 520)
    draw.text((LEFT, 146), story["number"], font=number, fill=INK)
    caption = load(SANS_BOLD, 18)
    lines = wrap_lines(draw, story["caption"], caption, 520)
    end = put_lines(draw, LEFT, 272, lines, caption, INK, 24)
    need(end <= 330, "hero caption")
    detail = load(SANS, 19)
    lines = []
    for item in story["details"]:
        lines.extend(wrap_lines(draw, item, detail, 360))
    end = put_lines(draw, 612, 140, lines, detail, INK, 26)
    need(end <= 330, "hero details")
    rule(draw, 340)


def pair_row(draw, stories):
    top = 356
    draw.line([(MID, top), (MID, 512)], fill=SOFT, width=1)
    for x, story in zip((LEFT, 528), stories):
        number = load(SANS_BOLD, 56)
        draw.text((x, top), story["number"], font=number, fill=INK)
        label = load(SANS_BOLD, 17)
        draw.text((x, 424), story["label"], font=label, fill=ACCENT)
        body = load(SANS, 16)
        lines = wrap_lines(draw, story["text"], body, 440)
        end = put_lines(draw, x, 450, lines, body, INK, 20)
        need(end <= 516, "pair text: " + story["number"])
    rule(draw, 524)


def tile_row(draw, stories):
    top = 540
    for x in (362, 684):
        draw.line([(x, top), (x, 668)], fill=SOFT, width=1)
    for x, story in zip((LEFT, 374, 696), stories):
        number = load(SANS_BOLD, 44)
        draw.text((x, top), story["number"], font=number, fill=INK)
        label = load(SANS_BOLD, 15)
        draw.text((x, 592), story["label"], font=label, fill=ACCENT)
        body = load(SANS, 15)
        lines = wrap_lines(draw, story["text"], body, 272)
        end = put_lines(draw, x, 616, lines, body, INK, 19)
        need(end <= 672, "tile text: " + story["number"])
    rule(draw, 680)


def card_row(draw, stories):
    top = 696
    draw.line([(MID, top), (MID, 812)], fill=SOFT, width=1)
    for x, story in zip((LEFT, 528), stories):
        head = fit(draw, story["headline"], SANS_BOLD, 22, 440)
        draw.text((x, top), story["headline"], font=head, fill=INK)
        body = load(SANS, 16)
        lines = wrap_lines(draw, story["text"], body, 440)
        end = put_lines(draw, x, top + 32, lines, body, INK, 20)
        need(end <= 816, "card text: " + story["headline"])
    rule(draw, 824)


def briefs(draw, items, footer_text):
    kick = load(SANS_BOLD, 15)
    draw.text((LEFT, 838), "IN BRIEF", font=kick, fill=ACCENT)
    small = load(SANS, 11)
    w = width_of(draw, footer_text, small)
    draw.text((RIGHT - w, 841), footer_text, font=small, fill=SOFT)
    half = (len(items) + 1) // 2
    columns = ((LEFT, items[:half]), (528, items[half:]))
    for x, column in columns:
        y = 862
        for item in column:
            font = fit(draw, "·  " + item, SANS, 13, 440)
            draw.text((x, y), "·  " + item, font=font, fill=INK)
            y += 15.5
        need(y - 15.5 + 13 <= 1020, "briefs column")


def main():
    with open(STORIES, encoding="utf-8") as handle:
        data = json.load(handle)
    img = Image.new("RGB", PAGE, PAPER)
    draw = ImageDraw.Draw(img)
    masthead(draw, data)
    hero(draw, data["hero"])
    pair_row(draw, data["pairs"])
    tile_row(draw, data["tiles"])
    card_row(draw, data["cards"])
    briefs(draw, data["briefs"], data["footer"])
    img.save(OUT, format="PNG")
    with open(OUT, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    print("wrote", OUT, os.path.getsize(OUT), "bytes, sha256", digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
