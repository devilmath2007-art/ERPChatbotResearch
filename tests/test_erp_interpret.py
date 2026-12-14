"""Real saved-model adapter contracts; never fits or re-evaluates holdout."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from erp_interpret import interpret
from model_store import load_model


class ErpAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_model()

    def request(self, messages):
        return {"requestId": "request", "dataset": "SYN-full-009a46312bca", "businessDate": "2026-12-10",
                "candidateVersion": "snapshot", "organizations": [{"id": "SALES_T1", "name": "영업 가상 팀1"},
                {"id": "FIN", "name": "회계재무"}], "messages": messages}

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
                     '2025-12-31 영업 가상 팀1 직원 명단', '2025-12-31 영업 가상 팀1 회계재무 직원 수'):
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

    def test_adapter_never_trains(self):
        from sklearn.pipeline import Pipeline
        with patch.object(Pipeline, 'fit', side_effect=AssertionError('runtime training prohibited')):
            self.assertFalse(interpret(self.request(['영업 가상 팀1 인원은?']), self.model)['gate_allowed'])


if __name__ == '__main__':
    unittest.main()
