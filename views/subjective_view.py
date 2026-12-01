# -*- coding: utf-8 -*-
import ast
import html
import json
import os
import random
import sqlite3
import time
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import db

SUBJECTIVE_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "oag_subjective_questions.json"
)

SUBJECTIVE_CATEGORIES = [
    {"id": 1, "code": "1.1", "icon": "🧠", "short": "หมวด 1: ตรรกะ & ขั้นตอนวิธี (1.1)", "name": "หมวด 1: หลักการเขียนโปรแกรม ตรรกะ และการออกแบบขั้นตอนวิธี (ข้อสอบ 1.1)"},
    {"id": 2, "code": "1.2", "icon": "🐍", "short": "หมวด 2: ภาษาโปรแกรม Python (1.2)", "name": "หมวด 2: การใช้ภาษาโปรแกรม Python (ข้อสอบ 1.2)"},
    {"id": 3, "code": "1.3", "icon": "🌐", "short": "หมวด 3: Web & Mobile App (1.3)", "name": "หมวด 3: การพัฒนาโปรแกรมประยุกต์ Web Application และ Mobile Application (ข้อสอบ 1.3)"},
    {"id": 4, "code": "1.4", "icon": "⚡", "short": "หมวด 4: Python Framework & Library (1.4)", "name": "หมวด 4: การพัฒนาโปรแกรมด้วย Framework และ Library ของ Python (ข้อสอบ 1.4)"},
    {"id": 5, "code": "ข้อ 2", "icon": "💻", "short": "หมวด 5: ภาษา SQL & DBMS (ข้อ 2)", "name": "หมวด 5: ภาษาสำหรับจัดการฐานข้อมูลและระบบจัดการฐานข้อมูล SQL (ข้อสอบข้อ 2)"},
    {"id": 6, "code": "ข้อ 3", "icon": "📊", "short": "หมวด 6: ออกแบบ & บริหารฐานข้อมูล (ข้อ 3)", "name": "หมวด 6: การออกแบบและบริหารจัดการฐานข้อมูล โครงสร้างและความสัมพันธ์ของข้อมูล (ข้อสอบข้อ 3)"},
    {"id": 7, "code": "ข้อ 4", "icon": "📐", "short": "หมวด 7: วิเคราะห์ออกแบบระบบ & SDLC (ข้อ 4)", "name": "หมวด 7: การวิเคราะห์และออกแบบระบบสารสนเทศ วงจรชีวิตการพัฒนาระบบ (ข้อสอบข้อ 4)"},
    {"id": 8, "code": "ข้อ 5", "icon": "🛡️", "short": "หมวด 8: ทดสอบ แก้บั๊ก บำรุงรักษา & Security (ข้อ 5)", "name": "หมวด 8: การทดสอบระบบ การตรวจสอบและแก้ไขข้อผิดพลาด การบำรุงรักษา และความมั่นคงปลอดภัย (ข้อสอบข้อ 5)"},
]


# ==============================================================================
# 1. SQL LAB ENGINE & DATABASE SETUP (In-Memory SQLite)
# ==============================================================================

def create_oag_sample_db():
    '''Creates an in-memory SQLite database populated with realistic OAG case data'''
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 1. Attorneys Table
    cursor.execute('''
    CREATE TABLE attorneys (
        attorney_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        position TEXT NOT NULL,
        department TEXT NOT NULL,
        active_status TEXT DEFAULT 'ACTIVE'
    );
    ''')

    attorneys_data = [
        (1, 'นายธนกร สัจจะพิทักษ์', 'อัยการจังหวัด', 'สำนักงานอัยการจังหวัดนนทบุรี', 'ACTIVE'),
        (2, 'นางสาวกานดา เที่ยงธรรม', 'รองอัยการจังหวัด', 'สำนักงานอัยการจังหวัดนนทบุรี', 'ACTIVE'),
        (3, 'นายพิเชษฐ์ ยุติธรรมรักษา', 'อัยการประจำกอง', 'สำนักงานคดีพิเศษ', 'ACTIVE'),
        (4, 'นางวรรณา รักษ์กฎหมาย', 'อัยการผู้เชี่ยวชาญ', 'สำนักงานคดีเศรษฐกิจและทรัพยากร', 'ACTIVE'),
        (5, 'นายสมศักดิ์ สุจริตธรรม', 'อัยการจังหวัดประจำสำนักงาน', 'สำนักงานคดีปราบปรามการทุจริต', 'INACTIVE')
    ]
    cursor.executemany('INSERT INTO attorneys VALUES (?, ?, ?, ?, ?)', attorneys_data)

    # 2. Courts Table
    cursor.execute('''
    CREATE TABLE courts (
        court_id INTEGER PRIMARY KEY,
        court_name TEXT NOT NULL,
        court_type TEXT NOT NULL
    );
    ''')

    courts_data = [
        (101, 'ศาลจังหวัดนนทบุรี', 'ศาลชั้นต้น'),
        (102, 'ศาลอาญาคดีทุจริตและประพฤติมิชอบภาค 1', 'ศาลชั้นต้นชำนัญพิเศษ'),
        (103, 'ศาลอาญา', 'ศาลชั้นต้น'),
        (104, 'ศาลทรัพย์สินทางปัญญาและการค้าระหว่างประเทศกลาง', 'ศาลชำนัญพิเศษ')
    ]
    cursor.executemany('INSERT INTO courts VALUES (?, ?, ?)', courts_data)

    # 3. Cases Table
    cursor.execute('''
    CREATE TABLE cases (
        case_id INTEGER PRIMARY KEY,
        case_number TEXT NOT NULL,
        title TEXT NOT NULL,
        charge TEXT NOT NULL,
        court_id INTEGER,
        attorney_id INTEGER,
        status TEXT NOT NULL,
        filing_date TEXT NOT NULL,
        lawsuit_amount REAL DEFAULT 0.0,
        FOREIGN KEY (court_id) REFERENCES courts(court_id),
        FOREIGN KEY (attorney_id) REFERENCES attorneys(attorney_id)
    );
    ''')

    cases_data = [
        (1001, 'อ.124/2567', 'คดีลักทรัพย์นายจ้างในเวลากลางคืน', 'ลักทรัพย์', 101, 1, 'กำลังดำเนินคดี', '2024-02-15', 350000.0),
        (1002, 'ทจ.45/2567', 'คดีเรียกรับสินบนจัดซื้อเครื่องตรวจจับ', 'ทุจริตต่อหน้าที่', 102, 3, 'กำลังดำเนินคดี', '2024-03-01', 12500000.0),
        (1003, 'อ.550/2567', 'คดีฉ้อโกงประชาชนผ่านระบบคอมพิวเตอร์', 'ฉ้อโกงประชาชน', 101, 2, 'สั่งฟ้องแล้ว', '2024-01-20', 4800000.0),
        (1004, 'ศก.12/2567', 'คดีลักลอบนำเข้าสินค้าเลี่ยงภาษีศุลกากร', 'ศุลกากร', 104, 4, 'กำลังดำเนินคดี', '2024-04-10', 8900000.0),
        (1005, 'อ.780/2567', 'คดีทำร้ายร่างกายสาหัสและพกพาอาวุธ', 'ทำร้ายร่างกาย', 103, 1, 'รอคำสั่งฟ้อง', '2024-05-02', 150000.0),
        (1006, 'ทจ.88/2567', 'คดีเอื้อประโยชน์ฮั้วประมูลระบบสายเคเบิล', 'ทุจริตต่อหน้าที่', 102, 3, 'กำลังดำเนินคดี', '2024-05-18', 45000000.0),
        (1007, 'อ.902/2567', 'คดีฟอกเงินขบวนการแก๊งคอลเซ็นเตอร์', 'ฉ้อโกงประชาชน', 103, 2, 'กำลังดำเนินคดี', '2024-06-01', 32000000.0),
        (1008, 'อ.915/2567', 'คดีหมิ่นประมาททางออนไลน์', 'พ.ร.บ.คอมพิวเตอร์', 101, 2, 'สั่งไม่ฟ้อง', '2024-06-15', 50000.0)
    ]
    cursor.executemany('INSERT INTO cases VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', cases_data)

    # 4. Evidence Items Table
    cursor.execute('''
    CREATE TABLE evidence_items (
        evidence_id INTEGER PRIMARY KEY,
        case_id INTEGER,
        item_name TEXT NOT NULL,
        item_type TEXT NOT NULL,
        storage_location TEXT,
        is_digital INTEGER DEFAULT 0,
        FOREIGN KEY (case_id) REFERENCES cases(case_id)
    );
    ''')

    evidence_data = [
        (201, 1001, 'ฮาร์ดดิสก์กล้องวงจรปิด CCTV', 'ดิจิทัล', 'ห้องเก็บหลักฐานดิจิทัล ชั้น 3', 1),
        (202, 1002, 'สมุดบัญชีเงินฝากธนาคารส่วยสินบน', 'เอกสาร', 'ตู้นิรภัย สอศ.', 0),
        (203, 1003, 'ไฟล์ Log การโอนเงินและแชตไลน์', 'ดิจิทัล', 'Cloud Storage สำนวนคดี', 1),
        (204, 1004, 'สินค้าสำแดงเท็จจำนวน 20 ลัง', 'วัตถุพยาน', 'คลังสินค้าทัณฑ์บน', 0),
        (205, 1006, 'ไฟล์เอกสารร่าง TOR ที่แก้ไข', 'ดิจิทัล', None, 1),
        (206, 1007, 'โทรศัพท์มือถือ iPhone 15 Pro Max', 'ดิจิทัล', None, 1)
    ]
    cursor.executemany('INSERT INTO evidence_items VALUES (?, ?, ?, ?, ?, ?)', evidence_data)

    conn.commit()
    return conn


# Alias for backward compatibility and tests
create_sample_oag_db = create_oag_sample_db


def run_custom_query(conn, query):
    '''Executes a SQL query on SQLite connection and returns (DataFrame, error_message)'''
    try:
        df = pd.read_sql_query(query, conn)
        return df, None
    except Exception as e:
        return None, str(e)


# ==============================================================================
# 2. SUBJECTIVE QUESTION BANK LOADER (8 Categories x 10 Questions = 80)
# ==============================================================================

def load_subjective_questions():
    '''Loads all 80 OAG subjective questions from data/oag_subjective_questions.json'''
    if not os.path.exists(SUBJECTIVE_JSON_PATH):
        return []
    with open(SUBJECTIVE_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def check_python_syntax(code_text: str):
    '''Checks Python syntax using ast.parse without executing untrusted code'''
    if not code_text or not code_text.strip():
        return False, "กรุณาพิมพ์โค้ด Python ก่อนกดตรวจสอบ"
    try:
        ast.parse(code_text)
        return True, "ไวยากรณ์ Python ถูกต้อง (Valid Python Syntax)"
    except SyntaxError as e:
        return False, f"SyntaxError บรรทัดที่ {e.lineno}: {e.msg}"


def check_security_patterns(qid: str, user_code: str):
    '''Performs heuristic static checks for OWASP / debugging questions in Category 8'''
    low = user_code.lower()
    if qid == "SUB_8_03":  # SQL Injection
        ok = ("?" in user_code or "%s" in user_code) and ('f"' not in user_code and "f'" not in user_code)
        msg = "ใช้ Parameterized Query ถูกต้อง ไม่มี f-string ต่อ SQL" if ok else "ยังควรใช้ Placeholder (?, %s) แยกพารามิเตอร์ออกจากสตริง SQL และหลีกเลี่ยง f-string"
        return ok, msg
    if qid == "SUB_8_04":  # XSS
        ok = "html.escape" in user_code or "escape(" in low
        msg = "มีการทำ HTML Output Encoding (html.escape) ถูกต้อง" if ok else "ยังพบว่าไม่มีการเรียก html.escape() เพื่อแปลงอักขระพิเศษก่อนแสดงผล HTML"
        return ok, msg
    if qid == "SUB_8_05":  # Password Hashing
        ok = ("pbkdf2" in low or "argon2" in low or "bcrypt" in low) and ("md5" not in low) and ("salt" in low or "urandom" in low)
        msg = "ใช้ Slow/Adaptive Hash ร่วมกับ Salt และยกเลิก MD5 แล้ว" if ok else "ควรยกเลิก MD5 และใช้ PBKDF2/Argon2/bcrypt พร้อม Salt สุ่ม (และ hmac.compare_digest)"
        return ok, msg
    if qid == "SUB_8_06":  # IDOR / BOLA
        ok = ("403" in user_code or "404" in user_code or "forbidden" in low) and ("attorney_id" in low or "owner" in low or "role" in low)
        msg = "มีการตรวจสอบสิทธิ์ความเป็นเจ้าของ (Object-Level Authorization) และคืน 403/404" if ok else "ควรตรวจสอบสิทธิ์เจ้าของคดี/บทบาทผู้ใช้ก่อนคืนข้อมูล และคืน HTTP 403 หรือ 404"
        return ok, msg
    if qid == "SUB_8_07":  # SSRF
        ok = ("https" in low) and ("ipaddress" in low or "is_private" in low or "is_loopback" in low)
        msg = "มีการบังคับ HTTPS และตรวจสอบ Private/Loopback IP ป้องกัน SSRF" if ok else "ควรตรวจ scheme == 'https', host whitelist และใช้ ipaddress บล็อก Private/Loopback/Link-Local IP"
        return ok, msg
    if qid == "SUB_8_08":  # Debugging 3 bugs
        ok = ("lock" in low) and (">" in user_code) and (">=" not in user_code or "max" in low)
        msg = "มีการใช้ Lock ป้องกัน Race Condition และปรับโครงสร้าง Cache/เงื่อนไขอายุความแล้ว" if ok else "อย่าลืมแก้ครบทั้ง 3 จุด: จำกัดขนาด Cache (LRU), ใช้ threading.Lock และแก้เงื่อนไขอายุความเป็น >"
        return ok, msg
    return None, ""


# Backward-compatible views of question subsets
_ALL_SUB = load_subjective_questions()
SQL_CHALLENGES = [q for q in _ALL_SUB if q.get("category_id") == 5]
ERD_CHALLENGES = [q for q in _ALL_SUB if q.get("category_id") == 6 and q.get("mode") == "mermaid"]
SECURITY_CHALLENGES = [q for q in _ALL_SUB if q.get("category_id") == 8 and q.get("mode") == "security"]


# ==============================================================================
# 3. UI HELPERS (Countdown Timer & Live Mermaid Renderer)
# ==============================================================================

def render_client_timer(minutes: int, qid: str):
    '''Smooth client-side JS countdown timer (10-15 min/question) without causing Streamlit reruns'''
    total_sec = int(minutes * 60)
    timer_html = f'''
    <!DOCTYPE html>
    <html>
    <body style="margin:0; padding:0; font-family: 'Segoe UI', Tahoma, sans-serif; background: transparent;">
      <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;
                  background: linear-gradient(90deg, #0f172a, #1e293b); color:#f8fafc;
                  padding:10px 16px; border-radius:12px; border:1px solid #38bdf8;">
        <div style="display:flex; align-items:center; gap:10px;">
          <span style="font-size:1.15rem;">⏱️</span>
          <span style="font-size:0.88rem; color:#cbd5e1; font-weight:600;">จับเวลาฝึกเขียนคำตอบ ({minutes} นาที):</span>
          <span id="clock_{qid}" style="font-size:1.25rem; font-weight:800; color:#38bdf8; font-family:monospace; letter-spacing:1px;">{minutes:02d}:00</span>
        </div>
        <div style="display:flex; gap:6px;">
          <button onclick="startTimer()" style="background:#10b981; color:white; border:none; border-radius:8px; padding:5px 12px; font-weight:700; cursor:pointer; font-size:0.82rem;">▶ เริ่มจับเวลา</button>
          <button onclick="pauseTimer()" style="background:#f59e0b; color:white; border:none; border-radius:8px; padding:5px 12px; font-weight:700; cursor:pointer; font-size:0.82rem;">⏸ พัก</button>
          <button onclick="resetTimer()" style="background:#475569; color:white; border:none; border-radius:8px; padding:5px 12px; font-weight:700; cursor:pointer; font-size:0.82rem;">↺ รีเซ็ต</button>
        </div>
      </div>
      <script>
        let remaining = {total_sec};
        let intervalId = null;
        const el = document.getElementById("clock_{qid}");
        function render() {{
          const m = Math.floor(remaining / 60);
          const s = remaining % 60;
          el.textContent = String(m).padStart(2, '0') + ":" + String(s).padStart(2, '0');
          if (remaining <= 60) el.style.color = "#ef4444";
          else if (remaining <= 180) el.style.color = "#f59e0b";
          else el.style.color = "#38bdf8";
        }}
        function startTimer() {{
          if (intervalId) return;
          intervalId = setInterval(() => {{
            if (remaining > 0) {{ remaining--; render(); }}
            else {{ clearInterval(intervalId); intervalId = null; el.textContent = "00:00 (หมดเวลา)"; }}
          }}, 1000);
        }}
        function pauseTimer() {{
          if (intervalId) {{ clearInterval(intervalId); intervalId = null; }}
        }}
        function resetTimer() {{
          pauseTimer();
          remaining = {total_sec};
          render();
        }}
      </script>
    </body>
    </html>
    '''
    components.html(timer_html, height=58)


def render_mermaid_preview(mermaid_code: str, height: int = 380):
    '''Renders Mermaid.js diagram safely inside an iframe component'''
    escaped_code = html.escape(mermaid_code)
    mermaid_html = f'''
    <!DOCTYPE html>
    <html>
    <head>
      <script type="module">
        import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
        mermaid.initialize({{ startOnLoad: true, theme: 'default', securityLevel: 'strict' }});
      </script>
    </head>
    <body style="background: transparent; margin: 0; padding: 8px; font-family: sans-serif;">
      <pre class="mermaid" style="background: white; padding: 16px; border-radius: 10px; border: 1px solid #cbd5e1; overflow: auto;">
{escaped_code}
      </pre>
    </body>
    </html>
    '''
    components.html(mermaid_html, height=height, scrolling=True)


# ==============================================================================
# 4. SUBJECTIVE MOCK EXAM ENGINE (5 ข้อ 100 คะแนน / 8 ข้อ 100 คะแนน)
# ==============================================================================

def generate_subjective_mock_paper(mode: str = "mock_5_100", difficulty: int = 0) -> list[dict]:
    '''
    สุ่มชุดข้อสอบจำลองอัตนัยตามโครงสร้างเอกสารแนบท้ายหมายเลข 7:
    - mock_5_100: 5 ข้อใหญ่ ข้อละ 20 คะแนน (ข้อ 1 จากหมวด 1-4, ข้อ 2=หมวด 5, ข้อ 3=หมวด 6, ข้อ 4=หมวด 7, ข้อ 5=หมวด 8)
    - mock_8_100: 8 ข้อครบทุกหมวด หมวดละ 1 ข้อ ข้อละ 12.5 คะแนน
    '''
    all_q = load_subjective_questions()
    if not all_q:
        return []

    def pick_from(cat_ids: list[int], part_label: str, max_pts: float) -> dict:
        pool = [q for q in all_q if q["category_id"] in cat_ids]
        if difficulty in (1, 2, 3):
            diff_pool = [q for q in pool if q["difficulty"] == difficulty]
            if diff_pool:
                pool = diff_pool
        chosen = dict(random.choice(pool))
        chosen["exam_part_label"] = part_label
        chosen["max_points"] = max_pts
        return chosen

    if mode == "mock_8_100":
        return [
            pick_from([c["id"]], f"ข้อที่ {i + 1} ({c['code']})", 12.5)
            for i, c in enumerate(SUBJECTIVE_CATEGORIES)
        ]

    # Default: Official 5-part 100-point Subjective Exam
    parts = [
        ([1, 2, 3, 4], "ข้อที่ 1: การเขียนโปรแกรม Python / Web / Framework (ข้อสอบ 1.1–1.4)", 20.0),
        ([5], "ข้อที่ 2: ภาษา SQL และระบบจัดการฐานข้อมูล (ข้อสอบข้อ 2)", 20.0),
        ([6], "ข้อที่ 3: การออกแบบและบริหารจัดการฐานข้อมูล / ERD (ข้อสอบข้อ 3)", 20.0),
        ([7], "ข้อที่ 4: การวิเคราะห์และออกแบบระบบสารสนเทศ / SDLC (ข้อสอบข้อ 4)", 20.0),
        ([8], "ข้อที่ 5: การทดสอบ แก้ไขข้อผิดพลาด บำรุงรักษา และความมั่นคงปลอดภัย (ข้อสอบข้อ 5)", 20.0),
    ]
    return [pick_from(cids, label, pts) for cids, label, pts in parts]


def render_subjective_mock_view():
    '''หน้าจำลองสอบจริงข้อเขียนอัตนัย (5 ข้อ 100 คะแนน / 8 ข้อ 100 คะแนน) พร้อมจับเวลาและบันทึกผลลง SQLite'''
    cur_user = st.session_state.get("current_user", "เฟิส")

    if "sub_mock_state" not in st.session_state:
        st.session_state.sub_mock_state = "lobby"  # lobby | active | grading
    if "sub_mock_paper" not in st.session_state:
        st.session_state.sub_mock_paper = []
    if "sub_mock_answers" not in st.session_state:
        st.session_state.sub_mock_answers = {}
    if "sub_mock_idx" not in st.session_state:
        st.session_state.sub_mock_idx = 0
    if "sub_mock_saved" not in st.session_state:
        st.session_state.sub_mock_saved = False

    state = st.session_state.sub_mock_state

    # ------------------------------------------------------------------
    # STAGE 1: LOBBY
    # ------------------------------------------------------------------
    if state == "lobby":
        st.markdown('''
        <div style="background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #4338ca 100%); padding: 24px 28px; border-radius: 16px; color: white; margin-bottom: 20px; border: 2px solid #d4af37; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
                <div>
                    <h2 style="margin:0 0 6px 0; color:#fef08a;">📝 จำลองสอบจริงข้อเขียนอัตนัย ภาค ข. (100 คะแนนเต็ม)</h2>
                    <p style="margin:0; color:#e0e7ff; font-size:0.96rem;">
                        สุ่มโจทย์ครบทุกส่วนตามประกาศสำนักงานอัยการสูงสุด — ซ่อนเฉลยระหว่างสอบ 100% พร้อมจับเวลาจริง และตรวจให้คะแนนตาม Scoring Rubric บันทึกลงฐานข้อมูล
                    </p>
                </div>
                <span style="background:rgba(212,175,55,0.25); border:1.5px solid #d4af37; color:#fef08a; padding:6px 14px; border-radius:20px; font-weight:700; font-size:0.88rem;">
                    💯 100 คะแนน | เกณฑ์ผ่าน 60+
                </span>
            </div>
        </div>
        ''', unsafe_allow_html=True)

        col_cfg, col_stat = st.columns([1.8, 1.2])
        with col_cfg:
            st.subheader("⚙️ ตั้งค่าชุดจำลองสอบอัตนัย")
            mock_mode = st.radio(
                "เลือกรูปแบบชุดข้อสอบ:",
                options=["mock_5_100", "mock_8_100"],
                format_func=lambda m: (
                    "🏆 ชุดมาตรฐานสนามจริง: 5 ข้อใหญ่ (ข้อละ 20 คะแนน = 100 คะแนน | 90 นาที)"
                    if m == "mock_5_100"
                    else "🔥 ชุดจัดเต็มครบทั้ง 8 หมวด: 8 ข้อ (ข้อละ 12.5 คะแนน = 100 คะแนน | 120 นาที)"
                ),
                key="sub_mock_mode_radio",
            )
            mock_diff = st.selectbox(
                "⭐ เลือกระดับความยากของข้อสอบที่สุ่ม:",
                options=[0, 1, 2, 3],
                format_func=lambda d: {
                    0: "🎯 คละทุกระดับเหมือนสนามสอบจริง (★ – ★★★)",
                    1: "★ พื้นฐาน (เหมาะสำหรับซ้อมรอบแรก)",
                    2: "★★ ปานกลาง (ระดับมาตรฐานสนามสอบ)",
                    3: "★★★ ยากเชิงลึก (ระดับลุ้น Top 10)",
                }[d],
                key="sub_mock_diff_select",
            )

            st.markdown("""
            **📋 โครงสร้างชุดข้อสอบมาตรฐาน (5 ข้อ / 100 คะแนน):**
            - **ข้อที่ 1 (20 คะแนน):** หลักการเขียนโปรแกรม, Python, Web/Mobile หรือ Framework (สุ่มจากหมวด 1–4)
            - **ข้อที่ 2 (20 คะแนน):** ภาษา SQL & DBMS (หมวด 5 — กดรันทดสอบบน SQLite จริงได้ขณะสอบ!)
            - **ข้อที่ 3 (20 คะแนน):** ออกแบบและบริหารฐานข้อมูล / ERD / Normalization (หมวด 6)
            - **ข้อที่ 4 (20 คะแนน):** วิเคราะห์และออกแบบระบบ / UML / SDLC (หมวด 7)
            - **ข้อที่ 5 (20 คะแนน):** ทดสอบระบบ แก้บั๊ก บำรุงรักษา และ OWASP Security (หมวด 8)
            """)

            if st.button("🚀 เริ่มจำลองสอบจริงอัตนัยทันที", type="primary", use_container_width=True, key="btn_start_sub_mock"):
                paper = generate_subjective_mock_paper(mode=mock_mode, difficulty=mock_diff)
                st.session_state.sub_mock_paper = paper
                st.session_state.sub_mock_mode = mock_mode
                st.session_state.sub_mock_duration_min = 90 if mock_mode == "mock_5_100" else 120
                st.session_state.sub_mock_start_ts = time.time()
                st.session_state.sub_mock_answers = {q["id"]: q.get("starter_code", "") for q in paper}
                st.session_state.sub_mock_idx = 0
                st.session_state.sub_mock_saved = False
                st.session_state.sub_mock_state = "active"
                st.rerun()

        with col_stat:
            sub_stats = db.get_subjective_exam_stats(username=cur_user)
            st.markdown(f'''
            <div style="background:#ffffff; border:2px solid #6366f1; border-radius:14px; padding:18px; margin-bottom:14px; box-shadow:0 4px 12px rgba(99,102,241,0.12);">
                <div style="font-weight:800; color:#312e81; font-size:1rem; border-bottom:1px solid #e2e8f0; padding-bottom:8px; margin-bottom:10px;">
                    📊 สถิติการจำลองสอบอัตนัย ({cur_user})
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:0.9rem;">
                    <span style="color:#64748b;">จำนวนครั้งที่สอบ:</span>
                    <b>{sub_stats['total_exams']} ครั้ง</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:0.9rem;">
                    <span style="color:#64748b;">คะแนนสูงสุด:</span>
                    <b style="color:#059669;">{sub_stats['max_score']} / 100 คะแนน</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:0.9rem;">
                    <span style="color:#64748b;">คะแนนเฉลี่ย:</span>
                    <b style="color:#d97706;">{sub_stats['avg_score']} / 100 คะแนน</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:0.9rem;">
                    <span style="color:#64748b;">ผ่านเกณฑ์ (60+):</span>
                    <b style="color:#1d4ed8;">{sub_stats['passed_count']} ครั้ง</b>
                </div>
                <div style="display:flex; justify-content:space-between; font-size:0.9rem;">
                    <span style="color:#64748b;">ระดับดีเยี่ยม (80+):</span>
                    <b style="color:#b45309;">{sub_stats['top_tier_count']} ครั้ง</b>
                </div>
            </div>
            ''', unsafe_allow_html=True)

            st.markdown("**📜 ประวัติสอบอัตนัยล่าสุด:**")
            recent = sub_stats.get("recent_sessions", [])
            if not recent:
                st.info("ยังไม่มีประวัติการสอบจำลองอัตนัย กดปุ่มเริ่มสอบเพื่อบันทึกผลรอบแรก!")
            else:
                for sess in recent[:5]:
                    pct = float(sess.get("percentage", 0.0))
                    badge = "🌟 ดีเยี่ยม" if pct >= 80 else ("✅ ผ่าน" if pct >= 60 else "❌ ต่ำกว่าเกณฑ์")
                    color = "#059669" if pct >= 60 else "#dc2626"
                    mins = int(sess.get("time_spent_seconds", 0)) // 60
                    st.markdown(f'''
                    <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:10px 12px; margin-bottom:8px; font-size:0.84rem;">
                        <div style="display:flex; justify-content:space-between; font-weight:700;">
                            <span>รอบ #{sess['id']} ({sess['total_questions']} ข้อ)</span>
                            <span style="color:{color};">{sess['score']}/{sess['max_score']} ({badge})</span>
                        </div>
                        <div style="color:#64748b; font-size:0.78rem; margin-top:2px;">📅 {sess['created_at']} • ⏱️ {mins} นาที</div>
                    </div>
                    ''', unsafe_allow_html=True)
        return

    # ------------------------------------------------------------------
    # STAGE 2: ACTIVE TIMED EXAM (SOLUTIONS HIDDEN)
    # ------------------------------------------------------------------
    paper = st.session_state.sub_mock_paper
    if state == "active":
        total_n = len(paper)
        dur_min = st.session_state.get("sub_mock_duration_min", 90)
        elapsed_sec = int(time.time() - st.session_state.get("sub_mock_start_ts", time.time()))
        rem_min = max(1, (dur_min * 60 - elapsed_sec) // 60)

        st.markdown(f'''
        <div style="background:#0f172a; color:white; padding:14px 20px; border-radius:12px; border:1.5px solid #f59e0b; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div>
                <b style="color:#fef08a; font-size:1.05rem;">📝 กำลังทำข้อสอบจำลองอัตนัย ({total_n} ข้อ • 100 คะแนน)</b><br>
                <span style="color:#94a3b8; font-size:0.84rem;">โหมดสนามสอบจริง: ซ่อนเฉลยทุกข้อจนกว่าจะกดส่งกระดาษคำตอบ</span>
            </div>
            <span style="background:rgba(245,158,11,0.2); border:1px solid #f59e0b; color:#fde68a; padding:4px 12px; border-radius:16px; font-size:0.82rem; font-weight:700;">
                ⏱️ เวลารวม {dur_min} นาที
            </span>
        </div>
        ''', unsafe_allow_html=True)

        render_client_timer(rem_min, "mock_exam_overall")

        # Question Navigation Bar
        nav_cols = st.columns(total_n)
        for i, q_item in enumerate(paper):
            ans_txt = st.session_state.sub_mock_answers.get(q_item["id"], "").strip()
            starter_txt = q_item.get("starter_code", "").strip()
            has_edited = bool(ans_txt) and (ans_txt != starter_txt)
            lbl = f"{'✅' if has_edited else '⬜'} ข้อ {i + 1}"
            btn_type = "primary" if i == st.session_state.sub_mock_idx else "secondary"
            with nav_cols[i]:
                if st.button(lbl, key=f"mock_nav_{i}", type=btn_type, use_container_width=True):
                    st.session_state.sub_mock_idx = i
                    st.rerun()

        cur_i = st.session_state.sub_mock_idx
        q = paper[cur_i]
        qid = q["id"]
        mode = q.get("mode", "python")

        st.markdown(f'''
        <div style="background:#ffffff; border:1.5px solid #cbd5e1; border-left:6px solid #4338ca; border-radius:12px; padding:16px 20px; margin:12px 0;">
            <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
                <span style="font-size:0.84rem; font-weight:700; color:#4338ca;">{q['exam_part_label']}</span>
                <span style="background:#fef3c7; color:#b45309; padding:2px 10px; border-radius:999px; font-size:0.8rem; font-weight:700;">
                    {q['max_points']} คะแนน • {q['difficulty_stars']}
                </span>
            </div>
            <h4 style="margin:0; color:#0f172a;">{q['title']}</h4>
        </div>
        ''', unsafe_allow_html=True)

        st.markdown(q["prompt"])
        if q.get("given_code"):
            st.code(q["given_code"], language="python")

        if mode == "sql" and q["category_id"] == 5:
            with st.expander("🔍 ดูโครงสร้างตารางฐานข้อมูลจำลอง อสส. (Schema)", expanded=False):
                st.caption("`cases(case_id, case_number, title, charge, court_id, attorney_id, status, filing_date, lawsuit_amount)`")
                st.caption("`attorneys(attorney_id, name, position, department, active_status)`")
                st.caption("`courts(court_id, court_name, court_type)`")
                st.caption("`evidence_items(evidence_id, case_id, item_name, item_type, storage_location, is_digital)`")

        ans_val = st.text_area(
            f"✍️ กระดาษคำตอบข้อที่ {cur_i + 1}:",
            value=st.session_state.sub_mock_answers.get(qid, ""),
            height=240,
            key=f"mock_ta_{qid}",
        )
        st.session_state.sub_mock_answers[qid] = ans_val

        # Allowed live tools during exam (NO solution reveal!)
        if mode == "sql" and q["category_id"] == 5:
            if st.button("▶️ ทดสอบรันคำสั่ง SQL (ไม่แสดงเฉลย)", key=f"mock_run_sql_{qid}"):
                conn = create_oag_sample_db()
                df, err = run_custom_query(conn, ans_val)
                conn.close()
                if err:
                    st.error(f"❌ SQL Error: {err}")
                else:
                    st.dataframe(df, use_container_width=True)
        elif mode == "mermaid":
            if st.checkbox("🖼️ แสดง Live Preview แผนภาพของฉัน", value=True, key=f"mock_mmd_{qid}"):
                render_mermaid_preview(ans_val, height=340)
        elif mode in ("python", "security"):
            if st.button("🔍 ตรวจ Syntax Python (AST)", key=f"mock_ast_{qid}"):
                ok, msg = check_python_syntax(ans_val)
                if ok:
                    st.success(f"✅ {msg}")
                else:
                    st.error(f"❌ {msg}")

        st.markdown("---")
        b1, b2, b3, b4 = st.columns([1, 1, 1.5, 1])
        with b1:
            if st.button("⬅️ ข้อก่อนหน้า", disabled=(cur_i <= 0), use_container_width=True, key="mock_prev"):
                st.session_state.sub_mock_idx -= 1
                st.rerun()
        with b2:
            if st.button("ข้อถัดไป ➡️", disabled=(cur_i >= total_n - 1), use_container_width=True, key="mock_next"):
                st.session_state.sub_mock_idx += 1
                st.rerun()
        with b3:
            if st.button("📤 ส่งกระดาษคำตอบและตรวจให้คะแนน", type="primary", use_container_width=True, key="mock_submit"):
                st.session_state.sub_mock_time_spent = max(1, int(time.time() - st.session_state.get("sub_mock_start_ts", time.time())))
                st.session_state.sub_mock_state = "grading"
                st.rerun()
        with b4:
            if st.button("❌ ยกเลิกการสอบ", use_container_width=True, key="mock_cancel"):
                st.session_state.sub_mock_state = "lobby"
                st.rerun()
        return

    # ------------------------------------------------------------------
    # STAGE 3: SELF-GRADING WITH RUBRIC & SAVE TO SQLITE
    # ------------------------------------------------------------------
    if state == "grading":
        st.markdown('''
        <div style="background: linear-gradient(135deg, #064e3b 0%, #047857 100%); padding: 20px 24px; border-radius: 14px; color: white; margin-bottom: 18px;">
            <h2 style="margin:0 0 6px 0; color:#ffffff;">✅ ตรวจกระดาษคำตอบและให้คะแนนตาม Scoring Rubric (100 คะแนน)</h2>
            <p style="margin:0; color:#d1fae5; font-size:0.92rem;">
                เทียบคำตอบของคุณกับเฉลยต้นแบบ ติ๊กเช็กลิสต์เกณฑ์คะแนนรายข้อเพื่อคำนวณคะแนนอัตโนมัติ แล้วกดบันทึกผลลงฐานข้อมูล
            </p>
        </div>
        ''', unsafe_allow_html=True)

        total_score = 0.0
        max_total = sum(float(q["max_points"]) for q in paper)
        grading_details = []

        for idx, q in enumerate(paper):
            qid = q["id"]
            max_pts = float(q["max_points"])
            user_ans = st.session_state.sub_mock_answers.get(qid, "")
            key_points = q.get("key_points", [])

            with st.expander(f"ข้อที่ {idx + 1}: {q['title']} (เต็ม {max_pts} คะแนน • {q['difficulty_stars']})", expanded=(idx == 0)):
                st.caption(q["exam_part_label"])
                c_usr, c_sol = st.columns(2)
                with c_usr:
                    st.markdown("**✍️ คำตอบของคุณ:**")
                    st.code(user_ans or "(ไม่ได้พิมพ์คำตอบ)", language=q.get("solution_code_lang", "python"))
                    if q.get("mode") == "sql" and q["category_id"] == 5 and user_ans.strip():
                        conn = create_oag_sample_db()
                        u_df, u_err = run_custom_query(conn, user_ans)
                        s_df, _ = run_custom_query(conn, q["solution_code"])
                        conn.close()
                        if u_err:
                            st.error(f"SQL Error: {u_err}")
                        elif s_df is not None and len(u_df) == len(s_df) and u_df.values.tolist() == s_df.values.tolist():
                            st.success("🎉 ผลรัน SQL ตรงกับเฉลย 100%!")
                        else:
                            st.warning("ผลรัน SQL ยังไม่ตรงกับเฉลยทั้งหมด")
                with c_sol:
                    st.markdown("**✅ เฉลยต้นแบบ (Model Solution):**")
                    st.code(q["solution_code"], language=q.get("solution_code_lang", "python"))

                if q.get("solution_code_lang") == "mermaid":
                    st.markdown("**🖼️ พรีวิวแผนภาพเฉลยต้นแบบ:**")
                    render_mermaid_preview(q["solution_code"], height=340)

                st.markdown(q["solution_explanation"])
                st.markdown("**🎯 ติ๊กประเมินเกณฑ์ที่คำตอบของคุณครอบคลุม:**")

                checked_count = 0
                for kp_i, kp in enumerate(key_points):
                    if st.checkbox(f"✔️ {kp}", key=f"grade_kp_{qid}_{kp_i}"):
                        checked_count += 1

                suggested = round((checked_count / len(key_points)) * max_pts, 1) if key_points else 0.0
                q_score = st.slider(
                    f"คะแนนที่ได้สำหรับข้อที่ {idx + 1} (แนะนำตามเช็กลิสต์: {suggested} / {max_pts}):",
                    min_value=0.0,
                    max_value=max_pts,
                    value=suggested,
                    step=0.5,
                    key=f"grade_score_{qid}",
                )
                total_score += q_score
                grading_details.append({
                    "id": qid,
                    "title": q["title"],
                    "category_id": q["category_id"],
                    "score": q_score,
                    "max_points": max_pts,
                })

        pct = round((total_score / max_total) * 100, 1) if max_total > 0 else 0.0
        tier_msg = (
            "🌟 ระดับดีเยี่ยม ลุ้นบรรจุตัวจริง (80+ คะแนน)"
            if pct >= 80
            else ("✅ ผ่านเกณฑ์มาตรฐาน ภาค ข. (60+ คะแนน)" if pct >= 60 else "❌ ยังไม่ผ่านเกณฑ์ 60% ควรทบทวนจุดที่ขาดแล้วสอบใหม่")
        )
        tier_bg = "#ecfdf5" if pct >= 60 else "#fef2f2"
        tier_col = "#047857" if pct >= 60 else "#b91c1c"

        st.markdown(f'''
        <div style="background:{tier_bg}; border:2px solid {tier_col}; border-radius:14px; padding:18px 24px; margin:16px 0; text-align:center;">
            <div style="font-size:0.95rem; color:#475569; font-weight:700;">สรุปผลคะแนนจำลองสอบอัตนัยรอบนี้</div>
            <div style="font-size:2.2rem; font-weight:900; color:{tier_col}; margin:4px 0;">{total_score:.1f} / {max_total:.0f} คะแนน ({pct}%)</div>
            <div style="font-size:1rem; font-weight:700; color:{tier_col};">{tier_msg}</div>
        </div>
        ''', unsafe_allow_html=True)

        g1, g2 = st.columns([2, 1])
        with g1:
            if not st.session_state.sub_mock_saved:
                if st.button("💾 บันทึกผลสอบอัตนัยลงฐานข้อมูล", type="primary", use_container_width=True, key="btn_save_sub_mock"):
                    db.save_subjective_exam_session(
                        mode=st.session_state.get("sub_mock_mode", "mock_5_100"),
                        total_questions=len(paper),
                        score=total_score,
                        max_score=max_total,
                        time_spent_seconds=st.session_state.get("sub_mock_time_spent", 0),
                        details=grading_details,
                        username=cur_user,
                    )
                    st.session_state.sub_mock_saved = True
                    st.success("🎉 บันทึกผลสอบอัตนัยลงฐานข้อมูลเรียบร้อยแล้ว! (รองรับ Export/Import JSON ในหน้าแดชบอร์ด)")
                    st.rerun()
            else:
                st.success("✅ บันทึกผลสอบรอบนี้ลงฐานข้อมูลแล้ว")
        with g2:
            if st.button("🔄 กลับหน้าหลักสอบอัตนัย / เริ่มชุดใหม่", use_container_width=True, key="btn_back_sub_lobby"):
                st.session_state.sub_mock_state = "lobby"
                st.rerun()


# ==============================================================================
# 5. MAIN PRACTICE VIEW RENDERER (8 Categories x 10 Questions = 80 Questions)
# ==============================================================================

def render_subjective_view(allowed_cat_ids=None, section_title=None, section_subtitle=None):
    all_questions = load_subjective_questions()

    visible_categories = (
        [c for c in SUBJECTIVE_CATEGORIES if c["id"] in allowed_cat_ids]
        if allowed_cat_ids
        else SUBJECTIVE_CATEGORIES
    )
    visible_cat_ids = [c["id"] for c in visible_categories]
    scoped_questions = [q for q in all_questions if q["category_id"] in visible_cat_ids]

    if "sub_completed_ids" not in st.session_state:
        st.session_state.sub_completed_ids = set()
    if "sub_selected_cat" not in st.session_state or st.session_state.sub_selected_cat not in visible_cat_ids:
        st.session_state.sub_selected_cat = visible_cat_ids[0] if visible_cat_ids else 1
        st.session_state.sub_q_index = 0
    if "sub_q_index" not in st.session_state:
        st.session_state.sub_q_index = 0

    completed_ids = st.session_state.sub_completed_ids
    total_q = len(scoped_questions)
    done_count = sum(1 for q in scoped_questions if q["id"] in completed_ids)

    hero_title = section_title or f"✍️ คลังข้อสอบอัตนัย ภาค ข. ครบ 8 หมวด ({total_q} ข้อ • ภาษา Python)"
    hero_sub = section_subtitle or "ตำแหน่งนักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด — เรียงจากง่ายไปยาก (★ ถึง ★★★) พร้อมจับเวลา ปิด/เปิดเฉลย รัน SQL จริง และพรีวิว Mermaid สด"

    # Top Hero Banner
    st.markdown(f'''
    <div style="background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 50%, #312e81 100%); padding: 22px 26px; border-radius: 16px; color: white; margin-bottom: 18px; border: 1.5px solid #d4af37; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
                <h2 style="margin: 0 0 6px 0; color: #fef08a;">{hero_title}</h2>
                <p style="margin: 0; color: #e2e8f0; font-size: 0.95rem;">{hero_sub}</p>
            </div>
            <div style="background: rgba(212, 175, 55, 0.2); border: 1.5px solid #d4af37; border-radius: 12px; padding: 10px 16px; text-align: center;">
                <div style="font-size: 0.78rem; color: #fde68a;">ความคืบหน้าในส่วนนี้</div>
                <div style="font-size: 1.35rem; font-weight: 800; color: #ffffff;">{done_count} / {total_q} ข้อ</div>
            </div>
        </div>
    </div>
    ''', unsafe_allow_html=True)

    if not all_questions:
        st.error("ไม่พบไฟล์คลังข้อสอบอัตนัย data/oag_subjective_questions.json")
        return

    # Usage Guide (matching study method)
    with st.expander("📖 แนวทางฝึกทำข้อสอบอัตนัยให้ได้คะแนนเต็ม (แนะนำ)", expanded=False):
        st.markdown("""
        - **ปิดเฉลยไว้ก่อน:** ระบบซ่อนส่วนเฉลยไว้เป็นค่าเริ่มต้น ให้ลองเขียนคำตอบ/โค้ดด้วยตัวเองก่อนแล้วค่อยกดเปิดเทียบ
        - **จับเวลาข้อละ 10–15 นาที:** ใช้ตัวจับเวลาด้านบนของแต่ละข้อเพื่อจำลองแรงกดดันห้องสอบจริง
        - **ไล่ระดับ ★ ➔ ★★ ➔ ★★★:** ข้อสอบในแต่ละหมวดเรียงจากพื้นฐานไปจนถึงโจทย์ประยุกต์ระดับสูง
        - **หมวด 5 (SQL):** พิมพ์คำสั่งแล้วกด **▶️ รันทดสอบ SQL** กับฐานข้อมูลจำลอง อสส. เพื่อตรวจผลลัพธ์จริงทันที
        - **หมวด 6–7 (ERD/UML):** พิมพ์โค้ด Mermaid.js แล้วดูแผนภาพ Live Preview ด้านล่างทันที
        """)

    # Category & Difficulty Filter Controls
    col_cat, col_diff = st.columns([2.6, 1.4])
    with col_cat:
        cat_ids = visible_cat_ids
        cat_map = {c["id"]: c for c in visible_categories}

        def fmt_cat(cid):
            c = cat_map[cid]
            cat_qs = [q for q in all_questions if q["category_id"] == cid]
            cat_done = sum(1 for q in cat_qs if q["id"] in completed_ids)
            return f"{c['icon']} {c['short']} ({cat_done}/{len(cat_qs)} ข้อ)"

        selected_cat = st.selectbox(
            "📚 เลือกหมวดข้อสอบอัตนัย:",
            options=cat_ids,
            format_func=fmt_cat,
            index=cat_ids.index(st.session_state.sub_selected_cat) if st.session_state.sub_selected_cat in cat_ids else 0,
            key=f"sub_cat_selectbox_{'_'.join(map(str, cat_ids))}",
        )
        if selected_cat != st.session_state.sub_selected_cat:
            st.session_state.sub_selected_cat = selected_cat
            st.session_state.sub_q_index = 0
            st.rerun()

    with col_diff:
        diff_filter = st.selectbox(
            "⭐ กรองระดับความยาก:",
            options=[0, 1, 2, 3],
            format_func=lambda d: {0: "ทุกระดับ (★ – ★★★)", 1: "★ ง่าย (พื้นฐาน)", 2: "★★ ปานกลาง", 3: "★★★ ยาก (เชิงลึก)"}[d],
            key="sub_diff_filter",
        )

    # Filter questions
    filtered_qs = [
        q for q in all_questions
        if q["category_id"] == selected_cat and (diff_filter == 0 or q["difficulty"] == diff_filter)
    ]

    if not filtered_qs:
        st.info("ไม่มีข้อสอบในตัวกรองที่เลือก")
        return

    if st.session_state.sub_q_index >= len(filtered_qs):
        st.session_state.sub_q_index = 0

    # Question selector + Prev/Next navigation
    nav_c1, nav_c2, nav_c3 = st.columns([0.8, 3.4, 0.8])
    with nav_c1:
        if st.button("⬅️ ข้อก่อนหน้า", use_container_width=True, disabled=(st.session_state.sub_q_index <= 0)):
            st.session_state.sub_q_index -= 1
            st.rerun()
    with nav_c2:
        def fmt_q(idx):
            q_item = filtered_qs[idx]
            done_mark = "✅ " if q_item["id"] in completed_ids else ""
            return f"{done_mark}ข้อ {q_item['number_in_category']}/10 [{q_item['difficulty_stars']}] {q_item['title']}"

        chosen_idx = st.selectbox(
            "เลือกข้อสอบในหมวดนี้:",
            options=range(len(filtered_qs)),
            format_func=fmt_q,
            index=st.session_state.sub_q_index,
            label_visibility="collapsed",
            key=f"sub_q_selector_{selected_cat}_{diff_filter}",
        )
        if chosen_idx != st.session_state.sub_q_index:
            st.session_state.sub_q_index = chosen_idx
            st.rerun()
    with nav_c3:
        if st.button("ข้อถัดไป ➡️", use_container_width=True, disabled=(st.session_state.sub_q_index >= len(filtered_qs) - 1)):
            st.session_state.sub_q_index += 1
            st.rerun()

    q = filtered_qs[st.session_state.sub_q_index]
    qid = q["id"]
    mode = q.get("mode", "python")

    # Question Header Card
    diff_colors = {1: ("#059669", "#d1fae5"), 2: ("#d97706", "#fef3c7"), 3: ("#dc2626", "#fee2e2")}
    d_fg, d_bg = diff_colors.get(q["difficulty"], ("#1e40af", "#dbeafe"))
    mode_labels = {
        "python": "🐍 Python / Algorithm",
        "sql": "💻 SQL Lab (รัน SQLite จริง)",
        "mermaid": "📊 Mermaid Diagram (พรีวิวสด)",
        "security": "🛡️ Code & Security Fix",
        "design": "📐 System & Architecture Design",
    }

    st.markdown(f'''
    <div style="background: #ffffff; border: 1.5px solid #cbd5e1; border-left: 6px solid #1e40af; border-radius: 14px; padding: 18px 22px; margin: 12px 0 14px 0; box-shadow: 0 4px 10px rgba(0,0,0,0.04);">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:10px;">
            <span style="font-size:0.82rem; font-weight:700; color:#475569;">{q['category_name']}</span>
            <div style="display:flex; gap:8px; align-items:center;">
                <span style="background:#eff6ff; color:#1d4ed8; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">{mode_labels.get(mode, mode)}</span>
                <span style="background:{d_bg}; color:{d_fg}; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">ความยาก {q['difficulty_stars']}</span>
                <span style="background:#f1f5f9; color:#334155; padding:3px 10px; border-radius:999px; font-size:0.78rem; font-weight:700;">ID: {qid}</span>
            </div>
        </div>
        <h3 style="margin:0; color:#0f172a; font-size:1.22rem;">ข้อที่ {q['number_in_category']}: {q['title']}</h3>
    </div>
    ''', unsafe_allow_html=True)

    # Client-side Timer (10-15 min)
    render_client_timer(q.get("recommended_minutes", 12), qid)

    # Question Prompt
    st.markdown("#### 📋 โจทย์คำถาม:")
    st.markdown(q["prompt"])

    # Optional Given / Vulnerable Code block
    if q.get("given_code"):
        st.markdown("##### 📄 โค้ดที่โจทย์กำหนด (Given / Vulnerable Code):")
        st.code(q["given_code"], language="python")

    # ==========================================================================
    # MODE-SPECIFIC WORKSPACE
    # ==========================================================================
    if mode == "sql" and q["category_id"] == 5:
        with st.expander("🔍 ดูโครงสร้างตารางและข้อมูลตัวอย่างในฐานข้อมูลจำลอง อสส. (SQLite Schema)", expanded=False):
            sc1, sc2 = st.columns(2)
            with sc1:
                st.markdown("**ตาราง `cases` (สำนวนคดี — 8 แถว):**")
                st.caption("`case_id`, `case_number`, `title`, `charge`, `court_id`, `attorney_id`, `status`, `filing_date`, `lawsuit_amount`")
                st.markdown("**ตาราง `attorneys` (พนักงานอัยการ — 5 แถว):**")
                st.caption("`attorney_id`, `name`, `position`, `department`, `active_status`")
            with sc2:
                st.markdown("**ตาราง `courts` (ศาล — 4 แถว):**")
                st.caption("`court_id`, `court_name`, `court_type`")
                st.markdown("**ตาราง `evidence_items` (พยานหลักฐาน — 6 แถว):**")
                st.caption("`evidence_id`, `case_id`, `item_name`, `item_type`, `storage_location`, `is_digital`")

            sample_conn = create_oag_sample_db()
            tbl_choice = st.radio("ดูข้อมูลตัวอย่างในตาราง:", ["cases", "attorneys", "courts", "evidence_items"], horizontal=True, key=f"tbl_prev_{qid}")
            st.dataframe(pd.read_sql_query(f"SELECT * FROM {tbl_choice}", sample_conn), use_container_width=True)
            sample_conn.close()

        user_answer = st.text_area(
            "✍️ พิมพ์คำสั่ง SQL ของคุณที่นี่:",
            value=st.session_state.get(f"sub_ans_{qid}", q.get("starter_code", "")),
            height=180,
            key=f"sub_input_{qid}",
        )
        st.session_state[f"sub_ans_{qid}"] = user_answer

        if st.button("▶️ รันทดสอบคำสั่ง SQL กับฐานข้อมูลจำลอง อสส.", type="primary", use_container_width=True, key=f"run_sql_{qid}"):
            conn = create_oag_sample_db()
            try:
                user_df, err = run_custom_query(conn, user_answer)
                if err:
                    st.error(f"❌ SQL Syntax / Execution Error: {err}")
                else:
                    sol_df, _ = run_custom_query(conn, q["solution_code"])
                    st.markdown("##### 📊 ผลลัพธ์จากคำสั่ง SQL ของคุณ:")
                    st.dataframe(user_df, use_container_width=True)

                    is_match = False
                    if sol_df is not None and len(user_df) == len(sol_df) and len(user_df.columns) == len(sol_df.columns):
                        try:
                            is_match = (user_df.values.tolist() == sol_df.values.tolist())
                        except Exception:
                            is_match = False

                    if is_match:
                        st.success("🎉 ถูกต้องสมบูรณ์! ผลลัพธ์ตรงตามเฉลยต้นแบบทุกแถวและทุกคอลัมน์")
                    else:
                        st.warning("⚠️ คำสั่ง SQL รันผ่านแล้ว แต่ผลลัพธ์ยังไม่ตรงกับเฉลยต้นแบบ ลองตรวจเงื่อนไข WHERE / JOIN / ORDER BY อีกครั้ง")
                        with st.expander("👀 ดูตารางผลลัพธ์ที่ถูกต้องตามเฉลยต้นแบบ", expanded=False):
                            st.dataframe(sol_df, use_container_width=True)
            finally:
                conn.close()

    elif mode == "mermaid":
        user_answer = st.text_area(
            "✍️ เขียนโค้ด Mermaid.js ของคุณ (แผนภาพจะพรีวิวสดด้านล่างทันที):",
            value=st.session_state.get(f"sub_ans_{qid}", q.get("starter_code", "")),
            height=210,
            key=f"sub_input_{qid}",
        )
        st.session_state[f"sub_ans_{qid}"] = user_answer

        st.markdown("##### 🖼️ ผลการแสดงผลแผนภาพของคุณ (Live Mermaid Preview):")
        render_mermaid_preview(user_answer, height=360)

    elif mode in ("python", "security"):
        user_answer = st.text_area(
            "✍️ พิมพ์โค้ด Python / คำตอบของคุณที่นี่:",
            value=st.session_state.get(f"sub_ans_{qid}", q.get("starter_code", "")),
            height=220,
            key=f"sub_input_{qid}",
        )
        st.session_state[f"sub_ans_{qid}"] = user_answer

        if st.button("🔍 ตรวจสอบไวยากรณ์ Python (AST) & เช็กหลักความปลอดภัย", type="primary", use_container_width=True, key=f"check_py_{qid}"):
            syn_ok, syn_msg = check_python_syntax(user_answer)
            if syn_ok:
                st.success(f"✅ {syn_msg}")
            else:
                st.error(f"❌ {syn_msg}")

            sec_ok, sec_msg = check_security_patterns(qid, user_answer)
            if sec_ok is True:
                st.success(f"🛡️ ผ่านเกณฑ์ความปลอดภัยเบื้องต้น: {sec_msg}")
            elif sec_ok is False:
                st.warning(f"⚠️ ข้อควรปรับปรุงด้านความปลอดภัย: {sec_msg}")

    else:  # design / analytical essay / non-executable SQL
        label_txt = "✍️ พิมพ์คำสั่ง SQL / คำอธิบายของคุณที่นี่:" if mode == "sql" else "✍️ ร่างคำตอบอัตนัยของคุณที่นี่ (จัดหัวข้อเป็นข้อๆ เหมือนในกระดาษคำตอบ):"
        user_answer = st.text_area(
            label_txt,
            value=st.session_state.get(f"sub_ans_{qid}", q.get("starter_code", "")),
            height=220,
            key=f"sub_input_{qid}",
        )
        st.session_state[f"sub_ans_{qid}"] = user_answer

    # ==========================================================================
    # HINT, REVEAL SOLUTION & COMPLETION TRACKER
    # ==========================================================================
    st.write("")
    ctrl1, ctrl2, ctrl3 = st.columns([1.4, 2.0, 1.4])
    with ctrl1:
        show_hint = st.checkbox("💡 เปิดดูคำใบ้ (Hint)", key=f"sub_hint_{qid}")
    with ctrl2:
        show_sol = st.checkbox("🔓 เปิดดูเฉลยต้นแบบ & คำอธิบายละเอียด", key=f"sub_sol_{qid}")
    with ctrl3:
        is_done_now = qid in completed_ids
        mark_done = st.checkbox("✅ ทำข้อนี้เสร็จแล้ว", value=is_done_now, key=f"sub_done_{qid}")
        if mark_done and not is_done_now:
            st.session_state.sub_completed_ids.add(qid)
            st.rerun()
        elif not mark_done and is_done_now:
            st.session_state.sub_completed_ids.discard(qid)
            st.rerun()

    if show_hint:
        st.info(f"💡 **คำใบ้แนวคิด:** {q['hint']}")

    if show_sol:
        st.markdown("---")
        st.markdown("#### ✅ เฉลยต้นแบบ (Model Solution)")
        sol_lang = q.get("solution_code_lang", "python")
        st.code(q["solution_code"], language=sol_lang)

        if sol_lang == "mermaid":
            st.markdown("##### 🖼️ พรีวิวแผนภาพเฉลยต้นแบบ (Model Diagram Preview):")
            render_mermaid_preview(q["solution_code"], height=400)

        if q.get("data_dictionary"):
            st.markdown("##### 📘 ตารางพจนานุกรมข้อมูล (Data Dictionary):")
            st.table(pd.DataFrame(q["data_dictionary"]))

        st.markdown(q["solution_explanation"])

        if q.get("key_points"):
            st.markdown("##### 🎯 เกณฑ์จุดสำคัญที่กรรมการตรวจให้คะแนน (Scoring Checklist):")
            for pt in q["key_points"]:
                st.markdown(f"- ✔️ {pt}")
