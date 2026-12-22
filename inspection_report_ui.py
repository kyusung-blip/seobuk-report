# -*- coding: utf-8 -*-
"""SEOBUK 차량 진단평가 — 공용 UI (업로드 / 차량번호 검색 / 보고서 보기)

  · seobuk_inspection_app.py  : 단독(공개) 앱 엔트리
  · pages/18_└ 진단평가 검색.py · pages/19_└ 진단평가 업로드.py · pages/20_└ 진단평가 보고서.py
    에서도 이 모듈을 불러 쓴다.
"""

import base64
import datetime as dt
import html as H
from urllib.parse import quote, urlencode

import streamlit as st

import inspection_report_lib as L
import car_diagram

BRAND_NONE = "(선택)"

# ==========================================================
# 공통 CSS (사이드바·툴바 숨김 + 보고서 카드 스타일 + 인쇄용 CSS)
# ==========================================================
APP_CSS = """
<style>
/* --- Streamlit 기본 크롬 숨김 (외부 공개 페이지) --- */
[data-testid="stSidebar"], [data-testid="stSidebarNav"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], header[data-testid="stHeader"], footer { display:none !important; }
.block-container { padding-top: 1.3rem !important; padding-bottom: 4rem !important; max-width: 1080px; }
.stApp, [data-testid="stAppViewContainer"] { background: #EEF2F7 !important; color: #0F172A !important; color-scheme: light; }

/* --- 히어로 --- */
.hero { background: linear-gradient(135deg,#0A224E 0%,#14489E 100%); color:#fff; padding:1.3rem 1.6rem;
        border-radius:14px; border-bottom:4px solid #00B8F1; margin-bottom:1rem; }
.hero .tag { color:#7DD3FC; font-size:.72rem; font-weight:800; letter-spacing:.14em; }
.hero .title { font-size:1.5rem; font-weight:800; margin-top:.15rem; }
.hero .desc { color:#DBE7FA; font-size:.85rem; margin-top:.3rem; }

/* --- 보고서 머리 --- */
.rpt-head { display:flex; align-items:center; gap:16px; background:linear-gradient(135deg,#081C3F,#123E8E);
            color:#fff; border-radius:14px; padding:16px 20px; border-bottom:4px solid #00B8F1; }
.rpt-head img { height:42px; background:#fff; padding:5px 10px; border-radius:8px; }
.rpt-head .t { font-size:1.35rem; font-weight:800; line-height:1.2; }
.rpt-head .s { color:#BFDBFE; font-size:.85rem; }
.rpt-head .d { margin-left:auto; text-align:right; color:#BFDBFE; font-size:.8rem; }

/* --- 카드 --- */
.rpt-card { background:#fff; color:#0F172A; border:1px solid #E2E8F0; border-radius:12px; padding:14px 18px; margin:10px 0;
            box-shadow:0 1px 4px rgba(15,23,42,.05); }
.rpt-card h3 { font-size:1.02rem; font-weight:800; color:#0A224E; margin:0 0 10px 0;
               padding-bottom:6px; border-bottom:2px solid #E2E8F0; }
.car-diagram { margin:2px 0 8px; break-inside:avoid; page-break-inside:avoid; }
.diag-row { display:flex; gap:16px; align-items:flex-start; }
.diag-left { flex:0 0 44%; max-width:460px; min-width:200px; }
.diag-right { flex:1 1 0; min-width:0; }
.diag-left .car-diagram { margin:0; }
@media (max-width:760px) { .diag-row { flex-direction:column; } .diag-left { flex:1 1 auto; max-width:100%; } }
table.chk-table { table-layout:fixed; }
table.chk-table th { background:#F1F5F9; }
.chk-group { margin-bottom:12px; break-inside:avoid; page-break-inside:avoid; }
.chk-title { font-weight:800; color:#0A224E; margin:6px 0 4px; }
.abn-item { margin:3px 0; color:#1E293B; }
.sec-no { display:inline-block; font-size:.68rem; font-weight:800; letter-spacing:.05em; color:#fff; background:#0A224E;
          border-radius:6px; padding:2px 7px 1px; margin-right:8px; vertical-align:2px; }
.sec-head { display:flex; align-items:center; font-size:1.35rem; font-weight:800; color:#0A224E; margin:1.1rem 0 .45rem; }
.sec-head .sec-no { font-size:.75rem; padding:3px 8px 2px; }
.coat-legend { font-size:.8rem; color:#475569; margin:2px 0 10px; }
.cdot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:5px; vertical-align:middle; }
.kv-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px 14px; }
@media (max-width:760px) { .kv-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
.kv .k { font-size:.72rem; color:#64748B; }
.kv .v { font-size:.95rem; font-weight:700; color:#0F172A; word-break:break-all; }
.chip { display:inline-block; padding:2px 9px; border-radius:999px; font-size:.78rem; font-weight:700; margin:2px 4px 2px 0; }
.chip-x { background:#FEE2E2; color:#B91C1C; }
.chip-w { background:#FEF3C7; color:#B45309; }
.chip-p { background:#DBEAFE; color:#1D4ED8; }
.chip-a { background:#FEE2E2; color:#B91C1C; }
.chip-t { background:#EDE9FE; color:#6D28D9; }
.chip-c { background:#DCFCE7; color:#166534; }
.chip-u { background:#FFEDD5; color:#C2410C; }
.chip-none { background:#F1F5F9; color:#64748B; }
.part-list { font-size:.88rem; color:#334155; margin:2px 0 6px 0; }
table.mini { width:100%; border-collapse:collapse; font-size:.88rem; }
table.mini th { background:#F1F5F9; color:#0A224E; text-align:left; padding:5px 8px; border:1px solid #E2E8F0; }
table.mini td { padding:5px 8px; border:1px solid #E2E8F0; color:#1E293B; background:#fff; }
table.mini td.num { text-align:right; font-variant-numeric:tabular-nums; }
.bad { color:#DC2626 !important; font-weight:800; }
.good { color:#059669 !important; }
.stat-row { display:flex; gap:10px; flex-wrap:wrap; margin-top:8px; }
.stat { background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:6px 12px; font-size:.82rem; color:#334155; }
.stat b { font-size:.95rem; color:#0A224E; }
.summary-text { white-space:pre-wrap; font-size:.95rem; line-height:1.55; color:#1E293B; }

/* --- 다크 모드에서도 상단 버튼·언어 드롭다운 선명하게 고정 --- */
.stDownloadButton button, .stButton button {
  background:#fff !important; color:#0A224E !important; border:1px solid #CBD5E1 !important; font-weight:700 !important;
}
.stDownloadButton button p, .stButton button p { color:#0A224E !important; }
.stDownloadButton button:hover, .stButton button:hover {
  background:#F1F5F9 !important; border-color:#94A3B8 !important; color:#0A224E !important;
}
.stSelectbox [data-baseweb="select"] > div {
  background:#fff !important; color:#0F172A !important; border:1px solid #CBD5E1 !important;
}
.stSelectbox [data-baseweb="select"] div, .stSelectbox [data-baseweb="select"] span,
.stSelectbox [data-baseweb="select"] input { color:#0F172A !important; }
.stSelectbox [data-baseweb="select"] svg { fill:#0F172A !important; color:#0F172A !important; }
[data-testid="stCaptionContainer"], .stCaption { color:#475569 !important; }

/* --- 오른쪽 스크롤바 항상 선명하게 표시 --- */
html, body, [data-testid="stAppViewContainer"], section.main {
  scrollbar-width: auto !important;
  scrollbar-color: #64748B #E2E8F0 !important;
}
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: #E2E8F0; }
::-webkit-scrollbar-thumb { background: #64748B; border-radius: 6px; border: 2px solid #E2E8F0; }
::-webkit-scrollbar-thumb:hover { background: #0A224E; }
/* --- 사진: 구간별 3칸 동일 크기 + 클릭 시 원본 크기 --- */
.ph-sec { margin:16px 0 6px; }
.ph-head { background:linear-gradient(135deg,#0A224E 0%,#14489E 100%); color:#fff; font-weight:800; text-align:center;
           border-radius:10px; padding:10px 12px; font-size:1.02rem; margin:0 0 8px; letter-spacing:.02em;
           border-bottom:3px solid #00B8F1; }
.photo-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; }
.photo-grid .ph { display:block; aspect-ratio:4/3; overflow:hidden; border-radius:8px; background:#E2E8F0;
                  border:none; padding:0; break-inside:avoid; page-break-inside:avoid; }
.photo-grid .ph img { width:100%; height:100%; object-fit:cover; display:block; }
@media (max-width:760px) { .photo-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
.lb { display:none; position:fixed; inset:0; z-index:999999; background:rgba(0,0,0,.9);
      align-items:center; justify-content:center; padding:14px; cursor:zoom-out; }
.lb:target { display:flex; }
.lb img { max-width:96vw; max-height:90vh; width:auto; height:auto; border-radius:6px; box-shadow:0 10px 40px rgba(0,0,0,.6); pointer-events:none; }
.lb .lbx { position:fixed; top:10px; right:18px; color:#fff; font-size:34px; line-height:1; }

/* --- 인쇄(PDF) --- */
@media print {
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"],
  [data-testid="stStatusWidget"], .stButton, .stDownloadButton, .stSelectbox, .stRadio,
  .stCheckbox, .stForm, .stAlert, iframe, .no-print,
  [data-testid="stPageLink"], .stPageLink { display:none !important; }
  .stApp, [data-testid="stAppViewContainer"], [data-testid="stVerticalBlock"] { background:#fff !important; }
  .block-container { max-width:100% !important; padding:0 !important; }
  .rpt-card { box-shadow:none !important; border:1px solid #CBD5E1 !important; break-inside:avoid; page-break-inside:avoid; }
  .rpt-head { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  .chip { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  .sec-no { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  /* 인쇄 폭에서는 좁은 화면용 세로 배치가 걸리지 않게 가로 배치 유지 */
  .diag-row { flex-direction:row !important; }
  .diag-left { flex:0 0 42% !important; max-width:440px !important; }
  /* 사진은 그리드 대신 흐르는 3칸 배치 — 페이지 넘김에서 잘리거나 빈 페이지가 생기지 않게 */
  .photo-grid { display:block !important; }
  .photo-grid .ph { display:inline-block; width:32%; margin:0 0.65% 6px 0; vertical-align:top;
                    break-inside:avoid; page-break-inside:avoid; }
  .photo-grid .ph img { width:100%; height:100%; object-fit:cover; }
  .lb { display:none !important; }
  .ph-head { -webkit-print-color-adjust:exact; print-color-adjust:exact;
             break-after:avoid; page-break-after:avoid; }
}
</style>
"""
def apply_css():
    st.markdown(APP_CSS, unsafe_allow_html=True)


# ==========================================================
# helpers
# ==========================================================
def _qp(key, default=None):
    v = st.query_params.get(key, default)
    if isinstance(v, list):
        return v[0] if v else default
    return v


qp = _qp  # 공개용 별칭


def _logo_b64():
    for fname in ("logo.png", "서북.png"):
        try:
            with open(fname, "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
        except Exception:
            continue
    return ""


LOGO_B64 = _logo_b64()


def _public_base():
    """공유 링크용 현재 앱 주소. secrets 의 REPORT_BASE_URL 이 있으면 우선 사용."""
    try:
        v = st.secrets.get("REPORT_BASE_URL", "")
        if v:
            return str(v).rstrip("/")
    except Exception:
        pass
    try:
        h = st.context.headers.get("host")
        if h:
            return f"https://{h}"
    except Exception:
        pass
    return ""


PAGE_SEARCH_FILE = "pages/18_└ 진단평가 검색.py"
PAGE_UPLOAD_FILE = "pages/19_└ 진단평가 업로드.py"
PAGE_REPORT_FILE = "pages/20_└ 진단평가 보고서.py"
# Streamlit 이 pages/ 파일명에서 번호를 떼고 공백을 _ 로 바꾼 이름 = 페이지 URL 경로
REPORT_PAGE_PATH = quote("└_진단평가_보고서")
UPLOAD_PAGE_PATH = quote("└_진단평가_업로드")
SEARCH_PAGE_PATH = quote("└_진단평가_검색")


def _public_report_base():
    """공개 보고서 전용 앱(public_report/app.py) 주소. secrets 의 PUBLIC_REPORT_URL."""
    try:
        v = st.secrets.get("PUBLIC_REPORT_URL", "")
        if v:
            return str(v).rstrip("/")
    except Exception:
        pass
    return ""


def _report_url(report_id, lang=None):
    qs = f"?id={report_id}"
    if lang:
        qs += f"&lang={lang}"
    pub = _public_report_base()
    if pub:
        return f"{pub}/{qs}"
    base = _public_base()
    path = REPORT_PAGE_PATH
    return f"{base}/{path}{qs}" if base else f"{path}{qs}"


def _og_base():
    try:
        v = st.secrets.get("OG_BASE_URL", "")
        if v:
            return str(v).rstrip("/")
    except Exception:
        pass
    return ""


def _share_url(report_id, plate="", brand="", model="", lang=None):
    """카톡 미리보기 카드용 주소(Netlify /r?...). OG_BASE_URL 이 없으면 보고서 직링크."""
    target = _report_url(report_id, lang=lang)
    base = _og_base()
    if not base or not target.startswith("http"):
        return target
    params = {"id": report_id, "plate": plate or "", "brand": brand or "", "model": model or "", "to": target}
    if lang:
        params["lang"] = lang
    return f"{base}/r?{urlencode(params)}"


def _edit_url(report_id):
    base = _public_base()
    qs = f"?edit={report_id}"
    path = UPLOAD_PAGE_PATH
    return f"{base}/{path}{qs}" if base else f"{path}{qs}"


@st.cache_data(ttl=60, show_spinner=False)
def cached_list_reports():
    return L.list_reports()


@st.cache_data(ttl=120, show_spinner=False)
def cached_load_report(report_id):
    return L.load_report(report_id)


@st.cache_data(ttl=300, show_spinner=False)
def cached_photos(report_id):
    return L.list_photos(report_id)


@st.cache_data(ttl=600, show_spinner=False, max_entries=800)
def cached_photo_bytes(file_id):
    return L.download_bytes(file_id)


@st.cache_data(ttl=600, show_spinner=False, max_entries=12)
def cached_zip(report_id):
    return L.get_photos_zip(report_id)


def _esc(v):
    return H.escape(str(v if v is not None else ""))


# ==========================================================
# 업로드 페이지
# ==========================================================
def _clear_up_state():
    for k in [k for k in list(st.session_state.keys()) if str(k).startswith("up_")]:
        del st.session_state[k]


def _init_upload_defaults():
    ss = st.session_state
    ss.setdefault("up_plate", "")
    ss.setdefault("up_brand", BRAND_NONE)
    ss.setdefault("up_model", "")
    ss.setdefault("up_year", "")
    ss.setdefault("up_vin", "")
    ss.setdefault("up_color", "")
    ss.setdefault("up_inspector", "")
    ss.setdefault("up_request_date", dt.date.today())
    ss.setdefault("up_inspect_date", dt.date.today())
    ss.setdefault("up_fuel", L.FUEL_OPTIONS[0])
    ss.setdefault("up_transmission", L.TRANSMISSION_OPTIONS[0])
    ss.setdefault("up_drive", L.DRIVE_OPTIONS[0])
    ss.setdefault("up_mileage", 0)
    ss.setdefault("up_key_smart", 0)
    ss.setdefault("up_key_normal", 0)
    ss.setdefault("up_key_card", 0)
    ss.setdefault("up_acc_map", {})
    ss.setdefault("up_dmg_map", {})
    ss.setdefault("up_acc_state", "X")
    ss.setdefault("up_dmg_state", "A")
    for i in range(len(L.COATING_SPOTS)):
        ss.setdefault(f"up_coat_{i}", 0)
    for g in L.CHECK_GROUPS:
        for f in g["fields"]:
            wk = "up_chk_" + f["key"]
            if f.get("type") == "year":
                ss.setdefault(wk, 0)
            else:
                ss.setdefault(wk, f["options"][0][0])
    ss.setdefault("up_summary", "")
    ss.setdefault("up_compress", True)


def _to_date(v, default=None):
    try:
        if isinstance(v, dt.datetime):
            return v.date()
        if isinstance(v, dt.date):
            return v
        s = str(v).strip()[:10].replace(".", "-").replace("/", "-")
        return dt.date.fromisoformat(s)
    except Exception:
        return default or dt.date.today()


def _seed_upload_state(report):
    """기존 report.json 을 업로드 화면에 채워 넣기."""
    ss = st.session_state
    _init_upload_defaults()
    b = report.get("basic", {}) or {}
    ss["up_plate"] = report.get("plate", "")
    brand = (b.get("brand", "") or "").strip()
    ss["up_brand"] = brand if brand else BRAND_NONE
    ss["up_model"] = b.get("model", "") or ""
    ss["up_year"] = str(b.get("year", "") or "")
    ss["up_vin"] = b.get("vin", "") or ""
    ss["up_color"] = b.get("color", "") or ""
    ss["up_inspector"] = b.get("inspector", "") or ""
    ss["up_request_date"] = _to_date(b.get("request_date"), dt.date.today())
    ss["up_inspect_date"] = _to_date(b.get("inspect_date"), dt.date.today())
    ss["up_fuel"] = b.get("fuel") if b.get("fuel") in L.FUEL_OPTIONS else L.FUEL_OPTIONS[0]
    ss["up_transmission"] = b.get("transmission") if b.get("transmission") in L.TRANSMISSION_OPTIONS else L.TRANSMISSION_OPTIONS[0]
    ss["up_drive"] = b.get("drive") if b.get("drive") in L.DRIVE_OPTIONS else L.DRIVE_OPTIONS[0]
    ss["up_mileage"] = int(b.get("mileage") or 0)
    ss["up_key_smart"] = int(b.get("key_smart") or 0)
    ss["up_key_normal"] = int(b.get("key_normal") or 0)
    ss["up_key_card"] = int(b.get("key_card") or 0)

    acc = report.get("accident", {}) or {}
    ss["up_acc_map"] = {p: c for p, c in acc.items() if p in car_diagram.ZONE_NAMES and c in ("X", "W", "P")}
    dmg = report.get("damage", {}) or {}
    ss["up_dmg_map"] = {p: c for p, c in dmg.items()
                        if p in car_diagram.DAMAGE_ZONE_NAMES and c in ("A", "T", "C", "U")}
    ss["up_acc_state"] = "X"
    ss["up_dmg_state"] = "A"

    coat_map = {c.get("part"): c.get("value") for c in (report.get("coating") or [])}
    for i, (spot_ko, _en) in enumerate(L.COATING_SPOTS):
        try:
            ss[f"up_coat_{i}"] = int(coat_map.get(spot_ko) or 0)
        except Exception:
            ss[f"up_coat_{i}"] = 0

    checks = report.get("checks", {}) or {}
    for g in L.CHECK_GROUPS:
        for f in g["fields"]:
            wk = "up_chk_" + f["key"]
            if f.get("type") == "year":
                try:
                    ss[wk] = int(checks.get(f["key"]) or 0)
                except Exception:
                    ss[wk] = 0
            else:
                codes = [o[0] for o in f["options"]]
                ss[wk] = checks.get(f["key"]) if checks.get(f["key"]) in codes else codes[0]

    ss["up_summary"] = report.get("summary", "") or ""


def _do_upload(edit_id, uploads, compress):
    """폼 제출 처리: Drive 폴더 생성/갱신 + 사진 업로드 + report.json 저장."""
    ss = st.session_state
    plate = (ss.get("up_plate") or "").strip()
    if not plate:
        st.error("차량번호를 입력해 주세요.")
        return

    acc = {p: c for p, c in (ss.get("up_acc_map") or {}).items()
           if p in car_diagram.ZONE_NAMES and c in ("X", "W", "P")}
    dmg = {p: c for p, c in (ss.get("up_dmg_map") or {}).items()
           if p in car_diagram.DAMAGE_ZONE_NAMES and c in ("A", "T", "C", "U")}
    brand_sel = ss.get("up_brand", BRAND_NONE)
    brand_val = "" if (brand_sel is None or brand_sel == BRAND_NONE) else str(brand_sel).strip()
    _rd = ss.get("up_request_date")
    _id = ss.get("up_inspect_date")
    req_s = _rd.isoformat() if isinstance(_rd, (dt.date, dt.datetime)) else str(_rd or "").strip()
    ins_s = _id.isoformat() if isinstance(_id, (dt.date, dt.datetime)) else str(_id or "").strip()

    coating = []
    for i, (spot_ko, _en) in enumerate(L.COATING_SPOTS):
        v = ss.get(f"up_coat_{i}", 0) or 0
        try:
            v = int(v)
        except Exception:
            v = 0
        if v > 0:
            coating.append({"part": spot_ko, "value": v})

    checks = {}
    for g in L.CHECK_GROUPS:
        for f in g["fields"]:
            wk = "up_chk_" + f["key"]
            val = ss.get(wk, "")
            if f.get("type") == "year":
                try:
                    val = int(val or 0)
                except Exception:
                    val = 0
            checks[f["key"]] = val

    old_report = cached_load_report(edit_id) if edit_id else None
    folder_id = edit_id
    if not folder_id:
        try:
            with st.spinner("드라이브에 보고서 폴더를 만드는 중..."):
                folder_id, _fname = L.create_report_folder(plate)
        except Exception as e:
            st.error(f"드라이브 폴더를 만들지 못했습니다: {e}")
            return

    # -------- 사진 업로드 (8개씩 병렬: 압축 + 올리기) --------
    photos_now = L.list_photos(folder_id) if folder_id else []
    next_idx = {c: L.next_photo_index(photos_now, c) for c in L.PHOTO_CAT_KEYS}
    jobs = []
    failed = []
    for cat in L.PHOTO_CAT_KEYS:
        for f in (uploads.get(cat) or []):
            try:
                raw = f.getvalue() if hasattr(f, "getvalue") else f.read()
                ext = (f.name.rsplit(".", 1)[-1].lower() if "." in getattr(f, "name", "") else "jpg")
                if ext == "jpeg":
                    ext = "jpg"
                out_ext = "jpg" if compress else ext
                mime = "image/jpeg" if compress else {
                    "jpg": "image/jpeg", "png": "image/png", "webp": "image/webp",
                }.get(ext, "application/octet-stream")
                name = f"{cat}_{next_idx[cat]:03d}.{out_ext}"
                next_idx[cat] += 1
                jobs.append((name, raw, mime, compress))
            except Exception as e:
                failed.append(f"{getattr(f, 'name', '?')} ({e})")

    uploaded = 0
    uploaded_files = {}
    if jobs:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        def _upload_one(job):
            name, raw, mime, comp = job
            data = L.compress_image(raw, max_dim=1600, quality=85) if comp else raw
            L.upload_new_bytes(folder_id, name, data, mime)
            return name, data

        prog = st.progress(0.0, text=f"사진 올리는 중… 0/{len(jobs)}")
        with ThreadPoolExecutor(max_workers=10) as ex:
            futs = {ex.submit(_upload_one, j): j for j in jobs}
            done = 0
            for fu in as_completed(futs):
                nm = futs[fu][0]
                try:
                    name, data = fu.result()
                    uploaded_files[name] = data
                    uploaded += 1
                except Exception as e:
                    failed.append(f"{nm} ({e})")
                done += 1
                prog.progress(done / len(jobs), text=f"사진 올리는 중… {done}/{len(jobs)}")
        prog.empty()

    # -------- ZIP 재생성 (방금 올린 사진은 메모리에서 바로 사용) --------
    try:
        with st.spinner("사진 ZIP 파일을 만드는 중..."):
            L.save_photos_zip(folder_id, local_files=uploaded_files)
    except Exception:
        pass

    # -------- report.json 저장 --------
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    data = {
        "schema": 1,
        "id": folder_id,
        "plate": plate,
        "created_at": (old_report or {}).get("created_at") or now,
        "updated_at": now,
        "basic": {
            "brand": brand_val,
            "model": (ss.get("up_model") or "").strip(),
            "year": (ss.get("up_year") or "").strip(),
            "fuel": ss.get("up_fuel", ""),
            "mileage": int(ss.get("up_mileage", 0) or 0),
            "vin": (ss.get("up_vin") or "").strip().upper(),
            "transmission": ss.get("up_transmission", ""),
            "drive": ss.get("up_drive", ""),
            "color": (ss.get("up_color") or "").strip(),
            "inspector": (ss.get("up_inspector") or "").strip(),
            "request_date": req_s,
            "inspect_date": ins_s,
            "key_smart": int(ss.get("up_key_smart", 0) or 0),
            "key_normal": int(ss.get("up_key_normal", 0) or 0),
            "key_card": int(ss.get("up_key_card", 0) or 0),
        },
        "accident": acc,
        "damage": dmg,
        "coating": coating,
        "checks": checks,
        "summary": (ss.get("up_summary") or "").strip(),
    }
    try:
        with st.spinner("보고서 정보를 저장하는 중..."):
            L.save_report_json(folder_id, data)
    except Exception as e:
        st.error(f"report.json 저장 실패: {e}")
        return

    st.cache_data.clear()
    url = _report_url(folder_id)
    share_url = _share_url(
        folder_id, plate=plate, brand=brand_val, model=(ss.get("up_model") or "").strip()
    )
    st.success(f"✅ 저장 완료! (사진 {uploaded}장 업로드)")
    if failed:
        st.warning("일부 사진 업로드 실패: " + ", ".join(failed[:5]))
    st.markdown("**고객에게 보낼 보고서 주소**")
    st.code(share_url, language=None)
    _cc1, _cc2 = st.columns([1, 1])
    with _cc1:
        try:
            from st_copy_to_clipboard import st_copy_to_clipboard
            st_copy_to_clipboard(
                share_url, before_copy_label="📋 주소 복사", after_copy_label="✅ 복사됨!",
                key="copy_share_url",
            )
        except Exception:
            pass
    with _cc2:
        st.link_button("▶ 보고서 바로 열기", url, type="primary", use_container_width=True)
    if share_url != url:
        st.caption("카카오톡에 붙이면 미리보기 카드(썸네일 + 차량별 제목)가 뜹니다.")
    if not _public_base():
        st.caption("※ 주소가 `?id=...` 로만 보이면 Streamlit 앱 주소를 secrets 의 REPORT_BASE_URL 에 넣어 주세요.")


def render_upload():
    edit_id = _qp("edit")
    editing = bool(edit_id) and cached_load_report(edit_id) is not None
    if edit_id and not editing:
        st.warning("수정할 보고서를 찾지 못했습니다. 새 보고서로 작성합니다.")

    if editing:
        if st.session_state.get("_seeded_edit") != edit_id:
            _seed_upload_state(cached_load_report(edit_id))
            st.session_state["_seeded_edit"] = edit_id
    else:
        if st.session_state.get("_seeded_edit"):
            _clear_up_state()
            st.session_state["_seeded_edit"] = None
        if "up_plate" not in st.session_state:
            _init_upload_defaults()

    st.markdown(
        """
        <div class="hero">
          <div class="tag">SEOBUK INSPECTION</div>
          <div class="title">📤 차량 진단평가 업로드</div>
          <div class="desc">사진과 차량 상태를 입력하면 구글 드라이브(SEOBUK INSPECTION)에 저장되고,
          고객에게 보낼 보고서 링크가 만들어집니다.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if editing:
        st.info(f"✏️ 기존 보고서를 수정하고 있습니다. (id: {edit_id})")

    # ---------------- 1. 기본정보 ----------------
    st.markdown("### 1. 차량 기본정보")
    c1, c2, c3 = st.columns(3)
    c1.text_input("차량번호 *", key="up_plate", placeholder="예: 60로3032")
    c2.text_input("차종", key="up_model", placeholder="예: 520d")
    c3.text_input("연식", key="up_year", placeholder="예: 2018")

    try:
        brand_sel = st.selectbox(
            "제조사", [BRAND_NONE] + L.BRANDS, key="up_brand",
            filter_mode="contains", accept_new_options=True,
            placeholder="제조사 검색 (타이핑하면 목록이 걸러져요 · 목록에 없으면 그대로 입력)",
        )
    except TypeError:  # 이전 Streamlit 버전 폴백
        brand_sel = st.selectbox("제조사", [BRAND_NONE] + L.BRANDS, key="up_brand")

    c1, c2, c3, c4 = st.columns(4)
    c1.selectbox("연료", L.FUEL_OPTIONS, key="up_fuel")
    c2.selectbox("변속기", L.TRANSMISSION_OPTIONS, key="up_transmission")
    c3.selectbox("구동방식", L.DRIVE_OPTIONS, key="up_drive")
    c4.number_input("주행거리 (km)", min_value=0, step=100, key="up_mileage")

    c1, c2, c3 = st.columns(3)
    c1.text_input("차대번호 (VIN)", key="up_vin")
    c2.text_input("색상", key="up_color")
    c3.text_input("평가사", key="up_inspector", placeholder="예: 서북 김규성")

    c1, c2 = st.columns(2)
    c1.date_input("요청일자", key="up_request_date", format="YYYY-MM-DD")
    c2.date_input("진단일자", key="up_inspect_date", format="YYYY-MM-DD")

    st.markdown("**키**")
    c1, c2, c3 = st.columns(3)
    c1.number_input("스마트키", min_value=0, max_value=10, step=1, key="up_key_smart")
    c2.number_input("일반키", min_value=0, max_value=10, step=1, key="up_key_normal")
    c3.number_input("카드키", min_value=0, max_value=10, step=1, key="up_key_card")

    # ---------------- 2. 사고부위 (그림에서 클릭) ----------------
    st.divider()
    st.markdown("### 2. 사고부위 (교환 / 판금 / 도장)")
    st.caption("차 그림의 번호 핀을 눌러 선택하세요. 같은 번호를 다시 누르면 해제 · 외부패널+프레임 35개 부위")
    _acc_states = {"X": "교환 (X)", "W": "판금 (W)", "P": "도장 (P)"}
    st.radio("적용할 상태", list(_acc_states.keys()), format_func=lambda c: _acc_states[c],
             horizontal=True, key="up_acc_state")
    _acc_map = st.session_state.setdefault("up_acc_map", {})
    _acc_code = st.session_state.get("up_acc_state", "X")
    _acc_img = car_diagram.picker_image(_acc_map, "acc")
    if _acc_img is not None:
        try:
            from streamlit_image_coordinates import streamlit_image_coordinates
            _val = streamlit_image_coordinates(_acc_img, width=880, key="up_acc_pick")
            if _val and _val.get("x") is not None:
                _sig = (_val.get("x"), _val.get("y"), _val.get("unix_time"))
                if st.session_state.get("_up_acc_sig") != _sig:
                    st.session_state["_up_acc_sig"] = _sig
                    _w = float(_val.get("width") or 1260)
                    _h = float(_val.get("height") or 876)
                    _z = car_diagram.nearest_zone(_val["x"] * 1260.0 / _w, _val["y"] * 876.0 / _h, "acc")
                    if _z:
                        if _acc_map.get(_z) == _acc_code:
                            _acc_map.pop(_z, None)
                        else:
                            _acc_map[_z] = _acc_code
                        st.session_state["up_acc_map"] = _acc_map
                        st.rerun()
        except Exception:
            pass
    if _acc_map:
        _chips = ""
        for _c, _lab in (("X", "교환"), ("W", "판금"), ("P", "도장")):
            _ps = [_k for _k, _v in _acc_map.items() if _v == _c]
            if _ps:
                _chips += (f'<div><span class="chip chip-{_c.lower()}">{_lab} {len(_ps)}</span>'
                           f'<span class="part-list">{_esc(", ".join(_ps))}</span></div>')
        st.markdown(_chips, unsafe_allow_html=True)
    else:
        st.caption("선택된 사고부위가 없습니다.")

    # ---------------- 3. 수리 필요 / 외관 데미지 (그림에서 클릭) ----------------
    st.divider()
    st.markdown("### 3. 수리 필요 (외관 데미지)")
    st.caption("차 그림의 번호 핀을 눌러 선택하세요. 같은 번호를 다시 누르면 해제 · 외부패널·필러·범퍼·미러·라이트·휠·유리 37개 부위")
    _dmg_states = {"A": "흠집 (A)", "T": "깨짐 (T)", "C": "부식 (C)", "U": "찌그러짐 (U)"}
    st.radio("적용할 상태", list(_dmg_states.keys()), format_func=lambda c: _dmg_states[c],
             horizontal=True, key="up_dmg_state")
    _dmg_map = st.session_state.setdefault("up_dmg_map", {})
    _dmg_code = st.session_state.get("up_dmg_state", "A")
    _dmg_img = car_diagram.picker_image(_dmg_map, "dmg")
    if _dmg_img is not None:
        try:
            from streamlit_image_coordinates import streamlit_image_coordinates
            _val = streamlit_image_coordinates(_dmg_img, width=880, key="up_dmg_pick")
            if _val and _val.get("x") is not None:
                _sig = (_val.get("x"), _val.get("y"), _val.get("unix_time"))
                if st.session_state.get("_up_dmg_sig") != _sig:
                    st.session_state["_up_dmg_sig"] = _sig
                    _w = float(_val.get("width") or 1260)
                    _h = float(_val.get("height") or 876)
                    _z = car_diagram.nearest_zone(_val["x"] * 1260.0 / _w, _val["y"] * 876.0 / _h, "dmg")
                    if _z:
                        if _dmg_map.get(_z) == _dmg_code:
                            _dmg_map.pop(_z, None)
                        else:
                            _dmg_map[_z] = _dmg_code
                        st.session_state["up_dmg_map"] = _dmg_map
                        st.rerun()
        except Exception:
            pass
    if _dmg_map:
        _chips = ""
        for _c, _lab in (("A", "흠집"), ("T", "깨짐"), ("C", "부식"), ("U", "찌그러짐")):
            _ps = [_k for _k, _v in _dmg_map.items() if _v == _c]
            if _ps:
                _chips += (f'<div><span class="chip chip-{_c.lower()}">{_lab} {len(_ps)}</span>'
                           f'<span class="part-list">{_esc(", ".join(_ps))}</span></div>')
        st.markdown(_chips, unsafe_allow_html=True)
    else:
        st.caption("선택된 수리 필요 부위가 없습니다.")

    # ---------------- 4. 도막측정 ----------------
    st.divider()
    st.markdown("### 4. 도막측정 (μm)")
    st.caption("외부패널 + 필러 17곳 · 측정한 부위만 입력하세요 (0 이면 미측정). 정상 기준 85 ~ 135 μm")
    cols2 = st.columns(2)
    _spots = list(enumerate(L.COATING_SPOTS))
    _half = (len(_spots) + 1) // 2
    for ci in (0, 1):
        with cols2[ci]:
            for idx, (spot_ko, _en) in _spots[ci * _half:(ci + 1) * _half]:
                st.number_input(spot_ko, min_value=0, max_value=2000, step=5, key=f"up_coat_{idx}")

    # ---------------- 5. 점검내역 ----------------
    st.divider()
    st.markdown("### 5. 점검내역")
    for g in L.CHECK_GROUPS:
        st.markdown(f"**{g['ko']}**")
        cols = st.columns(2)
        for i, f in enumerate(g["fields"]):
            with cols[i % 2]:
                wk = "up_chk_" + f["key"]
                if f.get("type") == "year":
                    st.number_input(f["ko"], min_value=0, max_value=2100, step=1, key=wk)
                else:
                    codes = [o[0] for o in f["options"]]
                    st.radio(
                        f["ko"], codes,
                        format_func=lambda c, opts=f["options"]: L.option_label(opts, c, "ko"),
                        key=wk, horizontal=True,
                    )

    # ---------------- 6. 진단총평 ----------------
    st.divider()
    st.markdown("### 6. 진단총평")
    st.text_area(
        "진단총평", key="up_summary", height=110,
        placeholder="예: 앞도어 손잡이 마감재 부분헤짐 / 브레이킹시 패드 미세 소음 있음",
        label_visibility="collapsed",
    )

    # ---------------- 7. 사진 업로드 ----------------
    st.divider()
    st.markdown("### 7. 사진 업로드")
    st.caption("사진을 고르면 저장할 때 자동으로 긴 변 1600px · JPEG 85% 로 줄여서 올립니다.")
    uploads = {}
    for cat in L.PHOTO_CATS:
        uploads[cat["key"]] = st.file_uploader(
            f"📷 {cat['ko']}", type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True, key="up_photos_" + cat["key"],
        )
    st.checkbox("사진 자동 압축 (1600px · JPEG 85%) — 끄면 원본 그대로", key="up_compress")

    submitted = st.button("💾 저장하고 보고서 링크 만들기", type="primary", use_container_width=True)
    if submitted:
        _do_upload(edit_id if editing else None, uploads, bool(st.session_state.get("up_compress", True)))
    st.caption("※ 한 번 저장하면 새 보고서 폴더가 만들어집니다. 같은 보고서를 고칠 때는 아래 최근 보고서 목록의 [수정]으로 들어오세요.")

    # ---------------- 최근 보고서 목록 ----------------
    st.divider()
    st.markdown("### 📋 최근 보고서")
    try:
        reps = cached_list_reports()
    except Exception as e:
        st.caption(f"목록을 불러오지 못했습니다: {e}")
        reps = []
    if not reps:
        st.caption("아직 등록된 보고서가 없습니다.")
    for r in reps[:20]:
        cols = st.columns([5, 1, 1])
        created = (r.get("createdTime") or "")[:16].replace("T", " ")
        cols[0].markdown(f"**{r.get('name', r['id'])}**  \n`{created}`")
        try:
            cols[1].page_link(PAGE_REPORT_FILE, label="열기", use_container_width=True,
                              query_params={"id": r["id"]})
            cols[2].page_link(PAGE_UPLOAD_FILE, label="수정", use_container_width=True,
                              query_params={"edit": r["id"]})
        except Exception:
            cols[1].link_button("열기", _report_url(r["id"]), use_container_width=True)
            cols[2].link_button("수정", _edit_url(r["id"]), use_container_width=True)


# ==========================================================
# 차량번호 검색 페이지
# ==========================================================
def render_search():
    st.markdown(
        """
        <div class="hero">
          <div class="tag">SEOBUK INSPECTION</div>
          <div class="title">🔎 차량 진단평가 검색</div>
          <div class="desc">차량번호로 등록된 진단평가 보고서를 찾을 수 있습니다.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([3, 1])
    with c1:
        q = st.text_input("차량번호 검색", placeholder="차량번호 입력 (예: 60로3032, 3032)",
                          label_visibility="collapsed")
    with c2:
        try:
            st.page_link(PAGE_UPLOAD_FILE, label="📤 새 보고서 업로드", use_container_width=True)
        except Exception:
            pass

    try:
        reps = cached_list_reports()
    except Exception as e:
        st.error(f"목록을 불러오지 못했습니다: {e}")
        return

    qn = (q or "").strip().lower().replace(" ", "")
    if qn:
        rows = [r for r in reps if qn in str(r.get("name", "")).lower().replace(" ", "")]
        if not rows:
            st.info("검색 결과가 없습니다. 차량번호를 다시 확인해 주세요.")
            return
        st.caption(f"검색 결과 {len(rows)}건")
    else:
        rows = reps
        if not rows:
            st.info("등록된 보고서가 없습니다. 오른쪽 [새 보고서 업로드]로 첫 보고서를 만들어 보세요.")
            return
        st.caption(f"최근 보고서 {len(rows)}건")

    for r in rows[:60]:
        cols = st.columns([4, 1.3, 1.3, 1.5])
        name = str(r.get("name", ""))
        plate = name.split("_")[0] if "_" in name else name
        created = (r.get("createdTime") or "")[:16].replace("T", " ")
        cols[0].markdown(
            f"**{plate}**  \n<span style='color:#64748B;font-size:.8rem'>{name} · {created}</span>",
            unsafe_allow_html=True,
        )
        try:
            cols[1].page_link(PAGE_REPORT_FILE, label="📄 보고서", use_container_width=True,
                              query_params={"id": r["id"]})
            cols[2].page_link(PAGE_UPLOAD_FILE, label="✏️ 수정", use_container_width=True,
                              query_params={"edit": r["id"]})
        except Exception:
            cols[1].link_button("📄 보고서", _report_url(r["id"]), use_container_width=True)
            cols[2].link_button("✏️ 수정", _edit_url(r["id"]), use_container_width=True)
        try:
            from st_copy_to_clipboard import st_copy_to_clipboard
            with cols[3]:
                st_copy_to_clipboard(
                    _share_url(r["id"], plate=plate),
                    before_copy_label="🔗 주소복사", after_copy_label="✅ 복사됨",
                    key=f"cp_search_{r['id']}",
                )
        except Exception:
            pass


# ==========================================================
# 보고서 보기 페이지
# ==========================================================
LANG_OPTIONS = [
    ("ko", "한국어"),
    ("en", "English"),
    ("ru", "Русский"),
    ("es", "Español"),
    ("ar", "العربية"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("zh-CN", "中文"),
]
LANG_CODES = [c for c, _ in LANG_OPTIONS]
LANG_NAMES = dict(LANG_OPTIONS)


def _kv(k, v):
    return f'<div class="kv"><div class="k">{_esc(k)}</div><div class="v">{_esc(v)}</div></div>'


def render_view(report_id, show_back_link=True):
    lang = st.session_state.get("rv_lang")
    if lang not in LANG_CODES:
        ql = _qp("lang", "ko")
        lang = ql if ql in LANG_CODES else "ko"
        st.session_state["rv_lang"] = lang

    data = cached_load_report(report_id)
    if not data:
        st.error(L.label("report_not_found", "ko"))
        return

    T = lambda k: L.label(k, lang)  # noqa: E731

    # ---- 상단: 검색으로 돌아가기 + 언어 변경 ----
    lc1, lc2 = st.columns([6, 2])
    with lc1:
        if show_back_link:
            try:
                st.page_link(PAGE_SEARCH_FILE, label="← 차량번호 검색")
            except Exception:
                pass
    with lc2:
        lang = st.selectbox(
            "🌐 Language", LANG_CODES, format_func=lambda c: LANG_NAMES.get(c, c),
            key="rv_lang", label_visibility="collapsed",
        )

    plate = data.get("plate", "")
    b = data.get("basic", {}) or {}
    brand = b.get("brand", "") or ""
    model = b.get("model", "") or ""

    # ---- 헤더 ----
    logo_html = f'<img src="data:image/png;base64,{LOGO_B64}" alt="SEOBUK">' if LOGO_B64 else ""
    st.markdown(
        f"""
        <div class="rpt-head">
          {logo_html}
          <div>
            <div class="t">{_esc(T("report_title"))}</div>
            <div class="s">{_esc(plate)} · {_esc(brand)} {_esc(model)}</div>
          </div>
          <div class="d">{_esc(data.get("updated_at", ""))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- 다운로드/인쇄 버튼 ----
    bc1, bc2, bc3 = st.columns([2, 2, 3])
    with bc1:
        try:
            with st.spinner("사진 ZIP 준비 중..."):
                zb = cached_zip(report_id)
            st.download_button(
                T("download_photos_zip"),
                data=zb,
                file_name=f"{plate}_photos.zip" if plate else f"{report_id}_photos.zip",
                mime="application/zip",
                use_container_width=True,
            )
        except Exception as e:
            st.caption(f"ZIP 준비 실패: {e}")
    with bc2:
        st.iframe(
            """<!doctype html><html><body style="margin:0">
            <button onclick="window.parent.print()"
              style="width:100%;padding:0.55rem 0.8rem;border-radius:8px;border:1px solid #0A224E;
                     background:#0A224E;color:#fff;font-weight:700;font-size:.92rem;cursor:pointer;">
              📄 인쇄 / PDF 저장
            </button></body></html>""",
            height=44,
        )
    with bc3:
        st.markdown(
            f'<div class="no-print" style="font-size:.8rem;color:#64748B;line-height:1.35">🖨️ {_esc(T("print_hint"))}</div>',
            unsafe_allow_html=True,
        )

    # ---- 1. 기본정보 ----
    mileage = b.get("mileage") or 0
    try:
        mileage_txt = f"{int(mileage):,} km"
    except Exception:
        mileage_txt = str(mileage)
    keys_txt = f"{T('key_smart')} {int(b.get('key_smart') or 0)} · {T('key_normal')} {int(b.get('key_normal') or 0)} · {T('key_card')} {int(b.get('key_card') or 0)}"
    kv = "".join([
        _kv(T("plate"), plate),
        _kv(T("brand"), brand),
        _kv(T("model"), model),
        _kv(T("year"), b.get("year", "")),
        _kv(T("fuel"), L.fuel_label(b.get("fuel", ""), lang)),
        _kv(T("transmission"), L.transmission_label(b.get("transmission", ""), lang)),
        _kv(T("drive"), b.get("drive", "")),
        _kv(T("mileage"), mileage_txt),
        _kv(T("vin"), b.get("vin", "")),
        _kv(T("color"), b.get("color", "")),
        _kv(T("inspector"), b.get("inspector", "")),
        _kv(T("request_date"), b.get("request_date", "")),
        _kv(T("inspect_date"), b.get("inspect_date", "")),
        _kv(T("keys"), keys_txt),
    ])
    st.markdown(
        f'<div class="rpt-card"><h3><span class="sec-no">01</span>{_esc(T("basic_info"))}</h3><div class="kv-grid">{kv}</div></div>',
        unsafe_allow_html=True,
    )

    # ---- 2. 사고부위 ----
    acc = data.get("accident", {}) or {}
    acc_html = ""
    if acc:
        for code, _ko, _en in L.ACCIDENT_CODES:
            parts = [p for p, c in acc.items() if c == code]
            if parts:
                cls = {"X": "chip-x", "W": "chip-w", "P": "chip-p"}.get(code, "chip-none")
                names = ", ".join(L.panel_label(p, lang) for p in parts)
                acc_html += (
                    f'<div><span class="chip {cls}">{_esc(L.accident_label(code, lang))} {len(parts)}</span>'
                    f'<span class="part-list">{_esc(names)}</span></div>'
                )
    else:
        acc_html = f'<span class="chip chip-none">{_esc(T("none_detected"))}</span>'
    if acc:
        acc_body = (
            f'<div class="diag-row"><div class="diag-left"><div class="car-diagram">'
            f'{car_diagram.render_diagram_svg(acc)}</div></div><div class="diag-right">{acc_html}</div></div>'
        )
    else:
        acc_body = acc_html
    st.markdown(
        f'<div class="rpt-card"><h3><span class="sec-no">02</span>{_esc(T("accident_history"))}</h3>{acc_body}</div>',
        unsafe_allow_html=True,
    )

    # ---- 3. 외관 데미지 ----
    dmg = data.get("damage", {}) or {}
    if dmg:
        dmg_html = ""
        for code, _ko, _en in L.DAMAGE_CODES:
            parts = [p for p, c in dmg.items() if c == code]
            if parts:
                cls = {"A": "chip-a", "T": "chip-t", "C": "chip-c", "U": "chip-u"}.get(code, "chip-none")
                names = ", ".join(L.panel_label(p, lang) for p in parts)
                dmg_html += (
                    f'<div><span class="chip {cls}">{_esc(L.damage_label(code, lang))} {len(parts)}</span>'
                    f'<span class="part-list">{_esc(names)}</span></div>'
                )
    else:
        dmg_html = f'<span class="chip chip-none">{_esc(T("none_detected"))}</span>'
    if dmg:
        dmg_body = (
            f'<div class="diag-row"><div class="diag-left"><div class="car-diagram">'
            f'{car_diagram.render_diagram_svg(dmg)}</div></div><div class="diag-right">{dmg_html}</div></div>'
        )
    else:
        dmg_body = dmg_html
    st.markdown(
        f'<div class="rpt-card"><h3><span class="sec-no">03</span>{_esc(T("exterior_damage"))}</h3>{dmg_body}</div>',
        unsafe_allow_html=True,
    )

    # ---- 4. 도막측정 ----
    coat = data.get("coating") or []
    if coat:
        rows = ""
        vals = []
        coat_vals = {}
        abn_cnt = 0
        abn_items = []
        for c in coat:
            part = c.get("part", "")
            try:
                v = int(c.get("value") or 0)
            except Exception:
                v = 0
            if v > 0:
                vals.append(v)
                coat_vals[part] = v
            is_bad = (v > 0 and (v < L.COATING_MIN or v > L.COATING_MAX))
            if is_bad:
                abn_cnt += 1
                abn_items.append((part, v))
            cls = "bad" if is_bad else ""
            rows += (
                f'<tr><td>{_esc(L.panel_label(part, lang))}</td>'
                f'<td class="num {cls}">{v if v > 0 else "-"} μm</td></tr>'
            )
        mn = min(vals) if vals else "-"
        mx = max(vals) if vals else "-"
        stats = (
            f'<div class="stat-row">'
            f'<div class="stat">{_esc(T("coating_measured"))} <b>{len(vals)}</b></div>'
            f'<div class="stat">{_esc(T("coating_min"))} <b>{mn}</b></div>'
            f'<div class="stat">{_esc(T("coating_max"))} <b>{mx}</b></div>'
            f'<div class="stat">{_esc(T("coating_abnormal"))} <b class="bad">{abn_cnt}</b></div>'
            f'<div class="stat">{_esc(T("coating_standard"))}</div>'
            f'</div>'
        )
        coat_diagram = f'<div class="car-diagram">{car_diagram.render_coating_svg(coat_vals)}</div>'
        coat_legend = (
            '<div class="coat-legend">'
            '<span class="cdot" style="background:#DC2626"></span>' + _esc(T("coating_abnormal")) +
            ' · ' + _esc(T("coating_standard")) +
            '</div>'
        )
        if abn_items:
            abn_html = "".join(
                f'<div class="abn-item"><span class="chip chip-x">{_esc(L.panel_label(p, lang))}</span> '
                f'<b class="bad">{v} μm</b></div>'
                for p, v in abn_items
            )
        else:
            abn_html = f'<span class="chip chip-none">{_esc(T("none_detected"))}</span>'
        coat_html = (
            f'<div class="diag-row"><div class="diag-left">{coat_diagram}</div>'
            f'<div class="diag-right">{coat_legend}{abn_html}{stats}</div></div>'
            f'<table class="mini"><tr><th>{_esc(T("part"))}</th><th style="text-align:right">{_esc(T("coating_value"))}</th></tr>'
            + rows + "</table>"
        )
    else:
        coat_html = f'<span class="chip chip-none">{_esc(T("none_detected"))}</span>'
    st.markdown(
        f'<div class="rpt-card"><h3><span class="sec-no">04</span>{_esc(T("paint_thickness"))}</h3>{coat_html}</div>',
        unsafe_allow_html=True,
    )

    # ---- 5. 점검 상세내역 ----
    checks = data.get("checks", {}) or {}
    chk_html = ""
    for g in L.CHECK_GROUPS:
        gtitle = g["ko"] if lang == "ko" else (g["en"] if lang == "en" else L.translate_text(g["en"], lang))
        fvals = []
        for f in g["fields"]:
            flabel = f["ko"] if lang == "ko" else (f["en"] if lang == "en" else L.translate_text(f["en"], lang))
            val = checks.get(f["key"], "")
            if f.get("type") == "year":
                vlabel = f"{val}" if val else "-"
            else:
                vlabel = L.option_label(f["options"], val, lang) if val else "-"
            fvals.append((flabel, vlabel))
        trs = ""
        for x in range(0, len(fvals), 2):
            a = fvals[x]
            if x + 1 < len(fvals):
                b = fvals[x + 1]
                trs += (f'<tr><td>{_esc(a[0])}</td><td><b>{_esc(a[1])}</b></td>'
                        f'<td>{_esc(b[0])}</td><td><b>{_esc(b[1])}</b></td></tr>')
            else:
                trs += (f'<tr><td>{_esc(a[0])}</td><td><b>{_esc(a[1])}</b></td>'
                        f'<td></td><td></td></tr>')
        chk_html += (
            f'<div class="chk-group"><div class="chk-title">{_esc(gtitle)}</div>'
            f'<table class="mini chk-table">'
            f'<colgroup><col style="width:31%"><col style="width:19%"><col style="width:31%"><col style="width:19%"></colgroup>'
            f'<thead><tr><th>{_esc(T("item"))}</th><th>{_esc(T("status"))}</th>'
            f'<th>{_esc(T("item"))}</th><th>{_esc(T("status"))}</th></tr></thead>'
            f'<tbody>{trs}</tbody></table></div>'
        )
    st.markdown(
        f'<div class="rpt-card"><h3><span class="sec-no">05</span>{_esc(T("inspection_details"))}</h3>{chk_html}</div>',
        unsafe_allow_html=True,
    )

    # ---- 6. 진단총평 ----
    summary = data.get("summary", "") or ""
    if summary:
        summary_show = summary if lang == "ko" else L.translate_any(summary, lang)
        st.markdown(
            f'<div class="rpt-card"><h3><span class="sec-no">06</span>{_esc(T("inspector_summary"))}</h3>'
            f'<div class="summary-text">{_esc(summary_show)}</div></div>',
            unsafe_allow_html=True,
        )

    # ---- 7. 사진 (카테고리별 구간으로 처음부터 쭉) ----
    st.markdown(f'<div class="sec-head"><span class="sec-no">07</span>{_esc(T("photos"))}</div>', unsafe_allow_html=True)
    try:
        photos = cached_photos(report_id)
    except Exception as e:
        photos = []
        st.caption(f"사진 목록 실패: {e}")
    if not photos:
        st.caption(T("no_photos"))
    else:
        blocks = ""
        for c in L.PHOTO_CATS:
            grp = [p for p in photos if L.photo_cat_of(p["name"]) == c["key"]]
            if not grp:
                continue
            cards = ""
            for i, p in enumerate(grp):
                thumb = p.get("thumbnailLink", "")
                if not thumb:
                    continue
                small = thumb.replace("=s220", "=s400")
                big = thumb.replace("=s220", "=s1600")
                lbid = f"lb-{c['key']}-{i}"
                nm = _esc(p["name"])
                cards += (
                    f'<a class="ph" href="#{lbid}"><img src="{_esc(small)}" alt="{nm}"></a>'
                    f'<a class="lb" id="{lbid}" href="#_"><img src="{_esc(big)}" loading="lazy" alt="{nm}">'
                    f'<span class="lbx">×</span></a>'
                )
            if cards:
                blocks += (
                    f'<div class="ph-sec"><div class="ph-head">{_esc(L.photo_cat_label(c["key"], lang))}</div>'
                    f'<div class="photo-grid">{cards}</div></div>'
                )
        if blocks:
            st.markdown(blocks, unsafe_allow_html=True)

    st.markdown(
        f'<div class="no-print" style="text-align:center;color:#94A3B8;font-size:.75rem;margin-top:28px">'
        f'SEOBUK INTERNATIONAL · {_esc(plate)} · {_esc(data.get("updated_at",""))}</div>',
        unsafe_allow_html=True,
    )
