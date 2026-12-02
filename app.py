# -*- coding: utf-8 -*-
"""
🏠 หน้าหลัก (Home Portal) — Streamlit Multi-page Router (st.navigation + st.Page)
- หน้าแรก ("home")  -> render_portal_view (ปุ่มใหญ่ 2 กล่อง: "ติว" / "สอบ")
- หน้า "ติว" ("study") -> pages/1_study.py
- หน้า "สอบ" ("exam")  -> pages/2_exam.py
"""
import importlib
import streamlit as st
import db
import quiz_engine
import exam_config
import views.portal_view

importlib.reload(db)
importlib.reload(quiz_engine)
importlib.reload(exam_config)
importlib.reload(views.portal_view)

from views.portal_view import render_portal_view

quiz_engine.init_session_state(st.session_state)
st.session_state.current_user = 'เฟิส'

if 'exam_category' not in st.session_state:
    st.session_state.exam_category = exam_config.DEFAULT_CATEGORY
exam_cfg = exam_config.get_active(st.session_state)

st.set_page_config(
    page_title=f"ระบบเตรียมสอบนักวิชาการคอมพิวเตอร์ปฏิบัติการ {exam_cfg['short_name']}",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

home_page = st.Page(
    render_portal_view,
    title=f"หน้าหลัก | {exam_cfg['short_name']}",
    icon="🏛️",
    url_path="home",
    default=True,
)
study_page = st.Page(
    "pages/1_study.py",
    title=f"ติว & คลังกฎหมาย | {exam_cfg['short_name']}",
    icon="📖",
    url_path="study",
)
exam_page = st.Page(
    "pages/2_exam.py",
    title=f"สอบ ปรนัย & อัตนัย | {exam_cfg['short_name']}",
    icon="✍️",
    url_path="exam",
)

st.session_state._nav_pages = {
    "home": home_page,
    "study": study_page,
    "exam": exam_page,
}

pg = st.navigation([home_page, study_page, exam_page], position="hidden")
pg.run()
