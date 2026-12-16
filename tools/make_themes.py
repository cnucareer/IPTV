"""TV 화면 템플릿 만들기: themes_src/ 그림 + 아래 색·자리 정의 → docs/themes/<id>/{list.jpg,detail.jpg,theme.css}, docs/themes/themes.json

그림은 '템플릿 모음.pptx' 16장을 1920x1080 으로 내보낸 것. 두 장이 한 템플릿이다.
  <id>1.png = 목록 화면, <id>2.png = 상세 화면(공고 카드·프로그램·공지·인터뷰)
화면(job/·programs/·notices/)은 주소 뒤에 ?theme=<id> 가 있으면 docs/themes/<id>/theme.css 를 덧씌운다.
그림은 고치지 않고, box(글자와 카드가 들어갈 빈 자리)에 맞춰 내용을 옮기거나 조금 줄인다.
새 템플릿 추가: themes_src/ 에 그림 두 장을 넣고 THEMES 에 한 묶음 추가한 뒤 다시 실행.

실행: python tools/make_themes.py
"""
import json
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "themes_src"
OUT = ROOT / "docs" / "themes"

# 화면별로 내용이 차지하는 자리 (왼, 위, 오른, 아래). templates/ 의 위치를 바꾸면 같이 고친다
VIEWS = {"v-list": (260, 136, 1660, 984), "p-job.v-detail": (130, 140, 1790, 932), "p-programs.v-detail": (290, 146, 1700, 996),
         "p-notices.v-detail": (290, 150, 1700, 966), "v-iv": (260, 150, 1660, 966)}


def look(box, bg, head, sub, card, ink, muted, accent, line, pill, dot, on, pillfg="#ffffff", extra="", at=None):
    """box 빈 자리 / bg 바탕 / head 제목 / sub 보조글 / card 카드 / ink 카드 글자 / muted 카드 보조글 / accent 강조 /
    line 테두리 / pill 아래 안내 띠 / dot, on 쪽수 점 / extra 더할 CSS (%(p)s = 이 그림이 쓰이는 화면) / at 화면별로 다른 box (제목이 꽃·리본에 걸리지 않게)"""
    return dict(locals())


# auto = '자동'일 때 쓰는 기간(월-일, 끝날 포함). 없으면 직접 고를 때만
THEMES = [
    dict(id="cnu", name="전남대",
         list=look((240, 160, 1680, 985), "#004d2f", "#00402a", "#3c6353", "#ffffff", "#00382a", "#4f6a60", "#b3261e", "#c6dbd0", "#e0b04c", "#3d7a5f", "#e0b04c",
                   pillfg="#00301f", extra="%(p)s #lv-foot { color: #ffffff; }\n%(p)s #lv-head { top: 108px; }"),
         detail=look((150, 70, 1770, 930), "#00201f", "#ffffff", "#b9d2c6", "#f7fbf8", "#00382a", "#4f6a60", "#b3261e", "#c6dbd0", "#0c7a4d", "#3d6358", "#e0b04c",
                     extra="%(p)s #foot .sub, %(p)s #dots { text-shadow: 0 0 8px #00201f, 0 0 8px #00201f, 0 0 4px #00201f; }")),
    dict(id="xmas", name="크리스마스", auto=["12-01", "12-26"],
         list=look((240, 190, 1680, 955), "#701029", "#6d0a26", "#7d5560", "#fff7f3", "#4a1020", "#8a5a64", "#c01f2e", "#efd8d5", "#8c1230", "#e3c3c6", "#8c1230"),
         detail=look((180, 130, 1740, 950), "#701029", "#6d0a26", "#7d5560", "#fff7f3", "#4a1020", "#8a5a64", "#c01f2e", "#efd8d5", "#8c1230", "#e3c3c6", "#8c1230",
                     at={"p-notices.v-detail": (345, 125, 1715, 950)})),
    dict(id="winter", name="겨울", auto=["12-27", "02-29"],
         list=look((260, 50, 1660, 900), "#000000", "#ffffff", "#c3d3ee", "#f4f8ff", "#12305c", "#54698c", "#b3261e", "#cfdcf0", "#2f6fc4", "#3f5c8c", "#ffd866"),
         detail=look((200, 60, 1720, 880), "#000000", "#ffffff", "#c3d3ee", "#f4f8ff", "#12305c", "#54698c", "#b3261e", "#cfdcf0", "#2f6fc4", "#3f5c8c", "#ffd866")),
    dict(id="autumn", name="가을", auto=["09-01", "11-30"],
         list=look((290, 120, 1630, 965), "#ede7d8", "#5a2d0c", "#735238", "#fffdf8", "#43230b", "#76593f", "#b23a12", "#dccfb6", "#a8410f", "#cdbb9c", "#b23a12"),
         detail=look((190, 100, 1730, 930), "#ffffff", "#5a2d0c", "#735238", "#fdf6ea", "#43230b", "#76593f", "#b23a12", "#e8d9bf", "#a8410f", "#dccbb0", "#b23a12",
                     at={"p-programs.v-detail": (180, 100, 1640, 930)})),
    dict(id="spring", name="봄", auto=["03-01", "05-31"],
         list=look((300, 135, 1620, 920), "#faf8ea", "#2f5d1e", "#5c6b45", "#ffffff", "#24401a", "#5f6b50", "#b3261e", "#cfdcae", "#4c7a2a", "#c5d3a2", "#4c7a2a"),
         detail=look((200, 195, 1720, 945), "#faf8ea", "#2f5d1e", "#5c6b45", "#ffffff", "#24401a", "#5f6b50", "#b3261e", "#cfdcae", "#4c7a2a", "#c5d3a2", "#4c7a2a",
                     at={"p-programs.v-detail": (200, 195, 1540, 945), "p-notices.v-detail": (330, 230, 1620, 950)})),
    dict(id="summer", name="여름", auto=["06-01", "08-31"],
         list=look((260, 110, 1660, 980), "#8fd5ff", "#0b3a66", "#17486f", "#ffffff", "#0b3a66", "#4a657d", "#c62f1f", "#bfe0f5", "#0b5c94", "#5f9fc4", "#d94f1a"),
         detail=look((160, 110, 1760, 1000), "#8fd5ff", "#0b3a66", "#17486f", "#ffffff", "#0b3a66", "#4a657d", "#c62f1f", "#bfe0f5", "#0b5c94", "#5f9fc4", "#d94f1a")),
    dict(id="flower", name="꽃",
         list=look((280, 160, 1640, 985), "#ffffff", "#5b4a1e", "#7a6a45", "#fffbee", "#4a3d1c", "#7a6a45", "#b8433f", "#eadcb0", "#a5761c", "#eadcb0", "#a5761c"),
         detail=look((180, 110, 1740, 960), "#ffffff", "#5b4a1e", "#7a6a45", "#fffbee", "#4a3d1c", "#7a6a45", "#b8433f", "#eadcb0", "#a5761c", "#eadcb0", "#a5761c",
                     at={"p-programs.v-detail": (150, 110, 1640, 960)})),
    dict(id="gold", name="골드",
         list=look((280, 105, 1640, 885), "#f7f4ed", "#4a3a1a", "#756341", "#ffffff", "#3d3015", "#756341", "#a3281c", "#dccfae", "#86682c", "#dccfae", "#86682c"),
         detail=look((190, 110, 1730, 960), "#ffffff", "#4a3a1a", "#756341", "#faf6ec", "#3d3015", "#756341", "#a3281c", "#dccfae", "#86682c", "#dccfae", "#86682c",
                     at={"p-notices.v-detail": (365, 110, 1735, 960)})),
]

HEAD = """/* 템플릿 '%(name)s' - tools/make_themes.py 가 만든 파일. 직접 고치지 말 것 */
html, html body, html #stage { background: %(bg)s; }
html .deco.bg { content: url(list.jpg); }
html body.v-detail .deco.bg, html body.v-iv .deco.bg { content: url(detail.jpg); }
html .deco.extra { display: none; }
/* 두 그림을 미리 읽어 두어 바뀔 때 깜빡이지 않게 */
html body:after { content: url(list.jpg) url(detail.jpg); position: absolute; left: -9999px; top: 0; }
html #view { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 0 0; }
"""

# %(p)s = 이 그림이 쓰이는 화면. 화면 안의 기본 색보다 먼저 적용되게 html 을 앞에 붙인다
CSS = """%(p)s, %(p)s #stage { background: %(bg)s; }
%(p)s { color: %(head)s; }
%(p)s #head h1, %(p)s #meta b, %(p)s #lv-head h1, %(p)s #lv-sub b, %(p)s #iv h1, %(p)s #iv-sub b, %(p)s #empty { color: %(head)s; }
%(p)s #head h1 small, %(p)s #meta, %(p)s #lv-sub, %(p)s #iv-sub { color: %(sub)s; }
%(p)s #foot .sub, %(p)s #lv-foot, %(p)s #dots { color: %(head)s; }
%(p)s .card, %(p)s #card, %(p)s #lv-panel, %(p)s .iv-item, %(p)s #poster .none { background: %(card)s; color: %(ink)s; box-shadow: 0 3px 16px rgba(0,0,0,.16); }
%(p)s #poster img { border-color: %(card)s; background: %(card)s; box-shadow: 0 3px 16px rgba(0,0,0,.22); }
%(p)s .title, %(p)s #lv-table { color: %(ink)s; }
%(p)s .tag.dday { background: %(card)s; color: %(ink)s; border-color: %(ink)s; }
%(p)s .lv-dd { color: %(ink)s; border-color: %(ink)s; }
%(p)s .tag.dday.urgent, %(p)s .lv-dd.urgent { color: %(accent)s; border-color: %(accent)s; }
%(p)s .tag.no, %(p)s .org .no { background: %(ink)s; color: %(card)s; }
%(p)s .org, %(p)s .iv-cate, %(p)s #poster .none .cat, %(p)s #lv-table .lv-urgent { color: %(accent)s; }
%(p)s .until, %(p)s .company, %(p)s .details, %(p)s .qr, %(p)s .row b, %(p)s .body.none,
%(p)s #lv-table th, %(p)s #lv-table .lv-no, %(p)s #lv-table .lv-muted { color: %(muted)s; }
%(p)s .rows, %(p)s .body { color: %(ink)s; }
%(p)s .body.none { color: %(muted)s; }
%(p)s .qr .box, %(p)s .iv-qr, %(p)s #media img { border-color: %(line)s; }
%(p)s #lv-table th, %(p)s #lv-table td { border-bottom-color: %(line)s; }
%(p)s #foot .notice, %(p)s #lv-foot .pill { background: %(pill)s; color: %(pillfg)s; }
%(p)s #dots span { background: %(dot)s; }
%(p)s #dots span.on { background: %(on)s; }
"""


def place(view, box):
    """내용을 box 안에 맞추는 이동·축소. 키우지는 않는다"""
    (l, t, r, b), (x0, y0, x1, y1) = VIEWS[view], box
    s = min((x1 - x0) / (r - l), (y1 - y0) / (b - t), 1)
    x, y = (x0 + x1 - (l + r) * s) / 2, y0 + ((y1 - y0) - (b - t) * s) / 2 - t * s
    return f"html body.{view} #view {{ transform: translate({x:.0f}px, {y:.0f}px) scale({s:.3f}); }}\n", s


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    listing = []
    for t in THEMES:
        listing.append({k: t[k] for k in ("id", "name", "auto") if k in t})
        d = OUT / t["id"]
        d.mkdir()
        css, scales = HEAD % dict(name=t["name"], bg=t["list"]["bg"]), []
        for part, n in (("list", 1), ("detail", 2)):
            Image.open(SRC / f"{t['id']}{n}.png").convert("RGB").save(d / f"{part}.jpg", quality=90, optimize=True)
            # :not 은 body.v-list 와 우선순위가 같다
            v = dict(t[part], p="html body.v-list" if part == "list" else "html body:not(.v-list)")
            css += (CSS + v["extra"] + "\n") % v
            for view in VIEWS:
                if (view == "v-list") == (part == "list"):
                    rule, s = place(view, (v["at"] or {}).get(view, v["box"]))
                    css += rule
                    scales.append(f"{s:.2f}")
        (d / "theme.css").write_text(css, encoding="utf-8", newline="\n")
        print(t["name"], "크기", *scales)
    (OUT / "themes.json").write_text(json.dumps({"default": "xmas", "themes": listing}, ensure_ascii=False, indent=1),
                                     encoding="utf-8", newline="\n")
    print(f"템플릿 {len(listing)}종 → {OUT}")


if __name__ == "__main__":
    main()
