# -*- coding: utf-8 -*-
"""
차량 전개도 — Heydealer '사고부위이미지'(car_frame.png, 1260×876) 위에 마커 표시

  · 이미지 출처: auction/auctions/heydealer.py 의 시트 18열(사고부위이미지, cloudfront PNG)
    → 저장소에 car_frame.png 로 복사해 둠
  · 보고서(보기 페이지)에 사고부위(X/W/P) · 외관데미지(A/T/C/U)를 마커로 찍는다.
  · 부위 이름(ZONE_NAMES)은 업로드 페이지의 사고부위·수리필요 선택 목록과 같다.
"""

import base64
import html as _html
import os

SVG_W, SVG_H = 1260, 876

ZONES = [
    # 외부패널
    ("후드", "Hood"),
    ("프론트 휀더(운전석)", "Front fender (driver)"),
    ("프론트 휀더(조수석)", "Front fender (passenger)"),
    ("앞문(운전석)", "Front door (driver)"),
    ("앞문(조수석)", "Front door (passenger)"),
    ("뒷문(운전석)", "Rear door (driver)"),
    ("뒷문(조수석)", "Rear door (passenger)"),
    ("트렁크리드", "Trunk lid"),
    # 프레임
    ("프론트패널", "Front panel"),
    ("라디에이터서포트", "Radiator support"),
    ("인사이드패널(운전석)", "Inside panel (driver)"),
    ("인사이드패널(조수석)", "Inside panel (passenger)"),
    ("앞 휠하우스(운전석)", "Front wheel house (driver)"),
    ("앞 휠하우스(조수석)", "Front wheel house (passenger)"),
    ("뒷 휠하우스(운전석)", "Rear wheel house (driver)"),
    ("뒷 휠하우스(조수석)", "Rear wheel house (passenger)"),
    ("필러패널 A(운전석)", "Pillar panel A (driver)"),
    ("필러패널 A(조수석)", "Pillar panel A (passenger)"),
    ("필러패널 B(운전석)", "Pillar panel B (driver)"),
    ("필러패널 B(조수석)", "Pillar panel B (passenger)"),
    ("필러패널 C(운전석)", "Pillar panel C (driver)"),
    ("필러패널 C(조수석)", "Pillar panel C (passenger)"),
    ("대쉬패널", "Dash panel"),
    ("플로어패널", "Floor panel"),
    ("사이드실 패널(운전석)", "Side sill panel (driver)"),
    ("사이드실 패널(조수석)", "Side sill panel (passenger)"),
    ("쿼터패널(운전석)", "Quarter panel (driver)"),
    ("쿼터패널(조수석)", "Quarter panel (passenger)"),
    ("리어패널", "Rear panel"),
    ("트렁크 플로어", "Trunk floor"),
    ("앞 사이드멤버(운전석)", "Front side member (driver)"),
    ("앞 사이드멤버(조수석)", "Front side member (passenger)"),
    ("뒷 사이드멤버(운전석)", "Rear side member (driver)"),
    ("뒷 사이드멤버(조수석)", "Rear side member (passenger)"),
    ("루프패널", "Roof panel"),
]

ZONE_NUM = {z[0]: idx + 1 for idx, z in enumerate(ZONES)}

ZONE_NAMES = [z[0] for z in ZONES]
ZONE_EN = {z[0]: z[1] for z in ZONES}

# ---- 수리필요(외관 데미지) 부위: 프레임 없이 외관 패널 + 미러 · 라이트 · 휠 · 유리 ----------
DAMAGE_ZONES = [
    ("후드", "Hood"),
    ("프론트 휀더(운전석)", "Front fender (driver)"),
    ("프론트 휀더(조수석)", "Front fender (passenger)"),
    ("앞문(운전석)", "Front door (driver)"),
    ("앞문(조수석)", "Front door (passenger)"),
    ("뒷문(운전석)", "Rear door (driver)"),
    ("뒷문(조수석)", "Rear door (passenger)"),
    ("트렁크리드", "Trunk lid"),
    ("루프패널", "Roof panel"),
    ("쿼터패널(운전석)", "Quarter panel (driver)"),
    ("쿼터패널(조수석)", "Quarter panel (passenger)"),
    ("사이드실 패널(운전석)", "Side sill panel (driver)"),
    ("사이드실 패널(조수석)", "Side sill panel (passenger)"),
    ("필러패널 A(운전석)", "Pillar panel A (driver)"),
    ("필러패널 A(조수석)", "Pillar panel A (passenger)"),
    ("필러패널 B(운전석)", "Pillar panel B (driver)"),
    ("필러패널 B(조수석)", "Pillar panel B (passenger)"),
    ("필러패널 C(운전석)", "Pillar panel C (driver)"),
    ("필러패널 C(조수석)", "Pillar panel C (passenger)"),
    ("프런트 범퍼", "Front bumper"),
    ("리어 범퍼", "Rear bumper"),
    ("사이드미러(운전석)", "Side mirror (driver)"),
    ("사이드미러(조수석)", "Side mirror (passenger)"),
    ("앞 라이트(운전석)", "Headlight (driver)"),
    ("앞 라이트(조수석)", "Headlight (passenger)"),
    ("뒤 라이트(운전석)", "Taillight (driver)"),
    ("뒤 라이트(조수석)", "Taillight (passenger)"),
    ("프런트휠(운전석)", "Front wheel (driver)"),
    ("프런트휠(조수석)", "Front wheel (passenger)"),
    ("리어휠(운전석)", "Rear wheel (driver)"),
    ("리어휠(조수석)", "Rear wheel (passenger)"),
    ("앞유리", "Windshield"),
    ("뒷유리", "Rear glass"),
    ("앞문유리(운전석)", "Front door glass (driver)"),
    ("앞문유리(조수석)", "Front door glass (passenger)"),
    ("뒷문유리(운전석)", "Rear door glass (driver)"),
    ("뒷문유리(조수석)", "Rear door glass (passenger)"),
]
DAMAGE_ZONE_NAMES = [z[0] for z in DAMAGE_ZONES]
DAMAGE_ZONE_EN = {z[0]: z[1] for z in DAMAGE_ZONES}
DAMAGE_ZONE_NUM = {z[0]: idx + 1 for idx, z in enumerate(DAMAGE_ZONES)}

# ---- 마커 위치 (1260 × 876 기준) ---------------------------------------
ANCHORS = {
    # 사용자가 번호(1~35)로 찍어 보낸 위치 (1260 × 876 좌표)
    "후드": (442, 213),
    "프론트 휀더(운전석)": (126, 231),
    "프론트 휀더(조수석)": (1131, 232),
    "앞문(운전석)": (115, 382),
    "앞문(조수석)": (1143, 382),
    "뒷문(운전석)": (115, 520),
    "뒷문(조수석)": (1143, 520),
    "트렁크리드": (442, 723),
    "프론트패널": (811, 152),
    "라디에이터서포트": (442, 136),
    "인사이드패널(운전석)": (715, 232),
    "인사이드패널(조수석)": (909, 231),
    "앞 휠하우스(운전석)": (715, 301),
    "앞 휠하우스(조수석)": (909, 300),
    "뒷 휠하우스(운전석)": (722, 578),
    "뒷 휠하우스(조수석)": (901, 578),
    "필러패널 A(운전석)": (219, 382),
    "필러패널 A(조수석)": (1030, 382),
    "필러패널 B(운전석)": (208, 469),
    "필러패널 B(조수석)": (1046, 468),
    "필러패널 C(운전석)": (238, 537),
    "필러패널 C(조수석)": (1014, 537),
    "대쉬패널": (810, 382),
    "플로어패널": (810, 468),
    "사이드실 패널(운전석)": (46, 430),
    "사이드실 패널(조수석)": (1208, 430),
    "쿼터패널(운전석)": (139, 671),
    "쿼터패널(조수석)": (1119, 671),
    "리어패널": (810, 749),
    "트렁크 플로어": (810, 649),
    "앞 사이드멤버(운전석)": (773, 268),
    "앞 사이드멤버(조수석)": (850, 268),
    "뒷 사이드멤버(운전석)": (722, 650),
    "뒷 사이드멤버(조수석)": (905, 651),
    "루프패널": (443, 502),
    # 수리필요(외관) — 사용자가 번호(구 14~31)로 찍은 위치 (새 번호 순)
    "프런트 범퍼": (446, 34),
    "리어 범퍼": (449, 840),
    "사이드미러(운전석)": (300, 325),
    "사이드미러(조수석)": (588, 324),
    "앞 라이트(운전석)": (357, 68),
    "앞 라이트(조수석)": (534, 69),
    "뒤 라이트(운전석)": (362, 810),
    "뒤 라이트(조수석)": (531, 811),
    "프런트휠(운전석)": (53, 241),
    "프런트휠(조수석)": (1201, 241),
    "리어휠(운전석)": (54, 628),
    "리어휠(조수석)": (1201, 628),
    "앞유리": (446, 336),
    "뒷유리": (447, 649),
    "앞문유리(운전석)": (202, 421),
    "앞문유리(조수석)": (1049, 421),
    "뒷문유리(운전석)": (207, 517),
    "뒷문유리(조수석)": (1037, 517),
}

_MARK_COLORS = {
    "X": "#DC2626", "W": "#D97706", "P": "#2563EB",
    "A": "#DC2626", "T": "#7C3AED", "C": "#15803D", "U": "#C2410C",
}

_FRAME_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "car_frame.png")


def _frame_data_uri():
    with open(_FRAME_PATH, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


_FRAME_URI = None


def _esc(v):
    return (str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_diagram_svg(marks: dict) -> str:
    """marks: {부위이름: 코드} → 전개도(이미지 + 마커) SVG 문자열."""
    global _FRAME_URI
    if _FRAME_URI is None:
        _FRAME_URI = _frame_data_uri()

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SVG_W} {SVG_H}" role="img" '
        f'aria-label="차량 전개도" style="width:100%;height:auto;max-width:960px;display:block;'
        f'margin:4px auto;-webkit-print-color-adjust:exact;print-color-adjust:exact">',
        f'<image href="{_FRAME_URI}" x="0" y="0" width="{SVG_W}" height="{SVG_H}"/>',
    ]
    for zone, code in (marks or {}).items():
        if zone not in ANCHORS:
            continue
        cx, cy = ANCHORS[zone]
        color = _MARK_COLORS.get(code, "#64748B")
        out.append(
            f'<g><title>{_esc(zone)}</title>'
            f'<circle cx="{cx}" cy="{cy}" r="17" fill="{color}" stroke="#FFFFFF" stroke-width="2.5"/>'
            f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" font-size="16" font-weight="700" '
            f'fill="#FFFFFF" font-family="Arial, Helvetica, sans-serif">{_esc(code)}</text></g>'
        )
    out.append('</svg>')
    return "".join(out)


# ==========================================================
# 도막측정 값 표시 (외부패널 11곳 위치에 숫자 배지)
# ==========================================================
COAT_MIN, COAT_MAX = 85, 135

COAT_ANCHORS = {
    "후드": (442, 213),
    "프론트 휀더(운전석)": (126, 231),
    "프론트 휀더(조수석)": (1131, 232),
    "앞문(운전석)": (115, 382),
    "앞문(조수석)": (1143, 382),
    "뒷문(운전석)": (115, 520),
    "뒷문(조수석)": (1143, 520),
    "쿼터패널(운전석)": (139, 671),
    "쿼터패널(조수석)": (1119, 671),
    "트렁크리드": (442, 723),
    "루프패널": (443, 502),
    "필러패널 A(운전석)": (219, 382),
    "필러패널 A(조수석)": (1030, 382),
    "필러패널 B(운전석)": (208, 469),
    "필러패널 B(조수석)": (1046, 468),
    "필러패널 C(운전석)": (238, 537),
    "필러패널 C(조수석)": (1014, 537),
}


def render_coating_svg(values: dict) -> str:
    """values: {부위이름: μm} → 전개도 위에 측정값 배지 표시."""
    global _FRAME_URI
    if _FRAME_URI is None:
        _FRAME_URI = _frame_data_uri()
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SVG_W} {SVG_H}" role="img" '
        f'aria-label="도막측정 전개도" style="width:100%;height:auto;max-width:960px;display:block;'
        f'margin:4px auto;-webkit-print-color-adjust:exact;print-color-adjust:exact">',
        f'<image href="{_FRAME_URI}" x="0" y="0" width="{SVG_W}" height="{SVG_H}"/>',
    ]
    for name, val in (values or {}).items():
        if name not in COAT_ANCHORS:
            continue
        try:
            v = int(val or 0)
        except Exception:
            v = 0
        if v <= 0:
            continue
        # 정상 범위(85~135)는 표시하지 않고, 이상 값만 배지로 찍는다
        if COAT_MIN <= v <= COAT_MAX:
            continue
        cx, cy = COAT_ANCHORS[name]
        color = "#DC2626"
        txt = str(v)
        wpx = 30 + 10 * len(txt)
        out.append(
            f'<g><title>{_esc(name)}: {v} μm</title>'
            f'<rect x="{cx - wpx / 2:.0f}" y="{cy - 17}" width="{wpx}" height="34" rx="17" '
            f'fill="{color}" stroke="#FFFFFF" stroke-width="2"/>'
            f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-size="16" font-weight="700" '
            f'fill="#FFFFFF" font-family="Arial, Helvetica, sans-serif">{txt}</text></g>'
        )
    out.append('</svg>')
    return "".join(out)


# ==========================================================
# 업로드 페이지 — 차 그림에서 번호(핀)를 눌러 부위 선택
# ==========================================================
def _pil_font(size):
    try:
        from PIL import ImageFont
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def picker_image(marks: dict, kind: str = "acc"):
    """클릭 선택용 전개도(PIL Image): 번호 핀 + 선택된 부위는 상태 글자(X/W/P, A/T/C/U)."""
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    names = ZONE_NAMES if kind == "acc" else DAMAGE_ZONE_NAMES
    base = Image.open(_FRAME_PATH).convert("RGBA")
    bg = Image.new("RGBA", base.size, (255, 255, 255, 255))
    img = Image.alpha_composite(bg, base).convert("RGB")
    d = ImageDraw.Draw(img)
    f_num = _pil_font(12)
    f_sel = _pil_font(17)
    for i, nm in enumerate(names):
        xy = ANCHORS.get(nm)
        if not xy:
            continue
        x, y = xy
        code = (marks or {}).get(nm)
        if code:
            r = 16
            d.ellipse([x - r, y - r, x + r, y + r], fill=_MARK_COLORS.get(code, "#64748B"),
                      outline="#FFFFFF", width=2)
            d.text((x, y), code, font=f_sel, fill="#FFFFFF", anchor="mm")
        else:
            r = 12
            d.ellipse([x - r, y - r, x + r, y + r], fill="#FFFFFF", outline="#94A3B8", width=1)
            d.text((x, y + 1), str(i + 1), font=f_num, fill="#334155", anchor="mm")
    return img


def nearest_zone(x: float, y: float, kind: str = "acc", max_dist: float = 42.0):
    names = ZONE_NAMES if kind == "acc" else DAMAGE_ZONE_NAMES
    best, bd = None, 1e9
    for nm in names:
        ax, ay = ANCHORS.get(nm, (0, 0))
        dd = ((ax - x) ** 2 + (ay - y) ** 2) ** 0.5
        if dd < bd:
            best, bd = nm, dd
    return best if bd <= max_dist else None
