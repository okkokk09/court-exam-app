# -*- coding: utf-8 -*-
"""
🏠 หน้าแรก (Home Portal) — ดีไซน์มินิมอลหรูหรา 2 กล่องสีน้ำเงินกลางจอ ("ติว" / "สอบ")
ระบบเตรียมสอบนักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด
"""
import streamlit as st


def render_portal_view():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Prompt:wght@400;500;600;700&display=swap');

    /* พื้นหลังสีขาวสะอาดพร้อมแสงไล่เฉดบางเบา และซ่อน Sidebar + Header ของ Streamlit เฉพาะหน้า home */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
        background: radial-gradient(circle at 50% 0%, #FFFFFF 0%, #F8FAFC 100%) !important;
        font-family: 'Prompt', 'Segoe UI', Tahoma, sans-serif !important;
    }
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    header[data-testid="stHeader"],
    [data-testid="stToolbar"],
    #MainMenu,
    footer {
        display: none !important;
    }

    /* จัดกึ่งกลางหน้าจอทั้งแนวตั้งและแนวนอน */
    [data-testid="stMainBlockContainer"], .block-container {
        min-height: 100vh !important;
        max-width: 1120px !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }

    .home-header {
        text-align: center;
        margin-bottom: 42px;
    }
    .home-eyebrow {
        display: inline-block;
        font-size: 0.85rem;
        font-weight: 600;
        color: #3B66B7;
        background: rgba(59, 102, 183, 0.08);
        border: 1px solid rgba(59, 102, 183, 0.22);
        padding: 5px 16px;
        border-radius: 999px;
        letter-spacing: 0.4px;
        margin-bottom: 12px;
    }
    .home-title, h1.home-title {
        font-size: 1.85rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        margin: 0 !important;
        letter-spacing: -0.2px;
    }

    /* กล่องปุ่มสี่เหลี่ยมสีน้ำเงินขนาดใหญ่ 2 กล่อง */
    div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] > button {
        height: 280px !important;
        width: 100% !important;
        border-radius: 14px !important;
        background: linear-gradient(145deg, #4372C9 0%, #3B66B7 55%, #2F56A0 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.22) !important;
        box-shadow: 0 14px 32px -8px rgba(59, 102, 183, 0.35), 0 4px 10px -2px rgba(15, 23, 42, 0.08) !important;
        font-family: 'Prompt', 'Segoe UI', Tahoma, sans-serif !important;
        font-size: 32px !important;
        font-weight: 600 !important;
        letter-spacing: 0.6px !important;
        white-space: pre-line !important;
        transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.25s cubic-bezier(0.22, 1, 0.36, 1),
                    background 0.25s ease !important;
    }

    div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] > button p {
        font-family: 'Prompt', 'Segoe UI', Tahoma, sans-serif !important;
        font-size: 32px !important;
        font-weight: 600 !important;
        line-height: 1.5 !important;
        color: #FFFFFF !important;
        margin: 0 !important;
        white-space: pre-line !important;
    }

    div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] > button:hover,
    div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] > button:focus {
        background: linear-gradient(145deg, #355EA8 0%, #2C4F91 60%, #234078 100%) !important;
        color: #FFFFFF !important;
        border-color: rgba(212, 175, 55, 0.65) !important;
        transform: translateY(-6px) !important;
        box-shadow: 0 24px 44px -10px rgba(44, 79, 145, 0.45), 0 8px 16px -4px rgba(15, 23, 42, 0.12) !important;
    }

    div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] > button:active {
        transform: translateY(-2px) scale(0.99) !important;
    }

    .home-footer {
        text-align: center;
        margin-top: 34px;
        font-size: 0.86rem;
        color: #64748B;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="home-header">
        <div class="home-eyebrow">🏛️ สำนักงานอัยการสูงสุด • ภาค ข. 200 คะแนน</div>
        <h1 class="home-title">นักวิชาการคอมพิวเตอร์ปฏิบัติการ</h1>
    </div>
    """, unsafe_allow_html=True)

    _, col_left, _, col_right, _ = st.columns([1, 2, 0.5, 2, 1])

    with col_left:
        if st.button("📖\nติว", use_container_width=True, key="home_btn_study"):
            st.session_state.app_mode = "study"
            st.session_state.study_page = "knowledge"
            nav_pages = st.session_state.get("_nav_pages", {})
            st.switch_page(nav_pages.get("study", "pages/1_study.py"))

    with col_right:
        if st.button("✍️\nสอบ", use_container_width=True, key="home_btn_exam"):
            st.session_state.app_mode = "exam"
            nav_pages = st.session_state.get("_nav_pages", {})
            st.switch_page(nav_pages.get("exam", "pages/2_exam.py"))

    st.markdown(
        '<div class="home-footer">เลือก <b>ติว</b> เพื่ออ่านตัวบทกฎหมาย & เช็คลิสต์ • เลือก <b>สอบ</b> เพื่อทำข้อสอบปรนัย 9 หมวด & อัตนัย 8 หมวด</div>',
        unsafe_allow_html=True,
    )
