# -*- coding: utf-8 -*-
"""
SEOBUK 차량 진단평가 보고서 — 외부 고객 공개 전용 앱 (SEOBUKInspection).

Streamlit Community Cloud에서 Main file path를 `app.py`로 두고 Public으로 배포하면
로그인 없이 링크(?id=...)만으로 보고서·사진·PDF·언어 변경을 볼 수 있습니다.
사내 검색·업로드 페이지(test 저장소)는 포함되지 않습니다.
"""
import streamlit as st
import inspection_report_ui as UI

st.set_page_config(
    page_title="진단평가 보고서 | SEOBUK",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)
UI.apply_css()

_rid = UI.qp("id")
if _rid:
    UI.render_view(_rid, show_back_link=False)
else:
    logo_html = (
        f'<img src="data:image/png;base64,{UI.LOGO_B64}" alt="SEOBUK" '
        f'style="height:44px;margin-bottom:16px;">'
        if UI.LOGO_B64 else ""
    )
    st.markdown(
        f"""
        <div style="max-width:520px;margin:80px auto;text-align:center;
                    padding:36px 28px;border:1px solid #e2e8f0;border-radius:16px;
                    background:#ffffff;">
          {logo_html}
          <h3 style="margin:0 0 10px;color:#0A224E;">SEOBUK 차량 진단평가 보고서</h3>
          <p style="margin:0;color:#475569;font-size:15px;line-height:1.6;">
            전달받으신 보고서 전용 링크로 접속해 주세요.<br>
            Please open this page using your report link.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
