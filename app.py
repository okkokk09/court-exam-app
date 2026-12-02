# -*- coding: utf-8 -*-
"""
🏠 หน้าหลัก (Home Portal) — Streamlit Multi-page Entry Point
เปิดเว็บมาเจอหน้านี้ก่อนเสมอ (2 กล่องสีน้ำเงิน: "ติว" / "สอบ")
- กด "ติว"  -> pages/1_ติว.py
- กด "สอบ" -> pages/2_สอบ.py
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
st.session_state.app_mode = 'home'

if 'exam_category' not in st.session_state:
    st.session_state.exam_category = exam_config.DEFAULT_CATEGORY
exam_cfg = exam_config.get_active(st.session_state)

st.set_page_config(
    page_title=f"ระบบเตรียมสอบนักวิชาการคอมพิวเตอร์ปฏิบัติการ {exam_cfg['short_name']}",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

render_portal_view()
