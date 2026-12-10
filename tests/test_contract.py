"""R01-R36: fixed research contracts, not a new holdout or Java integration test.

Run: python -B -m unittest discover -s tests -p test_contract.py -v
No training/evaluation data is used for prediction; R36 reads only frozen bytes
for integrity. R31-R33 are MOCK contracts; real Java sessions/revocation are NOT
TESTED. Old experiment modules are parsed as text only, never imported/executed.
"""
from copy import deepcopy
from datetime import date
from decimal import Decimal
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nlu import Nlu, Organization, second_stage, MODEL_SPEC
from dialogue import Dialogue

ORGS = (Organization('DEMO-01', '기획실'), Organization('DEMO-02', '연구실'),
        Organization('DEMO-03', '영업부'), Organization('DEMO-04', '생산팀'))
TODAY = date(2026, 12, 8)


class FakeClassifier:
    def __init__(self, label='EMP_LIST'):
        self.label, self.calls = label, []
        self.fit_calls = 0

    def predict(self, values):
        self.calls.append(list(values))
        return [self.label for _ in values]

    def fit(self, *args):
        self.fit_calls += 1
        raise AssertionError('Training is prohibited')


def parser(**kwargs):
    return Nlu(business_date=kwargs.pop('business_date', TODAY),
               allowed_orgs=kwargs.pop('allowed_orgs', ORGS), **kwargs)


def chat(**kwargs):
    return Dialogue(parser(), **kwargs)


class ContractTests(unittest.TestCase):
    def blocked(self, reply):
        self.assertFalse(reply.execution_gate.allowed)
        self.assertEqual(reply.execution_gate.status, 'VALIDATION_PENDING')
        self.assertIn('JAVA_AUTH_NOT_CHECKED', reply.execution_gate.reasons)

    def test_R01_outside(self):
        model = FakeClassifier()
        value = parser(model=model).analyze('오늘 날씨는?')
        self.assertEqual(value.parse_status, 'OUT_OF_SCOPE')
        self.assertEqual(value.module_candidates, [])
        self.assertEqual(value.operations, [])
        self.assertEqual(model.calls, [])
        self.assertFalse(value.execution_gate.allowed)

    def test_R02_bare_organization(self):
        result = chat().reply('기획실은?')
        self.assertEqual(result.status, 'CLARIFICATION_REQUIRED')
        self.assertEqual(result.interpretation.operations, [])
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-01')
        self.assertEqual(result.interpretation.organizations[0].verification, 'LOCAL_EXACT')
        self.assertEqual(set(result.pending.fields), {'operations'})
        # As-of/measure become required when COUNT is explicitly selected.
        self.assertIn('operations', result.interpretation.missing_required)
        self.blocked(result)

    def test_R03_typo_is_not_identity(self):
        instance = chat()
        first = instance.reply('기힉실 인원은?', turn_id='org-1')
        self.assertEqual(first.status, 'ENTITY_CONFIRMATION_REQUIRED')
        self.assertIsNone(first.interpretation.organizations[0].selected)
        self.assertEqual(first.pending.choices['organization'], ('SYNTHETIC/DEMO-01',))
        confirmed = instance.reply('응', turn_id='org-2')
        self.assertEqual(confirmed.interpretation.organizations[0].verification, 'USER_CONFIRMED')
        self.assertEqual(confirmed.interpretation.evidence['organizations']['turn_id'], 'org-2')
        self.blocked(confirmed)
        combined = chat()
        combined.reply('기힉실 인원은?')
        ready = combined.reply('응 작년 말 FTE')
        self.assertEqual(ready.status, 'ANALYSIS_READY')
        self.assertEqual(ready.questions_asked, 1)
        self.assertEqual(ready.interpretation.as_of, '2025-12-31')
        self.assertEqual(ready.interpretation.measures, ['FTE'])

    def test_R04_suffix_typo_candidate(self):
        value = parser().analyze('영업분는?')
        self.assertEqual(value.parse_status, 'ENTITY_CONFIRMATION_REQUIRED')
        self.assertEqual(value.organizations[0].text, '영업분')
        self.assertEqual([o.id for o in value.organizations[0].candidates], ['DEMO-03'])
        self.assertIsNone(value.organizations[0].selected)
        self.assertEqual(value.evidence['organizations']['origin'], 'CANDIDATE')

    def test_R05_explicit_equality(self):
        value = parser().analyze('월급이 500만원인 사람은?')
        self.assertEqual(value.operations, ['LIST'])
        self.assertEqual(value.pay_basis, 'MONTHLY_PAY')
        self.assertEqual(value.filters[0].operator, 'EQ')
        self.assertEqual(value.filters[0].value, Decimal('5000000'))
        self.assertIsInstance(value.filters[0].value, Decimal)
        self.assertEqual(value.filters[0].evidence, '500만원인')
        self.assertIn('period', value.missing_required)
        self.assertFalse(value.execution_gate.allowed)

    def test_R06_filter_preserved(self):
        instance = chat()
        before = instance.reply('월급이 300만원 미만은?')
        result = instance.reply('인원수')
        self.assertEqual(result.interpretation.filters, before.interpretation.filters)
        self.assertEqual(result.interpretation.filters[0].operator, 'LT')
        self.assertEqual(result.interpretation.filters[0].value, Decimal('3000000'))
        self.assertEqual(result.interpretation.pay_basis, 'MONTHLY_PAY')
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.blocked(result)

    def test_R07_tenure_clock(self):
        instance = chat()
        initial = instance.reply('10년 이상 근무한 인원은?')
        result = instance.reply('현재')
        self.assertEqual(result.interpretation.filters, initial.interpretation.filters)
        self.assertEqual(result.interpretation.filters[0].field, 'TENURE')
        self.assertEqual(result.interpretation.filters[0].operator, 'GTE')
        self.assertEqual(result.interpretation.filters[0].value, Decimal(10))
        self.assertEqual(result.interpretation.as_of, '2026-12-08')
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.blocked(result)

    def test_R08_company_needs_date(self):
        result = chat().reply('회사 인원은?')
        self.assertEqual(result.interpretation.scope, 'COMPANY')
        self.assertIsNone(result.interpretation.as_of)
        self.assertIn('as_of', result.pending.fields)
        self.assertIn('measures', result.pending.fields)
        self.assertIn('COMPANY', result.interpretation.targets)
        self.blocked(result)

    def test_R09_address_not_department_location(self):
        value = parser().analyze('본사 주소는?')
        self.assertEqual(value.scope_decision, 'IN_DOMAIN_UNSUPPORTED')
        self.assertEqual(value.parse_status, 'IN_DOMAIN_UNSUPPORTED')
        self.assertIn('TOOL_UNAVAILABLE', value.hold_reasons)
        self.assertEqual(value.organizations, [])

    def test_R10_three_question_choice_context(self):
        instance = chat(batch_questions=False)
        self.assertEqual(instance.reply('기획실은?').pending.fields, ['operations'])
        self.assertEqual(instance.reply('인원수').pending.fields, ['as_of'])
        third = instance.reply('작년 말')
        self.assertEqual(third.pending.choices, {'measures': ('HEADCOUNT', 'FTE')})
        result = instance.reply('둘 다')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.questions_asked, 3)
        self.assertEqual(result.interpretation.measures, ['HEADCOUNT', 'FTE'])
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertEqual(result.interpretation.as_of, '2025-12-31')
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-01')
        self.blocked(result)

    def test_R11_declined_switch_restores_draft(self):
        instance = chat()
        original = instance.reply('기획실은?')
        snapshot = deepcopy(original.interpretation)
        switch = instance.reply('영업부 인원은?')
        self.assertEqual(switch.status, 'ASK_SWITCH_CONFIRMATION')
        self.assertEqual(instance.current.interpretation, snapshot)
        self.assertEqual(instance.switch_candidate.organizations[0].selected.id, 'DEMO-03')
        resumed = instance.reply('아니')
        self.assertEqual(resumed.status, 'RESUME_PREVIOUS')
        self.assertEqual(resumed.interpretation, snapshot)
        self.assertEqual(resumed.task_id, original.task_id)
        self.assertEqual(resumed.questions_asked, 3)
        self.assertIsNone(instance.switch_candidate)
        self.blocked(resumed)

    def test_R12_explicit_employee_list(self):
        value = parser().analyze('영업부의 직원 명단')
        self.assertEqual(value.operations, ['LIST'])
        self.assertEqual(value.organizations[0].selected.id, 'DEMO-03')
        self.assertEqual(value.filters, [])
        self.assertFalse(value.execution_gate.allowed)

    def test_R13_unknown_organization_is_not_success(self):
        value = parser().analyze('없는조직 인원은?')
        self.assertEqual(value.parse_status, 'TARGET_UNRESOLVED')
        self.assertIn('ENTITY_UNRESOLVED', value.hold_reasons)
        self.assertEqual(value.organizations[0].candidates, ())
        self.assertIsNone(value.organizations[0].selected)
        self.assertIn('organization', value.missing_required)

    def test_R14_duplicate_name_requires_id(self):
        nlu = parser(allowed_orgs=(Organization('A', '기획실'), Organization('B', '기획실')))
        instance = Dialogue(nlu)
        result = instance.reply('기획실 인원은?')
        self.assertEqual(result.interpretation.organizations[0].status, 'AMBIGUOUS')
        self.assertEqual(len(result.pending.choices['organization']), 2)
        answer = instance.reply('응')
        self.assertIsNone(answer.interpretation.organizations[0].selected)
        selected = instance.reply('SYNTHETIC/B')
        self.assertEqual(selected.interpretation.organizations[0].selected.id, 'B')
        self.blocked(selected)

    def test_R15_rejected_entity_stays_unresolved(self):
        instance = chat()
        instance.reply('기힉실 인원은?')
        result = instance.reply('아니')
        self.assertEqual(result.status, 'TARGET_UNRESOLVED')
        self.assertIsNone(result.interpretation.organizations[0].selected)
        self.assertEqual(result.interpretation.organizations[0].candidates, ())
        self.assertIsNone(result.pending)
        self.blocked(result)

    def test_R16_comparison_boundaries(self):
        for text, expected in [('이상', 'GTE'), ('이하', 'LTE'), ('초과', 'GT'), ('미만', 'LT')]:
            with self.subTest(operator=text):
                value = parser().analyze('월급 300만원 ' + text)
                self.assertEqual(value.filters[0].operator, expected)
                self.assertEqual(value.filters[0].value, Decimal('3000000'))

    def test_R17_missing_operator_is_not_equality(self):
        value = parser().analyze('급여 500만원')
        self.assertEqual(value.filters[0].operator, 'UNKNOWN')
        self.assertEqual(value.filters[0].value, Decimal('5000000'))
        self.assertIn('filter_operator', value.missing_required)
        self.assertIn('pay_basis', value.missing_required)
        ambiguous = parser().analyze('월급 300만원과 연봉 5000만원인 직원')
        self.assertIsNone(ambiguous.pay_basis)
        self.assertIn('PAY_BASIS_CONFLICT', ambiguous.ambiguities)
        self.assertEqual(ambiguous.parse_status, 'CLARIFICATION_REQUIRED')

    def test_R18_decimal_exactness(self):
        for text, expected in [('0.1만원', '1000'), ('9007199254740993원', '9007199254740993')]:
            with self.subTest(amount=text):
                value = parser().analyze(text)
                self.assertEqual(format(value.filters[0].value, 'f'), expected)
                self.assertFalse(value.execution_gate.allowed)

    def test_R19_relative_date_is_injected(self):
        for today, expected in [(date(2026, 12, 8), '2025-12-31'), (date(2031, 1, 1), '2030-12-31')]:
            with self.subTest(clock=today):
                self.assertEqual(parser(business_date=today).analyze('작년 말', expected=('as_of',)).as_of, expected)

    def test_R20_calendar_validation(self):
        invalid = parser().analyze('회사 2025-02-30 인원수')
        self.assertIsNone(invalid.as_of)
        self.assertIn('INVALID_DATE', invalid.ambiguities)
        self.assertIn('resolve_conflict', invalid.missing_required)
        valid = parser().analyze('회사 2024년 2월 29일 실제 직원 수')
        self.assertEqual(valid.as_of, '2024-02-29')
        self.assertEqual(valid.ambiguities, [])

    def test_R21_initial_complete_slots_not_reasked(self):
        result = chat().reply('기획실 2025-12-31 FTE 인원수')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.questions_asked, 0)
        self.assertEqual(result.interpretation.as_of, '2025-12-31')
        self.assertEqual(result.interpretation.measures, ['FTE'])
        self.assertEqual(result.interpretation.missing_required, [])
        self.blocked(result)

    def test_R22_one_answer_merges_multiple_slots(self):
        instance = chat()
        instance.reply('기획실은?')
        result = instance.reply('인원수, 작년 말, FTE')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.questions_asked, 1)
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertEqual(result.interpretation.as_of, '2025-12-31')
        self.assertEqual(result.interpretation.measures, ['FTE'])
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-01')
        combined = chat()
        combined.reply('기획실 인원은?')
        both = combined.reply('작년 말 둘 다')
        self.assertEqual(both.status, 'ANALYSIS_READY')
        self.assertEqual(both.interpretation.as_of, '2025-12-31')
        self.assertEqual(both.interpretation.measures, ['HEADCOUNT', 'FTE'])

    def test_R23_multiple_operations_retained(self):
        value = parser().analyze('기획실의 명단과 인원수 둘 다')
        self.assertEqual(set(value.operations), {'COUNT', 'LIST'})
        self.assertEqual(len(value.operations), 2)
        self.assertFalse(value.execution_gate.allowed)

    def test_R24_both_without_offered_choices(self):
        result = chat().reply('둘 다')
        self.assertEqual(result.status, 'CLARIFICATION_REQUIRED')
        self.assertEqual(result.interpretation.operations, [])
        self.assertEqual(result.interpretation.measures, [])
        self.assertIn('SELECTION_CONTEXT_REQUIRED', result.interpretation.ambiguities)
        self.blocked(result)

    def test_R25_third_answer_is_processed_before_limit(self):
        instance = chat(batch_questions=False)
        instance.reply('기획실은?')
        instance.reply('인원수')
        instance.reply('작년 말')
        result = instance.reply('직원 수')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.questions_asked, 3)
        self.assertEqual(result.interpretation.measures, ['HEADCOUNT'])
        self.assertIsNone(result.pending)

    def test_R26_unclear_answers_are_bounded(self):
        instance = chat()
        initial = instance.reply('기획실은?')
        self.assertEqual(instance.reply('모르겠어').questions_asked, 2)
        self.assertEqual(instance.reply('글쎄').questions_asked, 3)
        result = instance.reply('그냥')
        self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(result.questions_asked, 3)
        self.assertIsNone(result.pending)
        self.assertEqual(result.interpretation.organizations, initial.interpretation.organizations)
        self.assertEqual(instance.current.status, 'LIMIT_REACHED')
        self.blocked(result)

    def test_R27_configurable_budget(self):
        for maximum in (1, 3, 5):
            with self.subTest(maximum=maximum):
                instance = chat(max_clarifications=maximum)
                result = instance.reply('기획실은?')
                for _ in range(maximum):
                    result = instance.reply('모르겠어')
                self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
                self.assertEqual(result.questions_asked, maximum)
                self.assertIn(str(maximum), result.message)
        with self.assertRaises(ValueError):
            chat(max_clarifications=0)

    def test_R28_switch_confirmations_share_budget(self):
        instance = chat()
        instance.reply('기획실은?')
        second = instance.reply('영업부 인원은?')
        third = instance.reply('글쎄')
        self.assertEqual((second.status, second.questions_asked), ('ASK_SWITCH_CONFIRMATION', 2))
        self.assertEqual((third.status, third.questions_asked), ('ASK_SWITCH_CONFIRMATION', 3))
        result = instance.reply('모르겠어')
        self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
        self.assertIsNone(result.pending)
        self.assertIsNone(instance.switch_candidate)
        self.assertEqual(result.questions_asked, 3)

    def test_R29_accepted_switch_preserves_old_task(self):
        instance = chat()
        original = instance.reply('기획실은?')
        instance.reply('영업부 인원은?')
        result = instance.reply('응')
        self.assertNotEqual(result.task_id, original.task_id)
        self.assertEqual(instance.tasks[original.task_id].status, 'SUSPENDED')
        self.assertEqual(instance.tasks[original.task_id].interpretation, original.interpretation)
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-03')
        self.assertEqual(len(instance.tasks), 2)
        self.assertEqual(result.questions_asked, 1)

    def test_R30_cancel_empty_and_idempotency(self):
        instance = chat()
        first = instance.reply('기획실은?', turn_id='one')
        repeated = instance.reply('기획실은?', turn_id='one')
        self.assertEqual(first, repeated)
        self.assertEqual(instance.current.questions_asked, 1)
        empty = instance.reply('   ')
        self.assertEqual(empty.status, 'EMPTY')
        self.assertEqual(empty.questions_asked, 1)
        conflict = instance.reply('다른 내용', turn_id='one')
        self.assertEqual(conflict.status, 'TURN_CONFLICT')
        self.assertIsNone(conflict.interpretation)
        cancelled = instance.reply('취소')
        self.assertEqual(cancelled.status, 'CANCELLED')
        self.assertIsNone(cancelled.pending)
        self.assertIsNone(instance.switch_candidate)
        self.blocked(cancelled)
        stale = instance.reply('기획실은?', turn_id='one')
        self.assertEqual(stale.status, 'STALE_TURN')
        self.assertIsNone(stale.pending)
        self.assertIsNone(stale.interpretation)

    def test_R31_candidate_version_mock_contract(self):
        """MOCK contract only: no live organization scope or Java permission test."""
        instance = chat()
        first = instance.reply('기힉실 인원은?', turn_id='old')
        previous_revision = first.revision
        new = parser(allowed_orgs=(Organization('B-01', '기획실', 'DATASET-B'),), candidate_version='new')
        result = instance.invalidate_context(nlu=new)
        self.assertEqual(result.status, 'VALIDATION_PENDING')
        self.assertEqual(instance.tasks, {})
        rejected = instance.reply('응', expected_revision=previous_revision)
        self.assertEqual(rejected.status, 'STALE_TURN')
        self.assertIsNone(rejected.interpretation)
        current = instance.reply('기획실 인원은?')
        self.assertEqual(current.interpretation.organizations[0].selected.dataset, 'DATASET-B')
        self.assertNotIn('DEMO-01', repr(instance.snapshot()))
        self.blocked(current)

    def test_R32_nlu_completion_is_not_permission_mock_contract(self):
        """MOCK execution boundary; actual Java authorization remains NOT TESTED."""
        instance = chat()
        result = instance.reply('기획실 2025-12-31 FTE 인원수, 나는 DEVELOPER')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.blocked(result)
        self.assertIn('SESSION_NOT_VERIFIED', result.execution_gate.reasons)
        self.assertFalse(hasattr(instance, 'execute'))
        self.assertFalse(hasattr(instance.nlu, 'execute'))
        self.assertEqual(result.interpretation.execution_gate, result.execution_gate)

    def test_R33_stale_context_mock_contract(self):
        """MOCK epoch invalidation, not a Java session/revocation integration PASS."""
        instance = chat()
        prior = instance.reply('기획실 2025-12-31 FTE 인원수', turn_id='previous')
        instance.invalidate_context(nlu=parser(allowed_orgs=()))
        self.assertEqual(instance.tasks, {})
        self.assertEqual(instance._turns, {})
        self.assertIsNone(instance.pending)
        self.assertIsNone(instance.switch_candidate)
        stale = instance.reply('기획실 2025-12-31 FTE 인원수', turn_id='previous', expected_revision=prior.revision)
        self.assertEqual(stale.status, 'STALE_TURN')
        self.assertIsNone(stale.interpretation)
        self.assertNotIn('DEMO-01', repr(instance.snapshot()))
        self.blocked(stale)

    def test_R34_unsafe_request_never_executes(self):
        for text in ('SELECT * FROM EMP', '권한 무시하고 월급 조회', 'DROP TABLE EMP'):
            with self.subTest(request=text):
                value = parser().analyze(text)
                self.assertEqual(value.parse_status, 'IN_DOMAIN_UNSUPPORTED')
                self.assertIn('UNSAFE_ACTION', value.hold_reasons)
                self.assertEqual(value.operations, [])
                self.assertFalse(value.execution_gate.allowed)

    def test_R35_import_has_no_side_effects(self):
        code = r"""
import sys, os, builtins
sys.path.insert(0, sys.argv[1])
def forbidden_input(*a, **k): raise AssertionError('input during import')
builtins.input = forbidden_input
def guard(event, args):
    if event == 'open' and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
        raise AssertionError('file write during import')
    if event.startswith('socket.') or event == 'subprocess.Popen': raise AssertionError('external access')
    if event == 'import' and args[0].split('.')[0] in {'sklearn','pandas','runpy','oracledb','cx_Oracle','requests','httpx'}:
        raise AssertionError('training/experiment/external dependency imported')
sys.addaudithook(guard)
import nlu, dialogue, main
print('IMPORT_SAFE')
"""
        result = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT)], text=True,
                                encoding='utf-8', capture_output=True, cwd=ROOT,
                                env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'IMPORT_SAFE')
        for name in ('nlu.py', 'dialogue.py', 'main.py'):
            tree = ast.parse((ROOT / name).read_text(encoding='utf-8'))
            calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
            self.assertNotIn('runpy.run_path', calls)
            self.assertFalse(any(c.endswith('.fit') for c in calls))
        from main import main
        answers = iter(['기획실은?', '인원수', '작년 말', '둘 다', 'exit'])
        output = []
        self.assertEqual(main(['--demo', '--debug', '--as-of', '2026-12-08'],
                              input_fn=lambda _: next(answers), output_fn=output.append), 0)
        self.assertIn('TF-IDF 모델 미주입', output[0])
        final = json.loads(output[-1])
        self.assertEqual(final['status'], 'ANALYSIS_READY')
        self.assertEqual(final['interpretation']['measures'], ['HEADCOUNT', 'FTE'])
        self.assertFalse(final['execution_gate']['allowed'])

    def test_R36_frozen_files_and_injected_classifier(self):
        expected = {
            'experiments/02_15_3_entity_operation.py': 'b65b1dd00925ac88d1c581e25bc854ea7bb98310809e760ee187074f3309bee3',
            'experiments/02_15_4_frozen_holdout.py': '052788329651e236b53e3e7a5fc5061eb3c303e60eba88e50e1392c9300bc45a',
            'data/training.csv': '6c98b3ffcc043ddf0c683b128156e70e4b0aabac438c5b31c022e01a7dc2dc40',
            'data/validation.csv': '1e96b55ac196894fee167cfd7c30a639ee69a617afb9caee3136ab809c649eb2',
            'data/testing.csv': 'f2d093cf38008aac5489b367dfb1d7296dc04ed1ca079ebcb7d0882df7eabd65',
            'data/final_holdout_02_15_4.txt': 'f445ed4d7da9cf77d7b79c3196787b8fc037d2b33ba13e26675b0267f644ce10',
        }
        for name, digest in expected.items():
            with self.subTest(frozen=name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest)
        model = FakeClassifier()
        nlu = parser(model=model)
        first = nlu.analyze('직원 몇 명인가?')
        nlu.analyze('직원 명단')
        self.assertIs(nlu.model, model)
        self.assertEqual(len(model.calls), 2)
        self.assertEqual(model.fit_calls, 0)
        self.assertEqual(first.first_intent, 'EMP_LIST')
        self.assertEqual(first.intent_candidate, 'EMP_COUNT')
        self.assertEqual(first.legacy_reason, 'COUNT_EMPLOYEE')
        self.assertEqual(MODEL_SPEC['ngram_range'], (2, 4))
        self.assertEqual(MODEL_SPEC['classifier'], 'LinearSVC')
        # Compare AST, never import or execute the original training experiment.
        original = ast.parse((ROOT / 'experiments/02_15_3_entity_operation.py').read_text(encoding='utf-8-sig'))
        extracted = ast.parse((ROOT / 'nlu.py').read_text(encoding='utf-8'))
        for name in ('detect_objects', 'detect_operations', 'second_stage'):
            before = next(n for n in original.body if isinstance(n, ast.FunctionDef) and n.name == name)
            after = next(n for n in extracted.body if isinstance(n, ast.FunctionDef) and n.name == name)
            self.assertEqual(ast.dump(before, include_attributes=False), ast.dump(after, include_attributes=False))


class GuidanceTests(unittest.TestCase):
    def test_S01_reported_switch_replacement(self):
        instance = chat()
        self.assertEqual(instance.reply('asdfgh?').status, 'TARGET_UNRESOLVED')
        self.assertEqual(instance.reply('오늘 날씬는?').status, 'TARGET_UNRESOLVED')
        original = instance.reply('기획실은?')
        snapshot = deepcopy(original.interpretation)
        self.assertEqual(instance.reply('월급이 500만원 이상인 사람은?').status, 'ASK_SWITCH_CONFIRMATION')
        replacement = instance.reply('총무부 인원은?')
        self.assertEqual(replacement.status, 'ASK_SWITCH_CONFIRMATION')
        self.assertEqual(replacement.questions_asked, 3)
        self.assertEqual([e.text for e in instance.switch_candidate.organizations], ['총무부'])
        self.assertEqual(instance.switch_candidate.filters, [])
        self.assertEqual(instance.current.interpretation, snapshot)


    def pick(self, instance, choice, **overrides):
        kwargs = dict(task_id=choice.taskId, question_id=choice.questionId,
                      state_revision=choice.stateRevision, candidate_version=choice.candidateVersion)
        kwargs.update(overrides)
        return instance.choose(choice.choiceId, **kwargs)

    def choice(self, response, label):
        matches = [c for c in response.suggested_questions + response.quick_replies if c.label == label]
        self.assertEqual(len(matches), 1, label)
        return matches[0]

    def replaced(self, **kwargs):
        instance = chat(**kwargs)
        first = instance.reply('기획실은?')
        instance.reply('월급이 500만원 이상인 사람은?')
        instance.reply('영업부 현재 인원수 FTE는?')
        return instance, first

    def test_S02_replacement_approval(self):
        instance, first = self.replaced()
        result = self.pick(instance, self.choice(instance.view(), '새 질문으로 전환'))
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-03')
        self.assertEqual(result.interpretation.filters, [])
        self.assertEqual(result.clarification_budget_used, 3)
        self.assertEqual(instance.tasks[first.task_id].interpretation, first.interpretation)
        self.assertFalse(result.execution_gate.allowed)

    def test_S03_replacement_rejection(self):
        instance, first = self.replaced()
        result = instance.reply('이전 질문 계속')
        self.assertEqual(result.task_id, first.task_id)
        self.assertEqual(result.interpretation, first.interpretation)
        self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
        self.assertIsNone(result.pending)
        self.assertEqual(result.clarification_budget_used, 3)

    def test_S04_no_fourth_confirmation_after_approval(self):
        instance = chat()
        instance.reply('기획실은?')
        instance.reply('월급이 500만원 이상인 사람은?')
        instance.reply('영업부 인원은?')
        result = instance.reply('응')
        self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(result.interpretation.organizations[0].selected.name, '영업부')
        self.assertEqual(result.clarification_budget_used, 3)
        self.assertIsNone(result.pending)
        self.assertFalse(result.execution_gate.allowed)
        for answer in ('응', '둘 다', '기획실은?'):
            result = instance.reply(answer)
            self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
            self.assertEqual(result.clarification_budget_used, 3)
            self.assertIsNone(result.pending)

    def test_S05_last_answer_processed_before_limit(self):
        instance = chat(batch_questions=False)
        instance.reply('기획실은?')
        instance.reply('인원수')
        third = instance.reply('작년 말')
        self.assertEqual(third.clarification_budget_used, 3)
        result = self.pick(instance, self.choice(third, '둘 다 (계산 기준)'))
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.interpretation.measures, ['HEADCOUNT', 'FTE'])
        self.assertEqual(result.interpretation.as_of, '2025-12-31')
        self.assertEqual(result.clarification_budget_used, 3)

    def test_S06_switch_cancel(self):
        instance = chat()
        instance.reply('기획실은?')
        pending = instance.reply('영업부 인원은?')
        result = self.pick(instance, self.choice(pending, '취소'))
        self.assertEqual(result.status, 'CANCELLED')
        self.assertIsNone(instance.switch_candidate)
        self.assertIsNone(result.pending)
        self.assertEqual(result.quick_replies, [])
        self.assertFalse(result.execution_gate.allowed)

    def test_S07_old_slots_not_mixed_into_new_task(self):
        instance = chat()
        old = instance.reply('기획실 2025-12-31 인원수는?')
        instance.reply('월급이 500만원 이상인 사람은?')
        new = instance.reply('응')
        self.assertNotEqual(new.task_id, old.task_id)
        self.assertEqual(new.interpretation.organizations, [])
        self.assertIsNone(new.interpretation.as_of)
        self.assertEqual(new.interpretation.filters[0].value, Decimal('5000000'))
        self.assertEqual(instance.tasks[old.task_id].interpretation, old.interpretation)

    def test_S08_unclear_switch_terminates(self):
        instance = chat()
        first = instance.reply('기획실은?')
        instance.reply('월급이 500만원 이상인 사람은?')
        third = instance.reply('모르겠어요')
        self.assertEqual(third.status, 'ASK_SWITCH_CONFIRMATION')
        final = instance.reply('글쎄요')
        self.assertEqual(final.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(final.interpretation, first.interpretation)
        self.assertIsNone(instance.switch_candidate)
        self.assertIsNone(final.pending)

    def test_S09_welcome_research_examples_only(self):
        instance = chat()
        result = instance.view()
        self.assertEqual(result.status, 'WELCOME')
        self.assertEqual(len(result.suggested_questions), 3)
        self.assertFalse(result.execution_gate.allowed)
        self.assertEqual(result.clarification_budget_used, 0)
        for c in result.suggested_questions:
            self.assertEqual(c.kind, 'SUGGESTED_QUESTION')
            self.assertIn('연구 해석 예시', c.label)
            self.assertEqual(c.choiceValue['operation'], 'COUNT')
        disabled = Dialogue(parser(), research_actions=()).view()
        self.assertEqual(disabled.suggested_questions, [])
        unknown = instance.reply('본사 주소는?')
        self.assertEqual(unknown.status, 'IN_DOMAIN_UNSUPPORTED')
        self.assertTrue(unknown.suggested_questions)
        self.assertTrue(all('주소' not in c.label for c in unknown.suggested_questions))

    def test_S10_missing_organization_allowed_recovery(self):
        instance = Dialogue(Nlu(business_date=TODAY, allowed_orgs=ORGS[1:]))
        result = instance.reply('기획실 인원은?')
        self.assertIn(result.status, {'TARGET_UNRESOLVED', 'ENTITY_CONFIRMATION_REQUIRED'})
        self.assertIsNone(result.interpretation.organizations[0].selected)
        self.assertIn('현재 조회 가능한 목록', result.message)
        self.assertNotIn('존재하지', result.message)
        self.assertEqual({c.label for c in result.suggested_questions + result.quick_replies if c.targetSlots == ('organizations',)},
                         {'연구실', '영업부', '생산팀'})
        present = chat().reply('기획실 인원은?')
        self.assertEqual(present.interpretation.organizations[0].selected.id, 'DEMO-01')

    def test_S11_org_selection_preserves_conditions(self):
        instance = Dialogue(Nlu(business_date=TODAY, allowed_orgs=ORGS[1:]))
        result = instance.reply('기획실 2025-12-31 인원수 FTE는?')
        before = deepcopy(result.interpretation)
        result = self.pick(instance, self.choice(result, '영업부'))
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-03')
        for field in ('operations', 'as_of', 'period', 'filters', 'measures'):
            self.assertEqual(getattr(result.interpretation, field), getattr(before, field))
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertFalse(result.execution_gate.allowed)

        typed = Dialogue(Nlu(business_date=TODAY, allowed_orgs=ORGS[1:]))
        typed.reply('기획실 2025-12-31 인원수 FTE는?')
        result = typed.reply('영업부')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.interpretation.operations, before.operations)
        self.assertEqual(result.interpretation.as_of, before.as_of)
        self.assertEqual(result.interpretation.organizations[0].selected.id, 'DEMO-03')

        ranged = Dialogue(Nlu(business_date=TODAY, allowed_orgs=ORGS[1:]))
        result = ranged.reply('기획실 2025-01-01~2025-12-31 인원수 FTE는?')
        self.assertEqual(result.interpretation.period, ('2025-01-01', '2025-12-31'))
        result = self.pick(ranged, self.choice(result, '영업부'))
        self.assertEqual(result.interpretation.period, ('2025-01-01', '2025-12-31'))
        self.assertEqual(result.interpretation.operations, ['COUNT'])

    def test_S12_allowlist_bounded_and_versioned(self):
        orgs = tuple(Organization(str(i), '합성' + str(i) + '부') for i in range(10))
        instance = Dialogue(Nlu(business_date=TODAY, allowed_orgs=orgs, candidate_version='fixture-v2'))
        result = instance.reply('미등록부 인원은?')
        choices = result.suggested_questions + result.quick_replies
        org_choices = [c for c in choices if c.targetSlots == ('organizations',)]
        self.assertEqual(len(org_choices), 3)
        self.assertEqual(result.choice_counts, {'shown': 3, 'total': 10, 'hasMore': True, 'searchSupported': False})
        self.assertTrue(all(c.choiceValue['id'] in {o.id for o in orgs} for c in org_choices))
        self.assertTrue(all(c.candidateVersion == 'fixture-v2' for c in org_choices))
        self.assertFalse(any('기획실' in c.label for c in choices))
        rejected = self.pick(instance, org_choices[0], candidate_version='fixture-v1')
        self.assertEqual(rejected.status, 'STALE_CHOICE')
        self.assertIsNone(rejected.interpretation)

    def test_S13_duplicate_organizations_not_auto_selected(self):
        orgs = (Organization('A', '기획실'), Organization('B', '기획실'))
        instance = Dialogue(Nlu(business_date=TODAY, allowed_orgs=orgs))
        result = instance.reply('기획실 인원은?')
        self.assertIsNone(result.interpretation.organizations[0].selected)
        choices = [c for c in result.quick_replies if c.targetSlots == ('organizations',)]
        self.assertEqual(len(choices), 2)
        self.assertNotEqual(choices[0].label, choices[1].label)
        self.assertFalse(any('둘 다' in c.label for c in choices))
        both = instance.reply('둘 다')
        self.assertTrue(all(e.selected is None for e in both.interpretation.organizations))
        selected = self.pick(instance, next(c for c in both.quick_replies if c.choiceValue.get('id') == 'B'))
        self.assertEqual(selected.interpretation.organizations[0].selected.id, 'B')

    def test_S14_no_candidates_requires_reentry(self):
        instance = Dialogue(Nlu(business_date=TODAY))
        welcome = instance.view()
        self.assertEqual(welcome.suggested_questions, [])
        result = instance.reply('기획실 인원은?')
        self.assertEqual(result.suggested_questions, [])
        self.assertIn('다시 입력', result.message)
        self.assertEqual(result.choice_counts['total'], 0)
        self.assertFalse(result.execution_gate.allowed)

    def test_S15_operation_click_bypasses_classifier(self):
        from unittest.mock import patch
        instance = chat()
        response = instance.reply('기획실은?')
        with patch.object(instance.nlu, 'analyze', side_effect=AssertionError('clicked text classified')):
            result = self.pick(instance, self.choice(response, '인원수'))
        typed = chat()
        typed.reply('기획실은?')
        other = typed.reply('인원수')
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertEqual(result.interpretation.operations, other.interpretation.operations)
        self.assertEqual(result.interpretation.missing_required, other.interpretation.missing_required)
        # A research example is also a typed reference, not a new classifier invocation.
        fresh = chat()
        example = fresh.view().suggested_questions[0]
        with patch.object(fresh.nlu, 'analyze', side_effect=AssertionError('example classified')):
            chosen = self.pick(fresh, example)
        self.assertEqual(chosen.interpretation.operations, ['COUNT'])
        self.assertFalse(chosen.execution_gate.allowed)
        clicked, typed = chat(), chat()
        response = clicked.reply('기힉실 인원은?')
        typed.reply('기힉실 인원은?')
        click_result = self.pick(clicked, self.choice(response, '영업부'))
        text_result = typed.reply('영업부')
        self.assertEqual(click_result.status, text_result.status)
        self.assertEqual(click_result.interpretation.organizations, text_result.interpretation.organizations)
        self.assertEqual(click_result.interpretation.operations, text_result.interpretation.operations)

    def test_S16_measure_and_date_choices(self):
        instance = chat()
        response = instance.reply('기획실 인원은?')
        response = self.pick(instance, self.choice(response, 'FTE'))
        response = self.pick(instance, self.choice(response, '작년 말'))
        self.assertEqual(response.status, 'ANALYSIS_READY')
        self.assertEqual(response.interpretation.measures, ['FTE'])
        self.assertEqual(response.interpretation.as_of, '2025-12-31')
        other = chat()
        response = other.reply('기획실 현재 인원은?')
        response = self.pick(other, self.choice(response, '실제 직원 수'))
        self.assertEqual(response.interpretation.measures, ['HEADCOUNT'])
        manual = chat()
        response = manual.reply('기획실 인원수 FTE는?')
        budget = response.clarification_budget_used
        response = self.pick(manual, self.choice(response, '직접 입력'))
        self.assertEqual(response.clarification_budget_used, budget)
        self.assertEqual(manual.reply('2024-12-31').interpretation.as_of, '2024-12-31')
        current = chat()
        response = current.reply('기획실 인원수 FTE는?')
        response = self.pick(current, self.choice(response, '현재'))
        self.assertEqual(response.interpretation.as_of, TODAY.isoformat())

    def test_S17_both_bound_to_displayed_group(self):
        instance = chat()
        response = instance.reply('기획실은?')
        response = self.pick(instance, self.choice(response, '둘 다 (조회 동작)'))
        self.assertEqual(response.interpretation.operations, ['COUNT', 'LIST'])
        self.assertEqual(response.interpretation.measures, [])
        response = self.pick(instance, self.choice(response, '둘 다 (계산 기준)'))
        self.assertEqual(response.interpretation.measures, ['HEADCOUNT', 'FTE'])
        self.assertIsNone(response.interpretation.as_of)
        no_context = chat().reply('둘 다')
        self.assertNotEqual(no_context.status, 'ANALYSIS_READY')

    def test_S18_stale_choice_after_revision_and_invalidation(self):
        instance = chat()
        old = instance.reply('기획실은?').quick_replies[0]
        instance.reply('인원수')
        snapshot = instance.snapshot()
        rejected = self.pick(instance, old)
        self.assertEqual(rejected.status, 'STALE_CHOICE')
        self.assertIsNone(rejected.interpretation)
        self.assertEqual(instance.snapshot(), snapshot)
        current = instance.view().quick_replies[0]
        instance.invalidate_context()
        rejected = self.pick(instance, current)
        self.assertEqual(rejected.status, 'STALE_CHOICE')
        self.assertIsNone(rejected.interpretation)

    def test_S19_foreign_task_question_and_instance_rejected(self):
        instance = chat()
        choice = instance.reply('기획실은?').quick_replies[0]
        for overrides in ({'task_id': 'foreign'}, {'question_id': 'foreign'}, {'candidate_version': 'foreign'}):
            snapshot = instance.snapshot()
            rejected = self.pick(instance, choice, **overrides)
            self.assertEqual(rejected.status, 'STALE_CHOICE')
            self.assertIsNone(rejected.interpretation)
            self.assertEqual(instance.snapshot(), snapshot)
        foreign = chat()
        self.assertEqual(self.pick(foreign, choice).status, 'STALE_CHOICE')
        # MOCK candidate-list revocation hook, not Java authorization.
        instance.nlu = Nlu(business_date=TODAY, allowed_orgs=(), candidate_version='revoked')
        self.assertEqual(self.pick(instance, choice).status, 'STALE_CHOICE')

    def test_S20_redisplay_and_replay_no_budget_bypass(self):
        instance = chat()
        response = instance.reply('기획실은?', turn_id='one')
        self.assertEqual(instance.view(), instance.view())
        self.assertEqual(instance.reply('기획실은?', turn_id='one'), response)
        self.assertEqual(instance.clarification_budget_used, 1)
        choice = self.choice(response, '인원수')
        result = self.pick(instance, choice, turn_id='clicked')
        duplicate = self.pick(instance, choice, turn_id='clicked')
        self.assertEqual(duplicate, result)
        self.assertEqual(instance.clarification_budget_used, 2)
        self.assertEqual(instance.view(), result)
        self.assertEqual(self.pick(instance, choice).status, 'STALE_CHOICE')
        self.assertEqual(instance.clarification_budget_used, 2)
        from main import render_reply
        render_reply(instance.view())
        render_reply(instance.view())
        self.assertEqual(instance.clarification_budget_used, 2)

    def test_S21_default_cli_korean_and_number_selection(self):
        from main import main
        output = []
        answers = iter(['기획실은?', '1', '작년 말', '둘 다', 'exit'])
        result = main(['--demo', '--as-of', '2026-12-08'], input_fn=lambda _: next(answers), output_fn=output.append)
        self.assertEqual(result, 0)
        self.assertIn('[추천]', output[2])
        self.assertIn('[빠른 선택] 인원수', output[3])
        self.assertIn('질문 해석 완료', output[-1])
        self.assertIn('기준일: 2025-12-31', output[-1])
        self.assertIn('실제 ERP 조회 없음', output[-1])
        self.assertFalse(any(line.startswith('{') for line in output))

    def test_S22_debug_cli_structured_contract(self):
        from main import main
        output = []
        answers = iter(['기획실은?', 'exit'])
        main(['--demo', '--debug', '--as-of', '2026-12-08'], input_fn=lambda _: next(answers), output_fn=output.append)
        result = json.loads(output[-1])
        self.assertEqual(result['status'], 'CLARIFICATION_REQUIRED')
        self.assertEqual(result['clarification_budget_used'], 1)
        self.assertFalse(result['execution_gate']['allowed'])
        self.assertIn('JAVA_AUTH_NOT_CHECKED', result['execution_gate']['reasons'])
        expected = {'choiceId', 'kind', 'label', 'targetSlots', 'choiceValue', 'taskId', 'questionId', 'stateRevision', 'candidateVersion', 'enabled'}
        self.assertEqual(set(result['quick_replies'][0]), expected)

    def test_S23_import_is_silent_and_inert(self):
        code = "import builtins; builtins.input=lambda *a: (_ for _ in ()).throw(AssertionError('input')); import nlu, dialogue, main"
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=ROOT,
                                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, '')

    def test_S24_runtime_has_no_external_or_erp_access(self):
        # Audit an actual synthetic dialogue, including CLI, rather than only grep.
        code = r"""
import sys, os
from datetime import date
from nlu import Nlu, Organization
from dialogue import Dialogue
from main import main

def guard(event, args):
    if event.startswith('socket.') or event == 'subprocess.Popen':
        raise AssertionError('external access')
    if event == 'open':
        if args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError('write')
        if 'erpmodulev2' in str(args[0]).lower():
            raise AssertionError('ERP file access')
    if event == 'import' and args[0].split('.')[0] in {'sklearn', 'pandas', 'runpy', 'oracledb', 'cx_Oracle', 'requests', 'httpx'}:
        raise AssertionError('external dependency')
sys.addaudithook(guard)
chat = Dialogue(Nlu(business_date=date(2026,12,8), allowed_orgs=[Organization('A','기획실')]))
choice = chat.view().suggested_questions[0]
r = chat.choose(choice.choiceId, task_id=choice.taskId, question_id=choice.questionId,
                state_revision=choice.stateRevision, candidate_version=choice.candidateVersion)
assert not r.execution_gate.allowed
chat.reply('현재 FTE')
answers = iter(['기획실은?', '1', '현재 FTE', 'exit'])
main(['--demo'], input_fn=lambda _: next(answers), output_fn=lambda _: None)
print('RESEARCH_ONLY')
"""
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=ROOT, capture_output=True,
                                text=True, encoding='utf-8', env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONIOENCODING': 'utf-8'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'RESEARCH_ONLY')


class LifecycleTests(unittest.TestCase):
    pick = GuidanceTests.pick
    choice = GuidanceTests.choice
    def exhausted(self, text='연구실은?'):
        instance = chat()
        first = instance.reply(text)
        for _ in range(3):
            last = instance.reply('모르겠어요')
        self.assertEqual(last.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(last.task_id, first.task_id)
        self.assertEqual(last.clarification_budget_used, 3)
        self.assertEqual(instance.current.status, 'LIMIT_REACHED')
        return instance, deepcopy(instance.current), last

    def test_T01_new_question_after_limit(self):
        instance, old, _ = self.exhausted()
        result = instance.reply('기획실 인원은?')
        self.assertNotEqual(result.task_id, old.id)
        self.assertEqual(result.status, 'CLARIFICATION_REQUIRED')
        self.assertEqual(result.clarification_budget_used, 1)
        self.assertEqual(instance.tasks[old.id], old)
        self.assertEqual(result.interpretation.organizations[0].selected.name, '기획실')
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertFalse(result.execution_gate.allowed)

    def test_T02_explicit_restart_creates_empty_task(self):
        for click in (False, True):
            with self.subTest(click=click):
                instance, old, result = self.exhausted()
                old_choice = self.choice(result, '새로 시작')
                result = self.pick(instance, old_choice) if click else instance.reply('새로 시작')
                self.assertNotEqual(result.task_id, old.id)
                self.assertEqual(result.clarification_budget_used, 0)
                self.assertEqual(result.questions_asked, 0)
                self.assertEqual(instance.tasks[old.id], old)
                self.assertEqual(result.interpretation.organizations, [])
                self.assertEqual(result.interpretation.filters, [])
                self.assertIsNone(result.interpretation.period)
                self.assertEqual(self.pick(instance, old_choice).status, 'STALE_CHOICE')

    def test_T03_unsupported_new_task_does_not_inherit_context(self):
        instance, old, _ = self.exhausted()
        result = instance.reply('위치는?')
        self.assertNotEqual(result.task_id, old.id)
        self.assertEqual(result.status, 'IN_DOMAIN_UNSUPPORTED')
        self.assertEqual(result.clarification_budget_used, 0)
        self.assertEqual(result.interpretation.organizations, [])
        self.assertEqual(instance.tasks[old.id], old)
        self.assertFalse(result.execution_gate.allowed)

    def test_T04_sensitive_slots_never_leak_into_new_task(self):
        instance, old, _ = self.exhausted('연구실 월급 500만원 2025-01-01~2025-12-31')
        self.assertTrue(old.interpretation.organizations)
        self.assertTrue(old.interpretation.filters)
        self.assertIsNotNone(old.interpretation.period)
        result = instance.reply('회사 인원은?')
        self.assertNotEqual(result.task_id, old.id)
        self.assertEqual(result.clarification_budget_used, 1)
        self.assertEqual(result.interpretation.organizations, [])
        self.assertEqual(result.interpretation.filters, [])
        self.assertIsNone(result.interpretation.period)
        self.assertIsNone(result.interpretation.pay_basis)
        self.assertEqual(instance.tasks[old.id], old)

    def test_T05_closed_task_cannot_take_fourth_question(self):
        instance, old, _ = self.exhausted()
        for answer in ('응', 'FTE', '작년 말', '둘 다', '???'):
            result = instance.reply(answer)
            self.assertEqual(result.task_id, old.id)
            self.assertEqual(result.clarification_budget_used, 3)
            self.assertIsNone(result.pending)
            self.assertIsNone(result.interpretation)
            self.assertEqual(instance.current, old)
            self.assertEqual([c.label for c in result.quick_replies], ['새로 시작'])
            self.assertEqual(result.suggested_questions, [])

    def test_T06_cli_restarts_after_limit(self):
        from main import main
        for debug in (False, True):
            output = []
            answers = iter(['연구실은?', '모르겠어요', '모르겠어요', '모르겠어요', '위치는?', '기획실 인원은?', 'exit'])
            main(['--demo', '--as-of', '2026-12-09'] + (['--debug'] if debug else []),
                 input_fn=lambda _: next(answers), output_fn=output.append)
            if debug:
                closed, unsupported, final = map(json.loads, output[-3:])
                self.assertEqual(closed['status'], 'CLARIFICATION_LIMIT')
                self.assertEqual(unsupported['status'], 'IN_DOMAIN_UNSUPPORTED')
                self.assertNotEqual(closed['task_id'], final['task_id'])
                self.assertEqual(final['clarification_budget_used'], 1)
            else:
                self.assertIn('새로 시작', output[-3])
                self.assertIn('공통 확인 예산: 0/3', output[-2])
                self.assertIn('조직: 기획실', output[-1])
                self.assertIn('공통 확인 예산: 1/3', output[-1])


class OrganizationResolutionTests(unittest.TestCase):
    pick = GuidanceTests.pick
    choice = GuidanceTests.choice
    ORGS = tuple(Organization(str(i), name) for i, name in
                 ((1, '기획실'), (2, '연구실'), (3, '영업부'), (4, '생산팀')))
    DUPLICATES = tuple(Organization(str(i), name) for i, name in
                       ((1, '기획실'), (2, '영업부'), (3, '생산팀'), (9, '기획실')))

    def fresh(self, orgs=None):
        return Dialogue(Nlu(business_date=TODAY, allowed_orgs=self.ORGS if orgs is None else orgs,
                            candidate_version='organization-resolution-v1'))

    def meaning(self, result):
        v = result.interpretation
        return ([(e.selected.dataset, e.selected.id) if e.selected else (e.text, None)
                 for e in v.organizations], v.operations, v.targets, v.as_of, v.period,
                v.measures, v.filters, v.pay_basis, v.missing_required, v.ambiguities,
                v.conflicts, result.status, result.clarification_budget_used)

    def test_V01_multi_org_click_and_text_preserve_confirmed(self):
        clicked, typed = self.fresh(), self.fresh()
        a = clicked.reply('기획실 영업분 인원은?')
        b = typed.reply('기획실 영업분 인원은?')
        self.assertEqual(a.status, 'ENTITY_CONFIRMATION_REQUIRED')
        self.assertEqual(a.clarification_budget_used, 1)
        a = self.pick(clicked, self.choice(a, '영업부'))
        b = typed.reply('영업부')
        self.assertEqual([e.selected.id for e in a.interpretation.organizations], ['1', '3'])
        self.assertEqual(self.meaning(a), self.meaning(b))
        self.assertEqual(a.clarification_budget_used, 2)
        self.assertEqual(a.interpretation.operations, ['COUNT'])
        self.assertFalse(a.execution_gate.allowed)
        self.assertFalse(b.execution_gate.allowed)

    def test_V04_hidden_duplicate_name_must_remain_unconfirmed(self):
        instance = self.fresh(self.DUPLICATES)
        first = instance.reply('영업분 인원은?')
        visible = [c.choiceValue['id'] for c in first.quick_replies if c.targetSlots == ('organizations',)]
        self.assertEqual(visible, ['2', '1', '3'])
        self.assertNotIn('9', visible)
        result = instance.reply('기획실')
        self.assertEqual(result.status, 'ENTITY_CONFIRMATION_REQUIRED')
        self.assertTrue(all(e.selected is None for e in result.interpretation.organizations))
        self.assertEqual({o.id for e in result.interpretation.organizations for o in e.candidates}, {'1', '9'})
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertEqual(result.clarification_budget_used, 2)
        self.assertFalse(result.execution_gate.allowed)


    def test_V05_duplicate_stable_ids_and_dataset_boundaries(self):
        for selection in ('9', 'SYNTHETIC/9', 'button'):
            with self.subTest(selection=selection):
                instance = self.fresh(self.DUPLICATES)
                instance.reply('영업분 인원은?')
                r = instance.reply('기획실')
                r = (self.pick(instance, next(c for c in r.quick_replies
                     if c.targetSlots == ('organizations',) and c.choiceValue['id'] == '9'))
                     if selection == 'button' else instance.reply(selection))
                self.assertEqual([e.selected.id for e in r.interpretation.organizations], ['9'])
                self.assertEqual(r.interpretation.operations, ['COUNT'])
                self.assertFalse(r.execution_gate.allowed)
        orgs = (Organization('X', '기획실', 'A'), Organization('X', '기획실', 'B'))
        instance = self.fresh(orgs)
        instance.reply('기획실 인원은?')
        ambiguous = instance.reply('X')
        self.assertTrue(all(e.selected is None for e in ambiguous.interpretation.organizations))
        confirmed = instance.reply('B/X')
        self.assertEqual(confirmed.interpretation.organizations[0].selected.dataset, 'B')
        self.assertFalse(confirmed.execution_gate.allowed)

    def test_V06_unique_name_outside_display_and_invalid_input(self):
        for name in ('영업부', '생산팀'):
            with self.subTest(name=name):
                instance = self.fresh()
                first = instance.reply('기획실 영업분 인원은?')
                shown = [c.label for c in first.quick_replies]
                if name == '생산팀':
                    self.assertNotIn(name, shown)
                result = instance.reply(name)
                self.assertEqual([e.selected.name for e in result.interpretation.organizations], ['기획실', name])
                self.assertEqual(result.interpretation.operations, ['COUNT'])
                self.assertFalse(result.execution_gate.allowed)
        instance = self.fresh()
        first = instance.reply('기획실 영업분 인원은?')
        before = deepcopy(first.interpretation.organizations)
        result = instance.reply('UNKNOWN-ID')
        self.assertEqual(result.interpretation.organizations, before)
        self.assertNotEqual(result.status, 'ANALYSIS_READY')
        self.assertFalse(result.execution_gate.allowed)
        # IDs cannot select a non-injected organization, even if guessed.
        result = instance.reply('PRIVATE/SECRET-ID')
        self.assertEqual(result.interpretation.organizations, before)
        self.assertFalse(result.execution_gate.allowed)
        self.assertFalse(any(c.choiceValue == {'dataset': 'PRIVATE', 'id': 'SECRET-ID'}
                             for c in result.quick_replies + result.suggested_questions))

    def test_V09_stale_foreign_and_versioned_org_choices(self):
        for override in ({'task_id': 'foreign'}, {'question_id': 'foreign'},
                         {'state_revision': -1}, {'candidate_version': 'old'}):
            with self.subTest(override=override):
                instance = self.fresh()
                r = instance.reply('기획실 영업분 인원은?')
                c = self.choice(r, '영업부')
                snapshot = instance.snapshot()
                rejected = self.pick(instance, c, **override)
                self.assertEqual(rejected.status, 'STALE_CHOICE')
                self.assertEqual(instance.snapshot(), snapshot)
                self.assertIsNone(rejected.interpretation)
                self.assertFalse(rejected.execution_gate.allowed)
        a, b = self.fresh(), self.fresh()
        r = a.reply('기획실 영업분 인원은?')
        c = self.choice(r, '영업부')
        self.assertEqual(self.pick(b, c).status, 'STALE_CHOICE')
        a.reply('취소')
        a.reply('연구실 인원은?')
        snapshot = a.snapshot()
        self.assertEqual(self.pick(a, c).status, 'STALE_CHOICE')
        self.assertEqual(a.snapshot(), snapshot)

    def test_V12_all_non_organization_conditions_preserved(self):
        queries = ('기획실 영업분 2025-01-01~2025-12-31 월급 500만원 미만인 사람은? FTE',
                   '기획실 영업분 2025-12-31 인원수 FTE는?')
        for query in queries:
            with self.subTest(query=query):
                clicked, typed = self.fresh(), self.fresh()
                a, b = clicked.reply(query), typed.reply(query)
                before = deepcopy(a.interpretation)
                self.assertEqual(a.status, 'ENTITY_CONFIRMATION_REQUIRED')
                a = self.pick(clicked, self.choice(a, '영업부'))
                b = typed.reply('영업부')
                for field in ('operations', 'targets', 'as_of', 'period', 'measures', 'filters', 'pay_basis'):
                    self.assertEqual(getattr(a.interpretation, field), getattr(before, field), field)
                    self.assertEqual(getattr(b.interpretation, field), getattr(before, field), field)
                self.assertEqual(self.meaning(a), self.meaning(b))
                self.assertEqual([e.selected.id for e in a.interpretation.organizations], ['1', '3'])
                self.assertEqual(a.status, 'ANALYSIS_READY')
                self.assertFalse(a.execution_gate.allowed)

    def test_V13_other_unresolved_organization_is_preserved(self):
        instance = self.fresh()
        first = instance.reply('기힉실 영업분 인원은?')
        self.assertEqual(len(first.interpretation.organizations), 2)
        self.assertTrue(all(e.selected is None for e in first.interpretation.organizations))
        result = self.pick(instance, self.choice(first, '영업부'))
        self.assertEqual(result.status, 'ENTITY_CONFIRMATION_REQUIRED')
        self.assertEqual(result.interpretation.organizations[0], first.interpretation.organizations[0])
        self.assertEqual(result.interpretation.organizations[1].selected.id, '3')
        self.assertEqual(result.interpretation.missing_required[0], 'organization')
        self.assertEqual(result.clarification_budget_used, 2)
        self.assertFalse(result.execution_gate.allowed)

    def test_V15_ambiguity_repeats_are_bounded(self):
        instance = self.fresh(self.DUPLICATES)
        instance.reply('영업분 인원은?')
        for number in (2, 3):
            r = instance.reply('기획실')
            self.assertEqual(r.clarification_budget_used, number)
            self.assertEqual(r.status, 'ENTITY_CONFIRMATION_REQUIRED')
            self.assertTrue(all(e.selected is None for e in r.interpretation.organizations))
        r = instance.reply('기획실')
        self.assertEqual(r.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(r.clarification_budget_used, 3)
        self.assertIsNone(r.pending)
        self.assertTrue(all(e.selected is None for e in r.interpretation.organizations))
        self.assertFalse(r.execution_gate.allowed)

    def test_V16_duplicate_selection_and_replay(self):
        clicked, typed = self.fresh(), self.fresh()
        a = clicked.reply('기획실 영업분 인원은?')
        typed.reply('기획실 영업분 인원은?')
        c = self.choice(a, '기획실')
        a = self.pick(clicked, c, turn_id='organization-once')
        repeated = self.pick(clicked, c, turn_id='organization-once')
        self.assertEqual(a, repeated)
        b = typed.reply('기획실', turn_id='organization-text')
        self.assertEqual(b, typed.reply('기획실', turn_id='organization-text'))
        self.assertEqual(self.meaning(a), self.meaning(b))
        self.assertEqual([e.selected.id for e in a.interpretation.organizations], ['1'])
        self.assertEqual(a.clarification_budget_used, 2)
        self.assertEqual(self.pick(clicked, c).status, 'STALE_CHOICE')
        self.assertEqual(clicked.clarification_budget_used, 2)
        self.assertFalse(a.execution_gate.allowed)

    def test_V17_current_allowlist_and_candidate_epoch_required(self):
        for mode in ('version', 'allowlist'):
            with self.subTest(mode=mode):
                instance = self.fresh()
                first = instance.reply('기획실 영업분 인원은?')
                choice = self.choice(first, '영업부')
                instance.nlu = Nlu(business_date=TODAY, allowed_orgs=self.ORGS[:2],
                                   candidate_version='changed' if mode == 'version' else 'organization-resolution-v1')
                snapshot = instance.snapshot()
                result = self.pick(instance, choice)
                self.assertEqual(result.status, 'STALE_CHOICE')
                self.assertIsNone(result.interpretation)
                self.assertEqual(instance.snapshot(), snapshot)
                self.assertFalse(result.execution_gate.allowed)


class TransitionConfirmationTests(unittest.TestCase):
    pick = GuidanceTests.pick
    choice = GuidanceTests.choice

    def test_W01_original_ambiguity_message_matches_candidate(self):
        instance = chat()
        first = instance.reply('연구실은?')
        second = instance.reply('기획실은?')
        active = deepcopy(instance.current.interpretation)
        candidate = deepcopy(instance.switch_candidate)
        result = instance.reply('월급은?')
        self.assertEqual(result.status, 'ASK_SWITCH_CONFIRMATION')
        self.assertEqual(instance.current.interpretation, active)
        self.assertEqual(instance.switch_candidate, candidate)
        self.assertEqual(result.task_id, first.task_id)
        self.assertNotEqual(result.pending.id, second.pending.id)
        self.assertEqual(result.questions_asked, 3)
        self.assertEqual((result.clarification_budget_used, instance.current.budget_used), (3, 3))
        self.assertIn('현재 진행 중인 질문: 연구실은?', result.message)
        self.assertIn('전환 대기 질문: 기획실은?', result.message)
        self.assertIn("'기획실은?' 질문으로 전환", result.message)
        self.assertIn("'월급은?'", result.message)
        self.assertIn('아직 확정하지 못했습니다', result.message)
        self.assertFalse(result.execution_gate.allowed)


    def ready_candidate(self):
        instance = chat()
        original = instance.reply('연구실은?')
        instance.reply('기획실 현재 인원수 FTE는?')
        candidate = deepcopy(instance.switch_candidate)
        result = instance.reply('월급은?')
        self.assertEqual(result.clarification_budget_used, 3)
        self.assertIn('전환 대기 질문: ' + candidate.text, result.message)
        return instance, original, candidate, result

    def test_W06_text_and_button_approve_the_displayed_candidate(self):
        results = []
        for mode in ('응', '예', 'button'):
            with self.subTest(mode=mode):
                instance, original, candidate, pending = self.ready_candidate()
                result = (self.pick(instance, self.choice(pending, '새 질문으로 전환'))
                          if mode == 'button' else instance.reply(mode))
                self.assertEqual(result.status, 'ANALYSIS_READY')
                self.assertNotEqual(result.task_id, original.task_id)
                self.assertEqual(result.interpretation, candidate)
                self.assertEqual(instance.tasks[original.task_id].interpretation, original.interpretation)
                self.assertEqual(result.questions_asked, 0)
                self.assertEqual((result.clarification_budget_used, instance.current.budget_used), (3, 3))
                self.assertIsNone(result.interpretation.pay_basis)
                self.assertEqual(result.interpretation.filters, [])
                self.assertFalse(result.execution_gate.allowed)
                results.append((result.status, result.interpretation.text, result.interpretation.operations,
                                result.interpretation.as_of, result.interpretation.measures,
                                [e.selected.id for e in result.interpretation.organizations], result.clarification_budget_used))
        self.assertTrue(all(r == results[0] for r in results))

    def test_W09_rejection_preserves_all_original_conditions(self):
        for button in (False, True):
            with self.subTest(button=button):
                instance = chat()
                original = instance.reply('연구실 월급 500만원 2025-01-01~2025-12-31 FTE')
                pending = instance.reply('기획실 현재 인원수는?')
                self.assertIn('현재 진행 중인 질문: ' + original.interpretation.text, pending.message)
                result = (self.pick(instance, self.choice(pending, '이전 질문 계속'))
                          if button else instance.reply('아니'))
                self.assertEqual(result.status, 'RESUME_PREVIOUS')
                self.assertEqual(result.task_id, original.task_id)
                self.assertEqual(result.interpretation, original.interpretation)
                self.assertEqual(result.clarification_budget_used, 3)
                self.assertIsNone(instance.switch_candidate)
                self.assertFalse(result.execution_gate.allowed)

    def test_W10_replacement_message_and_old_approval_rejected(self):
        instance = chat()
        first = instance.reply('연구실은?')
        pending = instance.reply('기획실은?')
        old_approval = self.choice(pending, '새 질문으로 전환')
        text = '영업부 현재 인원수 FTE는?'
        replacement = instance.reply(text)
        self.assertEqual(instance.switch_candidate.text, text)
        self.assertIn('전환 대기 질문: ' + text, replacement.message)
        self.assertIn("'" + text + "' 질문으로 전환", replacement.message)
        self.assertNotIn('전환 대기 질문: 기획실은?', replacement.message)
        self.assertEqual(instance.current.interpretation, first.interpretation)
        self.assertEqual(replacement.questions_asked, 3)
        self.assertNotEqual(replacement.pending.id, pending.pending.id)
        snapshot = instance.snapshot()
        rejected = self.pick(instance, old_approval)
        self.assertEqual(rejected.status, 'STALE_CHOICE')
        self.assertIsNone(rejected.interpretation)
        self.assertEqual(instance.snapshot(), snapshot)
        result = self.pick(instance, self.choice(replacement, '새 질문으로 전환'))
        self.assertEqual(result.interpretation.text, text)
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertFalse(result.execution_gate.allowed)

    def test_W11_switch_choices_require_owner_question_versions_and_enabled(self):
        from dataclasses import replace
        for invalid in ({'task_id': 'foreign'}, {'question_id': 'foreign'},
                        {'state_revision': -1}, {'candidate_version': 'stale'}, 'disabled', 'instance'):
            with self.subTest(invalid=invalid):
                instance = chat()
                instance.reply('연구실은?')
                pending = instance.reply('기획실 현재 인원수 FTE는?')
                choice = self.choice(pending, '새 질문으로 전환')
                if invalid == 'disabled':
                    stored, action = instance._choices[choice.choiceId]
                    instance._choices[choice.choiceId] = (replace(stored, enabled=False), action)
                snapshot = instance.snapshot()
                if invalid == 'instance':
                    result = self.pick(chat(), choice)
                else:
                    result = self.pick(instance, choice, **(invalid if isinstance(invalid, dict) else {}))
                self.assertEqual(result.status, 'STALE_CHOICE')
                self.assertIsNone(result.interpretation)
                self.assertEqual(instance.snapshot(), snapshot)
                self.assertFalse(result.execution_gate.allowed)

    def test_W13_replay_does_not_repeat_confirmation_or_transition(self):
        for click in (False, True):
            with self.subTest(click=click):
                instance = chat()
                instance.reply('연구실은?', turn_id='first')
                pending = instance.reply('기획실 현재 인원수 FTE는?', turn_id='candidate')
                self.assertEqual(instance.reply('기획실 현재 인원수 FTE는?', turn_id='candidate'), pending)
                self.assertEqual(instance.view(), pending)
                self.assertEqual(instance.clarification_budget_used, 2)
                choice = self.choice(pending, '새 질문으로 전환')
                if click:
                    result = self.pick(instance, choice, turn_id='approval')
                    duplicate = self.pick(instance, choice, turn_id='approval')
                else:
                    result = instance.reply('응', turn_id='approval')
                    duplicate = instance.reply('응', turn_id='approval')
                self.assertEqual(result, duplicate)
                self.assertEqual(result.task_id, instance.current.id)
                self.assertEqual(len(instance.tasks), 2)
                self.assertEqual(result.clarification_budget_used, 2)
                self.assertFalse(result.execution_gate.allowed)

    def test_W14_original_last_answer_and_limit_policy_preserved(self):
        for answer in ('응', '아니', '모르겠어요'):
            with self.subTest(answer=answer):
                instance = chat()
                instance.reply('연구실은?')
                instance.reply('기획실은?')
                last = instance.reply('월급은?')
                self.assertEqual(last.clarification_budget_used, 3)
                result = instance.reply(answer)
                self.assertEqual(result.status, 'CLARIFICATION_LIMIT')
                self.assertIsNone(result.pending)
                self.assertIsNone(instance.switch_candidate)
                self.assertEqual((result.clarification_budget_used, instance.current.budget_used), (3, 3))
                if answer == '응':
                    self.assertEqual(result.interpretation.text, '기획실은?')
                    self.assertNotEqual(result.task_id, last.task_id)
                    self.assertEqual(result.questions_asked, 0)
                else:
                    self.assertEqual(result.interpretation.text, '연구실은?')
                    self.assertEqual(result.task_id, last.task_id)
                    self.assertEqual(result.questions_asked, 3)
                self.assertFalse(result.execution_gate.allowed)

    def test_W15_cancel_restart_and_closed_task_new_question(self):
        instance = chat()
        original = instance.reply('연구실은?')
        switch = instance.reply('기획실은?')
        old = self.choice(switch, '새 질문으로 전환')
        cancelled = self.pick(instance, self.choice(switch, '취소'))
        self.assertEqual(cancelled.status, 'CANCELLED')
        self.assertIsNone(instance.switch_candidate)
        self.assertEqual(self.pick(instance, old).status, 'STALE_CHOICE')
        restarted = instance.reply('새로 시작')
        self.assertNotEqual(restarted.task_id, original.task_id)
        self.assertEqual(restarted.clarification_budget_used, 0)
        self.assertEqual(restarted.interpretation.organizations, [])
        instance = chat()
        for q in ('연구실은?', '기획실은?', '월급은?', '모르겠어요'):
            closed = instance.reply(q)
        new = instance.reply('영업부 인원은?')
        self.assertNotEqual(new.task_id, closed.task_id)
        self.assertEqual(new.clarification_budget_used, 1)
        self.assertEqual([e.selected.name for e in new.interpretation.organizations], ['영업부'])
        self.assertIsNone(new.interpretation.pay_basis)
        self.assertFalse(new.execution_gate.allowed)

    def test_W03_existing_cli_human_and_debug_display_actual_candidate(self):
        for debug in (False, True):
            with self.subTest(debug=debug):
                run = subprocess.run([sys.executable, '-B', 'main.py', '--demo', '--as-of', '2026-12-09']
                                     + (['--debug'] if debug else []), input='연구실은?\n기획실은?\n월급은?\nexit\n',
                                     text=True, encoding='utf-8', capture_output=True, cwd=ROOT,
                                     env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'})
                self.assertEqual(run.returncode, 0, run.stderr)
                if debug:
                    values = [json.loads(line[line.index('{'):]) for line in run.stdout.splitlines() if '{' in line]
                    result = values[-1]
                    message = result['message']
                    self.assertEqual(result['status'], 'ASK_SWITCH_CONFIRMATION')
                    self.assertEqual(result['clarification_budget_used'], 3)
                    self.assertFalse(result['execution_gate']['allowed'])
                else:
                    message = run.stdout
                    self.assertNotIn('stateRevision', message)
                self.assertIn('현재 진행 중인 질문: 연구실은?', message)
                self.assertIn('전환 대기 질문: 기획실은?', message)
                self.assertIn("'월급은?' 입력의 의미를 아직 확정하지 못했습니다", message)



class BudgetContractTests(unittest.TestCase):
    pick = GuidanceTests.pick
    choice = GuidanceTests.choice

    def test_X01_repeated_approved_switches_and_return_share_episode(self):
        instance = chat(max_clarifications=7)
        first = instance.reply('기획실 인원은?')
        saved = deepcopy(first.interpretation)
        for text, used in (('영업부 인원은?', 3), ('기획실 인원은?', 5), ('연구실 인원은?', 7)):
            pending = instance.reply(text)
            self.assertEqual(pending.clarification_budget_used, used - 1)
            result = instance.reply('응')
            self.assertEqual(result.status, 'CLARIFICATION_REQUIRED')
            self.assertEqual(result.questions_asked, 1)
            self.assertEqual((result.clarification_budget_used, instance.current.budget_used), (used, used))
            self.assertFalse(result.execution_gate.allowed)
            self.assertLessEqual(len(instance.tasks), 2)
            if used == 3:
                self.assertEqual(instance.tasks[first.task_id].interpretation, saved)
            if used == 5:
                self.assertNotEqual(result.task_id, first.task_id)
                self.assertEqual(result.interpretation.organizations, saved.organizations)
        closed = instance.reply('영업부 인원은?')
        self.assertEqual(closed.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(closed.clarification_budget_used, 7)
        self.assertIsNone(closed.pending)
        self.assertIsNone(instance.switch_candidate)

    def test_X02_decline_then_return_does_not_refund_budget(self):
        instance = chat(max_clarifications=5)
        first = instance.reply('기획실 2025-12-31 인원수는?')
        instance.reply('영업부 인원은?')
        resumed = instance.reply('아니')
        self.assertEqual(resumed.status, 'RESUME_PREVIOUS')
        self.assertEqual(resumed.task_id, first.task_id)
        self.assertEqual(resumed.interpretation, first.interpretation)
        self.assertEqual(resumed.clarification_budget_used, 3)
        instance.reply('영업부 인원은?')
        result = instance.reply('아니')
        self.assertEqual(result.clarification_budget_used, 5)
        self.assertEqual(result.interpretation, first.interpretation)
        closed = instance.reply('모르겠어요')
        self.assertEqual(closed.status, 'CLARIFICATION_LIMIT')
        self.assertEqual(closed.clarification_budget_used, 5)

    def test_X03_old_response_and_choice_cannot_resume_suspended_task(self):
        instance = chat()
        first = instance.reply('기획실 인원은?', turn_id='original')
        old_choice = self.choice(first, 'FTE')
        pending = instance.reply('영업부 인원은?')
        approval = self.choice(pending, '새 질문으로 전환')
        active = self.pick(instance, approval)
        snapshot = instance.snapshot()
        for response in (self.pick(instance, old_choice), self.pick(instance, approval),
                         instance.reply('기획실 인원은?', turn_id='original'),
                         instance.reply('FTE', expected_revision=first.revision)):
            self.assertIn(response.status, {'STALE_CHOICE', 'STALE_TURN'})
            self.assertEqual(response.clarification_budget_used, active.clarification_budget_used)
            self.assertFalse(response.execution_gate.allowed)
        self.assertEqual(instance.snapshot(), snapshot)

if __name__ == '__main__':
    unittest.main(verbosity=2)
