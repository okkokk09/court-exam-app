# -*- coding: utf-8 -*-
"""
📖 หน้าโหมดติว (Study Mode) — Streamlit Multi-page
คลังตัวบทกฎหมาย & จุดจำ (7 หมวด) + เช็คลิสต์การอ่าน (Study Tracker)
"""
import importlib
from datetime import datetime, timezone, timedelta
import streamlit as st
import db
import quiz_engine
import styles
import exam_config
import views.knowledge_view
import views.checklist_view

importlib.reload(db)
importlib.reload(quiz_engine)
importlib.reload(styles)
importlib.reload(exam_config)
importlib.reload(views.knowledge_view)
importlib.reload(views.checklist_view)

from views.knowledge_view import render_knowledge_view
from views.checklist_view import render_checklist_view

STUDY_NAV_OPTIONS = {
    'knowledge': '📚 คลังตัวบทกฎหมาย & จุดจำ (ครบทุกมาตรา)',
    'checklist': '📋 เช็คลิสต์การอ่าน (Study Tracker)',
}

quiz_engine.init_session_state(st.session_state)
st.session_state.current_user = 'เฟิส'
st.session_state.app_mode = 'study'

if 'exam_category' not in st.session_state:
    st.session_state.exam_category = exam_config.DEFAULT_CATEGORY
exam_cfg = exam_config.get_active(st.session_state)

study_page = st.session_state.get('study_page', 'knowledge')
if study_page not in STUDY_NAV_OPTIONS:
    study_page = 'knowledge'
    st.session_state.study_page = 'knowledge'

if study_page == 'checklist':
    page_title = f"เช็คลิสต์การอ่าน (Study Tracker) | {exam_cfg['short_name']}"
    page_icon = "📋"
else:
    page_title = f"คลังตัวบทกฎหมาย & จุดจำ | {exam_cfg['short_name']}"
    page_icon = "📚"

st.set_page_config(
    page_title=page_title,
    page_icon=page_icon,
    layout="wide",
    initial_sidebar_state="expanded",
)

current_theme = st.session_state.get('selected_theme', 'court_navy')
st.markdown(styles.get_custom_css(current_theme), unsafe_allow_html=True)
# ซ่อนเมนู multi-page อัตโนมัติของ Streamlit เพื่อใช้ปุ่ม "🏠 กลับหน้าหลัก" ที่สะอาดกว่า
st.markdown("<style>[data-testid='stSidebarNav'] { display: none !important; }</style>", unsafe_allow_html=True)

with st.sidebar:
    if st.button("🏠 กลับหน้าหลัก", use_container_width=True, key="btn_back_home_study"):
        st.session_state.app_mode = "home"
        st.switch_page("app.py")

    st.write("---")
    st.markdown(f'''<div style="text-align: center; padding: 4px 0 12px 0;">
<div style="font-size: 2.3rem;">📖</div>
<h3 style="margin: 4px 0 0 0; color: #065f46;">โหมดติว & อ่านหนังสือ</h3>
<p style="font-size: 0.82rem; color: #64748b; margin: 0;">ตำแหน่ง{exam_cfg['position']}</p>
</div>''', unsafe_allow_html=True)

    chk_sum = db.get_study_checklist_summary(username='เฟิส')
    st.markdown(f'''<div style="background: #f0fdf4; border: 1.5px solid #22c55e; border-radius: 10px; padding: 10px 12px; margin-bottom: 12px; text-align: center;">
<div style="font-weight: 700; color: #15803d; font-size: 0.88rem;">📋 อ่านจบแล้ว {chk_sum['done_all']}/{chk_sum['total_all']} หัวข้อ ({chk_sum['pct_all']}%)</div>
<div style="font-size: 0.78rem; color: #64748b; margin-top: 3px;">ปรนัย {chk_sum['done_objective']}/{chk_sum['total_objective']} • อัตนัย {chk_sum['done_subjective']}/{chk_sum['total_subjective']}</div>
</div>''', unsafe_allow_html=True)

    st.markdown("**📖 เมนูโหมดติว & คลังกฎหมาย:**")
    chosen_study = st.radio(
        "Study Navigation",
        options=list(STUDY_NAV_OPTIONS.keys()),
        format_func=lambda k: STUDY_NAV_OPTIONS[k],
        index=list(STUDY_NAV_OPTIONS.keys()).index(study_page),
        label_visibility="collapsed",
        key="study_nav_radio",
    )
    if chosen_study != study_page:
        st.session_state.study_page = chosen_study
        st.rerun()

    st.write("---")
    if st.button("✍️ สลับไปหน้าสอบ", type="secondary", use_container_width=True, key="btn_go_exam_from_study"):
        st.session_state.app_mode = "exam"
        st.switch_page("pages/2_exam.py")

    st.write("---")
    st.markdown("**🎨 เลือกธีมสีหน้าจอ (Theme):**")
    theme_keys = list(styles.THEMES.keys())
    cur_theme_idx = theme_keys.index(st.session_state.selected_theme) if st.session_state.selected_theme in theme_keys else 0
    chosen_theme = st.selectbox(
        "เลือกธีมสี:",
        options=theme_keys,
        format_func=lambda k: styles.THEMES[k]['name'],
        index=cur_theme_idx,
        key="theme_selector_study",
        label_visibility="collapsed",
    )
    if chosen_theme != st.session_state.selected_theme:
        st.session_state.selected_theme = chosen_theme
        st.rerun()

    st.write("---")
    tz_bkk = timezone(timedelta(hours=7))
    now = datetime.now(tz_bkk)
    app_dl = datetime(2026, 12, 17, 23, 59, 59, tzinfo=tz_bkk)
    pay_dl = datetime(2026, 12, 18, 21, 0, 0, tzinfo=tz_bkk)
    d_app = app_dl - now
    d_pay = pay_dl - now
    d_app_str = f"{d_app.days} วัน {d_app.seconds // 3600} ชม." if d_app.total_seconds() > 0 else "สิ้นสุดแล้ว"
    d_pay_str = f"{d_pay.days} วัน {d_pay.seconds // 3600} ชม." if d_pay.total_seconds() > 0 else "สิ้นสุดแล้ว"
    st.markdown(f'''
    <div style="background: #0f172a; padding: 12px 14px; border-radius: 12px; font-size: 0.82rem; border: 1.5px solid #38bdf8; margin-bottom: 14px; color: white;">
        <div style="font-weight: 700; color: #38bdf8; margin-bottom: 8px;">⏱️ นับถอยหลังวันสำคัญ อสส.</div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 6px; font-size: 0.8rem;">
            <span style="color: #94a3b8;">⏳ ปิดรับสมัคร:</span>
            <b style="color: #60a5fa;">17 ธ.ค. ({d_app_str})</b>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem;">
            <span style="color: #94a3b8;">💳 ปิดจ่ายเงิน:</span>
            <b style="color: #34d399;">18 ธ.ค. 21น. ({d_pay_str})</b>
        </div>
    </div>
    ''', unsafe_allow_html=True)
    st.caption(f"พัฒนาสำหรับเตรียมสอบ{exam_cfg['short_name']} © 2026")

# Main content
if study_page == 'checklist':
    render_checklist_view()
else:
    render_knowledge_view()
