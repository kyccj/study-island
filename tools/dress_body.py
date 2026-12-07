# 원피스를 "입은" 캐릭터 그림 만들기: player.png의 셔츠·반바지 화소를 원피스 색으로 칠하고
# 반바지 아래로 치마 단을 2줄 넓혀 그린다. 몸 모양·그림자·걷는 모습을 그대로 따라간다.
# 사용: python tools/dress_body.py   (assets/a/player_d_<id>.png 생성, pillow 필요)
import colorsys, os
from PIL import Image

A = os.path.join(os.path.dirname(__file__), '..', 'assets', 'a')
FW, FH = 36, 48
OUT = (62, 32, 44)  # 테두리 색

LOOK = {
    'white':   dict(c=(248, 243, 234), hem=(255, 255, 255), lace=True),
    'flower':  dict(c=(250, 238, 200), pat='dot', a=(240, 140, 150), a2=(244, 196, 80)),
    'gingham': dict(c=(252, 222, 218), pat='check', a=(236, 140, 132)),
    'sailor':  dict(c=(64, 76, 128), collar=(255, 255, 255), bow=(214, 64, 60)),
    'overall': dict(c=(98, 132, 196), blouse=(255, 250, 240)),
    'frill':   dict(c=(248, 182, 196), hem=(255, 236, 240), bow=(222, 104, 132), lace=True, tier=True),
    'star':    dict(c=(84, 70, 150), pat='star', a=(246, 212, 96), collar=(246, 212, 96)),
    'lemon':   dict(c=(248, 216, 86), pat='dot', a=(255, 255, 255), collar=(255, 255, 255)),
    'wetsuit': dict(c=(44, 54, 104), a=(64, 196, 216), full=True, flare=0),
}

def hls(c):
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c[:3])); return h * 360, l, s

def kind(c):
    if c[3] < 128: return None
    h, l, s = hls(c)
    if 34 <= h <= 65 and s > .45: return 'shirt'
    if 70 <= h <= 180 and s > .08 and l < .75: return 'shorts'
    if (.3 * c[0] + .59 * c[1] + .11 * c[2]) > 140 and c[0] > 200 and h < 40: return 'skin'
    return 'other'

def shade(base, k):
    return tuple(max(0, min(255, int(v * k))) for v in base) + (255,)

def frame(px, ox, oy, view, L):
    """view: 0 앞, 1 뒤, 2 옆"""
    cells = {(x, y): kind(px[ox + x, oy + y]) for x in range(FW) for y in range(FH)}
    cloth = [(x, y) for (x, y), k in cells.items() if k in ('shirt', 'shorts')]
    if not cloth: return
    top = min(y for x, y in cloth if cells[(x, y)] == 'shirt')
    hem = max(y for x, y in cloth)
    row1 = [x for x, y in cloth if y == top + 1] or [x for x, y in cloth if y == top]
    cx = round(sum(row1) / len(row1))
    put = lambda x, y, c: px.__setitem__((ox + x, oy + y), c)
    for x, y in cloth:
        c = px[ox + x, oy + y]; _, l, _ = hls(c)
        k = min(1.12, max(.62, l / (.74 if cells[(x, y)] == 'shirt' else .5)))
        rel = y - top; col = L['c']
        if 'blouse' in L and rel < 3 and abs(x - cx) not in (2, 3): col = L['blouse']
        p = L.get('pat')
        if p == 'check' and ((x // 2) + (y // 2)) % 2: col = L['a']
        if p == 'dot' and (x * 5 + y * 3) % 7 == 0: col = L['a'] if (x + y) % 2 else L.get('a2', L['a'])
        if p == 'star' and (x * 3 + y * 5) % 9 == 0: col = L['a']
        if 'collar' in L and rel == 0: col = L['collar']
        if 'collar' in L and rel == 1 and view != 1 and abs(x - cx) >= 2 and 'bow' in L: col = L['collar']
        if L.get('tier') and y == hem: col = L['hem']
        put(x, y, shade(col, k))
    if 'bow' in L and view == 0:
        for dx in (-1, 0, 1):
            if cells.get((cx + dx, top + 1)) in ('shirt', 'shorts'): put(cx + dx, top + 1, L['bow'] + (255,))
    if L.get('full'):  # 잠수복: 팔다리 피부도 덮고 옆선
        for (x, y), k in cells.items():
            if k == 'skin' and y >= top: put(x, y, shade(L['c'], .95))
        xs = [x for x, y in cloth if y == top + 3]
        if xs and view != 1:
            for y in range(top + 1, hem + 1):
                for x in (min(xs), max(xs)):
                    if cells.get((x, y)) in ('shirt', 'shorts', 'skin'): put(x, y, L['a'] + (255,))
    if L.get('full'): return
    # 치마: 허리(셔츠 마지막 줄) 아래로 4줄, 아래로 갈수록 넓어지는 사다리꼴로 다리 위를 덮는다
    shirt_rows = {}
    for x, y in cloth:
        if cells[(x, y)] == 'shirt': shirt_rows.setdefault(y, []).append(x)
    waist = max(y for y, xs in shirt_rows.items() if len(xs) >= 3)
    xs = shirt_rows[waist]; wcx = (min(xs) + max(xs)) / 2; hw0 = (max(xs) - min(xs)) / 2 + .5
    N = 4
    for i in range(1, N + 1):
        y = waist + i
        if y >= FH: break
        hw = hw0 + (i + 1) // 2 - (1 if view == 2 else 0)
        a, b = round(wcx - hw), round(wcx + hw)
        for x in range(a, b + 1):
            if not 0 <= x < FW: continue
            col = L['c']; k = .95 - .04 * i
            pt = L.get('pat')
            if pt == 'check' and ((x // 2) + (y // 2)) % 2: col = L['a']
            if pt == 'dot' and (x * 5 + y * 3) % 7 == 0: col = L['a'] if (x + y) % 2 else L.get('a2', L['a'])
            if pt == 'star' and (x * 3 + y * 5) % 9 == 0: col = L['a']
            if L.get('tier') and i == 2: col = L['hem']; k = 1
            if i == N: col = L.get('hem') or col; k = .8 if not L.get('hem') else .95
            if i == N and L.get('lace') and x % 2: col = L['c']; k = .85
            c = shade(col, k)
            if x in (a, b): c = OUT + (255,)
            put(x, y, c)
    # 치마 밖으로 남은 반바지 색은 다리 색으로
    for (x, y), k in cells.items():
        if k == 'shorts' and y > waist + N: put(x, y, (238, 170, 150, 255))

def main():
    src = Image.open(os.path.join(A, 'player.png')).convert('RGBA')
    for did, L in LOOK.items():
        im = src.copy(); px = im.load()
        for r in range(5):
            view = 1 if r == 1 else 2 if r in (2, 3) else 0
            for col in range(3): frame(px, col * FW, r * FH, view, L)
        im.save(os.path.join(A, f'player_d_{did}.png'))
    print('ok')

if __name__ == '__main__':
    main()
