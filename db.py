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
    
    # Seed and sync questions from JSON
    seed_questions_if_empty()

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

def reset_all_statistics(username=None):
    conn = get_connection()
    cursor = conn.cursor()
    if username and username != 'all':
        cursor.execute('DELETE FROM exam_sessions WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM question_stats WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM user_bookmarks WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
        cursor.execute('DELETE FROM subjective_exam_sessions WHERE username = ? OR (username IS NULL AND ? = "เฟิส")', (username, username))
    else:
        cursor.execute('DELETE FROM exam_sessions')
        cursor.execute('DELETE FROM question_stats')
        cursor.execute('DELETE FROM user_bookmarks')
        cursor.execute('DELETE FROM subjective_exam_sessions')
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
    
    conn.close()
    
    return {
        'version': '1.1',
        'exported_at': datetime.now().isoformat(),
        'target_exam': 'นักวิชาการคอมพิวเตอร์ปฏิบัติการ สำนักงานอัยการสูงสุด (ภาค ข. 200 คะแนน)',
        'username': user,
        'summary': {
            'total_sessions': len(sessions),
            'total_stats_records': len(stats),
            'total_bookmarks': len(bookmarks),
            'total_subjective_sessions': len(sub_sessions)
        },
        'exam_sessions': sessions,
        'question_stats': stats,
        'user_bookmarks': bookmarks,
        'subjective_exam_sessions': sub_sessions
    }

def import_user_data(data: dict, username='เฟิส') -> tuple:
    '''นำเข้าประวัติการสอบ สถิติรายข้อ บุ๊กมาร์ก และประวัติสอบอัตนัยจากข้อมูล JSON'''
    user = username or 'เฟิส'
    if not isinstance(data, dict):
        return False, "รูปแบบไฟล์ข้อมูลไม่ถูกต้อง (ต้องเป็น JSON Object)"
    
    sessions = data.get('exam_sessions', [])
    stats = data.get('question_stats', [])
    bookmarks = data.get('user_bookmarks', [])
    sub_sessions = data.get('subjective_exam_sessions', [])
    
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
            
        conn.commit()
        conn.close()
        return True, f"นำเข้าข้อมูลสำเร็จเรียบร้อย! (ประวัติสอบปรนัย: {len(sessions)} ชุด, อัตนัย: {len(sub_sessions)} ชุด, สถิติสะสม: {len(stats)} ข้อ, บุ๊กมาร์ก: {len(bookmarks)} ข้อ)"
    except Exception as e:
        conn.rollback()
        conn.close()
        return False, f"เกิดข้อผิดพลาดในการนำเข้าข้อมูล: {str(e)}"

# Initialize upon import
init_db()
