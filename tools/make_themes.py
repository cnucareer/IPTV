"""TV 화면 템플릿 만들기: themes_src/ 원본 그림 + 아래 색 정의 → docs/themes/<id>/bg.jpg, theme.css, docs/themes/themes.json

화면(job/·programs/·notices/)은 주소 뒤에 ?theme=<id> 가 있으면 docs/themes/<id>/theme.css 를 덧씌운다.
카드 위치와 글자 크기는 모든 템플릿이 같고, 배경 그림과 색만 다르다.
새 템플릿 추가: themes_src/ 에 1920x1080 그림을 넣고 THEMES 에 한 묶음 추가한 뒤 다시 실행.

실행: python tools/make_themes.py
"""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "themes_src"
OUT = ROOT / "docs" / "themes"
W, H = 1920, 1080


def load(name):
    return Image.open(SRC / name).convert("RGB")


def spread(img, up=0, down=0, left=0, right=0):
    """그림을 가운데에서 갈라 바깥으로 민다(가운데는 단색이라 티가 안 난다). 테두리가 넓어져 카드가 안에 들어간다."""
    if up or down:
        o = img.copy()
        o.paste(img.crop((0, up, W, H // 2 + up)).crop((0, 0, W, H // 2)), (0, 0))
        o.paste(img.crop((0, H // 2 - down, W, H - down)), (0, H // 2))
        img = o
    if left or right:
        o = img.copy()
        o.paste(img.crop((left, 0, W // 2 + left, H)), (0, 0))
        o.paste(img.crop((W // 2 - right, 0, W - right, H)), (W // 2, 0))
        img = o
    return img


def winter():
    """눈사람·트리를 작게 줄여 카드에 안 가리는 아래 양쪽 구석으로, 눈 언덕은 아래로. 검정 바탕은 짙은 남색으로."""
    src, base = load("winter2.jpg"), (14, 33, 66)

    def cut(box, scale):
        c = src.crop(box)
        r, g, b = c.split()
        mask = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: min(255, v * 5))
        size = (round(c.width * scale), round(c.height * scale))
        return c.resize(size, Image.LANCZOS), mask.resize(size, Image.LANCZOS)

    img = Image.new("RGB", (W, H), base)
    for box, pos, scale in (((0, 900, W, H), (0, 985), 1), ((110, 0, W, 262), (110, 0), 1),
                            ((10, 530, 262, 935), (34, 790), .62), ((1590, 610, 1890, 940), (1696, 800), .72)):
        c, m = cut(box, scale)
        img.paste(c, pos, m)
    return img


def spring():
    return spread(load("leaf2.jpg"), up=75, down=70, left=110)


def summer():
    """위쪽 모래사장을 아래로(180도 돌림). 제목과 카드는 바다 위에."""
    img = load("sea2.jpg").rotate(180)
    out = Image.new("RGB", (W, H), img.getpixel((960, 300)))
    out.paste(img.crop((0, 0, W, H - 110)), (0, 110))
    sand = out.getpixel((960, 1060))                # 아래로 밀려 잘린 물놀이 그림은 지우고, 작게 줄여 온전히 다시 넣음
    ImageDraw.Draw(out).rectangle((0, 955, 380, H), fill=sand)
    c = load("sea2.jpg").crop((1560, 50, 1890, 250)).resize((231, 140), Image.LANCZOS)
    out.paste(c, (16, 938))
    return out


def autumn():
    img = load("autumn1.jpg")
    ImageDraw.Draw(img).rectangle((290, 280, 1655, 300), fill=img.getpixel((900, 400)))     # 제목 밑줄 지움
    img = spread(img, up=60, down=55, left=100, right=100)
    ImageDraw.Draw(img).rectangle((1500, 1046, 1720, H), fill=img.getpixel((900, 1070)))    # 잘린 낙엽 조각 지움
    return img


def cnu():
    img = load("cnu_notice.jpg")
    badge = img.crop((1230, 44, W, 168))          # 'CNU NOTICE' 배지를 맨 위로 올려 제목과 떨어뜨림
    img.paste(img.crop((1230, 168, W, 212)), (1230, 124))
    img.paste(badge, (1230, 0))
    # 아래 안내 글자가 지나가는 건물 왼쪽은 어둡게 눌러 글자가 또렷하게 보이게
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for x in range(1080, 1690):
        d.line((x, 770, x, 984), fill=215 if x < 1560 else int(215 * (1690 - x) / 130))
    img.paste(Image.new("RGB", (W, H), (0, 32, 31)), (0, 0), mask)
    return img


def people():
    src = load("people1.jpg")
    img = Image.new("RGB", (W, H), "white")
    img.paste(src.crop((0, 100, W, 500)), (0, 0))
    for box, x in (((40, 600, 300, 970), 34), ((1660, 600, 1860, 970), 1734)):
        c = src.crop(box)
        c = c.resize((round(c.width * .72), round(c.height * .72)), Image.LANCZOS)
        img.paste(c, (x, 1066 - c.height))
    return ImageChops.multiply(img, Image.new("RGB", (W, H), (255, 243, 228)))


def gold():
    img = load("gold2.jpg")
    ImageDraw.Draw(img).rectangle((370, 232, 1770, 248), fill=img.getpixel((900, 400)))
    return spread(img, up=45, down=50, left=100, right=45)


# 색: bg 바탕 / head 제목 / sub 보조글 / card 카드 / ink 카드 글자 / muted 카드 보조글 / accent 강조 /
#     line 테두리 / pill 아래 안내 띠 / dot, on 쪽수 점. auto = '자동'일 때 쓰는 기간(월-일, 끝날 포함)
THEMES = [
    dict(id="xmas", name="크리스마스", auto=["12-01", "12-26"]),          # 화면에 기본으로 들어 있는 템플릿
    dict(id="winter", name="겨울", auto=["12-27", "02-29"], make=winter, bg="#0e2142", head="#ffffff", sub="#c3d3ee",
         card="#f4f8ff", ink="#12305c", muted="#54698c", accent="#b3261e", line="#cfdcf0", pill="#2f6fc4", pillfg="#ffffff",
         dot="#3f5c8c", on="#ffd866"),
    dict(id="spring", name="봄", auto=["03-01", "05-31"], make=spring, bg="#faf8ea", head="#2f5d1e", sub="#5c6b45",
         card="#ffffff", ink="#24401a", muted="#5f6b50", accent="#b3261e", line="#cfdcae", pill="#4c7a2a", pillfg="#ffffff",
         dot="#c5d3a2", on="#4c7a2a"),
    dict(id="summer", name="여름", auto=["06-01", "08-31"], make=summer, bg="#8fd5ff", head="#0b3a66", sub="#17486f",
         card="#ffffff", ink="#0b3a66", muted="#4a657d", accent="#c62f1f", line="#bfe0f5", pill="#0b5c94", pillfg="#ffffff",
         dot="#7fb0cc", on="#d94f1a"),
    dict(id="autumn", name="가을", auto=["09-01", "11-30"], make=autumn, bg="#ede7d8", head="#5a2d0c", sub="#735238",
         card="#fffdf8", ink="#43230b", muted="#76593f", accent="#b23a12", line="#dccfb6", pill="#a8410f", pillfg="#ffffff",
         dot="#cdbb9c", on="#b23a12"),
    dict(id="cnu", name="전남대", make=cnu, bg="#00201f", head="#ffffff", sub="#b9d2c6",
         card="#f7fbf8", ink="#00382a", muted="#4f6a60", accent="#b3261e", line="#c6dbd0", pill="#0c7a4d", pillfg="#ffffff",
         dot="#3d6358", on="#e0b04c"),
    dict(id="people", name="일러스트", make=people, bg="#fff3e4", head="#2b2b2b", sub="#6b5a48",
         card="#ffffff", ink="#2b2b2b", muted="#6e6257", accent="#c24a00", line="#f0d9bf", pill="#c24a00", pillfg="#ffffff",
         dot="#e8cfb3", on="#c24a00"),
    dict(id="gold", name="골드", make=gold, bg="#ffffff", head="#4a3a1a", sub="#756341",
         card="#faf6ec", ink="#3d3015", muted="#756341", accent="#a3281c", line="#dccfae", pill="#86682c", pillfg="#ffffff",
         dot="#dccfae", on="#86682c"),
]

# 선택자 앞의 html 은 화면 안의 기본 색보다 먼저 적용되게 하려는 것
CSS = """/* 템플릿 '%(name)s' - tools/make_themes.py 가 만든 파일. 직접 고치지 말 것 */
html, html body, html #stage { background: %(bg)s; }
html body { color: %(head)s; }
html .deco.bg { content: url(bg.jpg); }
html .deco.extra { display: none; }
html #head h1, html #meta b, html #lv-head h1, html #lv-sub b, html #iv h1, html #iv-sub b, html #empty { color: %(head)s; }
html #head h1 small, html #meta, html #lv-sub, html #iv-sub { color: %(sub)s; }
html #foot .sub, html #lv-foot, html #dots { color: %(head)s; }
html .card, html #card, html #lv-panel, html .iv-item, html #poster .none { background: %(card)s; color: %(ink)s; box-shadow: 0 3px 16px rgba(0,0,0,.16); }
html #poster img { border-color: %(card)s; background: %(card)s; box-shadow: 0 3px 16px rgba(0,0,0,.22); }
html .title, html #lv-table { color: %(ink)s; }
html .tag.dday { background: %(card)s; color: %(ink)s; border-color: %(ink)s; }
html .lv-dd { color: %(ink)s; border-color: %(ink)s; }
html .tag.dday.urgent, html .lv-dd.urgent { color: %(accent)s; border-color: %(accent)s; }
html .tag.no, html .org .no { background: %(ink)s; color: %(card)s; }
html .org, html .iv-cate, html #poster .none .cat, html #lv-table .lv-urgent { color: %(accent)s; }
html .until, html .company, html .details, html .qr, html .row b, html .body.none,
html #lv-table th, html #lv-table .lv-no, html #lv-table .lv-muted { color: %(muted)s; }
html .rows, html .body { color: %(ink)s; }
html .body.none { color: %(muted)s; }
html .qr .box, html .iv-qr, html #media img { border-color: %(line)s; }
html #lv-table th, html #lv-table td { border-bottom-color: %(line)s; }
html #foot .notice, html #lv-foot .pill { background: %(pill)s; color: %(pillfg)s; }
html #dots span { background: %(dot)s; }
html #dots span.on { background: %(on)s; }
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    listing = []
    for t in THEMES:
        listing.append({k: t[k] for k in ("id", "name", "auto") if k in t})
        if "make" not in t:
            continue
        d = OUT / t["id"]
        d.mkdir(exist_ok=True)
        t["make"]().save(d / "bg.jpg", quality=88, optimize=True)
        (d / "theme.css").write_text(CSS % t, encoding="utf-8", newline="\n")
    (OUT / "themes.json").write_text(json.dumps({"default": "xmas", "themes": listing}, ensure_ascii=False, indent=1),
                                     encoding="utf-8", newline="\n")
    print(f"템플릿 {len(listing)}종 → {OUT}")


if __name__ == "__main__":
    main()
