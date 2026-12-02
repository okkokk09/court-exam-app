# -*- coding: utf-8 -*-
import unittest
import os
import json
import db
import quiz_engine

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), 'test_exam_data_runner.db')

class TestQuizApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig_db_path = db.DB_PATH
        db.DB_PATH = TEST_DB_PATH
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)
        db.init_db()

    @classmethod
    def tearDownClass(cls):
        db.DB_PATH = cls.orig_db_path
        if os.path.exists(TEST_DB_PATH):
            try:
                os.remove(TEST_DB_PATH)
            except Exception:
                pass

    def setUp(self):
        db.reset_all_statistics()
        
    def test_database_questions(self):
        questions = db.get_all_questions()
        self.assertGreaterEqual(len(questions), 800, 'Database should contain at least 800 questions (400 OAG Law + 415 Computer)')
        
        # Ensure legacy Court of Justice questions (Q001..) are completely purged
        legacy_qs = [q for q in questions if q['id'].startswith('Q') and not q['id'].startswith('OAG')]
        self.assertEqual(len(legacy_qs), 0, 'Legacy Court of Justice law questions must be completely removed')
        
        # Verify question structure
        for q in questions[:10]:
            self.assertTrue(q['id'].startswith('OAG') or q['id'].startswith('COM'))
            self.assertEqual(len(q['options']), 4)
            self.assertIn(q['answer_index'], [0, 1, 2, 3])
            self.assertTrue(len(q['explanation']) > 0)
            self.assertTrue(len(q['law_ref']) > 0)
            
    def test_subjects_filtering(self):
        law_qs = db.get_all_questions(subject='law')
        com_qs = db.get_all_questions(subject='computer')
        self.assertEqual(len(law_qs), 400, 'Should have exactly 400 OAG Law questions')
        self.assertGreaterEqual(len(com_qs), 50, 'Should have at least 50 Computer questions')
        
        # Check random sampling for subjects
        random_com = db.get_random_questions(count=30, subject='computer')
        self.assertEqual(len(random_com), 30)
        for q in random_com:
            self.assertEqual(q['subject'], 'computer')
            
    def test_random_selection(self):
        sample_50 = db.get_random_questions(count=50)
        self.assertEqual(len(sample_50), 50)
        
        # Check uniqueness
        ids = [q['id'] for q in sample_50]
        self.assertEqual(len(ids), len(set(ids)), 'All 50 selected questions should be unique')
        
    def test_record_answer_and_mistake_tracking(self):
        # Pick first question
        q = db.get_all_questions()[0]
        qid = q['id']
        correct_ans = q['answer_index']
        wrong_ans = (correct_ans + 1) % 4
        
        # 1. Record a wrong answer
        db.record_answer(qid, wrong_ans, is_correct=False)
        
        # Check mistake bank
        mistakes = db.get_mistake_questions(limit=500)
        mistake_ids = [m['id'] for m in mistakes]
        self.assertIn(qid, mistake_ids, 'Question answered wrongly should appear in mistake bank')
        
        # 2. Record correct answers to increase mastery
        db.record_answer(qid, correct_ans, is_correct=True)
        db.record_answer(qid, correct_ans, is_correct=True)
        db.record_answer(qid, correct_ans, is_correct=True)
        
        stats = db.get_dashboard_stats()
        self.assertGreater(stats['practiced_count'], 0)
        
        # 3. Test clearing mistake on correct in review mode
        db.record_answer(qid, correct_ans, is_correct=True, clear_mistake_on_correct=True)
        mistakes_after = db.get_mistake_questions()
        mistake_ids_after = [m['id'] for m in mistakes_after]
        self.assertNotIn(qid, mistake_ids_after, 'Question cleared in review mode should no longer be in mistake bank')
        
        # 4. Test manual clear_question_mistake
        q2 = db.get_all_questions()[1]
        db.record_answer(q2['id'], (q2['answer_index'] + 1) % 4, is_correct=False)
        self.assertIn(q2['id'], [m['id'] for m in db.get_mistake_questions(limit=500)])
        db.clear_question_mistake(q2['id'])
        self.assertNotIn(q2['id'], [m['id'] for m in db.get_mistake_questions(limit=500)])
        
    def test_exam_session_calculation(self):
        class DummySessionState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__
            
        dummy_state = DummySessionState()
        quiz_engine.init_session_state(dummy_state)
        
        quiz_engine.start_simulation_exam(dummy_state, count=50, duration_minutes=60)
        self.assertTrue(dummy_state.exam_active)
        self.assertEqual(len(dummy_state.exam_questions), 50)
        
        # Answer first 30 correctly, next 10 wrongly, leave 10 unanswered
        for i in range(30):
            correct_idx = dummy_state.exam_questions[i]['answer_index']
            dummy_state.user_answers[i] = correct_idx
        for i in range(30, 40):
            correct_idx = dummy_state.exam_questions[i]['answer_index']
            dummy_state.user_answers[i] = (correct_idx + 1) % 4
            
        result = quiz_engine.calculate_and_save_exam_results(dummy_state)
        self.assertEqual(result['total_questions'], 50)
        self.assertEqual(result['score'], 30)
        self.assertEqual(result['wrong_count'], 10)
        self.assertEqual(result['unanswered_count'], 10)
        self.assertEqual(result['percentage'], 60.0)
        self.assertTrue(result['passed'])

    def test_shuffle_question_options(self):
        sample_q = {
            'id': 'TEST_01',
            'question': 'Sample Question?',
            'options': ['Choice A', 'Choice B', 'Choice C', 'Choice D'],
            'answer_index': 1, # Choice B
            'explanation': 'เฉลย: ข. Choice B ถูกต้อง'
        }
        choice_letters = ['ก', 'ข', 'ค', 'ง']
        
        # Test 50 iterations to ensure correct text is always tracked
        for _ in range(50):
            shuffled = quiz_engine.shuffle_question_options(sample_q)
            new_idx = shuffled['answer_index']
            self.assertEqual(shuffled['options'][new_idx], 'Choice B', 'Shuffled answer_index must always point to correct choice text')
            self.assertEqual(len(shuffled['options']), 4)
            self.assertEqual(set(shuffled['options']), set(sample_q['options']))
            expected_prefix = f"เฉลย: {choice_letters[new_idx]}."
            self.assertTrue(shuffled['explanation'].startswith(expected_prefix), f"Explanation letter must sync to {expected_prefix}")

    def test_abandon_exam(self):
        class DummySessionState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__
            
        dummy_state = DummySessionState()
        quiz_engine.init_session_state(dummy_state)
        quiz_engine.start_simulation_exam(dummy_state, count=50, duration_minutes=60)
        self.assertTrue(dummy_state.exam_active)
        
        # User abandons exam
        quiz_engine.abandon_exam(dummy_state)
        self.assertFalse(dummy_state.exam_active)
        self.assertFalse(dummy_state.exam_submitted)
        self.assertEqual(len(dummy_state.exam_questions), 0)
        self.assertEqual(len(dummy_state.user_answers), 0)
        self.assertIsNone(dummy_state.exam_result)

    def test_mistakes_retest_and_session_state(self):
        class DummySessionState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__
            
        dummy_state = DummySessionState()
        quiz_engine.init_session_state(dummy_state)
        quiz_engine.start_simulation_exam(dummy_state, count=20, duration_minutes=30)
        
        # Answer 15 correctly and 5 wrongly
        for i in range(15):
            correct_idx = dummy_state.exam_questions[i]['answer_index']
            dummy_state.user_answers[i] = correct_idx
        for i in range(15, 20):
            correct_idx = dummy_state.exam_questions[i]['answer_index']
            dummy_state.user_answers[i] = (correct_idx + 1) % 4
            
        result = quiz_engine.calculate_and_save_exam_results(dummy_state)
        self.assertEqual(result['wrong_count'], 5)
        self.assertEqual(len(dummy_state.mistakes), 5, 'st.session_state.mistakes should store exactly the 5 missed questions')
        
        # Start re-test with mistakes only
        retest_started = quiz_engine.start_mistakes_retest(dummy_state)
        self.assertTrue(retest_started)
        self.assertTrue(dummy_state.exam_active)
        self.assertEqual(dummy_state.exam_mode, 'mistakes_retest')
        self.assertEqual(len(dummy_state.exam_questions), 5, 'Retest questions should contain only the 5 missed questions')
        self.assertEqual(len(dummy_state.user_answers), 0)

    def test_full_simulation_exam(self):
        class DummySessionState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__
            
        # 1. Test database full simulation sampling
        sim_qs = db.get_full_simulation_questions(law_count=30, computer_count=70)
        self.assertEqual(len(sim_qs), 100, "Full simulation must contain exactly 100 questions")
        
        law_qs = [q for q in sim_qs if q.get('subject') == 'law']
        com_qs = [q for q in sim_qs if q.get('subject') == 'computer']
        self.assertEqual(len(law_qs), 30, "Must contain exactly 30 Law questions")
        self.assertEqual(len(com_qs), 70, "Must contain exactly 70 Computer questions")
        
        # Check uniqueness
        sim_ids = [q['id'] for q in sim_qs]
        self.assertEqual(len(sim_ids), len(set(sim_ids)), "All 100 questions must be unique")
        
        # 2. Test starting full simulation exam
        dummy_state = DummySessionState()
        quiz_engine.init_session_state(dummy_state)
        quiz_engine.start_full_simulation_exam(dummy_state, duration_minutes=180)
        
        self.assertTrue(dummy_state.exam_active)
        self.assertEqual(dummy_state.exam_mode, 'full_simulation')
        self.assertEqual(len(dummy_state.exam_questions), 100)
        self.assertEqual(dummy_state.duration_seconds, 180 * 60) # 10800s
        
        # Verify ordering: Law questions first (0..29), Computer questions second (30..99)
        for q in dummy_state.exam_questions[:30]:
            self.assertEqual(q['subject'], 'law', "First 30 questions must be Law")
        for q in dummy_state.exam_questions[30:]:
            self.assertEqual(q['subject'], 'computer', "Remaining 70 questions must be Computer")
        
        # 3. Test 200-point scoring: Answer 86 correctly (172 points -> Top 10 tier)
        for i in range(86):
            correct_idx = dummy_state.exam_questions[i]['answer_index']
            dummy_state.user_answers[i] = correct_idx
        for i in range(86, 95): # 9 wrong
            correct_idx = dummy_state.exam_questions[i]['answer_index']
            dummy_state.user_answers[i] = (correct_idx + 1) % 4
        # 5 unanswered (95..99)
        
        res = quiz_engine.calculate_and_save_exam_results(dummy_state)
        self.assertTrue(res['is_full_simulation'])
        self.assertEqual(res['total_questions'], 100)
        self.assertEqual(res['points_per_question'], 2)
        self.assertEqual(res['total_points'], 200)
        self.assertEqual(res['score'], 86)
        self.assertEqual(res['earned_points'], 172)
        self.assertEqual(res['wrong_count'], 9)
        self.assertEqual(res['unanswered_count'], 5)
        self.assertEqual(res['percentage'], 86.0)
        self.assertTrue(res['passed'])
        self.assertEqual(res['tier'], 'top10')
        self.assertIn('Top 10', res['tier_title'])
        
        # 4. Verify Subject Breakdown stats
        subj_stats = res['subject_stats']
        # 5. Verify get_full_simulation_stats
        full_stats = db.get_full_simulation_stats()
        self.assertGreater(full_stats['total_exams'], 0)
        self.assertGreater(full_stats['max_points'], 0)
        self.assertIsNotNone(full_stats['latest_session'])

    def test_multi_user_isolation(self):
        class DummySessionState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__

        # 1. เฟิส answers a question wrongly
        q1 = db.get_all_questions()[0]
        qid1 = q1['id']
        wrong_ans = (q1['answer_index'] + 1) % 4
        
        db.record_answer(qid1, wrong_ans, is_correct=False, username='เฟิส')
        
        # เฟิส should have this in mistake bank, ก้อง should NOT
        user1_mistakes = [m['id'] for m in db.get_mistake_questions(username='เฟิส')]
        user2_mistakes = [m['id'] for m in db.get_mistake_questions(username='ก้อง')]
        self.assertIn(qid1, user1_mistakes)
        self.assertNotIn(qid1, user2_mistakes)
        
        # 2. Bookmarks isolation
        db.toggle_bookmark(qid1, username='เฟิส')
        user1_bms = db.get_all_bookmarks(username='เฟิส')
        user2_bms = db.get_all_bookmarks(username='ก้อง')
        self.assertIn(qid1, user1_bms)
        self.assertNotIn(qid1, user2_bms)
        
        # 3. Exam sessions isolation
        u1_count_before = db.get_dashboard_stats(username='เฟิส')['total_exams']
        
        state_u2 = DummySessionState()
        quiz_engine.init_session_state(state_u2)
        state_u2.current_user = 'ก้อง'
        quiz_engine.start_simulation_exam(state_u2, count=10, duration_minutes=15)
        for i in range(10):
            state_u2.user_answers[i] = state_u2.exam_questions[i]['answer_index']
            
        res_u2 = quiz_engine.calculate_and_save_exam_results(state_u2)
        self.assertEqual(res_u2['score'], 10)
        
        # Verify stats isolation
        stats_u1 = db.get_dashboard_stats(username='เฟิส')
        stats_u2 = db.get_dashboard_stats(username='ก้อง')
        self.assertEqual(stats_u1['total_exams'], u1_count_before) # เฟิส count remains unchanged
        self.assertEqual(stats_u2['total_exams'], 1) # ก้อง took 1 exam
        
        # 4. Selective Reset Isolation (Reset เฟิส only)
        db.reset_all_statistics(username='เฟิส')
        self.assertEqual(len(db.get_all_bookmarks(username='เฟิส')), 0)
        self.assertEqual(db.get_dashboard_stats(username='เฟิส')['total_exams'], 0)
        
        # ก้อง exam history must remain intact
        stats_u2_after = db.get_dashboard_stats(username='ก้อง')
        self.assertEqual(stats_u2_after['total_exams'], 1)

    def test_time_formatting(self):
        # Test 3 hours countdown
        self.assertEqual(quiz_engine.format_time_hhmmss(10800), "03:00:00")
        self.assertEqual(quiz_engine.format_time_hhmmss(3665), "01:01:05")
        # Under 1 hour
        self.assertEqual(quiz_engine.format_time_hhmmss(3599), "59:59")
        self.assertEqual(quiz_engine.format_time_hhmmss(125), "02:05")
        self.assertEqual(quiz_engine.format_time_hhmmss(0), "00:00")

    def test_computer_exam_state_preservation(self):
        class DummySessionState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__

        dummy_state = DummySessionState()
        quiz_engine.init_session_state(dummy_state)
        self.assertEqual(dummy_state.selected_subject, 'law')
        self.assertEqual(dummy_state.exam_subject, 'law')

        # 1. Switch to Computer and start computer exam
        dummy_state.selected_subject = 'computer'
        quiz_engine.start_simulation_exam(dummy_state, count=20, duration_minutes=30, subject='computer')

        self.assertTrue(dummy_state.exam_active)
        self.assertEqual(dummy_state.selected_subject, 'computer')
        self.assertEqual(dummy_state.exam_subject, 'computer')
        self.assertEqual(len(dummy_state.exam_questions), 20)

        for q in dummy_state.exam_questions:
            self.assertEqual(q['subject'], 'computer')

        # 2. Answer questions and calculate results
        for i in range(15):
            dummy_state.user_answers[i] = dummy_state.exam_questions[i]['answer_index']
        for i in range(15, 20):
            dummy_state.user_answers[i] = (dummy_state.exam_questions[i]['answer_index'] + 1) % 4

        res = quiz_engine.calculate_and_save_exam_results(dummy_state)

        # Subject must remain computer after exam submission
        self.assertEqual(dummy_state.selected_subject, 'computer')
        self.assertEqual(dummy_state.exam_subject, 'computer')
        self.assertEqual(len(dummy_state.mistakes), 5)

        # 3. Retest mistakes from computer exam
        retest_ok = quiz_engine.start_mistakes_retest(dummy_state)
        self.assertTrue(retest_ok)
        self.assertTrue(dummy_state.exam_active)
        self.assertEqual(dummy_state.exam_subject, 'computer')
        for q in dummy_state.exam_questions:
            self.assertEqual(q['subject'], 'computer')

    def test_live_timer_fragment(self):
        import views.exam_view as exam_view
        self.assertTrue(hasattr(exam_view, 'render_live_timer'))
        self.assertTrue(callable(exam_view.render_live_timer))


    def test_oag_9_categories_and_mapping(self):
        import exam_config
        cats = exam_config.get_oag_9_categories()
        self.assertEqual(len(cats), 9, 'Must have exactly 9 OAG syllabus categories')
        
        for i in range(1, 10):
            cat = exam_config.get_category_by_id(i)
            self.assertIsNotNone(cat)
            self.assertEqual(cat['number'], i)
            self.assertTrue(len(cat['name']) > 0)
            self.assertTrue(len(cat['short']) > 0)
            self.assertTrue(len(cat['icon']) > 0)
            
        q_law = {'category': 'พ.ร.บ.องค์กรอัยการและพนักงานอัยการ พ.ศ. 2553', 'subject': 'law', 'law_ref': 'มาตรา 14'}
        cat = exam_config.map_question_to_oag_category(q_law)
        self.assertEqual(cat['number'], 1)

        q_cyber = {'category': 'พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์ พ.ศ. 2562', 'subject': 'law'}
        cat = exam_config.map_question_to_oag_category(q_cyber)
        self.assertEqual(cat['number'], 3)

        q_prog = {'category': 'การเขียนคำสั่งให้เครื่องคอมพิวเตอร์ทำงาน', 'subject': 'computer'}
        cat = exam_config.map_question_to_oag_category(q_prog)
        self.assertEqual(cat['number'], 8)

    def test_export_and_import_user_data(self):
        q = db.get_all_questions()[0]
        qid = q['id']
        db.record_answer(qid, q['answer_index'], is_correct=True, username='เฟิส')
        db.toggle_bookmark(qid, note='ข้อที่ต้องจำ', username='เฟิส')
        
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO exam_sessions (username, subject, mode, category, total_questions, score, percentage, time_spent_seconds, answers_json)
        VALUES ('เฟิส', 'law', 'simulation', 'ทั้งหมด', 50, 45, 90.0, 1200, '[]')
        ''')
        conn.commit()
        conn.close()
        
        backup = db.export_user_data(username='เฟิส')
        self.assertEqual(backup['username'], 'เฟิส')
        self.assertGreaterEqual(backup['summary']['total_sessions'], 1)
        self.assertGreaterEqual(backup['summary']['total_stats_records'], 1)
        self.assertGreaterEqual(backup['summary']['total_bookmarks'], 1)
        
        db.reset_all_statistics(username='เฟิส')
        self.assertEqual(len(db.get_all_bookmarks(username='เฟิส')), 0)
        self.assertEqual(db.get_dashboard_stats(username='เฟิส')['total_exams'], 0)
        
        success, msg = db.import_user_data(backup, username='เฟิส')
        self.assertTrue(success, f'Import should succeed: {msg}')
        self.assertIn(qid, db.get_all_bookmarks(username='เฟิส'))
        self.assertGreaterEqual(db.get_dashboard_stats(username='เฟิส')['total_exams'], 1)

    def test_knowledge_base_files_exist(self):
        kb_dir = os.path.join(os.path.dirname(__file__), 'knowledge_base')
        self.assertTrue(os.path.exists(kb_dir), 'knowledge_base directory must exist')
        
        md_files = [f for f in os.listdir(kb_dir) if f.endswith('.md')]
        self.assertGreaterEqual(len(md_files), 7, 'Must contain at least 7 OAG knowledge markdown files')
        
        for fname in md_files:
            fpath = os.path.join(kb_dir, fname)
            with open(fpath, 'r', encoding='utf-8') as f:
                c = f.read()
                self.assertGreater(len(c), 100, f'File {fname} should have substantive content')

    def test_subjective_sql_database(self):
        import views.subjective_view as subj_view
        conn = subj_view.create_sample_oag_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as cnt FROM cases')
        cases_count = cursor.fetchone()['cnt']
        self.assertGreaterEqual(cases_count, 6)
        
        cursor.execute('SELECT COUNT(*) as cnt FROM attorneys')
        attorneys_count = cursor.fetchone()['cnt']
        self.assertGreaterEqual(attorneys_count, 5)
        
        df, err = subj_view.run_custom_query(conn, "SELECT case_id, title, status FROM cases WHERE status = 'สั่งฟ้องแล้ว'")
        self.assertIsNone(err)
        self.assertFalse(df.empty)
        conn.close()


    def test_important_dates_countdown(self):
        import views.exam_view as ev
        self.assertTrue(hasattr(ev, 'render_important_dates_countdown'))
        self.assertTrue(callable(ev.render_important_dates_countdown))
        
        from datetime import datetime, timezone, timedelta
        tz_bkk = timezone(timedelta(hours=7))
        now = datetime.now(tz_bkk)
        app_dl = datetime(2026, 12, 17, 23, 59, 59, tzinfo=tz_bkk)
        pay_dl = datetime(2026, 12, 18, 21, 0, 0, tzinfo=tz_bkk)
        
        # Deadlines should be strictly in the future for test period (Dec 2026)
        self.assertGreater(app_dl, now, "Application deadline 17 Dec 2569 must be in the future")
        self.assertGreater(pay_dl, app_dl, "Payment deadline 18 Dec 2569 21:00 must be after application deadline")

    def test_oag_job_duties_scenario_questions(self):
        import exam_config
        com_qs = db.get_all_questions(subject='computer')
        self.assertGreaterEqual(len(com_qs), 445, "Must have at least 445 computer questions including 30 new scenario questions")
        
        # Verify COM416 to COM445 exist and reference document 7
        scenario_ids = [f"COM{i}" for i in range(416, 446)]
        scenario_qs = [q for q in com_qs if q['id'] in scenario_ids]
        self.assertEqual(len(scenario_qs), 30, "Must find all 30 scenario questions (COM416 - COM445)")
        
        cat8_found = 0
        cat9_found = 0
        for q in scenario_qs:
            self.assertEqual(len(q['options']), 4)
            self.assertIn(q['answer_index'], [0, 1, 2, 3])
            self.assertTrue('เอกสารแนบท้ายหมายเลข ๗' in q['explanation'] or 'เอกสารแนบท้ายหมายเลข ๗' in q['law_ref'])
            cat = exam_config.map_question_to_oag_category(q)
            self.assertIn(cat['number'], [8, 9])
            if cat['number'] == 8:
                cat8_found += 1
            elif cat['number'] == 9:
                cat9_found += 1
                
        self.assertEqual(cat8_found, 15, "Must have exactly 15 scenario questions mapped to Category 8 (Programming)")
        self.assertEqual(cat9_found, 15, "Must have exactly 15 scenario questions mapped to Category 9 (Systems & Security)")

    def test_subjective_8_categories_80_questions(self):
        import ast
        import views.subjective_view as subj_view

        all_q = subj_view.load_subjective_questions()
        self.assertEqual(len(all_q), 80, "Must have exactly 80 subjective questions (8 categories x 10)")

        by_cat = {}
        for q in all_q:
            by_cat.setdefault(q['category_id'], []).append(q)
            self.assertTrue(len(q['title']) > 0)
            self.assertTrue(len(q['prompt']) > 0)
            self.assertTrue(len(q['solution_code']) > 0)
            self.assertTrue(len(q['solution_explanation']) > 0)
            self.assertGreaterEqual(len(q['key_points']), 2)
            if q['solution_code_lang'] == 'python':
                ast.parse(q['solution_code'])

        self.assertEqual(sorted(by_cat.keys()), [1, 2, 3, 4, 5, 6, 7, 8])
        for cid, items in by_cat.items():
            self.assertEqual(len(items), 10, f"Category {cid} must have exactly 10 questions")
            diffs = [x['difficulty'] for x in items]
            self.assertEqual(diffs, sorted(diffs), f"Category {cid} must be ordered from easy to hard")

        # Execute all 10 Category 5 SQL solutions against in-memory OAG SQLite DB
        conn = subj_view.create_oag_sample_db()
        for q in by_cat[5]:
            df, err = subj_view.run_custom_query(conn, q['solution_code'])
            self.assertIsNone(err, f"SQL error in {q['id']}: {err}")
            self.assertFalse(df.empty, f"SQL solution in {q['id']} should return non-empty result")
        conn.close()

        # Verify syntax & security checkers
        ok_syn, _ = subj_view.check_python_syntax("def f(x):\n    return x + 1\n")
        self.assertTrue(ok_syn)
        bad_syn, _ = subj_view.check_python_syntax("def f(x)\n    return x")
        self.assertFalse(bad_syn)
        ok_sqli, _ = subj_view.check_security_patterns("SUB_8_03", "cursor.execute('SELECT * FROM cases WHERE id = ?', (cid,))")
        self.assertTrue(ok_sqli)

    def test_subjective_mock_exam_and_persistence(self):
        import views.subjective_view as subj_view

        # 1. Official 5-part 100-point paper
        paper5 = subj_view.generate_subjective_mock_paper(mode='mock_5_100', difficulty=0)
        self.assertEqual(len(paper5), 5)
        self.assertEqual(sum(q['max_points'] for q in paper5), 100.0)
        self.assertIn(paper5[0]['category_id'], [1, 2, 3, 4])
        self.assertEqual(paper5[1]['category_id'], 5)
        self.assertEqual(paper5[2]['category_id'], 6)
        self.assertEqual(paper5[3]['category_id'], 7)
        self.assertEqual(paper5[4]['category_id'], 8)

        # 2. Full 8-category 100-point paper
        paper8 = subj_view.generate_subjective_mock_paper(mode='mock_8_100', difficulty=2)
        self.assertEqual(len(paper8), 8)
        self.assertEqual(sum(q['max_points'] for q in paper8), 100.0)
        self.assertEqual([q['category_id'] for q in paper8], [1, 2, 3, 4, 5, 6, 7, 8])

        # 3. Save to SQLite, query stats, export -> reset -> import round-trip
        sid = db.save_subjective_exam_session(
            mode='mock_5_100',
            total_questions=5,
            score=82.5,
            max_score=100.0,
            time_spent_seconds=3600,
            details=[{'id': q['id'], 'score': 16.5} for q in paper5],
            username='เฟิส',
        )
        self.assertIsNotNone(sid)
        stats = db.get_subjective_exam_stats(username='เฟิส')
        self.assertEqual(stats['total_exams'], 1)
        self.assertEqual(stats['max_score'], 82.5)
        self.assertEqual(stats['passed_count'], 1)
        self.assertEqual(stats['top_tier_count'], 1)

        backup = db.export_user_data(username='เฟิส')
        self.assertEqual(backup['summary']['total_subjective_sessions'], 1)
        db.reset_all_statistics(username='เฟิส')
        self.assertEqual(db.get_subjective_exam_stats(username='เฟิส')['total_exams'], 0)

        ok, msg = db.import_user_data(backup, username='เฟิส')
        self.assertTrue(ok, msg)
        restored = db.get_subjective_exam_stats(username='เฟิส')
        self.assertEqual(restored['total_exams'], 1)
        self.assertEqual(restored['max_score'], 82.5)

    def test_study_checklist_crud_and_backup(self):
        import views.checklist_view as chk_view
        self.assertTrue(callable(chk_view.render_checklist_view))

        # 1. Verify automatic seeding of all 78 topics (50 objective + 28 subjective)
        items = db.get_study_checklist(username='เฟิส')
        self.assertEqual(len(items), 78, "Must seed exactly 78 checklist topics")
        obj_items = [i for i in items if i['part'] == 'objective']
        sub_items = [i for i in items if i['part'] == 'subjective']
        self.assertEqual(len(obj_items), 50, "Must have 50 objective topics (9 categories)")
        self.assertEqual(len(sub_items), 28, "Must have 28 subjective topics (5 categories)")

        # Verify distinct category counts
        self.assertEqual(len({i['category'] for i in obj_items}), 9)
        self.assertEqual(len({i['category'] for i in sub_items}), 5)

        # 2. Toggle completion and save note
        db.update_study_checklist_item('MCQ_01_01', is_completed=True, note='จำ ม.6 อสส. รักษาการ', username='เฟิส')
        db.update_study_checklist_item('SUB_05_05', is_completed=True, note='Parameterized Query ใช้ ? / %s', username='เฟิส')

        summary = db.get_study_checklist_summary(username='เฟิส')
        self.assertEqual(summary['done_all'], 2)
        self.assertEqual(summary['done_objective'], 1)
        self.assertEqual(summary['done_subjective'], 1)
        self.assertGreater(summary['pct_all'], 0.0)

        # 3. Export -> Reset -> Import round-trip
        backup = db.export_user_data(username='เฟิส')
        self.assertEqual(backup['summary']['total_checklist_items'], 78)
        self.assertEqual(backup['summary']['completed_checklist_items'], 2)

        db.reset_all_statistics(username='เฟิส')
        after_reset = db.get_study_checklist_summary(username='เฟิส')
        self.assertEqual(after_reset['total_all'], 78, "Topics must remain seeded after reset")
        self.assertEqual(after_reset['done_all'], 0, "Completion must be cleared after reset")

        ok, msg = db.import_user_data(backup, username='เฟิส')
        self.assertTrue(ok, msg)
        restored_sum = db.get_study_checklist_summary(username='เฟิส')
        self.assertEqual(restored_sum['done_all'], 2)
        restored_map = {i['id']: i for i in db.get_study_checklist(username='เฟิส')}
        self.assertEqual(restored_map['MCQ_01_01']['note'], 'จำ ม.6 อสส. รักษาการ')
        self.assertEqual(restored_map['SUB_05_05']['is_completed'], 1)

    def test_subjective_exam_bank_json(self):
        import views.subjective_bank_view as bank_view

        self.assertTrue(callable(bank_view.render_subjective_bank_view))
        items = bank_view.load_subjective_bank()
        self.assertEqual(len(items), 8, "Initial subjective_exam_bank.json must have 8 questions")

        ids = [q['id'] for q in items]
        self.assertEqual(len(ids), len(set(ids)), "All question IDs must be unique")

        required_fields = ('id', 'category', 'difficulty', 'question', 'model_answer', 'explanation')
        for q in items:
            for field in required_fields:
                self.assertTrue(q.get(field), f"Missing or empty field '{field}' in {q.get('id')}")
            self.assertIn(q['category_id'], range(1, 9))
            self.assertIn(q['difficulty_level'], (1, 2, 3))

        # Test filtering by category, difficulty, and status
        cat1 = bank_view.filter_bank(items, cat_id=1)
        self.assertEqual(len(cat1), 2)
        hard_qs = bank_view.filter_bank(items, diff_level=3)
        self.assertEqual(len(hard_qs), 2)

        mock_status_map = {
            'SUBJ-1.1-05': {'status': 'needs_review'},
            'SUBJ-1.1-06': {'status': 'mastered'},
        }
        new_qs = bank_view.filter_bank(items, status='new', status_map=mock_status_map)
        self.assertEqual(len(new_qs), 6)
        review_qs = bank_view.filter_bank(items, status='needs_review', status_map=mock_status_map)
        self.assertEqual([q['id'] for q in review_qs], ['SUBJ-1.1-05'])

    def test_subjective_attempts_crud_and_backup(self):
        # 1. Save two attempts for the same question: needs_review -> mastered
        aid1 = db.save_subjective_attempt(
            question_id='SUBJ-1.1-05',
            answer_text='def find_max(nums): pass',
            time_spent_seconds=320,
            self_status='needs_review',
            username='เฟิส',
        )
        self.assertIsNotNone(aid1)
        aid2 = db.save_subjective_attempt(
            question_id='SUBJ-1.1-05',
            answer_text='def find_max(nums):\n    if not nums: return None\n    m = nums[0]\n    for x in nums[1:]:\n        if x > m: m = x\n    return m',
            time_spent_seconds=410,
            self_status='mastered',
            username='เฟิส',
        )
        self.assertGreater(aid2, aid1)

        db.save_subjective_attempt(
            question_id='SUBJ-5-09',
            answer_text='1. Indexing 2. Redis Caching',
            time_spent_seconds=600,
            self_status='needs_review',
            username='เฟิส',
        )

        # 2. Verify latest status wins and summary counts are accurate
        smap = db.get_subjective_attempt_status_map(username='เฟิส')
        self.assertEqual(smap['SUBJ-1.1-05']['status'], 'mastered')
        self.assertEqual(smap['SUBJ-1.1-05']['attempts'], 2)
        self.assertEqual(smap['SUBJ-1.1-05']['last_time_seconds'], 410)
        self.assertEqual(smap['SUBJ-5-09']['status'], 'needs_review')

        summary = db.get_subjective_attempt_summary(username='เฟิส')
        self.assertEqual(summary['practiced_questions'], 2)
        self.assertEqual(summary['mastered'], 1)
        self.assertEqual(summary['needs_review'], 1)
        self.assertEqual(summary['total_attempts'], 3)

        hist = db.get_subjective_attempt_history(question_id='SUBJ-1.1-05', username='เฟิส')
        self.assertEqual(len(hist), 2)
        self.assertEqual(hist[0]['self_status'], 'mastered')

        # 3. Export -> Reset -> Import round-trip
        backup = db.export_user_data(username='เฟิส')
        self.assertEqual(backup['summary']['total_subjective_attempts'], 3)
        self.assertEqual(len(backup['subjective_attempts']), 3)

        db.reset_all_statistics(username='เฟิส')
        self.assertEqual(db.get_subjective_attempt_summary(username='เฟิส')['total_attempts'], 0)

        ok, msg = db.import_user_data(backup, username='เฟิส')
        self.assertTrue(ok, msg)
        restored_sum = db.get_subjective_attempt_summary(username='เฟิส')
        self.assertEqual(restored_sum['total_attempts'], 3)
        self.assertEqual(restored_sum['mastered'], 1)
        self.assertEqual(restored_sum['needs_review'], 1)

    def test_portal_and_study_mode_knowledge_features(self):
        import exam_config
        import views.portal_view as portal_view
        import views.knowledge_view as kv

        # 1. Default session state starts in 'portal' mode
        class DummyState(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__

        st_state = DummyState()
        quiz_engine.init_session_state(st_state)
        self.assertEqual(st_state.app_mode, 'home')
        self.assertEqual(st_state.study_page, 'knowledge')
        self.assertTrue(callable(portal_view.render_portal_view))

        # Verify Streamlit Multi-page files exist
        base_dir = os.path.dirname(__file__)
        for rel_path in ('app.py', os.path.join('pages', '1_study.py'), os.path.join('pages', '2_exam.py')):
            self.assertTrue(os.path.exists(os.path.join(base_dir, rel_path)), f"Missing multipage file: {rel_path}")

        # 2. All 7 knowledge_base files exist, map to valid OAG categories, and have template + `> 💡`
        docs = kv.load_markdown_files()
        valid_cat_ids = {c['id'] for c in exam_config.get_oag_9_categories()}
        self.assertEqual(len(kv.FILE_TO_OAG_CAT_ID), 7)
        for fname, cat_id in kv.FILE_TO_OAG_CAT_ID.items():
            self.assertIn(fname, docs, f"Missing knowledge_base file: {fname}")
            self.assertIn(cat_id, valid_cat_ids, f"Invalid OAG category id: {cat_id}")
            self.assertIn('[รอวางตัวบทเต็มจากกฤษฎีกา]', docs[fname])
            bulb_blocks = kv.extract_highlight_blocks(docs[fname], include_alerts=False)
            self.assertGreaterEqual(len(bulb_blocks), 1, f"{fname} must have at least one `> 💡` block")

        # 3. Highlight extractor & keyword filter
        sample_md = "## หัวข้อ\n\nข้อความทั่วไป\n\n> 💡 จุดจำ: แจ้งภายใน 72 ชั่วโมง\n\n> [!WARNING]\n> จุดหลอก"
        only_bulb = kv.extract_highlight_blocks(sample_md, include_alerts=False)
        self.assertEqual(len(only_bulb), 1)
        self.assertIn('72 ชั่วโมง', only_bulb[0])
        with_alerts = kv.extract_highlight_blocks(sample_md, include_alerts=True)
        self.assertEqual(len(with_alerts), 2)

        filtered, cnt = kv.filter_markdown_by_keyword(sample_md, '72 ชั่วโมง')
        self.assertEqual(cnt, 1)
        self.assertIn('<mark', filtered)

if __name__ == '__main__':
    unittest.main()



