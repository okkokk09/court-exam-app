# -*- coding: utf-8 -*-
import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'exam_data.db')
# คลังข้อสอบกฎหมาย: สำนักงานอัยการสูงสุด (ข้อสอบศาลยุติธรรมเดิมถูกย้ายไปเก็บที่ data/archive/)
QUESTIONS_JSON_PATH = os.path.join(os.path.dirname(__file__), 'data', 'oag_law_questions.json')
LAW_ID_PREFIX = 'OAG'
COMPUTER_JSON_PATH = os.path.join(os.path.dirname(__file__), 'data', 'computer_questions.json')

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Questions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS questions (
        id TEXT PRIMARY KEY,
        subject TEXT DEFAULT 'law',
        category TEXT,
        topic TEXT,
        question TEXT,
        options_json TEXT,
        answer_index INTEGER,
        explanation TEXT,
        law_ref TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Check if subject column exists, if not add it
    try:
        cursor.execute("ALTER TABLE questions ADD COLUMN subject TEXT DEFAULT 'law'")
        conn.commit()
    except Exception:
        pass
    
    # 2. Exam sessions history with username column
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS exam_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT DEFAULT 'เฟิส',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        subject TEXT DEFAULT 'law',
        mode TEXT,
        category TEXT,
        total_questions INTEGER,
        score INTEGER,
        percentage REAL,
        time_spent_seconds INTEGER,
        answers_json TEXT
    )
    ''')
    
    try:
        cursor.execute("ALTER TABLE exam_sessions ADD COLUMN subject TEXT DEFAULT 'law'")
        conn.commit()
    except Exception:
        pass
        
    try:
        cursor.execute("ALTER TABLE exam_sessions ADD COLUMN username TEXT DEFAULT 'เฟิส'")
        conn.commit()
    except Exception:
        pass
    
    # 3. Question statistics with (username, question_id) composite primary key
    cursor.execute("PRAGMA table_info(question_stats)")
    q_stats_cols = [r['name'] for r in cursor.fetchall()]
    if not q_stats_cols:
        cursor.execute('''
        CREATE TABLE question_stats (
            question_id TEXT,
            username TEXT DEFAULT 'เฟิส',
            times_answered INTEGER DEFAULT 0,
            times_correct INTEGER DEFAULT 0,
            times_wrong INTEGER DEFAULT 0,
            wrong_options_json TEXT DEFAULT '{}',
            last_answered_at TIMESTAMP,
            last_result INTEGER,
            mastery_level INTEGER DEFAULT 0,
            PRIMARY KEY (username, question_id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )
        ''')
        conn.commit()
    elif 'username' not in q_stats_cols:
        cursor.execute('''
        CREATE TABLE question_stats_new (
            question_id TEXT,
            username TEXT DEFAULT 'เฟิส',
            times_answered INTEGER DEFAULT 0,
            times_correct INTEGER DEFAULT 0,
            times_wrong INTEGER DEFAULT 0,
            wrong_options_json TEXT DEFAULT '{}',
            last_answered_at TIMESTAMP,
            last_result INTEGER,
            mastery_level INTEGER DEFAULT 0,
            PRIMARY KEY (username, question_id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )
        ''')
        cursor.execute('''
        INSERT INTO question_stats_new (question_id, username, times_answered, times_correct, times_wrong, wrong_options_json, last_answered_at, last_result, mastery_level)
        SELECT question_id, 'เฟิส', times_answered, times_correct, times_wrong, wrong_options_json, last_answered_at, last_result, mastery_level
        FROM question_stats
        ''')
        cursor.execute("DROP TABLE question_stats")
        cursor.execute("ALTER TABLE question_stats_new RENAME TO question_stats")
        conn.commit()
    
    # 4. Bookmarks table with (username, question_id) composite primary key
    cursor.execute("PRAGMA table_info(user_bookmarks)")
    bm_cols = [r['name'] for r in cursor.fetchall()]
    if not bm_cols:
        cursor.execute('''
        CREATE TABLE user_bookmarks (
            question_id TEXT,
            username TEXT DEFAULT 'เฟิส',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            note TEXT,
            PRIMARY KEY (username, question_id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )
        ''')
        conn.commit()
    elif 'username' not in bm_cols:
        cursor.execute('''
        CREATE TABLE user_bookmarks_new (
            question_id TEXT,
            username TEXT DEFAULT 'เฟิส',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            note TEXT,
            PRIMARY KEY (username, question_id),
            FOREIGN KEY (question_id) REFERENCES questions (id)
        )
        ''')
        cursor.execute('''
        INSERT INTO user_bookmarks_new (question_id, username, created_at, note)
        SELECT question_id, 'เฟิส', created_at, note
        FROM user_bookmarks
        ''')
        cursor.execute("DROP TABLE user_bookmarks")
        cursor.execute("ALTER TABLE user_bookmarks_new RENAME TO user_bookmarks")
        conn.commit()
    
    # 5. Subjective exam sessions table (อัตนัย 100 คะแนน)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS subjective_exam_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT DEFAULT 'เฟิส',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        mode TEXT DEFAULT 'mock_5_100',
        total_questions INTEGER DEFAULT 5,
        score REAL DEFAULT 0.0,
        max_score REAL DEFAULT 100.0,
        percentage REAL DEFAULT 0.0,
        time_spent_seconds INTEGER DEFAULT 0,
        details_json TEXT DEFAULT '[]'
    )
    ''')

    # 6. Study checklist table (เช็คลิสต์เตรียมสอบ ภาค ข. 200 คะแนน)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS study_checklist (
        id TEXT,
        username TEXT DEFAULT 'เฟิส',
        part TEXT NOT NULL,
        category TEXT NOT NULL,
        topic TEXT NOT NULL,
        sort_order INTEGER DEFAULT 0,
        is_completed INTEGER DEFAULT 0,
        note TEXT DEFAULT '',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (username, id)
    )
    ''')

    # 7. Subjective practice attempts (คลังฝึกทำข้อสอบอัตนัยรายข้อ ภาค ข.)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS subjective_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT DEFAULT 'เฟิส',
        question_id TEXT NOT NULL,
        answer_text TEXT DEFAULT '',
        time_spent_seconds INTEGER DEFAULT 0,
        self_status TEXT CHECK (self_status IN ('mastered', 'needs_review')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_subj_attempts_user_q ON subjective_attempts (username, question_id)')

    # Migrate legacy 'User 1' -> 'เฟิส' and 'User 2' -> 'ก้อง'
    try:
        cursor.execute("UPDATE exam_sessions SET username = 'เฟิส' WHERE username = 'User 1'")
        cursor.execute("UPDATE exam_sessions SET username = 'ก้อง' WHERE username = 'User 2'")
        cursor.execute("UPDATE question_stats SET username = 'เฟิส' WHERE username = 'User 1'")
        cursor.execute("UPDATE question_stats SET username = 'ก้อง' WHERE username = 'User 2'")
        cursor.execute("UPDATE user_bookmarks SET username = 'เฟิส' WHERE username = 'User 1'")
        cursor.execute("UPDATE user_bookmarks SET username = 'ก้อง' WHERE username = 'User 2'")
    except Exception:
        pass
    
    conn.commit()
    conn.close()
    
    # Seed and sync questions from JSON + seed study checklist
    seed_questions_if_empty()
    seed_study_checklist_if_empty(username='เฟิส')

def purge_legacy_court_questions(cursor):
    '''ลบข้อสอบกฎหมายศาลยุติธรรมเดิม (รหัส Q001...) และสถิติ/บุ๊กมาร์กที่ผูกกับข้อเหล่านั้นออกจากฐานข้อมูล'''
    legacy = "SELECT id FROM questions WHERE subject = 'law' AND id LIKE 'Q%' AND id NOT LIKE 'OAG%'"
    cursor.execute(f"DELETE FROM question_stats WHERE question_id IN ({legacy})")
    cursor.execute(f"DELETE FROM user_bookmarks WHERE question_id IN ({legacy})")
    cursor.execute("DELETE FROM questions WHERE subject = 'law' AND id LIKE 'Q%' AND id NOT LIKE 'OAG%'")

def seed_questions_if_empty():
    conn = get_connection()
    cursor = conn.cursor()
    
    purge_legacy_court_questions(cursor)
    conn.commit()
    
    # Sync Law Questions (สำนักงานอัยการสูงสุด)
    if os.path.exists(QUESTIONS_JSON_PATH):
        with open(QUESTIONS_JSON_PATH, 'r', encoding='utf-8') as f:
            items = json.load(f)
            
        for item in items:
            cursor.execute('''
            INSERT OR REPLACE INTO questions (id, subject, category, topic, question, options_json, answer_index, explanation, law_ref)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item['id'],
                'law',
                item.get('category', 'ทั่วไป'),
                item.get('topic', ''),
                item['question'],
                json.dumps(item['options'], ensure_ascii=False),
                item['answer_index'],
                item.get('explanation', ''),
                item.get('law_ref', '')
            ))
        conn.commit()
        
    # Sync Computer Questions
    if os.path.exists(COMPUTER_JSON_PATH):
        with open(COMPUTER_JSON_PATH, 'r', encoding='utf-8') as f:
            items = json.load(f)
            
        for item in items:
            cursor.execute('''
            INSERT OR REPLACE INTO questions (id, subject, category, topic, question, options_json, answer_index, explanation, law_ref)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item['id'],
                'computer',
                item.get('category', 'คอมพิวเตอร์ทั่วไป'),
                item.get('topic', ''),
                item['question'],
                json.dumps(item['options'], ensure_ascii=False),
                item['answer_index'],
                item.get('explanation', ''),
                item.get('law_ref', '')
            ))
        conn.commit()
        
    conn.close()

def get_all_questions(category=None, subject=None):
    conn = get_connection()
    cursor = conn.cursor()
    
    conditions = []
    params = []
    
    if subject:
        conditions.append("(subject = ? OR (subject IS NULL AND ? = 'law'))")
        params.extend([subject, subject])
    if category and category != 'ทั้งหมด':
        conditions.append("category = ?")
        params.append(category)
        
    where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
    cursor.execute(f'SELECT * FROM questions {where_clause} ORDER BY id', tuple(params))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        result.append({
            'id': r['id'],
            'subject': r['subject'] or 'law',
            'category': r['category'],
            'topic': r['topic'],
            'question': r['question'],
            'options': json.loads(r['options_json']),
            'answer_index': r['answer_index'],
            'explanation': r['explanation'],
            'law_ref': r['law_ref']
        })
    return result

def get_random_questions(count=50, category=None, subject=None):
    conn = get_connection()
    cursor = conn.cursor()
    
    conditions = []
    params = []
    
    if subject:
        conditions.append("(subject = ? OR (subject IS NULL AND ? = 'law'))")
        params.extend([subject, subject])
    if category and category != 'ทั้งหมด':
        conditions.append("category = ?")
        params.append(category)
        
    where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
    params.append(count)
    
    cursor.execute(f'SELECT * FROM questions {where_clause} ORDER BY RANDOM() LIMIT ?', tuple(params))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        result.append({
            'id': r['id'],
            'subject': r['subject'] or 'law',
            'category': r['category'],
            'topic': r['topic'],
            'question': r['question'],
            'options': json.loads(r['options_json']),
            'answer_index': r['answer_index'],
            'explanation': r['explanation'],
            'law_ref': r['law_ref']
        })
    return result

def get_full_simulation_questions(law_count=30, computer_count=70):
    '''
    Retrieves exactly law_count questions from 'law' and computer_count questions from 'computer',
    returns a combined list of 100 questions.
    '''
    law_qs = get_random_questions(count=law_count, subject='law')
    com_qs = get_random_questions(count=computer_count, subject='computer')
    return law_qs + com_qs

def get_mistake_questions(limit=50, filter_type='all_mistakes', subject=None, username='เฟิส'):
    '''
    filter_type options:
    - 'all_mistakes': Any question with times_wrong > 0
    - 'frequent_mistakes': Questions sorted by highest times_wrong
    - 'recent_mistakes': Questions where last_result == 0
    - 'unmastered': Questions with times_wrong > times_correct
    '''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    
    query = '''
    SELECT q.*, s.times_answered, s.times_correct, s.times_wrong, s.wrong_options_json, s.last_result, s.mastery_level
    FROM questions q
    JOIN question_stats s ON q.id = s.question_id
    WHERE s.times_wrong > 0 AND (s.username = ? OR (s.username IS NULL AND ? = 'เฟิส'))
    '''
    params = [user, user]
    if subject:
        query += " AND (q.subject = ? OR (q.subject IS NULL AND ? = 'law'))"
        params.extend([subject, subject])
    
    if filter_type == 'frequent_mistakes':
        query += ' ORDER BY s.times_wrong DESC, s.times_answered DESC LIMIT ?'
    elif filter_type == 'recent_mistakes':
        query += ' AND s.last_result = 0 ORDER BY s.last_answered_at DESC LIMIT ?'
    elif filter_type == 'unmastered':
        query += ' AND (s.times_wrong >= s.times_correct OR s.mastery_level < 2) ORDER BY s.times_wrong DESC LIMIT ?'
    else:
        query += ' ORDER BY s.times_wrong DESC, q.id ASC LIMIT ?'
        
    params.append(limit)
    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for r in rows:
        result.append({
            'id': r['id'],
            'subject': r['subject'] or 'law',
            'category': r['category'],
            'topic': r['topic'],
            'question': r['question'],
            'options': json.loads(r['options_json']),
            'answer_index': r['answer_index'],
            'explanation': r['explanation'],
            'law_ref': r['law_ref'],
            'times_answered': r['times_answered'],
            'times_correct': r['times_correct'],
            'times_wrong': r['times_wrong'],
            'last_result': r['last_result'],
            'mastery_level': r['mastery_level']
        })
    return result

def get_all_categories(subject=None):
    conn = get_connection()
    cursor = conn.cursor()
    if subject:
        cursor.execute('''
        SELECT category, COUNT(*) as count 
        FROM questions 
        WHERE subject = ? OR (subject IS NULL AND ? = 'law')
        GROUP BY category 
        ORDER BY count DESC
        ''', (subject, subject))
    else:
        cursor.execute('SELECT category, COUNT(*) as count FROM questions GROUP BY category ORDER BY count DESC')
    rows = cursor.fetchall()
    conn.close()
    return [(r['category'], r['count']) for r in rows]

def record_answer(question_id, selected_index, is_correct, clear_mistake_on_correct=False, username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Get existing stats for (username, question_id)
    cursor.execute('''
    SELECT * FROM question_stats 
    WHERE question_id = ? AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ''', (question_id, user, user))
    row = cursor.fetchone()
    
    if row:
        times_answered = row['times_answered'] + 1
        times_correct = row['times_correct'] + (1 if is_correct else 0)
        if is_correct and clear_mistake_on_correct:
            times_wrong = 0 # Mistake successfully repaired and cleared!
        else:
            times_wrong = row['times_wrong'] + (0 if is_correct else 1)
        
        wrong_opts = json.loads(row['wrong_options_json'] or '{}')
        if not is_correct and selected_index is not None:
            k = str(selected_index)
            wrong_opts[k] = wrong_opts.get(k, 0) + 1
            
        # Update mastery level
        # 0: new, 1: practiced, 2: progressing, 3: mastered
        if times_correct >= 3 and times_wrong == 0:
            mastery = 3
        elif is_correct and (times_correct > times_wrong or times_wrong == 0):
            mastery = 2
        elif is_correct:
            mastery = 1
        else:
            mastery = 0
            
        cursor.execute('''
        UPDATE question_stats
        SET times_answered = ?, times_correct = ?, times_wrong = ?,
            wrong_options_json = ?, last_answered_at = ?, last_result = ?, mastery_level = ?, username = ?
        WHERE question_id = ? AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
        ''', (times_answered, times_correct, times_wrong, json.dumps(wrong_opts), now, 1 if is_correct else 0, mastery, user, question_id, user, user))
    else:
        wrong_opts = {}
        if not is_correct and selected_index is not None:
            wrong_opts[str(selected_index)] = 1
        mastery = 1 if is_correct else 0
        times_wrong = 0 if is_correct else 1
        
        cursor.execute('''
        INSERT INTO question_stats (question_id, username, times_answered, times_correct, times_wrong, wrong_options_json, last_answered_at, last_result, mastery_level)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (question_id, user, 1, 1 if is_correct else 0, times_wrong, json.dumps(wrong_opts), now, 1 if is_correct else 0, mastery))
        
    conn.commit()
    conn.close()

def clear_question_mistake(question_id, username='เฟิส'):
    '''Clears mistake record for a specific question so it no longer appears in Mistake Bank'''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    UPDATE question_stats
    SET times_wrong = 0, last_result = 1, mastery_level = MAX(mastery_level, 2)
    WHERE question_id = ? AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ''', (question_id, user, user))
    conn.commit()
    conn.close()

def save_exam_session(mode, category, total_q, score, time_spent_seconds, answers_detail, subject='law', username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    
    percentage = (score / total_q * 100.0) if total_q > 0 else 0.0
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    cursor.execute('''
    INSERT INTO exam_sessions (username, created_at, subject, mode, category, total_questions, score, percentage, time_spent_seconds, answers_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user, now, subject, mode, category, total_q, score, round(percentage, 2), time_spent_seconds, json.dumps(answers_detail, ensure_ascii=False)))
    
    session_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # Also record individual question stats for this user
    for qid, detail in answers_detail.items():
        record_answer(qid, detail.get('selected'), detail.get('is_correct', False), username=user)
        
    return session_id

def get_exam_history(limit=20, subject=None, mode=None, username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    conditions = ["(username = ? OR (username IS NULL AND ? = 'เฟิส'))"]
    params = [user, user]
    
    if mode:
        conditions.append("mode = ?")
        params.append(mode)
    if subject:
        conditions.append("(subject = ? OR (subject IS NULL AND ? = 'law'))")
        params.extend([subject, subject])
        
    where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
    params.append(limit)
    cursor.execute(f'SELECT * FROM exam_sessions {where_clause} ORDER BY created_at DESC LIMIT ?', tuple(params))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_full_simulation_stats(username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Total questions in bank (global)
    cursor.execute('SELECT COUNT(*) as count FROM questions')
    total_bank = cursor.fetchone()['count']
    
    # 2. Full simulation sessions for this user
    cursor.execute('''
    SELECT 
        COUNT(*) as total_exams,
        AVG(percentage) as avg_score,
        MAX(score * 2) as max_points,
        AVG(score * 2) as avg_points,
        MAX(score) as max_score,
        SUM(CASE WHEN (score * 2) >= 120 THEN 1 ELSE 0 END) as passed_count,
        SUM(CASE WHEN (score * 2) >= 170 THEN 1 ELSE 0 END) as top10_count
    FROM exam_sessions
    WHERE (mode = 'full_simulation' OR total_questions = 100)
      AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ''', (user, user))
    stat_row = cursor.fetchone()
    total_exams = stat_row['total_exams'] or 0
    avg_score = round(stat_row['avg_score'] or 0.0, 1)
    max_points = stat_row['max_points'] or 0
    avg_points = round(stat_row['avg_points'] or 0.0, 1)
    passed_count = stat_row['passed_count'] or 0
    top10_count = stat_row['top10_count'] or 0
    
    # 3. Latest session
    cursor.execute('''
    SELECT * FROM exam_sessions
    WHERE (mode = 'full_simulation' OR total_questions = 100)
      AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ORDER BY created_at DESC LIMIT 1
    ''', (user, user))
    latest_row = cursor.fetchone()
    latest_session = dict(latest_row) if latest_row else None
    
    # 4. Recent sessions
    cursor.execute('''
    SELECT * FROM exam_sessions
    WHERE (mode = 'full_simulation' OR total_questions = 100)
      AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ORDER BY created_at DESC LIMIT 10
    ''', (user, user))
    recent_rows = cursor.fetchall()
    recent_sessions = [dict(r) for r in recent_rows]
    
    # 5. Mistakes and Practiced for this user
    cursor.execute('''
    SELECT 
        COUNT(*) as practiced_count,
        SUM(CASE WHEN times_wrong > 0 THEN 1 ELSE 0 END) as mistake_count,
        SUM(CASE WHEN mastery_level >= 2 THEN 1 ELSE 0 END) as mastered_count,
        SUM(times_answered) as total_answers,
        SUM(times_correct) as total_correct
    FROM question_stats
    WHERE (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ''', (user, user))
    q_stat = cursor.fetchone()
    practiced_count = q_stat['practiced_count'] or 0
    mistake_count = q_stat['mistake_count'] or 0
    mastered_count = q_stat['mastered_count'] or 0
    total_answers = q_stat['total_answers'] or 0
    total_correct = q_stat['total_correct'] or 0
    overall_accuracy = round((total_correct / total_answers * 100.0), 1) if total_answers > 0 else 0.0
    
    conn.close()
    
    return {
        'total_bank_questions': total_bank,
        'total_exams': total_exams,
        'avg_score': avg_score,
        'max_points': max_points,
        'avg_points': avg_points,
        'passed_count': passed_count,
        'top10_count': top10_count,
        'latest_session': latest_session,
        'recent_sessions': recent_sessions,
        'practiced_count': practiced_count,
        'mistake_count': mistake_count,
        'mastered_count': mastered_count,
        'overall_accuracy': overall_accuracy
    }

def get_dashboard_stats(subject=None, username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Total questions in bank
    if subject:
        cursor.execute('SELECT COUNT(*) as count FROM questions WHERE subject = ? OR (subject IS NULL AND ? = "law")', (subject, subject))
    else:
        cursor.execute('SELECT COUNT(*) as count FROM questions')
    total_bank_questions = cursor.fetchone()['count']
    
    # 2. Total exams taken (strictly filtered by subject and user)
    if subject:
        cursor.execute('''
        SELECT COUNT(*) as count, AVG(percentage) as avg_score, MAX(score) as max_score 
        FROM exam_sessions 
        WHERE mode = "simulation" AND (subject = ? OR (subject IS NULL AND ? = "law"))
          AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
        ''', (subject, subject, user, user))
    else:
        cursor.execute('''
        SELECT COUNT(*) as count, AVG(percentage) as avg_score, MAX(score) as max_score 
        FROM exam_sessions 
        WHERE mode = "simulation" AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
        ''', (user, user))
    exam_stat = cursor.fetchone()
    total_exams = exam_stat['count'] or 0
    avg_score = round(exam_stat['avg_score'] or 0.0, 1)
    
    # 3. Questions practiced & Mistakes for this user
    if subject:
        cursor.execute('''
        SELECT 
            COUNT(s.question_id) as practiced_count,
            SUM(CASE WHEN s.times_wrong > 0 THEN 1 ELSE 0 END) as mistake_count,
            SUM(CASE WHEN s.mastery_level >= 2 THEN 1 ELSE 0 END) as mastered_count,
            SUM(s.times_answered) as total_answers,
            SUM(s.times_correct) as total_correct
        FROM question_stats s
        JOIN questions q ON s.question_id = q.id
        WHERE (q.subject = ? OR (q.subject IS NULL AND ? = 'law'))
          AND (s.username = ? OR (s.username IS NULL AND ? = 'เฟิส'))
        ''', (subject, subject, user, user))
    else:
        cursor.execute('''
        SELECT 
            COUNT(*) as practiced_count,
            SUM(CASE WHEN times_wrong > 0 THEN 1 ELSE 0 END) as mistake_count,
            SUM(CASE WHEN mastery_level >= 2 THEN 1 ELSE 0 END) as mastered_count,
            SUM(times_answered) as total_answers,
            SUM(times_correct) as total_correct
        FROM question_stats
        WHERE (username = ? OR (username IS NULL AND ? = 'เฟิส'))
        ''', (user, user))
    stat_row = cursor.fetchone()
    practiced_count = stat_row['practiced_count'] or 0
    mistake_count = stat_row['mistake_count'] or 0
    mastered_count = stat_row['mastered_count'] or 0
    total_answers = stat_row['total_answers'] or 0
    total_correct = stat_row['total_correct'] or 0
    overall_accuracy = round((total_correct / total_answers * 100.0), 1) if total_answers > 0 else 0.0
    
    # 4. Performance by category for this user
    if subject:
        cursor.execute('''
        SELECT 
            q.category,
            COUNT(DISTINCT q.id) as total_in_cat,
            COUNT(s.question_id) as practiced_in_cat,
            COALESCE(SUM(s.times_answered), 0) as total_ans,
            COALESCE(SUM(s.times_correct), 0) as total_cor,
            COALESCE(SUM(s.times_wrong), 0) as total_wrg
        FROM questions q
        LEFT JOIN question_stats s ON q.id = s.question_id AND (s.username = ? OR (s.username IS NULL AND ? = 'เฟิส'))
        WHERE q.subject = ? OR (q.subject IS NULL AND ? = 'law')
        GROUP BY q.category
        ORDER BY total_in_cat DESC
        ''', (user, user, subject, subject))
    else:
        cursor.execute('''
        SELECT 
            q.category,
            COUNT(DISTINCT q.id) as total_in_cat,
            COUNT(s.question_id) as practiced_in_cat,
            COALESCE(SUM(s.times_answered), 0) as total_ans,
            COALESCE(SUM(s.times_correct), 0) as total_cor,
            COALESCE(SUM(s.times_wrong), 0) as total_wrg
        FROM questions q
        LEFT JOIN question_stats s ON q.id = s.question_id AND (s.username = ? OR (s.username IS NULL AND ? = 'เฟิส'))
        GROUP BY q.category
        ORDER BY total_in_cat DESC
        ''', (user, user))
    category_stats = []
    for r in cursor.fetchall():
        total_ans = r['total_ans']
        total_cor = r['total_cor']
        acc = round((total_cor / total_ans * 100.0), 1) if total_ans > 0 else 0.0
        category_stats.append({
            'category': r['category'],
            'total_in_cat': r['total_in_cat'],
            'practiced_in_cat': r['practiced_in_cat'],
            'accuracy': acc,
            'total_wrong': r['total_wrg']
        })
        
    # 5. Top 10 most missed questions for this user
    if subject:
        cursor.execute('''
        SELECT q.id, q.category, q.topic, q.question, q.law_ref, s.times_wrong, s.times_answered
        FROM questions q
        JOIN question_stats s ON q.id = s.question_id
        WHERE s.times_wrong > 0 AND (q.subject = ? OR (q.subject IS NULL AND ? = 'law'))
          AND (s.username = ? OR (s.username IS NULL AND ? = 'เฟิส'))
        ORDER BY s.times_wrong DESC, s.times_answered DESC
        LIMIT 10
        ''', (subject, subject, user, user))
    else:
        cursor.execute('''
        SELECT q.id, q.category, q.topic, q.question, q.law_ref, s.times_wrong, s.times_answered
        FROM questions q
        JOIN question_stats s ON q.id = s.question_id
        WHERE s.times_wrong > 0 AND (s.username = ? OR (s.username IS NULL AND ? = 'เฟิส'))
        ORDER BY s.times_wrong DESC, s.times_answered DESC
        LIMIT 10
        ''', (user, user))
    top_mistakes = [dict(r) for r in cursor.fetchall()]
    
    conn.close()
    
    return {
        'total_bank_questions': total_bank_questions,
        'total_exams': total_exams,
        'avg_score': avg_score,
        'practiced_count': practiced_count,
        'mistake_count': mistake_count,
        'mastered_count': mastered_count,
        'overall_accuracy': overall_accuracy,
        'category_stats': category_stats,
        'top_mistakes': top_mistakes
    }

def toggle_bookmark(question_id, note='', username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT * FROM user_bookmarks 
    WHERE question_id = ? AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ''', (question_id, user, user))
    if cursor.fetchone():
        cursor.execute('''
        DELETE FROM user_bookmarks 
        WHERE question_id = ? AND (username = ? OR (username IS NULL AND ? = 'เฟิส'))
        ''', (question_id, user, user))
        is_bookmarked = False
    else:
        cursor.execute('INSERT INTO user_bookmarks (question_id, username, note) VALUES (?, ?, ?)', (question_id, user, note))
        is_bookmarked = True
    conn.commit()
    conn.close()
    return is_bookmarked

def get_all_bookmarks(username='เฟิส'):
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT question_id FROM user_bookmarks 
    WHERE (username = ? OR (username IS NULL AND ? = 'เฟิส'))
    ''', (user, user))
    rows = cursor.fetchall()
    conn.close()
    return set([r['question_id'] for r in rows])

def add_custom_question(category, topic, question, options, answer_index, explanation, law_ref, subject='law'):
    conn = get_connection()
    cursor = conn.cursor()
    
    prefix = 'COM' if subject == 'computer' else LAW_ID_PREFIX
    cursor.execute('SELECT id FROM questions WHERE id LIKE ?', (f"{prefix}%",))
    nums = [int(r['id'][len(prefix):]) for r in cursor.fetchall() if r['id'][len(prefix):].isdigit()]
    count = (max(nums) if nums else 0) + 1
    new_id = f"{prefix}{count:03d}"
    
    cursor.execute('''
    INSERT INTO questions (id, subject, category, topic, question, options_json, answer_index, explanation, law_ref)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (new_id, subject, category, topic, question, json.dumps(options, ensure_ascii=False), answer_index, explanation, law_ref))
    
    conn.commit()
    conn.close()
    return new_id

# ==============================================================================
# STUDY CHECKLIST SEED DATA (78 Topics: 50 Objective + 28 Subjective)
# ==============================================================================
STUDY_CHECKLIST_SEED = [
    # === พาร์ทที่ 1: ข้อเขียนแบบปรนัย (100 คะแนน) ===
    ("MCQ_01_01", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "บททั่วไป: ผู้รักษาการ (อสส.) และหลักเกณฑ์การออกประกาศ/ระเบียบ (ม.1–6)"),
    ("MCQ_01_02", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "องค์ประกอบขององค์กรอัยการ (ก.อ., อสส., พนักงานอัยการอื่น) และสถานะนิติบุคคลของ อส. (ม.7–8)"),
    ("MCQ_01_03", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "ตำแหน่งพนักงานอัยการ 17 ตำแหน่ง + อัยการอาวุโส และกระบวนการแต่งตั้ง/พ้นจากตำแหน่ง อสส. (ม.9–10)"),
    ("MCQ_01_04", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "อำนาจหน้าที่และเขตอำนาจในการดำเนินคดีของ อสส., รอง อสส., อธิบดีอัยการภาค และอัยการอื่น (ม.11–15)"),
    ("MCQ_01_05", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "อำนาจเรียกบุคคลมาให้ถ้อยคำและข้อยกเว้น (ม.16)"),
    ("MCQ_01_06", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "ความเป็นอิสระในการสั่งคดี การคุ้มครองดุลพินิจ และการสั่งไม่ฟ้องคดีที่กระทบประโยชน์สาธารณะ (ม.21–22)"),
    ("MCQ_01_07", "objective", "หมวดที่ 1: พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553", "อำนาจหน้าที่ของสำนักงานอัยการสูงสุด 10 ข้อ และการตรวจสอบบัญชีโดย สตง. (ม.23–27)"),

    ("MCQ_02_01", "objective", "หมวดที่ 2: พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม", "ประเภทข้าราชการฝ่ายอัยการ (ข้าราชการอัยการ vs ข้าราชการธุรการ)"),
    ("MCQ_02_02", "objective", "หมวดที่ 2: พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม", "องค์ประกอบ อำนาจหน้าที่ วาระ และมติของคณะกรรมการอัยการ (ก.อ.)"),
    ("MCQ_02_03", "objective", "หมวดที่ 2: พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม", "คุณสมบัติทั่วไปและลักษณะต้องห้ามของข้าราชการธุรการ (ม.91) + เงื่อนไขการขอยกเว้น (มติ ก.อ. 4 ใน 5)"),
    ("MCQ_02_04", "objective", "หมวดที่ 2: พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม", "การบรรจุ แต่งตั้ง ทดลองปฏิบัติหน้าที่ราชการ การเลื่อนขั้นเงินเดือน และการออกจากราชการ"),
    ("MCQ_02_05", "objective", "หมวดที่ 2: พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม", "วินัยและการรักษาวินัย (วินัยร้ายแรง vs ไม่ร้ายแรง), การสอบสวนทางวินัย, โทษทางวินัย 5 สถาน"),
    ("MCQ_02_06", "objective", "หมวดที่ 2: พ.ร.บ.ระเบียบข้าราชการฝ่ายอัยการ พ.ศ. 2553 และที่แก้ไขเพิ่มเติม", "การอุทธรณ์และการร้องทุกข์ (ระยะเวลาและองค์กรผู้พิจารณา)"),

    ("MCQ_03_01", "objective", "หมวดที่ 3: พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562", "โครงสร้างและอำนาจหน้าที่ของคณะกรรมการ (กมช., กกม., สกมช.)"),
    ("MCQ_03_02", "objective", "หมวดที่ 3: พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562", "หน่วยงานโครงสร้างพื้นฐานสำคัญทางสารสนเทศ (CII) 7 ด้านหลัก และหน้าที่ของหน่วยงาน CII"),
    ("MCQ_03_03", "objective", "หมวดที่ 3: พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562", "ระดับของภัยคุกคามทางไซเบอร์ 3 ระดับ (ไม่ร้ายแรง, ร้ายแรง, วิกฤต) และผู้มีอำนาจสั่งการในแต่ละระดับ"),
    ("MCQ_03_04", "objective", "หมวดที่ 3: พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562", "การรับมือและมาตรการป้องกัน/แก้ไขภัยคุกคามทางไซเบอร์ (การเข้าถึงข้อมูล, การยึด/อายัดคอมพิวเตอร์, คำสั่งศาล)"),
    ("MCQ_03_05", "objective", "หมวดที่ 3: พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562", "บทกำหนดโทษทางอาญาและทางปกครอง (การฝ่าฝืนคำสั่ง, การเปิดเผยข้อมูลที่ล่วงรู้จากการปฏิบัติหน้าที่)"),

    ("MCQ_04_01", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "นิยามสำคัญ: ข้อมูลส่วนบุคคล, ข้อมูลอ่อนไหว (Sensitive Data - ม.26), ผู้ควบคุม/ผู้ประมวลผลข้อมูล"),
    ("MCQ_04_02", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "ฐานทางกฎหมายในการประมวลผลข้อมูล (Lawful Basis) 6 ฐาน + ความยินยอม (Consent - ม.19)"),
    ("MCQ_04_03", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "สิทธิของเจ้าของข้อมูลส่วนบุคคล 8 ประการ (แจ้งให้ทราบ, เข้าถึง, โอนย้าย, คัดค้าน, ลบ/ทำลาย, ระงับใช้, แก้ไข, ร้องเรียน)"),
    ("MCQ_04_04", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "หน้าที่ของผู้ควบคุมข้อมูลส่วนบุคคล, การบันทึกรายการ (ROPA), การแจ้งเหตุละเมิดภายใน 72 ชั่วโมง"),
    ("MCQ_04_05", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "เจ้าหน้าที่คุ้มครองข้อมูลส่วนบุคคล (DPO) กรณีที่หน่วยงานรัฐต้องแต่งตั้ง"),
    ("MCQ_04_06", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "ความรับผิดทางแพ่ง (ค่าสินไหมทดแทนเชิงลงโทษไม่เกิน 2 เท่า), โทษอาญา และโทษปรับทางปกครอง"),
    ("MCQ_04_07", "objective", "หมวดที่ 4: พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และนโยบาย PDPA ของ อส.", "นโยบายและแนวปฏิบัติการคุ้มครองข้อมูลส่วนบุคคลของสำนักงานอัยการสูงสุด"),

    ("MCQ_05_01", "objective", "หมวดที่ 5: ระเบียบสำนักนายกรัฐมนตรี ว่าด้วยงานสารบรรณ พ.ศ. 2526 และที่แก้ไขเพิ่มเติม", "ชนิดของหนังสือราชการ 6 ชนิด (ภายนอก, ภายใน, ประทับตรา, สั่งการ, ประชาสัมพันธ์, หลักฐาน)"),
    ("MCQ_05_02", "objective", "หมวดที่ 5: ระเบียบสำนักนายกรัฐมนตรี ว่าด้วยงานสารบรรณ พ.ศ. 2526 และที่แก้ไขเพิ่มเติม", "ชั้นความเร็ว 3 ระดับ (ด่วนที่สุด, ด่วนมาก, ด่วน) และชั้นความลับ (ลับที่สุด, ลับมาก, ลับ)"),
    ("MCQ_05_03", "objective", "หมวดที่ 5: ระเบียบสำนักนายกรัฐมนตรี ว่าด้วยงานสารบรรณ พ.ศ. 2526 และที่แก้ไขเพิ่มเติม", "การรับ-ส่งหนังสือ, ทะเบียนหนังสือรับ/ส่ง, การลงเลขรับ, การเกษียนหนังสือ"),
    ("MCQ_05_04", "objective", "หมวดที่ 5: ระเบียบสำนักนายกรัฐมนตรี ว่าด้วยงานสารบรรณ พ.ศ. 2526 และที่แก้ไขเพิ่มเติม", "การเก็บรักษา อายุการเก็บหนังสือ (ปกติไม่น้อยกว่า 10 ปี), การยืม และการทำลายหนังสือราชการ"),
    ("MCQ_05_05", "objective", "หมวดที่ 5: ระเบียบสำนักนายกรัฐมนตรี ว่าด้วยงานสารบรรณ พ.ศ. 2526 และที่แก้ไขเพิ่มเติม", "งานสารบรรณอิเล็กทรอนิกส์ (ฉบับที่ 4 พ.ศ. 2564): ระบบสารบรรณอิเล็กทรอนิกส์, ลายมือชื่ออิเล็กทรอนิกส์, ไปรษณีย์อิเล็กทรอนิกส์"),

    ("MCQ_06_01", "objective", "หมวดที่ 6: ระเบียบกระทรวงการคลังว่าด้วยการจัดซื้อจัดจ้างฯ พ.ศ. 2560", "วิธีการจัดซื้อจัดจ้าง 3 วิธี (ประกาศเชิญชวนทั่วไป, คัดเลือก, เฉพาะเจาะจง) และวงเงินแต่ละวิธี"),
    ("MCQ_06_02", "objective", "หมวดที่ 6: ระเบียบกระทรวงการคลังว่าด้วยการจัดซื้อจัดจ้างฯ พ.ศ. 2560", "การจัดทำแผนการจัดซื้อจัดจ้างประจำปี และการจัดทำร่างขอบเขตของงาน (TOR) / คุณลักษณะเฉพาะ"),
    ("MCQ_06_03", "objective", "หมวดที่ 6: ระเบียบกระทรวงการคลังว่าด้วยการจัดซื้อจัดจ้างฯ พ.ศ. 2560", "องค์ประกอบ หน้าที่ และองค์ประชุมของคณะกรรมการซื้อหรือจ้าง (พิจารณาผล, ตรวจรับพัสดุ, กำหนดราคากลาง)"),
    ("MCQ_06_04", "objective", "หมวดที่ 6: ระเบียบกระทรวงการคลังว่าด้วยการจัดซื้อจัดจ้างฯ พ.ศ. 2560", "การทำสัญญา, หลักประกันการเสนอราคา, หลักประกันสัญญา (ร้อยละ 5), ค่าปรับรายวัน (ร้อยละ 0.01 - 0.20)"),
    ("MCQ_06_05", "objective", "หมวดที่ 6: ระเบียบกระทรวงการคลังว่าด้วยการจัดซื้อจัดจ้างฯ พ.ศ. 2560", "การตรวจรับพัสดุ, การบริหารสัญญา, การแก้ไขสัญญา, การบอกเลิกสัญญา และการทิ้งงาน"),

    ("MCQ_07_01", "objective", "หมวดที่ 7: นโยบายอัยการสูงสุด โครงสร้าง ยุทธศาสตร์ และแผนปฏิบัติราชการ", "นโยบายการบริหารงานของอัยการสูงสุดคนปัจจุบัน"),
    ("MCQ_07_02", "objective", "หมวดที่ 7: นโยบายอัยการสูงสุด โครงสร้าง ยุทธศาสตร์ และแผนปฏิบัติราชการ", "วิสัยทัศน์ พันธกิจ ค่านิยม และยุทธศาสตร์ของสำนักงานอัยการสูงสุด"),
    ("MCQ_07_03", "objective", "หมวดที่ 7: นโยบายอัยการสูงสุด โครงสร้าง ยุทธศาสตร์ และแผนปฏิบัติราชการ", "โครงสร้างการแบ่งส่วนราชการภายใน (ส่วนกลาง และสำนักงานอัยการภาค 1–9)"),
    ("MCQ_07_04", "objective", "หมวดที่ 7: นโยบายอัยการสูงสุด โครงสร้าง ยุทธศาสตร์ และแผนปฏิบัติราชการ", "อำนาจหน้าที่และภารกิจหลักของสำนักงานอัยการสูงสุด (งานคดี, งานคุ้มครองสิทธิฯ, งานที่ปรึกษากฎหมาย)"),
    ("MCQ_07_05", "objective", "หมวดที่ 7: นโยบายอัยการสูงสุด โครงสร้าง ยุทธศาสตร์ และแผนปฏิบัติราชการ", "แผนปฏิบัติราชการและแผนพัฒนาดิจิทัลของสำนักงานอัยการสูงสุด"),

    ("MCQ_08_01", "objective", "หมวดที่ 8: ความรู้ในการเขียนคำสั่งให้เครื่องคอมพิวเตอร์ทำงาน", "โครงสร้างข้อมูล (Data Structures): Array, Linked List, Stack, Queue, Tree, Hash Table, Graph"),
    ("MCQ_08_02", "objective", "หมวดที่ 8: ความรู้ในการเขียนคำสั่งให้เครื่องคอมพิวเตอร์ทำงาน", "อัลกอริทึมพื้นฐาน (Sorting, Searching, Recursion, Big-O Notation)"),
    ("MCQ_08_03", "objective", "หมวดที่ 8: ความรู้ในการเขียนคำสั่งให้เครื่องคอมพิวเตอร์ทำงาน", "หลักการเขียนโปรแกรมเชิงโครงสร้าง และเชิงวัตถุ (OOP: Encapsulation, Inheritance, Polymorphism, Abstraction)"),
    ("MCQ_08_04", "objective", "หมวดที่ 8: ความรู้ในการเขียนคำสั่งให้เครื่องคอมพิวเตอร์ทำงาน", "การทำงานของ Compiler, Interpreter, ตัวแปร, ชนิดข้อมูล, Pointer/Reference, Exception Handling"),

    ("MCQ_09_01", "objective", "หมวดที่ 9: ความรู้ด้านระบบงานคอมพิวเตอร์", "สถาปัตยกรรมคอมพิวเตอร์, ฮาร์ดแวร์, ระบบปฏิบัติการ (Windows Server, Linux), Virtualization & Container (Docker)"),
    ("MCQ_09_02", "objective", "หมวดที่ 9: ความรู้ด้านระบบงานคอมพิวเตอร์", "ระบบเครือข่ายคอมพิวเตอร์: OSI Model 7 Layers, TCP/IP, Subnetting (IPv4/IPv6), Routing, Switching, VLAN, VPN"),
    ("MCQ_09_03", "objective", "หมวดที่ 9: ความรู้ด้านระบบงานคอมพิวเตอร์", "โปรโตคอลสำคัญ: HTTP/HTTPS, DNS, DHCP, SMTP, SSH, SFTP, SNMP"),
    ("MCQ_09_04", "objective", "หมวดที่ 9: ความรู้ด้านระบบงานคอมพิวเตอร์", "Cloud Computing (IaaS, PaaS, SaaS, Public/Private/Hybrid Cloud) และระบบสำรองข้อมูล (Backup & DR: RPO/RTO)"),
    ("MCQ_09_05", "objective", "หมวดที่ 9: ความรู้ด้านระบบงานคอมพิวเตอร์", "ความมั่นคงปลอดภัยระบบเครือข่าย (Firewall, IDS/IPS, WAF, Zero Trust, Cryptography, SSL/TLS, PKI)"),
    ("MCQ_09_06", "objective", "หมวดที่ 9: ความรู้ด้านระบบงานคอมพิวเตอร์", "หลักเกณฑ์ราคากลางและคุณลักษณะพื้นฐานครุภัณฑ์คอมพิวเตอร์ (MDES) สำหรับเขียน TOR"),

    # === พาร์ทที่ 2: ข้อเขียนแบบอัตนัย (100 คะแนน) ===
    ("SUB_01_01", "subjective", "หมวดที่ 1: หลักการเขียนโปรแกรมและการพัฒนาโปรแกรมประยุกต์", "การเขียน Flowchart (สัญลักษณ์มาตรฐาน) และ Pseudocode จากโจทย์ปัญหา"),
    ("SUB_01_02", "subjective", "หมวดที่ 1: หลักการเขียนโปรแกรมและการพัฒนาโปรแกรมประยุกต์", "การเขียนโค้ดด้วยมือ (Python / JavaScript): การจัดการ String, List/Dict, Loop, Function, File I/O"),
    ("SUB_01_03", "subjective", "หมวดที่ 1: หลักการเขียนโปรแกรมและการพัฒนาโปรแกรมประยุกต์", "สถาปัตยกรรม Web Application (Client-Server, MVC/MVT, Stateless vs Stateful)"),
    ("SUB_01_04", "subjective", "หมวดที่ 1: หลักการเขียนโปรแกรมและการพัฒนาโปรแกรมประยุกต์", "การออกแบบและใช้งาน RESTful API (HTTP Methods, Status Codes, JSON, JWT Authentication)"),
    ("SUB_01_05", "subjective", "หมวดที่ 1: หลักการเขียนโปรแกรมและการพัฒนาโปรแกรมประยุกต์", "โครงสร้างการทำงานของ Framework (Django/Flask และ React/Vue.js)"),

    ("SUB_02_01", "subjective", "หมวดที่ 2: ภาษาจัดการฐานข้อมูลและ DBMS", "คำสั่ง SQL DDL (CREATE, ALTER, DROP, Constraints: PK, FK, UNIQUE, NOT NULL, CHECK)"),
    ("SUB_02_02", "subjective", "หมวดที่ 2: ภาษาจัดการฐานข้อมูลและ DBMS", "คำสั่ง SQL DML (SELECT, INSERT, UPDATE, DELETE)"),
    ("SUB_02_03", "subjective", "หมวดที่ 2: ภาษาจัดการฐานข้อมูลและ DBMS", "การเชื่อมตาราง (INNER JOIN, LEFT JOIN, RIGHT JOIN, FULL JOIN, SELF JOIN)"),
    ("SUB_02_04", "subjective", "หมวดที่ 2: ภาษาจัดการฐานข้อมูลและ DBMS", "การจัดกลุ่มและฟังก์ชัน (GROUP BY, HAVING, COUNT, SUM, AVG, MIN, MAX, CASE WHEN)"),
    ("SUB_02_05", "subjective", "หมวดที่ 2: ภาษาจัดการฐานข้อมูลและ DBMS", "Subquery, CTE (WITH), View, Index (B-Tree vs Hash) และ Stored Procedure / Trigger"),
    ("SUB_02_06", "subjective", "หมวดที่ 2: ภาษาจัดการฐานข้อมูลและ DBMS", "Transaction Management & ACID Properties (COMMIT, ROLLBACK, Isolation Levels, Deadlock)"),

    ("SUB_03_01", "subjective", "หมวดที่ 3: การออกแบบและบริหารจัดการฐานข้อมูล", "การวิเคราะห์ Business Rules เพื่อหา Entities, Attributes และ Relationships"),
    ("SUB_03_02", "subjective", "หมวดที่ 3: การออกแบบและบริหารจัดการฐานข้อมูล", "การวาด ER-Diagram (Chen Notation / Crow's Foot Notation) ระบุ PK, FK และ Cardinality (1:1, 1:N, M:N)"),
    ("SUB_03_03", "subjective", "หมวดที่ 3: การออกแบบและบริหารจัดการฐานข้อมูล", "การแตกความสัมพันธ์ M:N เป็น Associative Entity (ตารางเชื่อม)"),
    ("SUB_03_04", "subjective", "หมวดที่ 3: การออกแบบและบริหารจัดการฐานข้อมูล", "การทำ Normalization (1NF, 2NF, 3NF) เพื่อลดความซ้ำซ้อนและแก้ Anomaly"),
    ("SUB_03_05", "subjective", "หมวดที่ 3: การออกแบบและบริหารจัดการฐานข้อมูล", "การจัดทำ Data Dictionary (ชื่อฟิลด์, Data Type, Size, Key, Constraint, คำอธิบาย)"),

    ("SUB_04_01", "subjective", "หมวดที่ 4: การวิเคราะห์และออกแบบระบบสารสนเทศ (SA)", "วงจรชีวิตการพัฒนาระบบ (SDLC): Waterfall, Agile/Scrum, Spiral, Iterative"),
    ("SUB_04_02", "subjective", "หมวดที่ 4: การวิเคราะห์และออกแบบระบบสารสนเทศ (SA)", "การวิเคราะห์ความต้องการ (Functional vs Non-Functional Requirements)"),
    ("SUB_04_03", "subjective", "หมวดที่ 4: การวิเคราะห์และออกแบบระบบสารสนเทศ (SA)", "การเขียน Data Flow Diagram (DFD): Context Diagram (Level 0) และ Level 1"),
    ("SUB_04_04", "subjective", "หมวดที่ 4: การวิเคราะห์และออกแบบระบบสารสนเทศ (SA)", "การเขียน Use Case Diagram (Actor, Use Case, Include, Extend) และ Use Case Specification"),
    ("SUB_04_05", "subjective", "หมวดที่ 4: การวิเคราะห์และออกแบบระบบสารสนเทศ (SA)", "การออกแบบ Sequence Diagram และ Activity Diagram เบื้องต้น"),

    ("SUB_05_01", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "ระดับการทดสอบระบบ: Unit Testing, Integration Testing, System Testing, UAT"),
    ("SUB_05_02", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "เทคนิคการทดสอบ: Black-box Testing (Equivalence Partitioning, Boundary Value) vs White-box Testing"),
    ("SUB_05_03", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "ประเภทการบำรุงรักษาระบบ (Maintenance): Corrective, Adaptive, Perfective, Preventive"),
    ("SUB_05_04", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "การปรับปรุงประสิทธิภาพระบบ (Performance Tuning): Query Optimization, Indexing, Caching, Load Balancing"),
    ("SUB_05_05", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "การป้องกันช่องโหว่ SQL Injection (Parameterized Query / Prepared Statement)"),
    ("SUB_05_06", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "การป้องกันช่องโหว่ Cross-Site Scripting / XSS (Input Validation และ Output Encoding)"),
    ("SUB_05_07", "subjective", "หมวดที่ 5: การทดสอบ การบำรุงรักษา และความมั่นคงปลอดภัยในการพัฒนาระบบ", "การป้องกันช่องโหว่ CSRF, Broken Authentication และ Sensitive Data Exposure (bcrypt/Argon2)"),
]

def seed_study_checklist_if_empty(username='เฟิส'):
    '''Seed หัวข้อเช็คลิสต์เตรียมสอบ 78 หัวข้อลงตาราง study_checklist อัตโนมัติเมื่อตารางของผู้ใช้ยังว่าง'''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as cnt FROM study_checklist WHERE username = ?', (user,))
    row = cursor.fetchone()
    if row and row['cnt'] == 0:
        now_iso = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        for idx, (item_id, part, category, topic) in enumerate(STUDY_CHECKLIST_SEED, start=1):
            cursor.execute('''
            INSERT OR IGNORE INTO study_checklist (id, username, part, category, topic, sort_order, is_completed, note, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, '', ?)
            ''', (item_id, user, part, category, topic, idx, now_iso))
        conn.commit()
    conn.close()

def get_study_checklist(username='เฟิส'):
    '''ดึงรายการเช็คลิสต์เตรียมสอบทั้งหมดของผู้ใช้เรียงตามลำดับ'''
    user = username or 'เฟิส'
    seed_study_checklist_if_empty(username=user)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT id, part, category, topic, sort_order, is_completed, note, updated_at
    FROM study_checklist
    WHERE username = ?
    ORDER BY sort_order ASC, id ASC
    ''', (user,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def update_study_checklist_item(item_id, is_completed=None, note=None, username='เฟิส'):
    '''อัปเดตสถานะการอ่านจบ (is_completed) และ/หรือ บันทึกโน้ตจุดเน้น (note) ของหัวข้อเช็คลิสต์'''
    user = username or 'เฟิส'
    seed_study_checklist_if_empty(username=user)
    now_iso = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = get_connection()
    cursor = conn.cursor()
    if is_completed is not None and note is not None:
        cursor.execute('''
        UPDATE study_checklist
        SET is_completed = ?, note = ?, updated_at = ?
        WHERE username = ? AND id = ?
        ''', (1 if is_completed else 0, note, now_iso, user, item_id))
    elif is_completed is not None:
        cursor.execute('''
        UPDATE study_checklist
        SET is_completed = ?, updated_at = ?
        WHERE username = ? AND id = ?
        ''', (1 if is_completed else 0, now_iso, user, item_id))
    elif note is not None:
        cursor.execute('''
        UPDATE study_checklist
        SET note = ?, updated_at = ?
        WHERE username = ? AND id = ?
        ''', (note, now_iso, user, item_id))
    conn.commit()
    conn.close()

def get_study_checklist_summary(username='เฟิส'):
    '''คำนวณสรุปความคืบหน้าเช็คลิสต์ (รวมทั้งหมด, พาร์ทปรนัย, พาร์ทอัตนัย)'''
    items = get_study_checklist(username=username)
    obj_items = [i for i in items if i['part'] == 'objective']
    sub_items = [i for i in items if i['part'] == 'subjective']

    total_all = len(items)
    done_all = sum(1 for i in items if i['is_completed'])
    total_obj = len(obj_items)
    done_obj = sum(1 for i in obj_items if i['is_completed'])
    total_sub = len(sub_items)
    done_sub = sum(1 for i in sub_items if i['is_completed'])

    return {
        'total_all': total_all,
        'done_all': done_all,
        'pct_all': round((done_all / total_all) * 100, 1) if total_all else 0.0,
        'total_objective': total_obj,
        'done_objective': done_obj,
        'pct_objective': round((done_obj / total_obj) * 100, 1) if total_obj else 0.0,
        'total_subjective': total_sub,
        'done_subjective': done_sub,
        'pct_subjective': round((done_sub / total_sub) * 100, 1) if total_sub else 0.0,
    }

def reset_all_statistics(username=None):
    conn = get_connection()
    cursor = conn.cursor()
    now_iso = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    if username and username != 'all':
        cursor.execute('DELETE FROM exam_sessions WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM question_stats WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM user_bookmarks WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM subjective_exam_sessions WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM subjective_attempts WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('UPDATE study_checklist SET is_completed = 0, note = "", updated_at = ? WHERE username = ?', (now_iso, username))
    else:
        cursor.execute('DELETE FROM exam_sessions')
        cursor.execute('DELETE FROM question_stats')
        cursor.execute('DELETE FROM user_bookmarks')
        cursor.execute('DELETE FROM subjective_exam_sessions')
        cursor.execute('DELETE FROM subjective_attempts')
        cursor.execute('UPDATE study_checklist SET is_completed = 0, note = "", updated_at = ?', (now_iso,))
    conn.commit()
    conn.close()

def save_subjective_exam_session(mode, total_questions, score, max_score, time_spent_seconds, details, username='เฟิส'):
    '''บันทึกประวัติการจำลองสอบข้อเขียนอัตนัย (100 คะแนน) ลง SQLite'''
    user = username or 'เฟิส'
    pct = round((score / max_score) * 100, 1) if max_score > 0 else 0.0
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO subjective_exam_sessions
    (username, mode, total_questions, score, max_score, percentage, time_spent_seconds, details_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user,
        mode,
        int(total_questions),
        round(float(score), 2),
        round(float(max_score), 2),
        pct,
        int(time_spent_seconds),
        json.dumps(details, ensure_ascii=False),
    ))
    session_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return session_id

def get_subjective_exam_history(limit=20, username='เฟิส'):
    '''ดึงประวัติการจำลองสอบข้อเขียนอัตนัยย้อนหลัง'''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT id, created_at, mode, total_questions, score, max_score, percentage, time_spent_seconds, details_json
    FROM subjective_exam_sessions
    WHERE username = ? OR (username IS NULL AND ? = 'เฟิส')
    ORDER BY id DESC
    LIMIT ?
    ''', (user, user, limit))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    for r in rows:
        try:
            r['details'] = json.loads(r.get('details_json') or '[]')
        except Exception:
            r['details'] = []
    return rows

def get_subjective_exam_stats(username='เฟิส'):
    '''สรุปสถิติการจำลองสอบข้อเขียนอัตนัย (100 คะแนน)'''
    history = get_subjective_exam_history(limit=200, username=username)
    if not history:
        return {
            'total_exams': 0,
            'max_score': 0.0,
            'avg_score': 0.0,
            'passed_count': 0,
            'top_tier_count': 0,
            'recent_sessions': [],
        }
    scores = [float(h.get('score', 0.0)) for h in history]
    passed = sum(1 for h in history if float(h.get('percentage', 0.0)) >= 60.0)
    top_tier = sum(1 for h in history if float(h.get('percentage', 0.0)) >= 80.0)
    return {
        'total_exams': len(history),
        'max_score': round(max(scores), 1),
        'avg_score': round(sum(scores) / len(scores), 1),
        'passed_count': passed,
        'top_tier_count': top_tier,
        'recent_sessions': history[:10],
    }

# ==============================================================================
# SUBJECTIVE PRACTICE ATTEMPTS (คลังฝึกทำข้อสอบอัตนัย ภาค ข.)
# ==============================================================================
SUBJECTIVE_ATTEMPT_STATUSES = ('mastered', 'needs_review')

def save_subjective_attempt(question_id, answer_text, time_spent_seconds, self_status, username='เฟิส'):
    '''บันทึกการฝึกเขียนคำตอบอัตนัย 1 ครั้ง (คำตอบ, เวลาที่ใช้, สถานะประเมินตนเอง)'''
    user = username or 'เฟิส'
    if self_status not in SUBJECTIVE_ATTEMPT_STATUSES:
        raise ValueError(f"self_status ต้องเป็น {SUBJECTIVE_ATTEMPT_STATUSES}")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO subjective_attempts (username, question_id, answer_text, time_spent_seconds, self_status, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        user,
        str(question_id),
        answer_text or '',
        max(0, int(time_spent_seconds or 0)),
        self_status,
        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    ))
    attempt_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return attempt_id

def get_subjective_attempt_history(question_id=None, username='เฟิส', limit=50):
    '''ดึงประวัติการฝึกอัตนัย (ล่าสุดก่อน) ของข้อที่ระบุ หรือทุกข้อถ้าไม่ระบุ question_id'''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    if question_id is None:
        cursor.execute('''
        SELECT id, question_id, answer_text, time_spent_seconds, self_status, created_at
        FROM subjective_attempts WHERE username = ?
        ORDER BY id DESC LIMIT ?
        ''', (user, limit))
    else:
        cursor.execute('''
        SELECT id, question_id, answer_text, time_spent_seconds, self_status, created_at
        FROM subjective_attempts WHERE username = ? AND question_id = ?
        ORDER BY id DESC LIMIT ?
        ''', (user, str(question_id), limit))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_subjective_attempt_status_map(username='เฟิส'):
    '''คืนค่า {question_id: {status, last_answer, last_time_seconds, last_at, attempts}} โดยใช้การฝึกครั้งล่าสุดเป็นสถานะปัจจุบัน'''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT a.question_id, a.self_status, a.answer_text, a.time_spent_seconds, a.created_at, c.cnt
    FROM subjective_attempts a
    JOIN (
        SELECT question_id, MAX(id) AS max_id, COUNT(*) AS cnt
        FROM subjective_attempts WHERE username = ?
        GROUP BY question_id
    ) c ON a.id = c.max_id
    ''', (user,))
    result = {}
    for r in cursor.fetchall():
        result[r['question_id']] = {
            'status': r['self_status'],
            'last_answer': r['answer_text'] or '',
            'last_time_seconds': r['time_spent_seconds'] or 0,
            'last_at': r['created_at'],
            'attempts': r['cnt'],
        }
    conn.close()
    return result

def get_subjective_attempt_summary(username='เฟิส'):
    '''สรุปจำนวนข้อที่ "เข้าใจแล้ว" / "ต้องฝึกซ้ำ" และจำนวนครั้งที่ฝึกทั้งหมด'''
    status_map = get_subjective_attempt_status_map(username=username)
    return {
        'practiced_questions': len(status_map),
        'mastered': sum(1 for v in status_map.values() if v['status'] == 'mastered'),
        'needs_review': sum(1 for v in status_map.values() if v['status'] == 'needs_review'),
        'total_attempts': sum(v['attempts'] for v in status_map.values()),
    }

def export_user_data(username='เฟิส'):
    '''ส่งออกประวัติการสอบ สถิติรายข้อ บุ๊กมาร์ก และประวัติสอบอัตนัยทั้งหมดของผู้ใช้เป็น Dict สำหรับบันทึกเป็น JSON'''
    user = username or 'เฟิส'
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Exam sessions
    cursor.execute('''
    SELECT created_at, subject, mode, category, total_questions, score, percentage, time_spent_seconds, answers_json
    FROM exam_sessions
    WHERE username = ? OR (username IS NULL AND ? = 'เฟิส')
    ORDER BY id ASC
    ''', (user, user))
    sessions = [dict(r) for r in cursor.fetchall()]
    
    # 2. Question stats
    cursor.execute('''
    SELECT question_id, times_answered, times_correct, times_wrong, wrong_options_json, last_answered_at, last_result, mastery_level
    FROM question_stats
    WHERE username = ? OR (username IS NULL AND ? = 'เฟิส')
    ''', (user, user))
    stats = [dict(r) for r in cursor.fetchall()]
    
    # 3. Bookmarks
    cursor.execute('''
    SELECT question_id, created_at, note
    FROM user_bookmarks
    WHERE username = ? OR (username IS NULL AND ? = 'เฟิส')
    ''', (user, user))
    bookmarks = [dict(r) for r in cursor.fetchall()]

    # 4. Subjective exam sessions
    cursor.execute('''
    SELECT created_at, mode, total_questions, score, max_score, percentage, time_spent_seconds, details_json
    FROM subjective_exam_sessions
    WHERE username = ? OR (username IS NULL AND ? = 'เฟิส')
    ORDER BY id ASC
    ''', (user, user))
    sub_sessions = [dict(r) for r in cursor.fetchall()]

    # 5. Study checklist
    cursor.execute('''
    SELECT id, part, category, topic, sort_order, is_completed, note, updated_at
    FROM study_checklist
    WHERE username = ?
    ORDER BY sort_order ASC, id ASC
    ''', (user,))
    checklist_items = [dict(r) for r in cursor.fetchall()]
    checklist_done = sum(1 for c in checklist_items if c.get('is_completed'))

    # 6. Subjective practice attempts
    cursor.execute('''
    SELECT question_id, answer_text, time_spent_seconds, self_status, created_at
    FROM subjective_attempts
    WHERE username = ? OR (username IS NULL AND ? = 'เฟิส')
    ORDER BY id ASC
    ''', (user, user))
    sub_attempts = [dict(r) for r in cursor.fetchall()]
    
    conn.close()
    
    return {
        'version': '1.3',
        'exported_at': datetime.now().isoformat(),
        'target_exam': 'นักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด (ภาค ข. 200 คะแนน)',
        'username': user,
        'summary': {
            'total_sessions': len(sessions),
            'total_stats_records': len(stats),
            'total_bookmarks': len(bookmarks),
            'total_subjective_sessions': len(sub_sessions),
            'total_checklist_items': len(checklist_items),
            'completed_checklist_items': checklist_done,
            'total_subjective_attempts': len(sub_attempts)
        },
        'exam_sessions': sessions,
        'question_stats': stats,
        'user_bookmarks': bookmarks,
        'subjective_exam_sessions': sub_sessions,
        'study_checklist': checklist_items,
        'subjective_attempts': sub_attempts
    }

def import_user_data(data: dict, username='เฟิส') -> tuple:
    '''นำเข้าประวัติการสอบ สถิติรายข้อ บุ๊กมาร์ก ประวัติสอบอัตนัย และเช็คลิสต์เตรียมสอบจากข้อมูล JSON'''
    user = username or 'เฟิส'
    if not isinstance(data, dict):
        return False, "รูปแบบไฟล์ข้อมูลไม่ถูกต้อง (ต้องเป็น JSON Object)"
    
    sessions = data.get('exam_sessions', [])
    stats = data.get('question_stats', [])
    bookmarks = data.get('user_bookmarks', [])
    sub_sessions = data.get('subjective_exam_sessions', [])
    checklist_items = data.get('study_checklist', [])
    sub_attempts = data.get('subjective_attempts', []) or []
    
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # 1. Import exam sessions
        for s in sessions:
            cursor.execute('''
            INSERT INTO exam_sessions (username, created_at, subject, mode, category, total_questions, score, percentage, time_spent_seconds, answers_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user,
                s.get('created_at', datetime.now().isoformat()),
                s.get('subject', 'law'),
                s.get('mode', 'practice'),
                s.get('category', 'ทั่วไป'),
                s.get('total_questions', 0),
                s.get('score', 0),
                s.get('percentage', 0.0),
                s.get('time_spent_seconds', 0),
                s.get('answers_json', '[]')
            ))
            
        # 2. Import question stats (Upsert)
        for qs in stats:
            cursor.execute('''
            INSERT OR REPLACE INTO question_stats (question_id, username, times_answered, times_correct, times_wrong, wrong_options_json, last_answered_at, last_result, mastery_level)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                qs.get('question_id'),
                user,
                qs.get('times_answered', 0),
                qs.get('times_correct', 0),
                qs.get('times_wrong', 0),
                qs.get('wrong_options_json', '{}'),
                qs.get('last_answered_at'),
                qs.get('last_result', 0),
                qs.get('mastery_level', 0)
            ))
            
        # 3. Import user bookmarks (Upsert)
        for bm in bookmarks:
            cursor.execute('''
            INSERT OR REPLACE INTO user_bookmarks (question_id, username, created_at, note)
            VALUES (?, ?, ?, ?)
            ''', (
                bm.get('question_id'),
                user,
                bm.get('created_at', datetime.now().isoformat()),
                bm.get('note', '')
            ))

        # 4. Import subjective exam sessions
        for ss in sub_sessions:
            cursor.execute('''
            INSERT INTO subjective_exam_sessions (username, created_at, mode, total_questions, score, max_score, percentage, time_spent_seconds, details_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user,
                ss.get('created_at', datetime.now().isoformat()),
                ss.get('mode', 'mock_5_100'),
                ss.get('total_questions', 5),
                ss.get('score', 0.0),
                ss.get('max_score', 100.0),
                ss.get('percentage', 0.0),
                ss.get('time_spent_seconds', 0),
                ss.get('details_json', '[]')
            ))

        # 5. Import study checklist (Upsert by username + id)
        for idx, chk in enumerate(checklist_items, start=1):
            if not chk.get('id'):
                continue
            cursor.execute('''
            INSERT OR REPLACE INTO study_checklist (id, username, part, category, topic, sort_order, is_completed, note, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                chk.get('id'),
                user,
                chk.get('part', 'objective'),
                chk.get('category', ''),
                chk.get('topic', ''),
                chk.get('sort_order', idx),
                1 if chk.get('is_completed') else 0,
                chk.get('note', ''),
                chk.get('updated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            ))

        # 6. Import subjective practice attempts
        for at in sub_attempts:
            if not at.get('question_id'):
                continue
            status = at.get('self_status')
            if status not in SUBJECTIVE_ATTEMPT_STATUSES:
                status = None
            cursor.execute('''
            INSERT INTO subjective_attempts (username, question_id, answer_text, time_spent_seconds, self_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                user,
                str(at.get('question_id')),
                at.get('answer_text', ''),
                int(at.get('time_spent_seconds', 0) or 0),
                status,
                at.get('created_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            ))
            
        conn.commit()
        conn.close()
        chk_done = sum(1 for c in checklist_items if c.get('is_completed'))
        return True, f"นำเข้าข้อมูลสำเร็จเรียบร้อย! (ปรนัย: {len(sessions)} ชุด, อัตนัย: {len(sub_sessions)} ชุด, สถิติสะสม: {len(stats)} ข้อ, บุ๊กมาร์ก: {len(bookmarks)} ข้อ, เช็คลิสต์อ่านจบ: {chk_done}/{len(checklist_items)} หัวข้อ, ฝึกอัตนัยรายข้อ: {len(sub_attempts)} ครั้ง)"
    except Exception as e:
        conn.rollback()
        conn.close()
        return False, f"เกิดข้อผิดพลาดในการนำเข้าข้อมูล: {str(e)}"

# Initialize upon import
init_db()
