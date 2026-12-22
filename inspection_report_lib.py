# -*- coding: utf-8 -*-
"""
SEOBUK 차량 진단평가 보고서 - 공용 라이브러리
  · Google Drive (SEOBUK INSPECTION 공유드라이브) 폴더/사진/JSON 입출력
  · 보고서 스키마 (기본정보 / 사고부위 / 외관데미지 / 도막측정 / 점검내역)
  · 한국어 / 영어 라벨 + 그 외 언어는 deep-translator(실패 시 영어) 로 자동 번역
"""

from __future__ import annotations

import io
import json
import datetime as dt
import threading
import zipfile

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload

try:
    from PIL import Image, ImageOps
except Exception:  # Pillow 없이도 앱이 죽지 않게
    Image = None
    ImageOps = None

SERVICE_ACCOUNT_FILE = "concise-isotope-456307-n5-8cf3eb97b093.json"
DRIVE_ID = "0AOiZMsTVv1zsUk9PVA"          # SEOBUK INSPECTION (공유드라이브)
REPORT_FLAG_KEY = "seobuk_report"
REPORT_FLAG_VALUE = "1"
SCOPES = ["https://www.googleapis.com/auth/drive"]

_drive_client = None
_tls = threading.local()


def _get_credentials():
    """Streamlit secrets 의 gcp_service_account(또는 GCP_SERVICE_ACCOUNT_JSON) 우선, 없으면 로컬 JSON 파일."""
    try:
        import streamlit as st
        if "gcp_service_account" in st.secrets:
            info = dict(st.secrets["gcp_service_account"])
            return Credentials.from_service_account_info(info, scopes=SCOPES)
        if "GCP_SERVICE_ACCOUNT_JSON" in st.secrets:
            info = json.loads(str(st.secrets["GCP_SERVICE_ACCOUNT_JSON"]))
            return Credentials.from_service_account_info(info, scopes=SCOPES)
    except Exception:
        pass
    return Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)


def get_drive():
    """스레드별 Drive 클라이언트 (병렬 업로드용) — 메인 스레드는 기존처럼 전역 캐시."""
    global _drive_client
    if threading.current_thread() is threading.main_thread():
        if _drive_client is None:
            creds = _get_credentials()
            _drive_client = build("drive", "v3", credentials=creds, cache_discovery=False)
        return _drive_client
    svc = getattr(_tls, "drive", None)
    if svc is None:
        creds = _get_credentials()
        svc = build("drive", "v3", credentials=creds, cache_discovery=False)
        _tls.drive = svc
    return svc


# ==========================================================
# Drive helpers
# ==========================================================
def _q(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace("'", "\\'")


def _find_children(folder_id: str, name: str | None = None):
    drive = get_drive()
    q = f"'{folder_id}' in parents and trashed = false"
    if name:
        q += f" and name = '{_q(name)}'"
    res = drive.files().list(
        q=q, fields="files(id,name,size,mimeType)", pageSize=50,
        supportsAllDrives=True, includeItemsFromAllDrives=True,
    ).execute()
    return res.get("files", [])


def list_reports():
    """보고서 폴더 목록 (appProperties 플래그가 붙은 폴더만) → 최신순."""
    drive = get_drive()
    q = (
        f"'{DRIVE_ID}' in parents and trashed = false "
        f"and mimeType = 'application/vnd.google-apps.folder' "
        f"and appProperties has {{ key='{REPORT_FLAG_KEY}' and value='{REPORT_FLAG_VALUE}' }}"
    )
    out, token = [], None
    while True:
        res = drive.files().list(
            q=q, fields="nextPageToken, files(id,name,createdTime,appProperties)",
            pageSize=200, supportsAllDrives=True, includeItemsFromAllDrives=True, pageToken=token,
        ).execute()
        out.extend(res.get("files", []))
        token = res.get("nextPageToken")
        if not token:
            break
    out.sort(key=lambda f: f.get("createdTime", ""), reverse=True)
    return out


def create_report_folder(plate: str, when: dt.datetime | None = None):
    drive = get_drive()
    now = when or dt.datetime.now()
    name = f"{plate}_{now:%Y%m%d_%H%M}"
    meta = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [DRIVE_ID],
        "appProperties": {REPORT_FLAG_KEY: REPORT_FLAG_VALUE, "plate": plate},
    }
    created = drive.files().create(
        body=meta, fields="id,name,createdTime", supportsAllDrives=True
    ).execute()
    return created["id"], created["name"]


def upload_bytes(folder_id: str, name: str, data: bytes, mime: str = "application/octet-stream"):
    """같은 이름의 파일이 있으면 내용을 바꿔치기, 없으면 새로 만든다."""
    drive = get_drive()
    existing = _find_children(folder_id, name)
    media = MediaIoBaseUpload(io.BytesIO(data), mimetype=mime, resumable=False)
    if existing:
        fid = existing[0]["id"]
        drive.files().update(fileId=fid, media_body=media, supportsAllDrives=True).execute()
        return fid
    created = drive.files().create(
        body={"name": name, "parents": [folder_id]}, media_body=media,
        fields="id", supportsAllDrives=True,
    ).execute()
    return created["id"]


def upload_new_bytes(folder_id: str, name: str, data: bytes, mime: str = "application/octet-stream"):
    """이름 충돌 확인 없이 바로 새 파일로 올린다 (새 사진 번호는 겹치지 않으므로 API 호출 절반)."""
    drive = get_drive()
    media = MediaIoBaseUpload(io.BytesIO(data), mimetype=mime, resumable=False)
    created = drive.files().create(
        body={"name": name, "parents": [folder_id]}, media_body=media,
        fields="id", supportsAllDrives=True,
    ).execute()
    return created["id"]


def download_bytes(file_id: str) -> bytes:
    drive = get_drive()
    request = drive.files().get_media(fileId=file_id, supportsAllDrives=True)
    buf = io.BytesIO()
    downloader = MediaIoBaseDownload(buf, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return buf.getvalue()


def save_report_json(folder_id: str, data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8")
    return upload_bytes(folder_id, "report.json", payload, "application/json")


def load_report(folder_id: str):
    found = _find_children(folder_id, "report.json")
    if not found:
        return None
    try:
        return json.loads(download_bytes(found[0]["id"]).decode("utf-8"))
    except Exception:
        return None


# ==========================================================
# 사진
# ==========================================================
PHOTO_CATS = [
    {"key": "cluster",  "ko": "계기판 / 스캐너 / 차대각인", "en": "Cluster / Scanner / VIN"},
    {"key": "exterior", "ko": "외관",                      "en": "Exterior"},
    {"key": "interior", "ko": "실내 / 도어 / 시트 / 옵션",   "en": "Interior / Seats / Options"},
    {"key": "engine",   "ko": "엔진룸 / 볼트 / 트렁크",      "en": "Engine Bay / Trunk"},
    {"key": "tire",     "ko": "타이어 / 휠 / 하체",          "en": "Tires / Wheels / Underbody"},
    {"key": "damage",   "ko": "데미지 / 수리필요 / 기타",     "en": "Damage / Repair / Other"},
]
PHOTO_CAT_KEYS = [c["key"] for c in PHOTO_CATS]
PHOTO_CAT_BY_KEY = {c["key"]: c for c in PHOTO_CATS}


def photo_cat_of(name: str) -> str:
    for c in PHOTO_CAT_KEYS:
        if name.startswith(c + "_"):
            return c
    return "etc"


def _photo_sort_key(f):
    nm = f.get("name", "")
    cat = photo_cat_of(nm)
    order = PHOTO_CAT_KEYS.index(cat) if cat in PHOTO_CAT_KEYS else 99
    try:
        num = int(nm.split("_")[-1].split(".")[0])
    except Exception:
        num = 0
    return (order, num, nm)


def list_photos(folder_id: str):
    drive = get_drive()
    out, token = [], None
    while True:
        res = drive.files().list(
            q=f"'{folder_id}' in parents and mimeType contains 'image/' and trashed = false",
            fields="nextPageToken, files(id,name,size,thumbnailLink)",
            pageSize=200, supportsAllDrives=True, includeItemsFromAllDrives=True, pageToken=token,
        ).execute()
        out.extend(res.get("files", []))
        token = res.get("nextPageToken")
        if not token:
            break
    out.sort(key=_photo_sort_key)
    return out


def next_photo_index(photos, cat: str) -> int:
    mx = 0
    for p in photos:
        nm = p.get("name", "")
        if nm.startswith(cat + "_"):
            try:
                mx = max(mx, int(nm.split("_")[-1].split(".")[0]))
            except Exception:
                pass
    return mx + 1


def compress_image(raw: bytes, max_dim: int = 1600, quality: int = 85) -> bytes:
    """긴 변 max_dim 이하 + JPEG quality 로 줄인다. 실패하면 원본 그대로."""
    if Image is None:
        return raw
    try:
        im = Image.open(io.BytesIO(raw))
        if ImageOps is not None:
            try:
                im = ImageOps.exif_transpose(im)
            except Exception:
                pass
        if im.mode != "RGB":
            im = im.convert("RGB")
        w, h = im.size
        scale = min(1.0, float(max_dim) / float(max(w, h)))
        if scale < 1.0:
            im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True)
        return buf.getvalue()
    except Exception:
        return raw


def make_photos_zip(folder_id: str):
    """폴더의 모든 사진을 zip bytes 로."""
    photos = list_photos(folder_id)
    zbuf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for p in photos:
            try:
                data = download_bytes(p["id"])
            except Exception:
                continue
            zf.writestr(p["name"], data)
            count += 1
    return zbuf.getvalue(), count


def save_photos_zip(folder_id: str, local_files: dict | None = None):
    """폴더 사진 전체를 zip 으로 저장. local_files({이름: bytes})에 있는 사진은
    드라이브에서 다시 받지 않고 그대로 사용한다."""
    local_files = local_files or {}
    photos = list_photos(folder_id)
    zbuf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for p in photos:
            nm = p.get("name", "")
            try:
                data = local_files.get(nm)
                if data is None:
                    data = download_bytes(p["id"])
            except Exception:
                continue
            zf.writestr(nm, data)
            count += 1
    zbytes = zbuf.getvalue()
    upload_bytes(folder_id, "photos.zip", zbytes, "application/zip")
    return len(zbytes), count


def get_photos_zip(folder_id: str):
    """저장된 photos.zip 이 있으면 그대로, 없으면 새로 만들어 올리고 받는다."""
    found = _find_children(folder_id, "photos.zip")
    if found:
        try:
            return download_bytes(found[0]["id"])
        except Exception:
            pass
    data, _ = make_photos_zip(folder_id)
    try:
        upload_bytes(folder_id, "photos.zip", data, "application/zip")
    except Exception:
        pass
    return data


# ==========================================================
# 보고서 스키마
# ==========================================================
from car_diagram import (ZONE_NAMES as _ZONE_NAMES, ZONE_EN as _ZONE_EN,
                        DAMAGE_ZONE_NAMES as _DAMAGE_NAMES, DAMAGE_ZONE_EN as _DAMAGE_EN)

BODY_PANELS = [(k, _ZONE_EN.get(k, k)) for k in _ZONE_NAMES]
PANEL_NAMES_KO = list(_ZONE_NAMES)
DAMAGE_PANEL_NAMES = list(_DAMAGE_NAMES)
PANEL_EN = {**_ZONE_EN, **_DAMAGE_EN}

ACCIDENT_CODES = [
    ("X", "교환", "Replaced"),
    ("W", "판금", "Repaired"),
    ("P", "도장", "Painted"),
]
DAMAGE_CODES = [
    ("A", "흠집", "Scratch"),
    ("T", "깨짐", "Cracked"),
    ("C", "부식", "Corrosion"),
    ("U", "찌그러짐", "Dented"),
]

COATING_SPOTS = [
    ("후드", "Hood"),
    ("프론트 휀더(운전석)", "Front fender (driver)"),
    ("프론트 휀더(조수석)", "Front fender (passenger)"),
    ("앞문(운전석)", "Front door (driver)"),
    ("앞문(조수석)", "Front door (passenger)"),
    ("뒷문(운전석)", "Rear door (driver)"),
    ("뒷문(조수석)", "Rear door (passenger)"),
    ("쿼터패널(운전석)", "Quarter panel (driver)"),
    ("쿼터패널(조수석)", "Quarter panel (passenger)"),
    ("트렁크리드", "Trunk lid"),
    ("루프패널", "Roof panel"),
    ("필러패널 A(운전석)", "Pillar panel A (driver)"),
    ("필러패널 A(조수석)", "Pillar panel A (passenger)"),
    ("필러패널 B(운전석)", "Pillar panel B (driver)"),
    ("필러패널 B(조수석)", "Pillar panel B (passenger)"),
    ("필러패널 C(운전석)", "Pillar panel C (driver)"),
    ("필러패널 C(조수석)", "Pillar panel C (passenger)"),
]
COATING_MIN = 85
COATING_MAX = 135

_OIL_OPTS = [
    ("none", "없음", "None"),
    ("slight", "미세", "Slight"),
    ("leak", "누유", "Leak"),
    ("clean", "정비필요", "Needs cleaning"),
]
_SOUND_OPTS = [
    ("good", "양호", "Good"),
    ("normal", "보통", "Normal"),
    ("slight", "미세", "Slight"),
    ("bad", "나쁨", "Bad"),
]

CHECK_GROUPS = [
    {"key": "engine", "ko": "엔진 상태", "en": "Engine", "fields": [
        {"key": "engine_oil", "ko": "엔진오일 누유", "en": "Engine oil leak", "options": _OIL_OPTS},
        {"key": "engine_sound", "ko": "엔진 소리", "en": "Engine sound", "options": _SOUND_OPTS},
    ]},
    {"key": "mission", "ko": "미션 상태", "en": "Transmission", "fields": [
        {"key": "mission_oil", "ko": "미션오일 누유", "en": "Transmission oil leak", "options": _OIL_OPTS},
        {"key": "mission_shock", "ko": "충격 상태", "en": "Shift shock", "options": [
            ("none", "없음", "None"), ("slight", "미세", "Slight"), ("big", "큼", "Strong")]},
        {"key": "mission_sound", "ko": "소리 상태", "en": "Transmission sound", "options": _SOUND_OPTS[:3]},
    ]},
    {"key": "mdps", "ko": "MDPS 상태", "en": "MDPS / Steering", "fields": [
        {"key": "mdps_state", "ko": "작동 상태", "en": "Operation", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("bad", "이상", "Fault")]},
        {"key": "steering_gear", "ko": "스티어링기어", "en": "Steering gear", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("bad", "이상", "Fault")]},
    ]},
    {"key": "tire", "ko": "타이어 상태", "en": "Tires", "fields": [
        {"key": "tire_front", "ko": "전륜 상태", "en": "Front condition", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("replace", "교체필요", "Replace")]},
        {"key": "tire_front_year", "ko": "전륜 연식", "en": "Front year", "type": "year"},
        {"key": "tire_rear", "ko": "후륜 상태", "en": "Rear condition", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("replace", "교체필요", "Replace")]},
        {"key": "tire_rear_year", "ko": "후륜 연식", "en": "Rear year", "type": "year"},
    ]},
    {"key": "under", "ko": "하부 상태", "en": "Underbody", "fields": [
        {"key": "shock", "ko": "쇽업쇼바", "en": "Shock absorber", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("bad", "이상", "Fault")]},
        {"key": "underbody_rust", "ko": "하체 부식", "en": "Underbody rust", "options": [
            ("none", "없음", "None"), ("slight", "약간", "Slight"), ("heavy", "심함", "Heavy")]},
    ]},
    {"key": "interior", "ko": "실내 상태", "en": "Interior", "fields": [
        {"key": "interior_state", "ko": "내장 상태", "en": "Interior condition", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("bad", "나쁨", "Bad")]},
        {"key": "smell", "ko": "실내 냄새", "en": "Odor", "options": [
            ("good", "양호", "Good"), ("normal", "보통", "Normal"), ("bad", "나쁨", "Bad")]},
        {"key": "function", "ko": "기능 작동", "en": "Functions", "options": [
            ("good", "양호", "Good"), ("partial", "일부 이상", "Partial issue"), ("bad", "이상", "Fault")]},
        {"key": "engine_warning", "ko": "엔진 경고등", "en": "Engine warning light", "options": [
            ("none", "없음", "None"), ("on", "있음", "On")]},
        {"key": "function_warning", "ko": "기능 경고등", "en": "Warning lights", "options": [
            ("none", "없음", "None"), ("on", "있음", "On")]},
    ]},
]

BRANDS = sorted([
    "Hyundai", "Kia", "Genesis", "BMW", "Mercedes-Benz", "Audi", "Volkswagen", "Tesla",
    "Toyota", "Honda", "BYD", "Peugeot", "Renault Korea", "Volvo", "Porsche", "Land Rover",
    "Lexus", "Ford", "Chevrolet", "Jeep", "MINI", "Jaguar", "Subaru", "Mazda", "Mitsubishi",
    "Suzuki", "Cadillac", "Lincoln", "Dodge", "Chrysler", "INFINITI", "Acura", "Alfa Romeo",
    "Fiat", "Citroen", "Polestar", "KG Mobility", "SsangYong", "Maserati", "Bentley",
    "Rolls-Royce", "Ferrari", "Lamborghini", "McLaren", "Isuzu", "Opel", "Skoda", "Seat",
])

FUEL_OPTIONS = ["가솔린", "디젤", "하이브리드", "전기", "LPG", "기타"]
FUEL_EN = {"가솔린": "Gasoline", "디젤": "Diesel", "하이브리드": "Hybrid", "전기": "Electric", "LPG": "LPG", "기타": "Other"}
TRANSMISSION_OPTIONS = ["오토", "수동", "세미오토", "기타"]
TRANSMISSION_EN = {"오토": "Automatic", "수동": "Manual", "세미오토": "Semi-automatic", "기타": "Other"}
DRIVE_OPTIONS = ["2WD", "4WD", "AWD"]


# ==========================================================
# 라벨 / 번역
# ==========================================================
LABELS = {
    "ko": {
        "report_title": "자동차 진단평가 보고서",
        "upload_title": "차량 진단평가 업로드",
        "upload_desc": "사진과 차량 상태를 입력하면 구글 드라이브(SEOBUK INSPECTION)에 저장되고, 고객에게 보낼 보고서 링크가 만들어집니다.",
        "basic_info": "기본정보",
        "accident_history": "사고부위",
        "exterior_damage": "수리 필요 (외관 데미지)",
        "paint_thickness": "도막측정",
        "inspection_details": "점검 상세내역",
        "inspector_summary": "진단총평",
        "photos": "사진",
        "photos_all": "전체 사진",
        "download_photos_zip": "📷 사진 다운로드 (ZIP)",
        "print_button": "📄 인쇄 / PDF 저장",
        "print_hint": "브라우저 인쇄(Ctrl+P)에서 'PDF로 저장'을 고르면 PDF 파일이 됩니다.",
        "report_not_found": "보고서를 찾을 수 없습니다.",
        "plate": "차량번호",
        "brand": "제조사",
        "model": "차종",
        "year": "연식",
        "fuel": "연료",
        "transmission": "변속기",
        "drive": "구동방식",
        "mileage": "주행거리",
        "vin": "차대번호",
        "color": "색상",
        "inspector": "평가사",
        "request_date": "요청일자",
        "inspect_date": "진단일자",
        "keys": "키",
        "key_smart": "스마트키",
        "key_normal": "일반키",
        "key_card": "카드키",
        "none_detected": "해당 없음",
        "coating_min": "최솟값",
        "coating_max": "최댓값",
        "coating_abnormal": "이상 부위",
        "coating_measured": "측정 부위",
        "coating_standard": "정상 기준 85 ~ 135 μm",
        "coating_value": "도막 두께",
        "no_photos": "등록된 사진이 없습니다.",
        "updated_at": "최종 수정",
        "item": "항목",
        "status": "상태",
        "part": "부위",
    },
    "en": {
        "report_title": "Vehicle Inspection Report",
        "upload_title": "Vehicle Inspection Upload",
        "upload_desc": "Photos and condition data are saved to Google Drive (SEOBUK INSPECTION) and a report link is created.",
        "basic_info": "Basic Information",
        "accident_history": "Accident History",
        "exterior_damage": "Repair Needed (Exterior Damage)",
        "paint_thickness": "Paint Thickness",
        "inspection_details": "Inspection Details",
        "inspector_summary": "Inspector's Summary",
        "photos": "Photos",
        "photos_all": "All photos",
        "download_photos_zip": "📷 Download Photos (ZIP)",
        "print_button": "📄 Print / Save PDF",
        "print_hint": "Use your browser's Print (Ctrl+P) and choose 'Save as PDF'.",
        "report_not_found": "Report not found.",
        "plate": "Plate",
        "brand": "Brand",
        "model": "Model",
        "year": "Year",
        "fuel": "Fuel",
        "transmission": "Transmission",
        "drive": "Drive",
        "mileage": "Mileage",
        "vin": "VIN",
        "color": "Color",
        "inspector": "Inspector",
        "request_date": "Requested",
        "inspect_date": "Inspected",
        "keys": "Keys",
        "key_smart": "Smart key",
        "key_normal": "Standard key",
        "key_card": "Card key",
        "none_detected": "None",
        "coating_min": "Min",
        "coating_max": "Max",
        "coating_abnormal": "Abnormal",
        "coating_measured": "Measured",
        "coating_standard": "Normal range 85–135 μm",
        "coating_value": "Thickness",
        "no_photos": "No photos.",
        "updated_at": "Updated",
        "item": "Item",
        "status": "Status",
        "part": "Part",
    },
}

_trans_cache = {}


def translate_text(text: str, lang: str) -> str:
    """영어(en) 원문을 다른 언어로 번역. 실패하면 원문."""
    if not text:
        return text
    if lang in ("ko", "en"):
        return text
    key = (text, lang)
    if key in _trans_cache:
        return _trans_cache[key]
    try:
        from deep_translator import GoogleTranslator
        out = GoogleTranslator(source="en", target=lang).translate(text)
        out = out or text
    except Exception:
        out = text
    _trans_cache[key] = out
    return out


def translate_any(text: str, lang: str) -> str:
    """한국어/영어 자유 텍스트를 대상 언어로 (자동 감지)."""
    if not text or lang == "ko":
        return text
    if lang == "en":
        key = ("ko->en", text)
        if key in _trans_cache:
            return _trans_cache[key]
        try:
            from deep_translator import GoogleTranslator
            out = GoogleTranslator(source="auto", target="en").translate(text) or text
        except Exception:
            out = text
        _trans_cache[key] = out
        return out
    key = ("any", text, lang)
    if key in _trans_cache:
        return _trans_cache[key]
    try:
        from deep_translator import GoogleTranslator
        out = GoogleTranslator(source="auto", target=lang).translate(text) or text
    except Exception:
        out = translate_any(text, "en")
    _trans_cache[key] = out
    return out


def label(key: str, lang: str = "ko") -> str:
    if lang == "ko":
        return LABELS["ko"].get(key, key)
    en = LABELS["en"].get(key, key)
    if lang == "en":
        return en
    return translate_text(en, lang)


def photo_cat_label(key: str, lang: str) -> str:
    c = PHOTO_CAT_BY_KEY.get(key)
    if not c:
        return key
    if lang == "ko":
        return c["ko"]
    if lang == "en":
        return c["en"]
    return translate_text(c["en"], lang)


def panel_label(ko_name: str, lang: str) -> str:
    if lang == "ko":
        return ko_name
    en = PANEL_EN.get(ko_name, ko_name)
    if lang == "en":
        return en
    return translate_text(en, lang)


def option_label(options, code, lang):
    for c, ko, en in options:
        if c == code:
            if lang == "ko":
                return ko
            if lang == "en":
                return en
            return translate_text(en, lang)
    return code or ""


def accident_label(code, lang):
    for c, ko, en in ACCIDENT_CODES:
        if c == code:
            return ko if lang == "ko" else (en if lang == "en" else translate_text(en, lang))
    return code


def damage_label(code, lang):
    for c, ko, en in DAMAGE_CODES:
        if c == code:
            return ko if lang == "ko" else (en if lang == "en" else translate_text(en, lang))
    return code


def fuel_label(value, lang):
    if lang == "ko":
        return value
    en = FUEL_EN.get(value, value)
    return en if lang == "en" else translate_text(en, lang)


def transmission_label(value, lang):
    if lang == "ko":
        return value
    en = TRANSMISSION_EN.get(value, value)
    return en if lang == "en" else translate_text(en, lang)


def empty_report(plate=""):
    """새 보고서 기본 데이터."""
    return {
        "schema": 1,
        "plate": plate,
        "created_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "updated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "basic": {
            "brand": "", "model": "", "year": "", "fuel": "", "mileage": 0, "vin": "",
            "transmission": "", "drive": "", "color": "", "inspector": "",
            "request_date": dt.date.today().isoformat(), "inspect_date": "",
            "key_smart": 0, "key_normal": 0, "key_card": 0,
        },
        "accident": {},     # {"부위": "X"|"W"|"P"}
        "damage": {},       # {"부위": "A"|"T"|"C"|"U"}
        "coating": [],      # [{"part": "...", "value": 230}]
        "checks": {},       # {"engine_oil": "none", ...}
        "summary": "",
    }
