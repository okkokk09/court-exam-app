# -*- coding: utf-8 -*-
import os
import re
import streamlit as st

KNOWLEDGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'knowledge_base')

TOPIC_TITLES = {
    '01_oag_org_act_2553.md': '⚖️ 1. พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553',
    '02_oag_civil_service_act_2553.md': '👥 2. พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม',
    '03_cybersecurity_act_2562.md': '🛡️ 3. พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562',
    '04_pdpa_2562.md': '🔒 4. พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA อสส.',
    '05_saraban_2526.md': '📝 5. ระเบียบสำนักนายกรัฐมนตรี ว่าด้วยงานสารบรรณ พ.ศ. 2526 และที่แก้ไขเพิ่มเติม',
    '06_procurement_2560.md': '💼 6. ระเบียบกระทรวงการคลังว่าด้วยการจัดซื้อจัดจ้างและการบริหารพัสดุภาครัฐ พ.ศ. 2560',
    '07_oag_policy_strategy.md': '🏛️ 7. นโยบายอัยการสูงสุด วิสัยทัศน์ พันธกิจ โครงสร้าง ยุทธศาสตร์ และแผนปฏิบัติราชการ',
}

# แมปไฟล์คลังกฎหมายทั้ง 7 ฉบับเข้ากับหมวดข้อสอบปรนัย อสส. (exam_config.OAG_9_CATEGORIES)
FILE_TO_OAG_CAT_ID = {
    '01_oag_org_act_2553.md': 'cat1_oag_org',
    '02_oag_civil_service_act_2553.md': 'cat2_oag_service',
    '03_cybersecurity_act_2562.md': 'cat3_cybersecurity',
    '04_pdpa_2562.md': 'cat4_pdpa',
    '05_saraban_2526.md': 'cat5_saraban',
    '06_procurement_2560.md': 'cat6_procurement',
    '07_oag_policy_strategy.md': 'cat7_oag_policy',
}


def load_markdown_files():
    if not os.path.exists(KNOWLEDGE_DIR):
        os.makedirs(KNOWLEDGE_DIR, exist_ok=True)
    files = sorted([f for f in os.listdir(KNOWLEDGE_DIR) if f.endswith('.md')])
    docs = {}
    for f in files:
        full_path = os.path.join(KNOWLEDGE_DIR, f)
        try:
            with open(full_path, 'r', encoding='utf-8') as fp:
                docs[f] = fp.read()
        except Exception:
            pass
    return docs


def extract_highlight_blocks(md_text: str, include_alerts: bool = True) -> list[str]:
    """
    ดึงเฉพาะบล็อกจุดจำและจุดหลอกข้อสอบจากไฟล์ Markdown:
    - บล็อกที่ขึ้นต้นด้วย `> 💡` (รองรับหลายบรรทัดที่ขึ้นต้นด้วย `>` ต่อเนื่อง)
    - และ (ถ้า include_alerts=True) บล็อกจุดหลอกเดิม `> [!WARNING]` / `> [!TIP]`
    """
    blocks = []
    lines = (md_text or "").splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].lstrip()
        is_bulb = stripped.startswith("> 💡")
        is_alert = include_alerts and (
            stripped.startswith("> [!WARNING]") or stripped.startswith("> [!TIP]")
        )
        if is_bulb or is_alert:
            buf = [lines[i]]
            i += 1
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                buf.append(lines[i])
                i += 1
            blocks.append("\n".join(buf))
        else:
            i += 1
    return blocks


def filter_markdown_by_keyword(md_text: str, keyword: str) -> tuple[str, int]:
    """
    กรองเฉพาะย่อหน้า/บล็อกในเอกสารที่มีคำค้นหา (ไม่แยกตัวพิมพ์เล็ก-ใหญ่)
    พร้อมไฮไลต์คำที่พบด้วยแท็ก <mark> และคืนค่า (filtered_markdown, match_count)
    """
    kw = (keyword or "").strip()
    if not kw:
        return md_text, 0

    pattern = re.compile(re.escape(kw), re.IGNORECASE)
    chunks = re.split(r"\n\s*\n", md_text or "")
    matched_chunks = []
    total_matches = 0
    last_heading = None

    for chunk in chunks:
        s = chunk.strip()
        if not s:
            continue
        if s.startswith("#"):
            last_heading = chunk
            if pattern.search(chunk):
                total_matches += len(pattern.findall(chunk))
                matched_chunks.append(pattern.sub(lambda m: f"<mark style='background:#fef08a; padding:1px 3px; border-radius:3px;'>{m.group(0)}</mark>", chunk))
                last_heading = None
            continue
        if pattern.search(chunk):
            if last_heading:
                matched_chunks.append(last_heading)
                last_heading = None
            total_matches += len(pattern.findall(chunk))
            matched_chunks.append(pattern.sub(lambda m: f"<mark style='background:#fef08a; padding:1px 3px; border-radius:3px;'>{m.group(0)}</mark>", chunk))

    return "\n\n".join(matched_chunks), total_matches


def style_knowledge_markdown(content: str) -> str:
    """แปลงบล็อก `> 💡` และ GitHub Alerts (`> [!WARNING]`, `[!TIP]`, `[!NOTE]`) ให้แสดงเป็นกล่องสวยงาม"""
    styled = content or ""

    # 1. Style `> 💡 ...` blocks (single or multi-line blockquote)
    def _replace_bulb(match):
        raw_lines = match.group(0).splitlines()
        cleaned = [re.sub(r"^\s*>\s?", "", ln) for ln in raw_lines]
        body = "<br>".join(cleaned)
        return (
            '<div style="background: rgba(245, 158, 11, 0.14); border-left: 5px solid #d97706; '
            'padding: 13px 16px; border-radius: 6px 10px 10px 6px; margin: 14px 0; color: #78350f;">'
            f'{body}</div>'
        )

    styled = re.sub(
        r"(?m)^[ \t]*>[ \t]*💡.*(?:\n[ \t]*>.*)*",
        _replace_bulb,
        styled,
    )

    # 2. Style GitHub Alerts
    styled = re.sub(
        r'> \[!WARNING\]\s*\n> (.*?)(?=\n\n|\n[^\>]|$)',
        r'<div style="background: rgba(239, 68, 68, 0.12); border-left: 4px solid #ef4444; padding: 12px 16px; border-radius: 4px 8px 8px 4px; margin: 14px 0;"><strong>⚠️ จุดหลอกยอดฮิต:</strong><br>\1</div>',
        styled,
        flags=re.DOTALL,
    )
    styled = re.sub(
        r'> \[!TIP\]\s*\n> (.*?)(?=\n\n|\n[^\>]|$)',
        r'<div style="background: rgba(16, 185, 129, 0.12); border-left: 4px solid #10b981; padding: 12px 16px; border-radius: 4px 8px 8px 4px; margin: 14px 0;"><strong>💡 ข้อสังเกต / เทคนิคจำ:</strong><br>\1</div>',
        styled,
        flags=re.DOTALL,
    )
    styled = re.sub(
        r'> \[!NOTE\]\s*\n> (.*?)(?=\n\n|\n[^\>]|$)',
        r'<div style="background: rgba(59, 130, 246, 0.12); border-left: 4px solid #3b82f6; padding: 12px 16px; border-radius: 4px 8px 8px 4px; margin: 14px 0;"><strong>ℹ️ ข้อมูลเพิ่มเติม:</strong><br>\1</div>',
        styled,
        flags=re.DOTALL,
    )
    return styled


def render_knowledge_view():
    st.markdown('''
    <div style="background: linear-gradient(135deg, #14532d 0%, #166534 50%, #15803d 100%); padding: 24px 28px; border-radius: 16px; color: white; margin-bottom: 20px; border: 1.5px solid #4ade80;">
        <h2 style="margin: 0 0 8px 0; color: #ffffff;">📚 คลังตัวบทกฎหมาย & จุดจำ (ครบทุกมาตรา 7 หมวด)</h2>
        <p style="margin: 0; color: #dcfce7; font-size: 0.98rem;">
            อ่านตัวบท พ.ร.บ. ระเบียบ และนโยบายสำนักงานอัยการสูงสุด ค้นหาเลขมาตราได้ทันที พร้อมโหมดกรองเฉพาะ "จุดจำ & จุดหลอกข้อสอบ"
        </p>
    </div>
    ''', unsafe_allow_html=True)

    docs = load_markdown_files()
    if not docs:
        st.warning("⚠️ ยังไม่พบไฟล์เนื้อหาในโฟลเดอร์ knowledge_base/")
        return

    c1, c2 = st.columns([2.4, 1.6])
    with c1:
        file_options = list(docs.keys())
        selected_file = st.selectbox(
            "📂 เลือกฉบับกฎหมาย / เนื้อหาที่ต้องการอ่าน (7 หมวดหลัก):",
            options=file_options,
            format_func=lambda x: TOPIC_TITLES.get(x, x),
            key="knowledge_file_selector",
        )
    with c2:
        search_kw = st.text_input(
            "🔍 ค้นหาเลขมาตราหรือคำสำคัญในฉบับนี้:",
            placeholder="เช่น มาตรา 14, 72 ชั่วโมง, เฉพาะเจาะจง, CII...",
            key="knowledge_search_input",
        )

    highlights_only = st.toggle(
        "💡 แสดงเฉพาะจุดจำ & จุดหลอกข้อสอบ (กรองบล็อก `> 💡` และจุดหลอกสำคัญ)",
        value=False,
        key="knowledge_highlights_only_toggle",
    )

    st.write("---")

    content = docs.get(selected_file, "")

    # 1. Apply highlights-only filter if toggled
    if highlights_only:
        blocks = extract_highlight_blocks(content, include_alerts=True)
        if not blocks:
            st.info("ยังไม่พบบล็อกจุดจำ (`> 💡`) ในเอกสารฉบับนี้")
            display_md = ""
        else:
            st.success(f"💡 กำลังแสดงเฉพาะจุดจำ & จุดหลอกข้อสอบในฉบับนี้ทั้งหมด **{len(blocks)} ประเด็น**")
            display_md = "\n\n".join(blocks)
    else:
        display_md = content

    # 2. Apply keyword search within current document (and report cross-doc matches)
    if search_kw.strip():
        kw = search_kw.strip()
        filtered_md, match_cnt = filter_markdown_by_keyword(display_md, kw)
        if match_cnt > 0:
            st.info(f"🔎 พบคำว่า **'{kw}'** จำนวน **{match_cnt} แห่ง** ในฉบับนี้")
            display_md = filtered_md
        else:
            other_hits = [
                TOPIC_TITLES.get(fn, fn)
                for fn, txt in docs.items()
                if fn != selected_file and kw.lower() in txt.lower()
            ]
            if other_hits:
                st.warning(f"❌ ไม่พบ '{kw}' ในฉบับนี้ แต่พบในฉบับอื่น: " + " | ".join(other_hits))
            else:
                st.warning(f"❌ ไม่พบคำว่า '{kw}' ในคลังกฎหมาย")
            display_md = ""

    # 3. Render styled markdown
    if display_md:
        st.markdown(style_knowledge_markdown(display_md), unsafe_allow_html=True)

    # 4. Shortcut button to jump directly to MCQ practice for this law category
    st.write("---")
    target_cat_id = FILE_TO_OAG_CAT_ID.get(selected_file)
    if target_cat_id:
        col_info, col_btn = st.columns([2.2, 1.3])
        with col_info:
            st.markdown(f"**พร้อมทดสอบความแม่นยำในหัวข้อนี้แล้วหรือยัง?**  \nฝึกทำข้อสอบปรนัยเฉพาะหมวด: *{TOPIC_TITLES.get(selected_file, selected_file)}*")
        with col_btn:
            if st.button("🎯 ไปทำข้อสอบหมวดนี้ทันที", type="primary", use_container_width=True, key=f"btn_jump_quiz_{selected_file}"):
                st.session_state.pending_practice_cat_id = target_cat_id
                st.session_state.app_mode = "exam"
                st.session_state.current_page = "practice"
                nav_pages = st.session_state.get("_nav_pages", {})
                st.switch_page(nav_pages.get("exam", "pages/2_exam.py"))

    st.caption("💡 แหล่งข้อมูลจัดทำเพื่อเตรียมสอบตำแหน่งนักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด (สามารถวางตัวบทเต็มจากกฤษฎีกาลงในไฟล์ `knowledge_base/` ได้ทันที)")
