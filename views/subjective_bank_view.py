# -*- coding: utf-8 -*-
"""
✍️ คลังฝึกทำข้อสอบอัตนัย (ภาค ข.) — Interactive Practice Mode
ตำแหน่งนักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด

- โหลดโจทย์จาก data/subjective_exam_bank.json (8 หมวดวิชา)
- กรองตามหมวด / ระดับความยาก / สถานะการฝึก
- จับเวลาต่อข้อ (แนะนำ 10–15 นาที) และบันทึกเวลาที่ใช้จริงลง SQLite (ตาราง subjective_attempts)
- ซ่อนเฉลยจนกว่าจะกดปุ่ม "ตรวจคำตอบ / ดูเฉลยต้นแบบ" แล้วเทียบ 2 คอลัมน์
"""
import html
import json
import os
import re
import time

import streamlit as st
import streamlit.components.v1 as components

import db

BANK_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "subjective_exam_bank.json"
)

BANK_CATEGORIES = [
    {"id": 1, "icon": "🧠", "name": "หลักการเขียนโปรแกรม ตรรกะ และขั้นตอนวิธี (ข้อสอบ 1.1)"},
    {"id": 2, "icon": "🐍", "name": "การใช้ภาษาโปรแกรม Python (ข้อสอบ 1.2)"},
    {"id": 3, "icon": "🌐", "name": "การพัฒนาโปรแกรมประยุกต์ Web และ Mobile Application (ข้อสอบ 1.3)"},
    {"id": 4, "icon": "⚡", "name": "การพัฒนาโปรแกรมด้วย Framework และ Library ของ Python (ข้อสอบ 1.4)"},
    {"id": 5, "icon": "💻", "name": "ภาษาจัดการฐานข้อมูลและ DBMS SQL (ข้อสอบข้อ 2)"},
    {"id": 6, "icon": "📊", "name": "การออกแบบและบริหารจัดการฐานข้อมูล (ข้อสอบข้อ 3)"},
    {"id": 7, "icon": "📐", "name": "การวิเคราะห์และออกแบบระบบสารสนเทศ (ข้อสอบข้อ 4)"},
    {"id": 8, "icon": "🛡️", "name": "การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัย (ข้อสอบข้อ 5)"},
]
CATEGORY_MAP = {c["id"]: c for c in BANK_CATEGORIES}

DIFFICULTY_LABELS = {1: "★ ง่าย", 2: "★★ ปานกลาง", 3: "★★★ ยาก"}
STATUS_FILTERS = {
    "all": "ทั้งหมด",
    "new": "ยังไม่เคยทำ",
    "needs_review": "ต้องทบทวน",
}
STATUS_BADGES = {
    "mastered": "✅ เข้าใจแล้ว",
    "needs_review": "🔁 ต้องฝึกซ้ำ",
    None: "⬜ ยังไม่เคยทำ",
}
TIMER_OPTIONS = [10, 12, 15]


# ==============================================================================
# 1. DATA LOADING & FILTERING (pure functions — unit-testable)
# ==============================================================================

def parse_category_id(category_text: str) -> int:
    """ดึงเลขหมวดจากข้อความ เช่น '6. การออกแบบ...' -> 6 (คืน 0 ถ้าไม่พบ)"""
    m = re.match(r"\s*(\d+)", category_text or "")
    return int(m.group(1)) if m else 0


def parse_difficulty_level(difficulty_text: str) -> int:
    """นับจำนวน ★ ในข้อความความยาก เช่น 'ปานกลาง ★★' -> 2 (จำกัดช่วง 1–3)"""
    stars = (difficulty_text or "").count("★")
    return min(max(stars, 1), 3)


def load_subjective_bank(path: str = BANK_JSON_PATH) -> list[dict]:
    """โหลดคลังโจทย์อัตนัยและเติม category_id / difficulty_level ให้แต่ละข้อ"""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        items = json.load(f)
    result = []
    for item in items:
        q = dict(item)
        q["category_id"] = parse_category_id(q.get("category", ""))
        q["difficulty_level"] = parse_difficulty_level(q.get("difficulty", ""))
        result.append(q)
    return result


def filter_bank(questions: list[dict], cat_id: int = 0, diff_level: int = 0,
                status: str = "all", status_map: dict | None = None) -> list[dict]:
    """
    กรองโจทย์ตาม:
    - cat_id: 0 = ทุกหมวด, 1–8 = หมวดที่เลือก
    - diff_level: 0 = ทุกระดับ, 1–3 = จำนวนดาว
    - status: 'all' | 'new' (ยังไม่เคยทำ) | 'needs_review' (สถานะล่าสุดคือต้องฝึกซ้ำ)
    """
    status_map = status_map or {}
    out = []
    for q in questions:
        if cat_id and q.get("category_id") != cat_id:
            continue
        if diff_level and q.get("difficulty_level") != diff_level:
            continue
        info = status_map.get(q["id"])
        if status == "new" and info is not None:
            continue
        if status == "needs_review" and (info is None or info.get("status") != "needs_review"):
            continue
        out.append(q)
    return out


def format_seconds(sec: int) -> str:
    sec = max(0, int(sec or 0))
    return f"{sec // 60:02d}:{sec % 60:02d} นาที"


# ==============================================================================
# 2. UI HELPERS
# ==============================================================================

def _render_countdown(start_epoch: float | None, minutes: int, qid: str):
    """นาฬิกานับถอยหลังฝั่ง Browser ที่อิงเวลาเริ่มจาก Server (ไม่รีเซ็ตเมื่อ Streamlit rerun)"""
    total_ms = minutes * 60 * 1000
    start_ms = int(start_epoch * 1000) if start_epoch else 0
    safe_id = re.sub(r"[^A-Za-z0-9_]", "_", qid)
    timer_html = f"""
    <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap;
                background:linear-gradient(90deg,#0f172a,#1e293b); color:#f8fafc; padding:10px 16px;
                border-radius:12px; border:1px solid #38bdf8; font-family:'Segoe UI',Tahoma,sans-serif;">
      <span style="font-size:0.88rem; color:#cbd5e1; font-weight:600;">⏱️ เวลาที่เหลือ (เกณฑ์ {minutes} นาที/ข้อ)</span>
      <span id="clk_{safe_id}" style="font-size:1.3rem; font-weight:800; font-family:monospace; color:#38bdf8;">{minutes:02d}:00</span>
      <span id="used_{safe_id}" style="font-size:0.8rem; color:#94a3b8;"></span>
    </div>
    <script>
      const startMs = {start_ms};
      const totalMs = {total_ms};
      const clk = document.getElementById("clk_{safe_id}");
      const used = document.getElementById("used_{safe_id}");
      function pad(n) {{ return String(n).padStart(2, '0'); }}
      function tick() {{
        if (!startMs) {{ used.textContent = "ยังไม่เริ่มจับเวลา"; return; }}
        const elapsed = Date.now() - startMs;
        const remain = totalMs - elapsed;
        const usedSec = Math.floor(elapsed / 1000);
        used.textContent = "ใช้ไปแล้ว " + pad(Math.floor(usedSec / 60)) + ":" + pad(usedSec % 60);
        if (remain <= 0) {{
          clk.textContent = "00:00 หมดเวลา!";
          clk.style.color = "#ef4444";
          return;
        }}
        const s = Math.floor(remain / 1000);
        clk.textContent = pad(Math.floor(s / 60)) + ":" + pad(s % 60);
        clk.style.color = s <= 60 ? "#ef4444" : (s <= 180 ? "#f59e0b" : "#38bdf8");
      }}
      tick();
      setInterval(tick, 1000);
    </script>
    """
    components.html(timer_html, height=62)


def _reset_question_state(qid: str):
    for k in (f"sbank_timer_start_{qid}", f"sbank_revealed_{qid}"):
        st.session_state.pop(k, None)


# ==============================================================================
# 3. MAIN VIEW
# ==============================================================================

def render_subjective_bank_view():
    cur_user = st.session_state.get("current_user", "เฟิส")
    questions = load_subjective_bank()
    status_map = db.get_subjective_attempt_status_map(username=cur_user)
    summary = db.get_subjective_attempt_summary(username=cur_user)

    total_q = len(questions)
    never_done = sum(1 for q in questions if q["id"] not in status_map)

    # ---------------- Hero banner ----------------
    st.markdown(f'''
    <div style="background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #312e81 100%); padding: 22px 26px; border-radius: 16px; color: white; margin-bottom: 16px; border: 1.5px solid #d4af37;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
                <h2 style="margin:0 0 6px 0; color:#fef08a;">✍️ คลังฝึกทำข้อสอบอัตนัย (ภาค ข.)</h2>
                <p style="margin:0; color:#e2e8f0; font-size:0.94rem;">นักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด — เขียนคำตอบเองก่อน จับเวลา 10–15 นาที/ข้อ แล้วค่อยเปิดเฉลยเทียบ</p>
            </div>
            <div style="display:flex; gap:10px; flex-wrap:wrap;">
                <div style="background:rgba(16,185,129,0.18); border:1px solid #10b981; border-radius:10px; padding:8px 14px; text-align:center;">
                    <div style="font-size:0.75rem; color:#a7f3d0;">เข้าใจแล้ว</div><div style="font-size:1.25rem; font-weight:800;">{summary['mastered']}</div>
                </div>
                <div style="background:rgba(245,158,11,0.18); border:1px solid #f59e0b; border-radius:10px; padding:8px 14px; text-align:center;">
                    <div style="font-size:0.75rem; color:#fde68a;">ต้องฝึกซ้ำ</div><div style="font-size:1.25rem; font-weight:800;">{summary['needs_review']}</div>
                </div>
                <div style="background:rgba(148,163,184,0.18); border:1px solid #94a3b8; border-radius:10px; padding:8px 14px; text-align:center;">
                    <div style="font-size:0.75rem; color:#e2e8f0;">ยังไม่เคยทำ</div><div style="font-size:1.25rem; font-weight:800;">{never_done}/{total_q}</div>
                </div>
            </div>
        </div>
    </div>
    ''', unsafe_allow_html=True)

    if not questions:
        st.error("ไม่พบไฟล์คลังโจทย์ data/subjective_exam_bank.json")
        return

    # ---------------- Filters ----------------
    f1, f2, f3 = st.columns([2.6, 1.3, 1.3])
    with f1:
        def fmt_cat(cid):
            if cid == 0:
                return f"📚 ทุกหมวด ({total_q} ข้อ)"
            c = CATEGORY_MAP[cid]
            n = sum(1 for q in questions if q["category_id"] == cid)
            return f"{c['icon']} {cid}. {c['name']} ({n} ข้อ)"
        cat_id = st.selectbox("หมวดวิชา (1–8):", options=[0] + [c["id"] for c in BANK_CATEGORIES],
                              format_func=fmt_cat, key="sbank_filter_cat")
    with f2:
        diff_level = st.selectbox("ระดับความยาก:", options=[0, 1, 2, 3],
                                  format_func=lambda d: "ทุกระดับ" if d == 0 else DIFFICULTY_LABELS[d],
                                  key="sbank_filter_diff")
    with f3:
        status_filter = st.selectbox("สถานะ:", options=list(STATUS_FILTERS.keys()),
                                     format_func=lambda s: STATUS_FILTERS[s], key="sbank_filter_status")

    filtered = filter_bank(questions, cat_id, diff_level, status_filter, status_map)
    if not filtered:
        if cat_id and not any(q["category_id"] == cat_id for q in questions):
            st.info("หมวดนี้ยังไม่มีโจทย์ในคลัง — เพิ่มโจทย์ได้ที่ไฟล์ data/subjective_exam_bank.json")
        else:
            st.info("ไม่มีโจทย์ที่ตรงกับตัวกรองที่เลือก ลองเปลี่ยนตัวกรองดูครับ")
        return

    # ---------------- Question navigation ----------------
    filter_sig = f"{cat_id}_{diff_level}_{status_filter}"
    if st.session_state.get("sbank_filter_sig") != filter_sig:
        st.session_state.sbank_filter_sig = filter_sig
        st.session_state.sbank_idx = 0
    idx = min(st.session_state.get("sbank_idx", 0), len(filtered) - 1)

    n1, n2, n3 = st.columns([0.8, 3.4, 0.8])
    with n1:
        if st.button("⬅️ ข้อก่อนหน้า", use_container_width=True, disabled=idx <= 0, key="sbank_prev"):
            st.session_state.sbank_idx = idx - 1
            st.rerun()
    with n2:
        def fmt_q(i):
            q_item = filtered[i]
            badge = STATUS_BADGES[status_map.get(q_item["id"], {}).get("status")]
            return f"{badge} | {q_item['id']} [{q_item['difficulty']}] {q_item['question'][:70]}..."
        select_key = f"sbank_q_select_{filter_sig}"
        # Keep the selectbox in sync with Prev/Next buttons (widget state must be set before rendering)
        if st.session_state.get(select_key) != idx:
            st.session_state[select_key] = idx

        def _on_select():
            st.session_state.sbank_idx = st.session_state[select_key]

        st.selectbox("เลือกข้อ", options=list(range(len(filtered))), format_func=fmt_q,
                     label_visibility="collapsed", key=select_key, on_change=_on_select)
    with n3:
        if st.button("ข้อถัดไป ➡️", use_container_width=True, disabled=idx >= len(filtered) - 1, key="sbank_next"):
            st.session_state.sbank_idx = idx + 1
            st.rerun()

    q = filtered[idx]
    qid = q["id"]
    info = status_map.get(qid)
    cat = CATEGORY_MAP.get(q["category_id"], {"icon": "📌", "name": q.get("category", "")})
    d_fg, d_bg = {1: ("#059669", "#d1fae5"), 2: ("#d97706", "#fef3c7"), 3: ("#dc2626", "#fee2e2")}[q["difficulty_level"]]

    # ---------------- Question card ----------------
    st.markdown(f'''
    <div style="background:#ffffff; border:1.5px solid #cbd5e1; border-left:6px solid #1e40af; border-radius:14px; padding:18px 22px; margin:10px 0 12px 0;">
        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
            <span style="font-size:0.84rem; font-weight:700; color:#475569;">{cat['icon']} {html.escape(q.get('category', ''))}</span>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <span style="background:{d_bg}; color:{d_fg}; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">{html.escape(q['difficulty'])}</span>
                <span style="background:#f1f5f9; color:#334155; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">{html.escape(qid)}</span>
                <span style="background:#eef2ff; color:#4338ca; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">{STATUS_BADGES[info['status'] if info else None]}{f" • ฝึก {info['attempts']} ครั้ง" if info else ""}</span>
            </div>
        </div>
        <div style="font-size:1.08rem; color:#0f172a; font-weight:600; line-height:1.7; white-space:pre-wrap;">📋 {html.escape(q['question'])}</div>
    </div>
    ''', unsafe_allow_html=True)

    # ---------------- Timer ----------------
    timer_key = f"sbank_timer_start_{qid}"
    t1, t2, t3 = st.columns([1.1, 1.2, 1.0])
    with t1:
        minutes = st.selectbox("เกณฑ์เวลา", options=TIMER_OPTIONS, index=1,
                               format_func=lambda m: f"⏳ {m} นาที/ข้อ", key="sbank_timer_minutes",
                               label_visibility="collapsed")
    with t2:
        started = timer_key in st.session_state
        if st.button("🔄 เริ่มจับเวลาใหม่" if started else "▶️ เริ่มจับเวลา", type="secondary" if started else "primary",
                     use_container_width=True, key=f"sbank_start_{qid}"):
            st.session_state[timer_key] = time.time()
            st.rerun()
    with t3:
        if started and st.button("⏹️ หยุด/ล้างเวลา", use_container_width=True, key=f"sbank_stop_{qid}"):
            st.session_state.pop(timer_key, None)
            st.rerun()
    _render_countdown(st.session_state.get(timer_key), minutes, qid)

    # ---------------- Answer area ----------------
    ans_key = f"sbank_ans_{qid}"
    user_answer = st.text_area(
        "✍️ พื้นที่เขียนคำตอบ (Pseudocode / โค้ด Python / SQL / ตารางเปรียบเทียบ) — เขียนเองทั้งหมดเหมือนในกระดาษคำตอบ:",
        height=360,
        key=ans_key,
        placeholder="เริ่มเขียนคำตอบที่นี่...",
    )

    # ---------------- Reveal answer ----------------
    revealed_key = f"sbank_revealed_{qid}"
    if not st.session_state.get(revealed_key, False):
        if st.button("🔍 ตรวจคำตอบ / ดูเฉลยต้นแบบ", type="primary", use_container_width=True, key=f"sbank_reveal_{qid}"):
            st.session_state[revealed_key] = True
            st.rerun()
        st.caption("🔒 เฉลยถูกซ่อนไว้ — ลองเขียนคำตอบให้ครบก่อนแล้วค่อยกดตรวจ")
    else:
        elapsed = int(time.time() - st.session_state[timer_key]) if timer_key in st.session_state else 0
        st.markdown("---")
        st.markdown(f"#### 🧾 เทียบคำตอบ {'(ใช้เวลา ' + format_seconds(elapsed) + ')' if elapsed else ''}")
        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown("**✍️ คำตอบที่คุณเขียน:**")
            st.code(user_answer if user_answer.strip() else "(ยังไม่ได้เขียนคำตอบ)", language="text")
        with c_right:
            st.markdown("**✅ เฉลยต้นแบบ (Model Answer):**")
            st.code(q.get("model_answer", ""), language="text")
            st.markdown(f'''
            <div style="background:#fffbeb; border:1.5px solid #f59e0b; border-radius:10px; padding:12px 16px; margin-top:6px;">
                <div style="font-weight:800; color:#b45309; margin-bottom:4px;">🎯 จุดเน้นกรรมการ</div>
                <div style="color:#78350f; line-height:1.65; white-space:pre-wrap;">{html.escape(q.get('explanation', ''))}</div>
            </div>
            ''', unsafe_allow_html=True)

        st.markdown("**📌 ประเมินตนเองแล้วบันทึกผล:**")
        b1, b2, b3 = st.columns([1.3, 1.3, 1.0])
        save_status = None
        with b1:
            if st.button("✅ เข้าใจแล้ว", type="primary", use_container_width=True, key=f"sbank_mastered_{qid}"):
                save_status = "mastered"
        with b2:
            if st.button("🔁 ต้องฝึกซ้ำ", use_container_width=True, key=f"sbank_review_{qid}"):
                save_status = "needs_review"
        with b3:
            if st.button("🙈 ซ่อนเฉลย", use_container_width=True, key=f"sbank_hide_{qid}"):
                st.session_state[revealed_key] = False
                st.rerun()

        if save_status:
            db.save_subjective_attempt(
                question_id=qid,
                answer_text=user_answer,
                time_spent_seconds=elapsed,
                self_status=save_status,
                username=cur_user,
            )
            _reset_question_state(qid)
            st.toast(f"บันทึก {qid} เป็น '{STATUS_BADGES[save_status]}' แล้ว", icon="💾")
            st.rerun()

    # ---------------- Attempt history ----------------
    history = db.get_subjective_attempt_history(question_id=qid, username=cur_user, limit=10)
    with st.expander(f"📜 ประวัติการฝึกข้อนี้ ({len(history)} ครั้งล่าสุด)", expanded=False):
        if not history:
            st.info("ยังไม่เคยบันทึกการฝึกข้อนี้")
        for h in history:
            st.markdown(f"**{STATUS_BADGES.get(h['self_status'], '-')}** • 📅 {h['created_at']} • ⏱️ {format_seconds(h['time_spent_seconds'])}")
            if h.get("answer_text"):
                st.code(h["answer_text"], language="text")
