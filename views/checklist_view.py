# -*- coding: utf-8 -*-
from collections import OrderedDict
import streamlit as st
import db


def _group_by_category(items: list[dict]) -> OrderedDict:
    grouped = OrderedDict()
    for item in items:
        cat = item["category"]
        grouped.setdefault(cat, []).append(item)
    return grouped


def _render_part_section(all_part_items: list[dict], filter_status: str, search_query: str, cur_user: str, tab_prefix: str):
    """เรนเดอร์รายการเช็คลิสต์ภายในแต่ละแท็บ จัดกลุ่มตามหมวดวิชาด้วย st.expander"""
    grouped_all = _group_by_category(all_part_items)
    q_lower = (search_query or "").strip().lower()

    shown_any = False

    for cat_idx, (cat_name, cat_items) in enumerate(grouped_all.items()):
        total_in_cat = len(cat_items)
        done_in_cat = sum(1 for x in cat_items if x["is_completed"])

        # Filter items within this category
        filtered_items = []
        for item in cat_items:
            is_done = bool(item["is_completed"])
            if filter_status == "ยังไม่เริ่มอ่าน" and is_done:
                continue
            if filter_status == "อ่านจบแล้ว" and not is_done:
                continue
            if q_lower:
                haystack = f"{item['category']} {item['topic']} {item.get('note', '')}".lower()
                if q_lower not in haystack:
                    continue
            filtered_items.append(item)

        if not filtered_items:
            continue

        shown_any = True
        pct_cat = round((done_in_cat / total_in_cat) * 100) if total_in_cat else 0
        cat_badge = "✅" if done_in_cat == total_in_cat and total_in_cat > 0 else ("🔥" if done_in_cat > 0 else "📌")
        expander_label = f"{cat_badge} {cat_name} ({done_in_cat}/{total_in_cat}) — {pct_cat}%"

        # Expand automatically when searching or when it's the first category
        auto_expand = bool(q_lower) or (cat_idx == 0)
        with st.expander(expander_label, expanded=auto_expand):
            st.progress(done_in_cat / total_in_cat if total_in_cat else 0.0)

            for item in filtered_items:
                item_id = item["id"]
                is_done = bool(item["is_completed"])
                cur_note = item.get("note") or ""
                updated_at = item.get("updated_at") or ""

                # Row layout: Checkbox + Topic on left, Note input + Save button on right
                c_chk, c_note, c_btn = st.columns([2.6, 1.8, 0.7])

                with c_chk:
                    display_topic = f"~~{item['topic']}~~" if is_done else item["topic"]
                    new_checked = st.checkbox(
                        display_topic,
                        value=is_done,
                        key=f"chk_{tab_prefix}_{item_id}",
                    )
                    if new_checked != is_done:
                        db.update_study_checklist_item(
                            item_id=item_id,
                            is_completed=new_checked,
                            username=cur_user,
                        )
                        st.rerun()
                    if is_done or cur_note:
                        meta_parts = []
                        if is_done:
                            meta_parts.append("✅ อ่านจบแล้ว")
                        if cur_note:
                            meta_parts.append("📝 มีโน้ตจุดเน้น")
                        if updated_at:
                            meta_parts.append(f"อัปเดต: {updated_at}")
                        st.caption(" • ".join(meta_parts))

                with c_note:
                    note_val = st.text_input(
                        "โน้ตจุดเน้น",
                        value=cur_note,
                        placeholder="จดจุดเน้น / เลขมาตรา / สูตรสำคัญ...",
                        key=f"note_{tab_prefix}_{item_id}",
                        label_visibility="collapsed",
                    )

                with c_btn:
                    if st.button("💾 บันทึก", key=f"save_{tab_prefix}_{item_id}", use_container_width=True):
                        db.update_study_checklist_item(
                            item_id=item_id,
                            note=note_val.strip(),
                            username=cur_user,
                        )
                        st.toast(f"บันทึกโน้ตหัวข้อ {item_id} เรียบร้อยแล้ว", icon="✅")
                        st.rerun()

                st.markdown("<hr style='margin: 6px 0 10px 0; border: none; border-top: 1px dashed #e2e8f0;'>", unsafe_allow_html=True)

    if not shown_any:
        st.info("ไม่พบหัวข้อที่ตรงกับเงื่อนไขตัวกรองหรือคำค้นหา ลองเปลี่ยนตัวกรองเป็น 'ทั้งหมด' หรือล้างคำค้นหาครับ")


def render_checklist_view():
    """หน้า 📋 เช็คลิสต์เตรียมสอบ (Study Tracker) ภาค ข. 200 คะแนน"""
    cur_user = st.session_state.get("current_user", "เฟิส")

    # Ensure checklist is seeded and fetch data
    all_items = db.get_study_checklist(username=cur_user)
    summary = db.get_study_checklist_summary(username=cur_user)

    obj_items = [i for i in all_items if i["part"] == "objective"]
    sub_items = [i for i in all_items if i["part"] == "subjective"]

    # Hero Banner
    st.markdown(f'''
    <div style="background: linear-gradient(135deg, #0f172a 0%, #0f766e 55%, #0d9488 100%); padding: 22px 26px; border-radius: 16px; color: white; margin-bottom: 20px; border: 1.5px solid #5eead4; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.25);">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
                <h2 style="margin: 0 0 6px 0; color: #ffffff;">📋 เช็คลิสต์เตรียมสอบ (Study Tracker — ภาค ข. 200 คะแนน)</h2>
                <p style="margin: 0; color: #ccfbf1; font-size: 0.96rem;">
                    ติดตามความคืบหน้าการอ่านหนังสือและจดโน้ตจุดเน้นครบทั้ง {summary['total_all']} หัวข้อ (ปรนัย {summary['total_objective']} หัวข้อ + อัตนัย {summary['total_subjective']} หัวข้อ) — บันทึกอัตโนมัติลง SQLite
                </p>
            </div>
            <div style="background: rgba(255, 255, 255, 0.14); border: 1.5px solid #99f6e4; border-radius: 12px; padding: 10px 18px; text-align: center;">
                <div style="font-size: 0.78rem; color: #ccfbf1;">ความพร้อมรวม</div>
                <div style="font-size: 1.45rem; font-weight: 900; color: #ffffff;">{summary['pct_all']}%</div>
            </div>
        </div>
    </div>
    ''', unsafe_allow_html=True)

    # 1. Top Overview Dashboard (st.metric + st.progress)
    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric(
            label="🎯 ความคืบหน้ารวมทั้งหมด",
            value=f"{summary['pct_all']}%",
            delta=f"{summary['done_all']} / {summary['total_all']} หัวข้อ",
        )
        st.progress(summary["done_all"] / summary["total_all"] if summary["total_all"] else 0.0)
    with m2:
        st.metric(
            label="📘 พาร์ทปรนัย (100 คะแนน)",
            value=f"{summary['pct_objective']}%",
            delta=f"{summary['done_objective']} / {summary['total_objective']} หัวข้อ",
        )
        st.progress(summary["done_objective"] / summary["total_objective"] if summary["total_objective"] else 0.0)
    with m3:
        st.metric(
            label="✍️ พาร์ทอัตนัย (100 คะแนน)",
            value=f"{summary['pct_subjective']}%",
            delta=f"{summary['done_subjective']} / {summary['total_subjective']} หัวข้อ",
        )
        st.progress(summary["done_subjective"] / summary["total_subjective"] if summary["total_subjective"] else 0.0)

    st.write("")

    # 2. Filter & Search Controls
    f1, f2 = st.columns([1.4, 2.6])
    with f1:
        filter_status = st.radio(
            "🔎 กรองสถานะการอ่าน:",
            options=["ทั้งหมด", "ยังไม่เริ่มอ่าน", "อ่านจบแล้ว"],
            horizontal=True,
            key="study_checklist_status_filter",
        )
    with f2:
        search_query = st.text_input(
            "🔍 ค้นหาคำสำคัญ (ชื่อหมวด / หัวข้อ / โน้ตที่จดไว้):",
            value="",
            placeholder="เช่น PDPA, SQL Injection, Normalization, มาตรา 21, 72 ชั่วโมง...",
            key="study_checklist_search_input",
        )

    st.write("")

    # 3. Main 2 Tabs (Objective 100 pts / Subjective 100 pts)
    tab_obj, tab_sub = st.tabs([
        f"📘 ข้อเขียนแบบปรนัย (100 คะแนน) — {summary['done_objective']}/{summary['total_objective']}",
        f"✍️ ข้อเขียนแบบอัตนัย (100 คะแนน) — {summary['done_subjective']}/{summary['total_subjective']}",
    ])

    with tab_obj:
        _render_part_section(obj_items, filter_status, search_query, cur_user, tab_prefix="obj")

    with tab_sub:
        _render_part_section(sub_items, filter_status, search_query, cur_user, tab_prefix="sub")

    st.caption("💡 ข้อมูลการติ๊กสถานะและโน้ตทั้งหมดจะถูกสำรองรวมอยู่ในไฟล์ Export/Import JSON ในหน้า '📊 แดชบอร์ดสถิติ & กู้คืนข้อมูล' โดยอัตโนมัติ")
