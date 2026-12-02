"""Evidence screenshots: render PDF page regions, box the matching lines, add a caption banner.

Usage:
    python3 -I tools/annotate_pdf.py spec.json

spec.json is a list of jobs:
[{"out": "evidence/img/K01.png",
  "caption": "Title line\\n1 — what mark 1 shows; 2 — ...",
  "parts": [{"pdf": "file.pdf", "page": 127, "dpi": 200,
             "crop": [0, 0.1, 1, 0.5],          # fractions of the page, or
             "auto": [0.01, 0.012],             # crop to the marks with top/bottom padding
             "marks": [{"re": "^Total", "color": "blue", "label": "1",
                        "x": [0, 0.5],          # optional: column limits (fractions of width)
                        "nth": 0,               # optional: only the n-th match (negative ok)
                        "mode": "row",          # "row" (whole table row) or "word"
                        "pad": 2},              # padding in PDF points
                       {"box": [0.1, 0.2, 0.9, 0.3], "color": "red", "label": "2"}]}]}]

Several parts are stacked vertically with a grey separator. Colours: green (main value),
blue (totals, headcount), orange (additional facts), red (errors in the source).
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

COLORS = {"red": (220, 30, 30), "green": (20, 150, 60), "blue": (30, 80, 220), "orange": (235, 130, 0)}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def page_words(pdf, page):
    """Return page width/height and lines [(text, [(x0, y0, x1, y1, word), ...]), ...]."""
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "b.html")
        subprocess.run(["pdftotext", "-q", "-bbox-layout", "-f", str(page), "-l", str(page), pdf, out], check=True)
        txt = open(out, encoding="utf-8").read()
    pg = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', txt)
    W, H = float(pg.group(1)), float(pg.group(2))
    wre = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', re.S)
    lines, words = [], []
    for ln in re.findall(r"<line[^>]*>(.*?)</line>", txt, re.S):
        ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in wre.findall(ln)]
        if ws:
            words.extend(ws)
            lines.append((" ".join(w[4] for w in ws), ws))
    return W, H, lines, words


def render(pdf, page, dpi):
    with tempfile.TemporaryDirectory() as td:
        base = os.path.join(td, "p")
        subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-png", pdf, base], check=True)
        f = [x for x in os.listdir(td) if x.endswith(".png")][0]
        return Image.open(os.path.join(td, f)).convert("RGB")


def find_marks(part, W, lines):
    """Return list of (y0, y1) of the lines selected by the marks (PDF points)."""
    ys = []
    for m in part.get("marks", []):
        if "re" not in m:
            continue
        rx = re.compile(m["re"])
        hits = [ws for t, ws in lines if rx.search(t)]
        if "x" in m:
            hits = [ws for ws in hits if m["x"][0] * W <= (ws[0][0] + ws[-1][2]) / 2 <= m["x"][1] * W]
        if m.get("nth") is not None and hits:
            hits = [hits[m["nth"]]]
        for ws in hits:
            ys.append((min(w[1] for w in ws), max(w[3] for w in ws)))
    return ys


def part_image(part):
    pdf, page, dpi = part["pdf"], part["page"], part.get("dpi", 200)
    W, H, lines, words = page_words(pdf, page)
    img = render(pdf, page, dpi)
    if (img.width > img.height) != (W > H):  # rotated page
        W, H = H, W
    sx, sy = img.width / W, img.height / H
    d = ImageDraw.Draw(img)
    lw = part.get("lw", max(2, dpi // 40))
    lab_font = ImageFont.truetype(FONT_B, max(14, dpi // 6))

    def label(box, text, col):
        tx, ty = box[0] - lab_font.size * 1.6, box[1] - 2
        if tx < 0:
            tx = box[2] + 4
        d.ellipse([tx, ty, tx + lab_font.size * 1.4, ty + lab_font.size * 1.4], fill=col)
        d.text((tx + lab_font.size * 0.7, ty + lab_font.size * 0.7), text, fill="white", font=lab_font, anchor="mm")

    for m in part.get("marks", []):
        col = COLORS[m.get("color", "red")]
        if "box" in m:
            b = m["box"]
            box = [b[0] * img.width, b[1] * img.height, b[2] * img.width, b[3] * img.height]
            d.rectangle(box, outline=col, width=lw)
            if m.get("label"):
                label(box, m["label"], col)
            continue
        rx = re.compile(m["re"])
        hits = [ws for t, ws in lines if rx.search(t)]
        if "x" in m:
            hits = [ws for ws in hits if m["x"][0] * W <= (ws[0][0] + ws[-1][2]) / 2 <= m["x"][1] * W]
        if not hits:
            print(f"  !! no match on page {page}: {m['re']}", file=sys.stderr)
            continue
        if m.get("nth") is not None:
            hits = [hits[m["nth"]]]
        for ws in hits:
            y0, y1 = min(w[1] for w in ws), max(w[3] for w in ws)
            if m.get("mode", "row") == "row":
                band = [w for w in words if y0 - 1 <= (w[1] + w[3]) / 2 <= y1 + 1]
                if "x" in m:
                    band = [w for w in band if m["x"][0] * W <= (w[0] + w[2]) / 2 <= m["x"][1] * W] or ws
                x0, x1 = min(w[0] for w in band), max(w[2] for w in band)
            else:
                x0, x1 = min(w[0] for w in ws), max(w[2] for w in ws)
            pad = m.get("pad", 2)
            box = [(x0 - pad) * sx, (y0 - pad) * sy, (x1 + pad) * sx, (y1 + pad) * sy]
            d.rectangle(box, outline=col, width=lw)
            if m.get("label"):
                label(box, m["label"], col)
                m = dict(m, label=None)  # label only the first matched line of this mark
    crop = part.get("crop")
    if part.get("auto"):
        ys = find_marks(part, W, lines)
        if ys:
            a, b = part["auto"]
            x0, x1 = (crop or [0, 0, 1, 1])[0], (crop or [0, 0, 1, 1])[2]
            crop = [x0, max(0, min(y for y, _ in ys) / H - a), x1, min(1, max(y for _, y in ys) / H + b)]
    if crop:
        img = img.crop((int(crop[0] * img.width), int(crop[1] * img.height), int(crop[2] * img.width), int(crop[3] * img.height)))
    return img


def wrap(text, font, width):
    out, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if font.getlength(t) <= width or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


def finish(out, caption, img):
    if caption:
        title, _, body = caption.partition("\n")
        fb = ImageFont.truetype(FONT_B, max(16, img.width // 75))
        f = ImageFont.truetype(FONT, max(15, img.width // 85))
        pad = 14
        tl = wrap(title, fb, img.width - 2 * pad)
        bl = wrap(body, f, img.width - 2 * pad) if body else []
        h = pad * 2 + len(tl) * int(fb.size * 1.35) + len(bl) * int(f.size * 1.45)
        canvas = Image.new("RGB", (img.width, img.height + h + 2), (255, 255, 255))
        d = ImageDraw.Draw(canvas)
        d.rectangle([0, 0, img.width, h], fill=(244, 244, 238))
        d.line([0, h, img.width, h], fill=(200, 200, 195), width=2)
        y = pad
        for line in tl:
            d.text((pad, y), line, fill=(15, 15, 15), font=fb)
            y += int(fb.size * 1.35)
        for line in bl:
            d.text((pad, y), line, fill=(30, 30, 30), font=f)
            y += int(f.size * 1.45)
        canvas.paste(img, (0, h + 2))
        img = canvas
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, optimize=True)
    print("saved", out, img.size)


def main():
    for job in json.load(open(sys.argv[1], encoding="utf-8")):
        imgs = [part_image(p) for p in job["parts"]]
        w = max(i.width for i in imgs)
        h = sum(i.height for i in imgs) + 10 * (len(imgs) - 1)
        img = Image.new("RGB", (w, h), (200, 200, 200))
        y = 0
        for i in imgs:
            img.paste(i, (0, y))
            y += i.height + 10
        finish(job["out"], job.get("caption", ""), img)


if __name__ == "__main__":
    main()
