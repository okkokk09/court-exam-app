# -*- coding: utf-8 -*-
"""
✍️ หน้าโหมดสอบ (Exam & Subjective Practice Mode) — Streamlit Multi-page
ข้อสอบปรนัย 9 หมวด, จำลองสอบจริง 200 คะแนน, คลังฝึกข้อสอบอัตนัย 8 หมวด, สถิติคะแนน & จัดการคลัง
"""
import importlib
from datetime import datetime, timezone, timedelta
import streamlit as st
import db
import quiz_engine
import styles
import exam_config
import views.exam_view
import views.review_view
import views.practice_view
import views.stats_view
import views.manage_view
import views.subjective_view
import views.subjective_bank_view

importlib.reload(db)
importlib.reload(quiz_engine)
importlib.reload(styles)
importlib.reload(exam_config)
importlib.reload(views.exam_view)
importlib.reload(views.review_view)
importlib.reload(views.practice_view)
importlib.reload(views.stats_view)
importlib.reload(views.manage_view)
importlib.reload(views.subjective_view)
importlib.reload(views.subjective_bank_view)

from views.exam_view import render_exam_view
from views.review_view import render_review_view
from views.practice_view import render_practice_view
from views.stats_view import render_stats_view
from views.manage_view import render_manage_view
from views.subjective_view import render_subjective_view, render_subjective_mock_view
from views.subjective_bank_view import render_subjective_bank_view

SUBJECTIVE_NAV_OPTIONS = {
    'subjective_bank': {
        'label': '✍️ คลังฝึกทำข้อสอบอัตนัย (ภาค ข.)',
        'cats': None,
        'title': '✍️ คลังฝึกทำข้อสอบอัตนัย (ภาค ข.)',
        'subtitle': 'ฝึกเขียนคำตอบเองพร้อมจับเวลา 10–15 นาที/ข้อ เปรียบเทียบเฉลยต้นแบบ 2 คอลัมน์ และบันทึกประวัติลงฐานข้อมูล',
    },
    'subjective_mock': {
        'label': '📝 จำลองสอบจริงอัตนัย (5 ข้อ 100 คะแนน)',
        'cats': None,
        'title': '📝 จำลองสอบจริงข้อเขียนอัตนัย ภาค ข. (100 คะแนน)',
        'subtitle': 'สุ่มโจทย์ครบทุกส่วนตามประกาศ อสส. พร้อมจับเวลาและตรวจให้คะแนนตาม Rubric',
    },
    'subjective_g1': {
        'label': '🐍 อัตนัย: ตรรกะ & Python (หมวด 1–2)',
        'cats': [1, 2],
        'title': '🐍 ฝึกอัตนัย หมวด 1–2: ตรรกะ ขั้นตอนวิธี & ภาษา Python (20 ข้อ)',
        'subtitle': 'ข้อสอบ 1.1 & 1.2 — Flowchart, Algorithm, Big-O, Python OOP, Generator, Decorator, Asyncio',
    },
    'subjective_g2': {
        'label': '🌐 อัตนัย: Web/Mobile & Framework (หมวด 3–4)',
        'cats': [3, 4],
        'title': '🌐 ฝึกอัตนัย หมวด 3–4: Web/Mobile & Python Framework (20 ข้อ)',
        'subtitle': 'ข้อสอบ 1.3 & 1.4 — REST API, JWT, CORS, FastAPI, Django ORM, N+1 Query, Celery, Docker, Pytest',
    },
    'subjective_g3': {
        'label': '💻 อัตนัย: SQL Lab รันจริง (หมวด 5)',
        'cats': [5],
        'title': '💻 ฝึกอัตนัย หมวด 5: ภาษา SQL & DBMS รันทดสอบจริงบน SQLite (10 ข้อ)',
        'subtitle': 'ข้อสอบข้อ 2 — JOIN, GROUP BY/HAVING, Anti-Join, CASE WHEN, Subquery, CTE, Window Functions',
    },
    'subjective_g4': {
        'label': '📊 อัตนัย: DB/ERD & SA/SDLC (หมวด 6–7)',
        'cats': [6, 7],
        'title': '📊 ฝึกอัตนัย หมวด 6–7: ออกแบบฐานข้อมูล ERD & วิเคราะห์ระบบ SDLC (20 ข้อ)',
        'subtitle': 'ข้อสอบข้อ 3 & 4 — Live Mermaid ERD/DFD/Sequence/State, Normalization 1NF–3NF, ACID, TOR, HA/DR',
    },
    'subjective_g5': {
        'label': '🛡️ อัตนัย: Testing & OWASP Security (หมวด 8)',
        'cats': [8],
        'title': '🛡️ ฝึกอัตนัย หมวด 8: การทดสอบ แก้บั๊ก บำรุงรักษา & OWASP Security (10 ข้อ)',
        'subtitle': 'ข้อสอบข้อ 5 — Test Cases, EP/BVA, SQLi, XSS, PBKDF2, IDOR, CSRF/SSRF, Debugging, Profiling, PDPA 72 ชม.',
    },
    'subjective': {
        'label': '📚 คลังอัตนัยรวมทุกหมวด (80 ข้อ)',
        'cats': None,
        'title': None,
        'subtitle': None,
    },
}

nav_options = {
    'full_exam': '🏆 สอบจริงเต็มรูปแบบ (Mock Exam 200 คะแนน)',
    'exam': '🏛️ จำลองสอบรายวิชา (Quick Exam)',
    'review': '🔄 ทบทวนข้อผิดซ้ำ (Mistake Bank)',
    'practice': '📚 ฝึกทำแยก 9 หมวดวิชา (Practice)',
    'stats': '📊 แดชบอร์ดสถิติ & กู้คืนข้อมูล',
    'manage': '⚙️ คลังข้อสอบ & จัดการ',
}

quiz_engine.init_session_state(st.session_state)
st.session_state.current_user = 'เฟิส'
st.session_state.app_mode = 'exam'

if 'exam_category' not in st.session_state:
    st.session_state.exam_category = exam_config.DEFAULT_CATEGORY
exam_cfg = exam_config.get_active(st.session_state)

full_exam_enabled = exam_cfg.get('full_exam_enabled', True)
if not full_exam_enabled and st.session_state.get('current_page') == 'full_exam':
    st.session_state.current_page = 'exam'

all_valid_exam_pages = set(nav_options.keys()) | set(SUBJECTIVE_NAV_OPTIONS.keys())
if st.session_state.get('current_page') not in all_valid_exam_pages:
    st.session_state.current_page = 'exam'

cur_subject = st.session_state.get('selected_subject', 'law')
is_com_subj = (cur_subject == 'computer')
cur_page = st.session_state.current_page
is_full_page = (cur_page == 'full_exam') or (st.session_state.get('exam_active') and st.session_state.get('exam_mode') == 'full_simulation')
is_subjective_page = (cur_page in SUBJECTIVE_NAV_OPTIONS)

if is_full_page:
    page_title = f"จำลองสอบจริงเต็มรูปแบบ {exam_cfg['short_name']} (200 คะแนน 180 นาที)"
    page_icon = "🏆"
elif is_subjective_page:
    page_title = f"สนามฝึกข้อเขียนอัตนัย 100 คะแนน | {exam_cfg['short_name']}"
    page_icon = "✍️"
elif is_com_subj:
    page_title = f"{exam_cfg['name']} | วิชา{exam_cfg['computer_label']}"
    page_icon = "💻"
else:
    page_title = f"{exam_cfg['name']} | วิชา{exam_cfg['law_label']}"
    page_icon = "⚖️"

st.set_page_config(
    page_title=page_title,
    page_icon=page_icon,
    layout="wide",
    initial_sidebar_state="expanded",
)

current_theme = st.session_state.get('selected_theme', 'court_navy')
st.markdown(styles.get_custom_css(current_theme), unsafe_allow_html=True)
st.markdown("<style>[data-testid='stSidebarNav'] { display: none !important; }</style>", unsafe_allow_html=True)

# Header Banner
if is_full_page:
    header_html = f'''<div class="app-header" style="background: linear-gradient(135deg, #0b2239 0%, #1e3a8a 50%, #1e40af 100%); border-left: 5px solid #d4af37;">
<div>
<h1 style="color: #fef08a;">🏆 ระบบจำลองสอบจริงเต็มรูปแบบ {exam_cfg['short_name']} (200 คะแนน 180 นาที)</h1>
<p style="color: #e2e8f0;">ภาคความรู้ความสามารถเฉพาะตำแหน่ง | ข้อ 1-30: {exam_cfg['law_short']} (60 คะแนน) • ข้อ 31-100: {exam_cfg['computer_short']} (140 คะแนน)</p>
</div>
<div style="text-align: right;">
<span class="nav-badge" style="background: rgba(212, 175, 55, 0.25); border-color: #d4af37; color: #fef08a;">FULL EXAM 200 PTS</span>
</div>
</div>'''
elif is_subjective_page:
    header_html = '''<div class="app-header" style="background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #4338ca 100%); border-left: 5px solid #818cf8;">
<div>
<h1 style="color: #ffffff;">✍️ สนามฝึกข้อเขียนอัตนัย ครบ 8 หมวด (100 คะแนน)</h1>
<p style="color: #c7d2fe;">ภาษา Python • ขั้นตอนวิธี • Web/Mobile • Framework • SQL Lab (SQLite) • ERD/UML (Mermaid.js) • Testing & OWASP Security</p>
</div>
<div style="text-align: right;">
<span class="nav-badge" style="background: rgba(129, 140, 248, 0.25); border-color: #818cf8; color: #e0e7ff;">SUBJECTIVE MODE</span>
</div>
</div>'''
elif is_com_subj:
    header_html = f'''<div class="app-header">
<div>
<h1>💻 {exam_cfg['name']} — วิชา{exam_cfg['computer_label']}</h1>
<p>ตำแหน่ง{exam_cfg['position']} | {exam_cfg['computer_desc']}</p>
</div>
<div style="text-align: right;">
<span class="nav-badge">{exam_cfg['badge']}</span>
</div>
</div>'''
else:
    header_html = f'''<div class="app-header">
<div>
<h1>⚖️ {exam_cfg['name']} — วิชา{exam_cfg['law_label']}</h1>
<p>ตำแหน่ง{exam_cfg['position']} | {exam_cfg['law_desc']}</p>
</div>
<div style="text-align: right;">
<span class="nav-badge">{exam_cfg['badge']}</span>
</div>
</div>'''
st.markdown(header_html, unsafe_allow_html=True)


def switch_subject(new_subj):
    st.session_state.selected_subject = new_subj
    st.session_state.exam_subject = new_subj
    st.session_state.exam_active = False
    st.session_state.exam_submitted = False
    st.session_state.practice_q_idx = 0
    st.session_state.review_q_idx = 0
    st.session_state.practice_selected = None
    st.session_state.practice_show_answer = False
    st.session_state.review_selected = None
    st.session_state.review_show_answer = False


if not is_full_page and not is_subjective_page:
    col_btn1, col_btn2, col_blank = st.columns([1.3, 1.3, 2.4])
    with col_btn1:
        law_type = "primary" if not is_com_subj else "secondary"
        if st.button(f"⚖️ วิชา{exam_cfg['law_short']}", type=law_type, use_container_width=True, disabled=st.session_state.get('exam_active', False)):
            if st.session_state.selected_subject != 'law':
                switch_subject('law')
                st.rerun()

    with col_btn2:
        com_type = "primary" if is_com_subj else "secondary"
        if st.button(f"💻 วิชา{exam_cfg['computer_short']}", type=com_type, use_container_width=True, disabled=st.session_state.get('exam_active', False)):
            if st.session_state.selected_subject != 'computer':
                switch_subject('computer')
                st.rerun()

    st.write("")

# Sidebar Navigation
with st.sidebar:
    if st.button("🏠 กลับหน้าหลัก", use_container_width=True, key="btn_back_home_exam"):
        if st.session_state.get('exam_active', False) and not st.session_state.get('exam_submitted', False):
            st.session_state.confirm_back_home = True
        else:
            st.session_state.app_mode = "home"
            st.switch_page("app.py")

    if st.session_state.get('confirm_back_home', False):
        st.warning("⚠️ กำลังสอบอยู่ ต้องการออกกลับหน้าหลักหรือไม่?")
        cp1, cp2 = st.columns(2)
        with cp1:
            if st.button("ยืนยันออก", type="primary", use_container_width=True, key="btn_confirm_home_yes"):
                st.session_state.exam_active = False
                st.session_state.confirm_back_home = False
                st.session_state.app_mode = "home"
                st.switch_page("app.py")
        with cp2:
            if st.button("ยกเลิก", use_container_width=True, key="btn_confirm_home_no"):
                st.session_state.confirm_back_home = False
                st.rerun()

    st.write("---")
    sidebar_icon = "🏆" if is_full_page else ("✍️" if is_subjective_page else ("💻" if is_com_subj else exam_cfg['icon']))
    sidebar_title = "สอบจริงเต็มรูปแบบ" if is_full_page else ("ข้อเขียนอัตนัย" if is_subjective_page else ("วิชาคอมพิวเตอร์" if is_com_subj else exam_cfg['short_name']))
    st.markdown(f'''<div style="text-align: center; padding: 6px 0 14px 0;">
<div style="font-size: 2.3rem;">{sidebar_icon}</div>
<h3 style="margin: 4px 0 0 0; color: #1e3a8a;">{sidebar_title}</h3>
<p style="font-size: 0.82rem; color: #64748b; margin: 0;">ตำแหน่ง{exam_cfg['position']}</p>
</div>''', unsafe_allow_html=True)

    if is_full_page:
        st.markdown(f'''<div style="background: rgba(212, 175, 55, 0.12); border: 1.5px solid #d4af37; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; text-align: center;">
<div style="font-weight: 700; color: #d97706; font-size: 0.88rem;">🏆 รวม 2 หมวดวิชา (100 ข้อ)</div>
<div style="font-size: 0.78rem; color: #64748b; margin-top: 3px;">ข้อ 1-30: {exam_cfg['law_short']} (60 คะแนน)<br>ข้อ 31-100: คอมพิวเตอร์ (140 คะแนน)</div>
</div>''', unsafe_allow_html=True)
    elif is_subjective_page:
        st.markdown('''<div style="background: #eef2ff; border: 1.5px solid #6366f1; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; text-align: center;">
<div style="font-weight: 700; color: #4338ca; font-size: 0.88rem;">✍️ ข้อเขียนอัตนัย 8 หมวด (100 คะแนน)</div>
<div style="font-size: 0.78rem; color: #64748b; margin-top: 3px;">Python • SQL Lab • ERD/UML • OWASP</div>
</div>''', unsafe_allow_html=True)
    elif st.session_state.get('exam_active', False) and not st.session_state.get('exam_submitted', False):
        active_subj = st.session_state.get('exam_subject', cur_subject)
        is_active_com = (active_subj == 'computer')
        badge_color = '#0284c7' if is_active_com else '#1e40af'
        badge_bg = '#e0f2fe' if is_active_com else '#eff6ff'
        badge_title = f"💻 กำลังสอบ: วิชา{exam_cfg['computer_short']}" if is_active_com else f"⚖️ กำลังสอบ: วิชา{exam_cfg['law_short']}"
        st.markdown(f'''<div style="background: {badge_bg}; border: 1.5px solid {badge_color}; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; text-align: center;">
<div style="font-weight: 700; color: {badge_color}; font-size: 0.88rem;">{badge_title}</div>
<div style="font-size: 0.78rem; color: #64748b; margin-top: 3px;">ข้อสอบกำลังดำเนินอยู่</div>
</div>''', unsafe_allow_html=True)
    else:
        st.markdown("**📖 เลือกวิชาข้อสอบ (Subject):**")
        subject_options = {
            'law': f"⚖️ {exam_cfg['law_short']}",
            'computer': f"💻 {exam_cfg['computer_short']}",
        }
        chosen_subj = st.radio(
            "Subject Selection",
            options=list(subject_options.keys()),
            format_func=lambda x: subject_options[x],
            index=list(subject_options.keys()).index(cur_subject) if cur_subject in subject_options else 0,
            label_visibility="collapsed",
        )
        if chosen_subj != st.session_state.selected_subject:
            switch_subject(chosen_subj)
            st.rerun()

    st.write("---")
    st.markdown("**📌 โหมดข้อสอบปรนัย 9 หมวด & สถิติ (100 คะแนน):**")
    radio_index = list(nav_options.keys()).index(cur_page) if cur_page in nav_options else None
    selected_page = st.radio(
        "Navigation",
        options=list(nav_options.keys()),
        format_func=lambda x: nav_options[x],
        index=radio_index,
        label_visibility="collapsed",
    )

    if selected_page is not None and selected_page != st.session_state.current_page:
        if st.session_state.exam_active and not st.session_state.exam_submitted:
            st.warning("⚠️ การเปลี่ยนหน้าจะทำให้การสอบรอบปัจจุบันสิ้นสุดลง")
            if st.button("ยืนยันเปลี่ยนหน้า", type="primary"):
                st.session_state.exam_active = False
                st.session_state.current_page = selected_page
                st.rerun()
        else:
            st.session_state.current_page = selected_page
            st.rerun()

    st.write("---")
    st.markdown("**✍️ สอบอัตนัย ภาค ข. (8 หมวด • Python):**")
    for sub_key, sub_meta in SUBJECTIVE_NAV_OPTIONS.items():
        btn_type = "primary" if st.session_state.current_page == sub_key else "secondary"
        if st.button(sub_meta['label'], key=f"sidebar_btn_{sub_key}", type=btn_type, use_container_width=True):
            if st.session_state.exam_active and not st.session_state.exam_submitted:
                st.session_state.exam_active = False
            st.session_state.current_page = sub_key
            st.rerun()

    st.write("---")
    if st.button("📖 สลับไปหน้าติว & คลังกฎหมาย", type="secondary", use_container_width=True, key="btn_go_study_from_exam"):
        if not (st.session_state.get('exam_active', False) and not st.session_state.get('exam_submitted', False)):
            st.session_state.app_mode = "study"
            st.switch_page("pages/1_study.py")
        else:
            st.warning("⚠️ กรุณาส่งหรือยกเลิกข้อสอบก่อนสลับหน้า")

    st.write("---")
    st.markdown("**🎨 เลือกธีมสีข้อสอบ (Theme):**")
    theme_keys = list(styles.THEMES.keys())
    cur_theme_idx = theme_keys.index(st.session_state.selected_theme) if st.session_state.selected_theme in theme_keys else 0
    chosen_theme = st.selectbox(
        "เลือกธีมสี:",
        options=theme_keys,
        format_func=lambda k: styles.THEMES[k]['name'],
        index=cur_theme_idx,
        key="theme_selector_exam",
        label_visibility="collapsed",
    )
    if chosen_theme != st.session_state.selected_theme:
        st.session_state.selected_theme = chosen_theme
        st.rerun()

    st.write("---")
    st.markdown("**🔀 สลับตำแหน่งตัวเลือก (Choice Randomizer):**")
    cur_shuffle = st.session_state.get('shuffle_options', True)
    new_shuffle = st.toggle(
        "สลับตัวเลือก (ก-ง) ทุกครั้ง",
        value=cur_shuffle,
        key="shuffle_choices_sidebar_toggle",
        help="สุ่มสลับตำแหน่งตัวเลือก ก, ข, ค, ง ทุกครั้งที่เริ่มทำข้อสอบ เพื่อป้องกันการท่องจำตำแหน่ง",
    )
    if new_shuffle != cur_shuffle:
        st.session_state.shuffle_options = new_shuffle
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

    active_user = st.session_state.get('current_user', 'เฟิส')
    if is_full_page:
        f_stats = db.get_full_simulation_stats(username=active_user) if hasattr(db, 'get_full_simulation_stats') else {}
        st.markdown(f'''
        <div style="background: #f1f5f9; padding: 14px; border-radius: 12px; font-size: 0.85rem; border: 1px solid #e2e8f0;">
            <div style="font-weight: 700; color: #0f172a; margin-bottom: 6px;">📈 สรุปสอบจริงเต็มรูปแบบ</div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="color: #64748b;">สอบไปแล้ว:</span>
                <b>{f_stats.get('total_exams', 0)} ครั้ง</b>
            </div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="color: #64748b;">คะแนนสูงสุด:</span>
                <b style="color: #059669;">{f_stats.get('max_points', 0)} / 200 คะแนน</b>
            </div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="color: #64748b;">คะแนนเฉลี่ย:</span>
                <b style="color: #d97706;">{f_stats.get('avg_points', 0.0)} / 200 คะแนน</b>
            </div>
            <div style="display: flex; justify-content: space-between;">
                <span style="color: #64748b;">ข้อผิดค้างทบทวน:</span>
                <b style="color: #ef4444;">{f_stats.get('mistake_count', 0)} ข้อ</b>
            </div>
        </div>
        ''', unsafe_allow_html=True)
    else:
        db_stats = db.get_dashboard_stats(subject=cur_subject, username=active_user)
        st.markdown(f'''
        <div style="background: #f1f5f9; padding: 14px; border-radius: 12px; font-size: 0.85rem; border: 1px solid #e2e8f0;">
            <div style="font-weight: 700; color: #0f172a; margin-bottom: 6px;">📈 สรุปภาพรวม ({ "คอมพิวเตอร์" if is_com_subj else exam_cfg['law_short'] })</div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="color: #64748b;">คลังข้อสอบ:</span>
                <b>{db_stats['total_bank_questions']} ข้อ</b>
            </div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="color: #64748b;">ฝึกไปแล้ว:</span>
                <b>{db_stats['practiced_count']} ข้อ</b>
            </div>
            <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                <span style="color: #64748b;">ข้อผิดค้างทบทวน:</span>
                <b style="color: #ef4444;">{db_stats['mistake_count']} ข้อ</b>
            </div>
            <div style="display: flex; justify-content: space-between;">
                <span style="color: #64748b;">ความแม่นยำ:</span>
                <b style="color: #10b981;">{db_stats['overall_accuracy']}%</b>
            </div>
        </div>
        ''', unsafe_allow_html=True)

    st.write("")
    st.caption(f"พัฒนาสำหรับเตรียมสอบ{exam_cfg['short_name']} © 2026")

# Main View Router
if cur_page in ('exam', 'full_exam'):
    render_exam_view()
elif cur_page == 'review':
    render_review_view()
elif cur_page == 'practice':
    render_practice_view()
elif cur_page == 'subjective_bank':
    render_subjective_bank_view()
elif cur_page == 'subjective_mock':
    render_subjective_mock_view()
elif cur_page in SUBJECTIVE_NAV_OPTIONS:
    meta = SUBJECTIVE_NAV_OPTIONS[cur_page]
    render_subjective_view(
        allowed_cat_ids=meta['cats'],
        section_title=meta['title'],
        section_subtitle=meta['subtitle'],
    )
elif cur_page == 'stats':
    render_stats_view()
elif cur_page == 'manage':
    render_manage_view()
