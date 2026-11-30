# 해설 PDF(모두CBT 인쇄본) → 문제/해설 그림 + 정답 → gichul.pack
# 사용: python gichul_pack.py <pdf폴더> <출력파일> [문제수=80]
import sys, os, re, io, json, struct
import pymupdf
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 14)
CIRCLES = []

ZOOM = 1.6
X0, X1 = 30, 566           # 내용 가로 범위(pt)
TOP, BOT = 34, 808          # 페이지 내용 세로 범위(pt)
BLUE = lambda c: c and c[2] > 0.6 and c[0] < 0.3

def is_blue(px):
    r, g, b = px[:3]
    return b > 150 and b - r > 60

def segments(doc):
    """문서 전체에서 (종류, 번호, 페이지, y) 표시들을 읽는 순서대로."""
    marks, circles = [], []
    for pi, page in enumerate(doc):
        words = page.get_text('words')
        for i, w in enumerate(words):
            x0, y0, x1, y1, t = w[:5]
            if x0 > 40: continue
            if t == '문제' and i + 1 < len(words) and re.fullmatch(r'\d+', words[i + 1][4]) and abs(words[i + 1][1] - y0) < 3:
                marks.append(('q', int(words[i + 1][4]), pi, y0, y1))
            elif t == '정답' and i + 2 < len(words) and words[i + 1][4] == '및' and words[i + 2][4] == '해설':
                marks.append(('e', None, pi, y0, y1))
        for dr in page.get_drawings():
            r = dr['rect']
            if r.x0 < 40 and 12 < r.width < 18 and 12 < r.height < 18 and dr.get('color'):
                circles.append((pi, r.y0, r.y1, BLUE(dr['color']), r.x0, r.x1))
    marks.sort(key=lambda m: (m[2], m[3]))
    return marks, circles

def render(doc, cache, pi):
    if pi not in cache:
        pix = doc[pi].get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=pymupdf.Rect(X0, 0, X1, 842))
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        # 보기 동그라미를 모두 똑같이 다시 그려 정답 표시(파란색)를 지움
        dr = ImageDraw.Draw(im)
        for c in CIRCLES:
            if c[0] != pi: continue
            x0, y0, x1, y1 = (c[4] - X0) * ZOOM, c[1] * ZOOM, (c[5] - X0) * ZOOM, c[2] * ZOOM
            dr.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill='white')
            dr.ellipse((x0 + 1, y0 + 1, x1 - 1, y1 - 1), outline=(205, 211, 211), width=2)
            t = str(c[6]); bb = dr.textbbox((0, 0), t, font=FONT)
            dr.text(((x0 + x1) / 2 - (bb[0] + bb[2]) / 2, (y0 + y1) / 2 - (bb[1] + bb[3]) / 2), t, fill=(56, 64, 64), font=FONT)
        cache[pi] = im
    return cache[pi]

def crop(doc, cache, a, b, hide_blue=False):
    """a=(page, y) 부터 b=(page, y) 까지 잘라 세로로 이어 붙임."""
    parts = []
    for pi in range(a[0], b[0] + 1):
        y0 = a[1] if pi == a[0] else TOP
        y1 = b[1] if pi == b[0] else BOT
        if y1 - y0 < 2: continue
        im = render(doc, cache, pi).crop((0, int(y0 * ZOOM), int((X1 - X0) * ZOOM), int(y1 * ZOOM)))
        parts.append(trim(im))
    parts = [p for p in parts if p is not None]
    if not parts: return None
    W = max(p.width for p in parts); H = sum(p.height for p in parts) + 8 * (len(parts) - 1)
    out = Image.new('RGB', (W, H), 'white'); y = 0
    for p in parts: out.paste(p, (0, y)); y += p.height + 8
    if hide_blue:
        px = out.load(); lim = int(30 * ZOOM)
        for yy in range(out.height):
            for xx in range(lim):
                if is_blue(px[xx, yy]): px[xx, yy] = (200, 205, 205)
    return out

def trim(im):
    g = im.convert('L'); w, h = g.size
    # 페이지 머리말(날짜·주소)이 남지 않게 아래·위 빈 줄 제거
    rows = [y for y in range(h) if min(g.crop((0, y, w, y + 1)).getdata()) < 235]
    if not rows: return None
    return im.crop((0, max(0, rows[0] - 4), w, min(h, rows[-1] + 5)))

def encode(im):
    g = im.convert('L').quantize(16, dither=Image.Dither.NONE)
    b = io.BytesIO(); g.save(b, 'PNG', optimize=True); return b.getvalue()

def do_pdf(path, nmax):
    doc = pymupdf.open(path); cache = {}
    marks, circles = segments(doc)
    CIRCLES.clear()
    qs = {}
    for i, m in enumerate(marks):
        if m[0] != 'q' or m[1] > nmax: continue
        n = m[1]
        e = marks[i + 1]; assert e[0] == 'e', (path, n)
        nxt = marks[i + 2] if i + 2 < len(marks) else ('end', None, len(doc) - 1, BOT, BOT)
        qa, qb = (m[2], m[4] + 3), (e[2], e[3] - 6)
        ea, eb = (e[2], e[4] + 3), (nxt[2], nxt[3] - 6)
        inq = [c for c in circles if (c[0], c[1]) > (qa[0], qa[1]) and (c[0], c[2]) < (qb[0], qb[1] + 6)]
        assert len(inq) == 4 and sum(c[3] for c in inq) == 1, (path, n, len(inq), sum(c[3] for c in inq))
        ans = [c[3] for c in inq].index(True) + 1
        for k, c in enumerate(inq): CIRCLES.append(c + (k + 1,))
        for pi in {c[0] for c in inq}: cache.pop(pi, None)
        qi = crop(doc, cache, qa, qb); ei = crop(doc, cache, ea, eb)
        qs[n] = (encode(qi), encode(ei), ans)
        if len(cache) > 6:
            for k in sorted(cache)[:-3]: del cache[k]
    assert sorted(qs) == list(range(1, nmax + 1)), (path, len(qs))
    return qs

def main():
    src, out = sys.argv[1], sys.argv[2]; nmax = int(sys.argv[3]) if len(sys.argv) > 3 else 80
    index, blob = {}, bytearray()
    for f in sorted(os.listdir(src)):
        mt = re.match(r'(\d\d)_(\d)_', f)
        if not mt or not f.endswith('.pdf'): continue
        key = f'20{mt[1]}-{mt[2]}'
        qs = do_pdf(os.path.join(src, f), nmax); rows = []
        for n in range(1, nmax + 1):
            q, e, a = qs[n]
            rows.append([len(blob), len(q), len(blob) + len(q), len(e), a]); blob += q + e
        index[key] = rows
        print(key, f'{len(blob) / 1e6:.1f}MB', flush=True)
    head = json.dumps({'v': 1, 'n': nmax, 'sets': index}, separators=(',', ':')).encode()
    with open(out, 'wb') as fo:
        fo.write(b'GCHL1\n'); fo.write(struct.pack('<I', len(head))); fo.write(head); fo.write(blob)
    print('done', out, os.path.getsize(out) / 1e6, 'MB')

if __name__ == '__main__':
    main()
