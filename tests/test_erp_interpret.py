"""Real saved-model adapter contracts; never fits or re-evaluates holdout."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_interpret import interpret
from model_store import load_model


class ErpAdapterTests(unittest.TestCase):
    def test_department_salary_rank_max_min_contract(self):
        for question, operation in [
            ("평균 연봉이 가장 높은 부서는 어디야?", "MAX"),
            ("평균 연봉이 가장 낮은 부서는 어디야?", "MIN"),
            ("2025-12-31 기준 평균 연봉이 가장 높은 부서는 어디야?", "MAX"),
        ]:
            with self.subTest(question=question):
                request = self.request([question]); request["defaultAsOf"] = "2025-12-31"
                value = interpret(request, self.model)
                self.assertEqual(value["status"], "ANALYSIS_READY", value)
                self.assertEqual(value["intent"], "DEPT_SALARY_RANK")
                self.assertEqual(value["operations"], [operation])
                self.assertEqual(value["measures"], ["ANNUAL_BASE"])
                self.assertEqual(value["as_of"], "2025-12-31")
                self.assertEqual(value["organizations"], [])
                self.assertFalse(value["gate_allowed"])

    def test_department_headcount_rank_max_min_contract(self):
        for question, operation in [
            ("직원 수가 가장 많은 부서는 어디야?", "MAX"),
            ("직원 수가 가장 적은 부서는 어디야?", "MIN"),
            ("2025-12-31 기준 직원 수가 가장 많은 부서는 어디야?", "MAX"),
        ]:
            with self.subTest(question=question):
                request = self.request([question]); request["defaultAsOf"] = "2025-12-31"
                value = interpret(request, self.model)
                self.assertEqual(value["status"], "ANALYSIS_READY", value)
                self.assertEqual(value["intent"], "DEPT_HEADCOUNT_RANK")
                self.assertEqual(value["operations"], [operation])
                self.assertEqual(value["measures"], ["HEADCOUNT"])
                self.assertEqual(value["as_of"], "2025-12-31")
                self.assertEqual(value["organizations"], [])
                self.assertFalse(value["gate_allowed"])

    def test_unsupported_analytics_do_not_fall_back_to_headcount(self):
        from datetime import date
        from nlu import Nlu
        nlu = Nlu(business_date=date(2026, 12, 21))
        questions = [
            "2025년 실적이 가장 높은 부서는 어디야?",
            "2025년 부서별 실적을 비교해줘.",
            "2025년 경영기획 부서의 직원별 성과를 비교해줘.",
            "2025년 경영기획 부서에서 기여도가 가장 높은 직원은 누구야?",
            "평균 연봉이 가장 낮은 부서 3개를 알려줘.",
            "경영기획과 영업의 평균 연봉 차이는 얼마야?",
            "평균 연봉이 6천만 원 이상인 부서를 알려줘.",

        ]
        for question in questions:
            with self.subTest(question=question):
                value = nlu.analyze(question)
                self.assertEqual(value.parse_status, "IN_DOMAIN_UNSUPPORTED")
                self.assertIn("ANALYTICS_OPERATION_UNAVAILABLE", value.hold_reasons)

    def test_unsupported_analytics_adapter_message_is_not_headcount_only(self):
        for question in [
            "2025년 실적이 가장 높은 부서는 어디야?",
            "평균 연봉이 가장 낮은 부서 3개를 알려줘.",
            "평균 연봉이 6천만 원 이상인 부서를 알려줘.",

        ]:
            with self.subTest(question=question):
                result = interpret(self.request([question]), self.model)
                self.assertIn(result["status"], {"UNSUPPORTED", "IN_DOMAIN_UNSUPPORTED"})
                self.assertNotIn("HEADCOUNT만 지원", result["message"])
                self.assertNotEqual(result["status"], "ANALYSIS_READY")
                self.assertFalse(result["gate_allowed"])

    def test_department_performance_aliases_and_year(self):
        for question in ['영업부 성과 분석해 줘', '영업 성과 보여줘', 'SALES 성과 분석', '2025년 영업부 성과 분석해 줘']:
            request = self.request([question])
            request['organizations'] = [{'id':'SALES','name':'영업 (가상)'}, {'id':'SALES_T1','name':'영업 가상 팀1'}]
            value = interpret(request, self.model)
            self.assertEqual(value['status'], 'ANALYSIS_READY', value)
            self.assertEqual(value['intent'], 'DEPT_PERFORMANCE', value)
            self.assertEqual(value['organizations'], [{'dataset':request['dataset'],'id':'SALES'}])
            self.assertEqual(value['operations'], ['LIST'])
            if question.startswith('2025년'):
                self.assertEqual(value['query_period'], ['2025-01-01','2026-01-01'])

    def test_department_alias_collision_never_selects_arbitrarily(self):
        request = self.request(['영업부 성과 분석해 줘'])
        request['organizations'] = [{'id':'SALES','name':'영업 (가상)'}, {'id':'OTHER','name':'영업부'}]
        value = interpret(request, self.model)
        self.assertNotEqual(value['status'], 'ANALYSIS_READY', value)

    def test_screen_date_default_explicit_override_and_new_question(self):
        for messages, expected in [
            (["영업 가상 팀1의 직원 수를 알려줘"], "2024-10-28"),
            (["2023-12-31 기준 영업 가상 팀1의 직원 수를 알려줘"], "2023-12-31"),
            (["2023-12-31 기준 영업 가상 팀1의 직원 수를 알려줘", "회계재무 직원 수 알려줘"], "2024-10-28")]:
            request=self.request(messages);request["defaultAsOf"]="2024-10-28"
            value=interpret(request,self.model)
            self.assertEqual(value["status"],"ANALYSIS_READY",value)
            self.assertEqual(value["intent"],"EMP_COUNT",value)
            self.assertEqual(value["as_of"],expected,value)
            self.assertNotIn("as_of",value["missing_required"])
        self.assertEqual(value["organizations"][0]["id"],"FIN")

    def test_date_only_completes_pending_but_does_not_reexecute_completed_query(self):
        value=interpret(self.request(["영업 가상 팀1의 직원 수를 알려줘","2024-12-01"]),self.model)
        self.assertEqual(value["status"],"ANALYSIS_READY",value)
        self.assertEqual(value["intent"],"EMP_COUNT");self.assertEqual(value["as_of"],"2024-12-01")
        for messages in [["2024-12-01"],["2025-12-31 기준 영업 가상 팀1 직원 수 알려줘","2024-12-01"]]:
            value=interpret(self.request(messages),self.model)
            self.assertEqual(value["status"],"TARGET_UNRESOLVED",value)
            self.assertIsNone(value["intent"]);self.assertIn("날짜만으로",value["message"])

        value=interpret(self.request(["2025-12-31 기준 영업 가상 팀1 직원 수 알려줘", "2024-12-01", "2025-12-31 기준 회계재무 직원 수 알려줘"]),self.model)
        self.assertEqual(value["status"],"ANALYSIS_READY",value)
        self.assertEqual(value["organizations"][0]["id"],"FIN")

    def test_screen_default_never_hides_invalid_date_or_period(self):
        request=self.request(["2024-99-99 기준 영업 가상 팀1 직원 수 알려줘"]);request["defaultAsOf"]="2024-10-28"
        self.assertNotEqual(interpret(request,self.model)["status"],"ANALYSIS_READY")
        request=self.request(["2025년 영업 가상 팀1 직원 수 알려줘"]);request["defaultAsOf"]="2024-10-28"
        self.assertNotEqual(interpret(request,self.model)["status"],"ANALYSIS_READY")

    def synonym_request(self, messages):
        request=self.request(messages)
        request['organizations']=[{'id':'LOGISTICS','name':'물류구매 (가상)'}, {'id':'SALES','name':'영업 (가상)'}]
        return request

    def test_performance_synonyms_and_explicit_operation_precedence(self):
        from datetime import date
        from nlu import Nlu, Organization
        nlu=Nlu(business_date=date(2026,12,17),model=self.model,
                allowed_orgs=[Organization('LOGISTICS','물류구매 (가상)'),Organization('SALES','영업 (가상)')])
        for question, expected in [
            ('물류구매부 성과 분석해 줘','DEPT_PERFORMANCE'),('물류구매부 실적 분석해 줘','DEPT_PERFORMANCE'),
            ('영업부 성과','DEPT_PERFORMANCE'),('영업부 실적','DEPT_PERFORMANCE'),
            ('물류구매부 목록 보여줘','DEPT_LIST'),('물류구매부 직원 수 알려줘','EMP_COUNT'),
            ('물류구매부 실적 추세 보여줘','TREND'),('물류구매부 성과 추세 보여줘','TREND')]:
            with self.subTest(question=question):
                parsed=nlu.analyze(question)
                self.assertEqual(parsed.intent_candidate,expected)
                value=interpret(self.synonym_request([question]),self.model)
                self.assertEqual(value['intent'],expected)
                if expected=='DEPT_PERFORMANCE':
                    self.assertEqual(value['status'],'ANALYSIS_READY');self.assertEqual(value['operations'],['LIST'])
                    self.assertEqual(value['organizations'][0]['id'],'SALES' if question.startswith('영업') else 'LOGISTICS')
                if expected=='TREND':
                    self.assertEqual(value['status'],'UNSUPPORTED');self.assertEqual(value['operations'],['TREND'])
                self.assertFalse(value['gate_allowed'])

    def test_performance_synonyms_override_different_classifier_proposals(self):
        from datetime import date
        from unittest.mock import Mock
        from nlu import Nlu, Organization
        for label in ['EMP_LIST','TREND','PERFORMANCE']:
            model=Mock();model.predict.return_value=[label]
            nlu=Nlu(business_date=date(2026,12,17),model=model,allowed_orgs=[Organization('SALES','영업 (가상)')])
            for term in ['성과','실적']:
                parsed=nlu.analyze('영업부 '+term)
                self.assertEqual(parsed.first_intent,label)
                self.assertEqual(parsed.intent_candidate,'DEPT_PERFORMANCE')
            model.fit.assert_not_called()

    def test_performance_synonyms_preserve_periods_and_scope_safety(self):
        for term in ['성과','실적']:
            for prefix, period in [('2025년 ',['2025-01-01','2026-01-01']),
                                   ('2025-01-01~2025-04-01 ',['2025-01-01','2025-04-01'])]:
                value=interpret(self.synonym_request([prefix+'물류구매부 '+term+' 분석해 줘']),self.model)
                self.assertEqual(value['intent'],'DEPT_PERFORMANCE');self.assertEqual(value['query_period'],period)
            request=self.synonym_request(['물류구매부 '+term]);request['organizations'].append({'id':'OTHER','name':'물류구매부'})
            self.assertNotEqual(interpret(request,self.model)['status'],'ANALYSIS_READY')
            request=self.synonym_request(['물류구매부 '+term]);request['organizations']=[{'id':'SALES','name':'영업 (가상)'}]
            self.assertNotEqual(interpret(request,self.model)['status'],'ANALYSIS_READY')

    def test_performance_synonyms_do_not_replace_other_business_requests(self):
        for term in ['성과','실적']:
            for suffix in ['목록 보여줘','직원 명단 보여줘','직원 수 알려줘',
                           '직원 SYN-E00001 상세 정보','비교해 줘','상관 분석해 줘',
                           '추세와 비교 보여줘','분석하고 직원 명단도 보여줘']:
                value=interpret(self.synonym_request(['물류구매부 '+term+' '+suffix]),self.model)
                self.assertNotEqual(value['intent'],'DEPT_PERFORMANCE',(term,suffix,value))
                self.assertFalse(value['gate_allowed'])

    def test_department_contract_salary_questions_and_dates(self):
        for question, expected in [('전체 부서의 평균 연봉을 비교해줘.','2025-12-31'),
                                   ('부서별 평균 연봉','2025-12-31'),
                                   ('2024년 부서별 평균 연봉은?','2024-12-31'),
                                   ('2024-10-28 기준 부서별 평균 연봉','2024-10-28')]:
            with self.subTest(question=question):
                request=self.request([question]);request['defaultAsOf']='2025-12-31'
                value=interpret(request,self.model)
                self.assertEqual(value['intent'],'DEPT_SALARY_AVG',value)
                self.assertEqual(value['status'],'ANALYSIS_READY',value)
                self.assertEqual(value['operations'],['AVERAGE']);self.assertEqual(value['measures'],['ANNUAL_BASE'])
                self.assertEqual(value['as_of'],expected);self.assertEqual(value['organizations'],[])
                self.assertFalse(value['gate_allowed'])

    def test_department_contract_salary_date_followup_and_switch(self):
        value=interpret(self.request(['부서별 평균 연봉','2024-12-31']),self.model)
        self.assertEqual(value['intent'],'DEPT_SALARY_AVG',value);self.assertEqual(value['as_of'],'2024-12-31')
        request=self.request(['부서별 평균 연봉','영업 가상 팀1 직원 수']);request['defaultAsOf']='2025-12-31'
        value=interpret(request,self.model);self.assertEqual(value['intent'],'EMP_COUNT',value)
        request=self.request(['영업 가상 팀1 직원 수','전체 부서의 평균 연봉을 비교해줘']);request['defaultAsOf']='2025-12-31'
        value=interpret(request,self.model);self.assertEqual(value['intent'],'DEPT_SALARY_AVG',value);self.assertEqual(value['organizations'],[])

    def test_department_contract_salary_does_not_widen_other_requests(self):
        for question in ['미등록부서 부서별 평균 연봉','영업 가상 팀1 부서별 평균 연봉',
                         '부서별 평균 연봉 추세','부서별 평균 연봉과 직원 수',
                         'SYN-E00001 부서별 평균 연봉','부서별 직원 수를 표로 보여줘']:
            value=interpret(self.request([question]),self.model)
            self.assertNotEqual(value['intent'],'DEPT_SALARY_AVG',value)

    def test_department_headcount_is_explicit_and_uses_screen_or_question_date(self):
        for messages, expected in [(['부서별 직원 수를 표로 보여줘'],'2025-12-31'),
                                   (['2024-12-01 기준 부서별 직원 수를 표로 보여줘'],'2024-12-01')]:
            request=self.request(messages);request['defaultAsOf']='2025-12-31'
            value=interpret(request,self.model)
            self.assertEqual(value['status'],'ANALYSIS_READY',value);self.assertEqual(value['intent'],'DEPT_HEADCOUNT')
            self.assertEqual(value['operations'],['COUNT']);self.assertEqual(value['measures'],['HEADCOUNT'])
            self.assertEqual(value['as_of'],expected);self.assertEqual(value['organizations'],[]);self.assertFalse(value['gate_allowed'])

    def test_department_headcount_date_followup_and_single_department_switch(self):
        value=interpret(self.request(['부서별 직원 수를 표로 보여줘','2025-12-31']),self.model)
        self.assertEqual(value['status'],'ANALYSIS_READY',value);self.assertEqual(value['intent'],'DEPT_HEADCOUNT');self.assertEqual(value['organizations'],[])
        request=self.request(['2025-12-31 기준 영업 가상 팀1 직원 수','부서별 직원 수를 표로 보여줘']);request['defaultAsOf']='2025-12-31'
        value=interpret(request,self.model);self.assertEqual(value['intent'],'DEPT_HEADCOUNT');self.assertEqual(value['organizations'],[])
        request=self.request(['부서별 직원 수를 표로 보여줘','영업 가상 팀1 직원 수']);request['defaultAsOf']='2025-12-31'
        value=interpret(request,self.model);self.assertEqual(value['intent'],'EMP_COUNT');self.assertEqual(value['organizations'][0]['id'],'SALES_T1')

    def test_department_headcount_does_not_widen_named_or_other_metric_requests(self):
        for question in ['영업 가상 팀1 부서별 직원 수','미등록부서 부서별 직원 수',
                         '부서별 직원 수 추세','부서별 직원 수와 성과','부서별 직원 수 FTE','부서별 직원 목록']:
            value=interpret(self.request([question]),self.model)
            self.assertNotEqual(value['intent'],'DEPT_HEADCOUNT',value);self.assertFalse(value['gate_allowed'])

    @classmethod
    def setUpClass(cls):
        cls.model = load_model()

    def request(self, messages):
        return {"requestId": "request", "dataset": "SYN-full-009a46312bca", "businessDate": "2026-12-10",
                "candidateVersion": "snapshot", "organizations": [{"id": "SALES_T1", "name": "영업 가상 팀1"},
                {"id": "FIN", "name": "회계재무"}], "messages": messages}

    def test_natural_lookup_seven_questions(self):
        cases = [('SYN-E00001','EMP_REPORT','SYN-E00001'),
          ('2025-12-31 기준 직원 SYN-E00032의 상세 정보를 보여줘.','EMP_REPORT','SYN-E00032'),
          ('SYN-E00001의 평가 결과를 보여줘','EMP_REPORT','SYN-E00001'),
          ('기획실','DEPT_LIST',None),('기획실 직원 명단','EMP_LIST',''),
          ('기획실의 평가 통계','DEPT_STATS',''),('이 직원의 평가 추세를 보여줘','EMP_TREND','@CURRENT')]
        for question,intent,query in cases:
            with self.subTest(question=question):
                request=self.request([question]);request['organizations'].append({'id':'PLAN','name':'기획실'})
                result=interpret(request,self.model)
                self.assertEqual(result['status'],'ANALYSIS_READY')
                self.assertEqual(result['intent'],intent);self.assertEqual(result.get('employee_query'),query)
                self.assertEqual(result['budget_used'],0);self.assertFalse(result['gate_allowed'])

    def test_employee_particles_names_positions_and_invalid_identifiers(self):
        cases = [('직원 SYN-E00032의 상세 정보','SYN-E00032'),('직원 SYN-E00032 의 상세 정보','SYN-E00032'),
          ('syn-e00032 직원 정보','SYN-E00032'),('직원 김철수의 상세 정보','김철수'),('김철수 직원 정보','김철수')]
        for question,query in cases:
            with self.subTest(question=question):
                result=interpret(self.request([question]),self.model)
                self.assertEqual(result['status'],'ANALYSIS_READY');self.assertEqual(result['employee_query'],query)
        for question in ['SYN-INVALID 직원 정보','직원 ???의 상세 정보']:
            result=interpret(self.request([question]),self.model);self.assertTrue(result.get('employee_query'))
        self.assertNotEqual(interpret(self.request(['SYN-E00001 SYN-E00032 직원 정보']),self.model)['status'],'ANALYSIS_READY')

    def test_pending_employee_change_uses_switch_and_does_not_merge_old_identity(self):
        from dialogue import Dialogue
        from nlu import Nlu,Organization
        from datetime import date
        d=Dialogue(Nlu(business_date=date(2026,12,14),model=self.model,allowed_orgs=[Organization('A','연구실'),Organization('B','연구실')]))
        first=d.reply('연구실 SYN-E00001 직원 정보 보여줘',turn_id='0')
        self.assertEqual(first.status,'ENTITY_CONFIRMATION_REQUIRED')
        switch=d.reply('SYN-E00032 직원 정보 보여줘',turn_id='1')
        self.assertEqual(switch.status,'ASK_SWITCH_CONFIRMATION')
        result=d.reply('응',turn_id='2')
        self.assertEqual(result.interpretation.employee_query,'SYN-E00032');self.assertEqual(result.interpretation.organizations,[])
        self.assertEqual(result.status,'ANALYSIS_READY');self.assertEqual(result.clarification_budget_used,2)

    def test_lookup_period_and_unknown_organization_stay_bounded(self):
        value=interpret(self.request(['SYN-E00001 평가 추세 2025-01-01~2026-01-01']),self.model)
        self.assertEqual(value['query_period'],['2025-01-01','2026-01-01']);self.assertEqual(value['intent'],'EMP_TREND')
        self.assertNotEqual(interpret(self.request(['미등록부 직원 명단']),self.model)['status'],'ANALYSIS_READY')

    def test_personnel_information_repro_needs_no_measure_confirmation(self):
        questions = ['영업 가상 팀1 인원 정보, 2025-01-01',
                     '영업 가상 팀1 직원 정보, 2025-01-01',
                     '영업 가상 팀1 직원 상세 정보, 2025-01-01',
                     '2025-01-01 영업 가상 팀1 인원 정보']
        for question in questions:
            with self.subTest(question=question):
                value = interpret(self.request([question]), self.model)
                self.assertEqual(value['status'], 'ANALYSIS_READY')
                self.assertEqual(value['intent'], 'EMP_REPORT')
                self.assertEqual(value['operations'], ['LIST'])
                self.assertEqual(value['measures'], [])
                self.assertEqual(value['employee_query'], '')
                self.assertEqual(value['as_of'], '2025-01-01')
                self.assertEqual(value['budget_used'], 0)
                self.assertFalse(value['gate_allowed'])

    def test_personnel_information_keeps_organization_confirmation_and_count_fte_policy(self):
        for question in ['영업 가상 팀1 인원 수, 2025-01-01', '영업 가상 팀1 몇 명, 2025-01-01']:
            value = interpret(self.request([question]), self.model)
            self.assertEqual(value['intent'], 'EMP_COUNT')
            self.assertEqual(value['operations'], ['COUNT'])
        for question in ['영업 가상 팀1 FTE, 2025-01-01', '영업 가상 팀1 인원 정보 FTE, 2025-01-01']:
            self.assertEqual(interpret(self.request([question]), self.model)['status'], 'UNSUPPORTED')
        request = self.request(['연구실 인원 정보, 2025-01-01'])
        request['organizations'] = [{'id':'A','name':'연구실'},{'id':'B','name':'연구실'}]
        value = interpret(request, self.model)
        self.assertEqual(value['status'], 'ENTITY_CONFIRMATION_REQUIRED')
        self.assertEqual(value['missing_required'], ['organization'])
        request['messages'].append('B')
        value = interpret(request, self.model)
        self.assertEqual((value['status'], value['intent']), ('ANALYSIS_READY', 'EMP_REPORT'))
        self.assertEqual(value['budget_used'], 1)
        self.assertEqual(value['as_of'], '2025-01-01')

    def test_employee_report_name_code_and_department(self):
        for question, query in [('김철수 직원 정보 보여줘.', '김철수'), ('김정의 직원 정보 보여줘.', '김정의'), ('SYN-E00001 직원 정보 보여줘', 'SYN-E00001'), ('2025-12-31 기준 영업 가상 팀1 부서 직원 정보 보여줘.', '')]:
            with self.subTest(question=question):
                value = interpret(self.request([question]), self.model)
                self.assertEqual(value['status'], 'ANALYSIS_READY')
                self.assertEqual(value['intent'], 'EMP_REPORT')
                self.assertEqual(value['employee_query'], query)
                self.assertFalse(value['gate_allowed'])
        value = interpret(self.request(['2025-12-31 기준 영업 가상 팀1 부서 직원 정보 보여줘.']), self.model)
        self.assertEqual(value['organizations'], [{'dataset': self.request([])['dataset'], 'id': 'SALES_T1'}])

    def test_exact_org_span_is_not_a_second_fuzzy_organization(self):
        from nlu import Organization, extract_org
        orgs = [Organization('RD', '연구개발 (가상)'),
                Organization('RD_T1', '연구개발 가상 팀1'),
                Organization('RD_T2', '연구개발 가상 팀2')]
        question = '2025-12-31 기준 연구개발 (가상) 부서의 직접 주 소속 직원 수 알려줘'
        entities = extract_org(question, orgs)
        self.assertEqual(len(entities), 1)
        self.assertEqual(entities[0].selected.id, 'RD')
        request = self.request([question])
        request['organizations'] = [{'id': o.id, 'name': o.name} for o in orgs]
        result = interpret(request, self.model)
        self.assertEqual(result['status'], 'ANALYSIS_READY')
        self.assertEqual(result['organizations'], [{'dataset': request['dataset'], 'id': 'RD'}])
        # The same partial expression at a different position is still real input.
        for suffix in (' 연구개발 직원 수', ' 연구개발 가상 팀1 직원 수'):
            request['messages'] = [question + suffix]
            self.assertEqual(len(extract_org(request['messages'][0], orgs)), 2)
            self.assertEqual(interpret(request, self.model)['status'], 'UNSUPPORTED')

    def test_org_span_resolution_keeps_confirmation_and_unknown_guards(self):
        from nlu import Organization, extract_org
        cases = [('기획실', [Organization('A', '기획실')], 'EXACT'),
                 ('기획실', [Organization('A', '기획실'), Organization('B', '기획실')], 'AMBIGUOUS'),
                 ('영업팀', [Organization('A', '영업부')], 'CONFIRM_REQUIRED'),
                 ('미등록부', [], 'NOT_FOUND')]
        for name, orgs, status in cases:
            with self.subTest(name=name, status=status):
                entities = extract_org(name + ' 직원 수', orgs)
                self.assertEqual(len(entities), 1)
                self.assertEqual(entities[0].status, status)
                if status != 'EXACT':
                    self.assertIsNone(entities[0].selected)

    def test_fragmented_explicit_headcount_sets_and_preserves_count_intent(self):
        from dialogue import Dialogue
        from nlu import Nlu, Organization
        from datetime import date
        messages = ['영업 (가상) (SALES)', '직접 소속 인원', '2025-12-31']
        for model in (None, self.model):
            with self.subTest(classifier=model is not None):
                dialogue = Dialogue(Nlu(business_date=date(2026, 12, 16), model=model,
                                       allowed_orgs=[Organization('SALES', '영업 (가상)')]))
                dialogue.reply(messages[0], turn_id='0')
                second = dialogue.reply(messages[1], turn_id='1')
                self.assertEqual(second.interpretation.intent_candidate, 'EMP_COUNT')
                final = dialogue.reply(messages[2], turn_id='2')
                self.assertEqual(final.status, 'ANALYSIS_READY')
                self.assertEqual(final.interpretation.intent_candidate, 'EMP_COUNT')
                request = self.request(messages)
                request['organizations'] = [{'id': 'SALES', 'name': '영업 (가상)'}]
                result = interpret(request, model)
                self.assertEqual((result['status'], result['intent'], result['operations'], result['measures'], result['as_of']),
                                 ('ANALYSIS_READY', 'EMP_COUNT', ['COUNT'], ['HEADCOUNT'], '2025-12-31'))
                self.assertEqual(result['organizations'], [{'dataset': request['dataset'], 'id': 'SALES'}])
                self.assertEqual(result['missing_required'], [])
                self.assertFalse(result['gate_allowed'])

    def test_complete_slots_without_intent_are_not_ready_or_defaulted(self):
        from nlu import Interpretation, refresh
        value = Interpretation('조건만 있는 초안', operations=['LIST'])
        refresh(value)
        self.assertNotEqual(value.parse_status, 'ANALYSIS_READY')
        self.assertIn('intent', value.missing_required)
        self.assertIsNone(value.intent_candidate)
        for model in (None, self.model):
            request = self.request(['영업 (가상) (SALES)', '2025-12-31'])
            request['organizations'] = [{'id': 'SALES', 'name': '영업 (가상)'}]
            result = interpret(request, model)
            self.assertNotEqual(result['status'], 'ANALYSIS_READY')
            self.assertNotIn('COUNT', result['operations'])
            self.assertNotEqual(result['intent'], 'EMP_COUNT')

    def test_actual_question_and_headcount_confirmation(self):
        messages = ['2025년 12월 31일 영업 가상 팀1의 재직 인원수는?']
        first = interpret(self.request(messages), self.model)
        self.assertEqual(first['intent'], 'EMP_COUNT')
        self.assertEqual(first['missing_required'], ['measures'])
        self.assertEqual(first['budget_used'], 1)
        ready = interpret(self.request(messages + ['실제 직원 수']), self.model)
        self.assertEqual(ready['status'], 'ANALYSIS_READY')
        self.assertEqual(ready['organizations'], [{'dataset': 'SYN-full-009a46312bca', 'id': 'SALES_T1'}])
        self.assertEqual((ready['as_of'], ready['operations'], ready['measures']), ('2025-12-31', ['COUNT'], ['HEADCOUNT']))
        self.assertFalse(ready['gate_allowed'])
        self.assertNotIn('headcount', ready)

    def test_switch_confirmation_and_budget_replay(self):
        messages = ['영업 가상 팀1 인원은?', '회계재무 인원은?', '모르겠어']
        pending = interpret(self.request(messages), self.model)
        self.assertEqual(pending['budget_used'], 3)
        self.assertEqual(pending['status'], 'ASK_SWITCH_CONFIRMATION')
        self.assertIn('회계재무 인원은?', pending['message'])
        for answer in ('응', '아니', '모르겠어'):
            final = interpret(self.request(messages + [answer]), self.model)
            self.assertEqual(final['budget_used'], 3)
            self.assertEqual(final['status'], 'CLARIFICATION_LIMIT')

    def test_unsupported_modes_are_not_mapped_to_count(self):
        for text in ('2025-12-31 영업 가상 팀1 FTE 인원은?', '2025-12-31 영업 가상 팀1 하위 포함 직원 수',
                     '2025-12-31 영업 가상 팀1 회계재무 직원 수'):
            result = interpret(self.request([text]), self.model)
            self.assertEqual(result['status'], 'UNSUPPORTED')
            self.assertFalse(result['gate_allowed'])

    def test_invalid_and_ambiguous_inputs_do_not_become_ready(self):
        request = self.request(['인원수는?'])
        with self.assertRaises(ValueError): interpret({**request, 'role': 'DEVELOPER'}, self.model)
        with self.assertRaises(ValueError): interpret({**request, 'messages': ['x'] * 17}, self.model)
        request['organizations'] = [{'id': 'A', 'name': '연구실'}, {'id': 'B', 'name': '연구실'}]
        request['messages'] = ['2025-12-31 연구실 직원 수']
        self.assertNotEqual(interpret(request, self.model)['status'], 'ANALYSIS_READY')

    def test_named_organization_list_is_not_an_employee_list(self):
        request=self.request(['영업부 목록 보여줘'])
        request['organizations']=[{'id':'SALES','name':'영업부'}]
        result=interpret(request,self.model)
        self.assertEqual(result['intent'],'DEPT_LIST')
        self.assertEqual(result['status'],'ANALYSIS_READY')
        self.assertEqual(result['operations'],['LIST'])
        self.assertEqual(result['organizations'],[{'dataset':request['dataset'],'id':'SALES'}])

    def test_department_list_without_selection_does_not_invent_a_date_or_allowlist(self):
        result=interpret(self.request(['부서 목록 보여줘']),self.model)
        self.assertEqual((result['intent'],result['status']),('DEPT_LIST','ANALYSIS_READY'))
        self.assertEqual(result['organizations'],[])
        self.assertIsNone(result['as_of'])
        self.assertEqual((result['missing_required'],result['budget_used']),([],0))
        self.assertFalse(result['gate_allowed'])

    def test_department_duplicate_names_require_id_confirmation(self):
        request=self.request(['연구실 목록 보여줘'])
        request['organizations']=[{'id':'A','name':'연구실'},{'id':'B','name':'연구실'}]
        ambiguous=interpret(request,self.model)
        self.assertEqual(ambiguous['status'],'ENTITY_CONFIRMATION_REQUIRED')
        self.assertEqual(ambiguous['organizations'],[])
        request['messages'].append('B')
        confirmed=interpret(request,self.model)
        self.assertEqual((confirmed['intent'],confirmed['status']),('DEPT_LIST','ANALYSIS_READY'))
        self.assertEqual(confirmed['organizations'],[{'dataset':request['dataset'],'id':'B'}])
        self.assertLessEqual(confirmed['budget_used'],3)

    def test_department_unsupported_conditions_and_unknown_target_do_not_execute(self):
        for text in ['부서 하위 조직 목록 보여줘','부서 목록 FTE 보여줘',
                     '영업 가상 팀1 회계재무 부서 목록','부서 목록 연봉 1000만원 이상',
                     '2025-01-01부터 2025-12-31까지 부서 목록','목록 보여줘']:
            with self.subTest(text=text):
                self.assertNotEqual(interpret(self.request([text]),self.model)['status'],'ANALYSIS_READY')
        self.assertNotEqual(interpret(self.request(['미등록부 목록 보여줘']),self.model)['status'],'ANALYSIS_READY')

    def test_explicit_employee_list_connects_existing_employee_report(self):
        result=interpret(self.request(['영업 가상 팀1 직원 명단']),self.model)
        self.assertEqual(result['intent'],'EMP_LIST')
        self.assertEqual(result['status'],'ANALYSIS_READY')
        self.assertEqual(result['employee_query'],'')

    def test_count_prompt_headcount_labels_are_executable(self):
        for label in ['직접 소속 인원', '직접 주 소속 인원']:
            with self.subTest(label=label):
                result=interpret(self.request(['2025-12-31 기준 영업 가상 팀1 '+label+' 수']),self.model)
                self.assertEqual(result['status'],'ANALYSIS_READY')
                self.assertEqual(result['intent'],'EMP_COUNT')
                self.assertEqual(result['measures'],['HEADCOUNT'])
        result=interpret(self.request(['2025-12-31 기준 영업 가상 팀1 인원은?', '직접 소속 인원']),self.model)
        self.assertEqual(result['status'],'ANALYSIS_READY')
        self.assertEqual(result['measures'],['HEADCOUNT'])

    def test_unsupported_fte_does_not_hide_new_employee_switch(self):
        messages=['2025-12-31 기준 영업 가상 팀1 FTE', '직원 SYN-INVALID의 상세 정보']
        result=interpret(self.request(messages),self.model)
        self.assertEqual(result['status'],'ASK_SWITCH_CONFIRMATION')
        self.assertFalse(result['gate_allowed'])
        result=interpret(self.request(messages+['응']),self.model)
        self.assertEqual(result['status'],'ANALYSIS_READY')
        self.assertEqual(result['intent'],'EMP_REPORT')
        self.assertEqual(result['employee_query'],'SYN-INVALID')

    def test_adapter_never_trains(self):
        from sklearn.pipeline import Pipeline
        with patch.object(Pipeline, 'fit', side_effect=AssertionError('runtime training prohibited')):
            self.assertFalse(interpret(self.request(['영업 가상 팀1 인원은?']), self.model)['gate_allowed'])


if __name__ == '__main__':
    unittest.main()
