"""M01 saved artifact integration; never fits or re-evaluates frozen holdout."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model_store import load_model, ModelError, MODEL, MANIFEST
from test_contract import parser
import test_contract as contracts
from dialogue import Dialogue
from main import main


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_model()

    def test_saved_predictions_and_dialogue(self):
        questions = ['영업부 직원은 몇 명이야?', '개발부 인원 알려줘.', '영업부 직원 수를 보여줘.']
        predicted = self.model.predict(questions).tolist()
        self.assertEqual(len(predicted), 3)
        for text, intent in zip(questions, predicted):
            result = Dialogue(parser(model=self.model)).reply(text)
            self.assertEqual(result.interpretation.first_intent, intent)
            self.assertFalse(result.execution_gate.allowed)
        instance = Dialogue(parser(model=self.model))
        result = instance.reply('영업부 현재 인원수 FTE는?')
        self.assertEqual(result.status, 'ANALYSIS_READY')
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertEqual(result.interpretation.organizations[0].selected.name, '영업부')

    def test_real_model_switch_decline_approval_budget_and_stale(self):
        for approve in (True, False):
            instance = Dialogue(parser(model=self.model))
            first = instance.reply('연구실은?', turn_id='old')
            original = deepcopy(first.interpretation)
            switch = instance.reply('영업부 인원은?')
            old_choice = contracts.GuidanceTests.choice(self, switch, '새 질문으로 전환')
            result = instance.reply('응' if approve else '아니')
            self.assertEqual(result.clarification_budget_used, 3)
            if not approve:
                self.assertEqual(result.interpretation, original)
            else:
                self.assertNotEqual(result.task_id, first.task_id)
                self.assertEqual(instance.tasks[first.task_id].interpretation, original)
            self.assertEqual(contracts.GuidanceTests.pick(self, instance, old_choice).status, 'STALE_CHOICE')
            limited = instance.reply('모르겠어요')
            self.assertEqual(limited.status, 'CLARIFICATION_LIMIT')
            self.assertEqual(limited.clarification_budget_used, 3)
            self.assertFalse(limited.execution_gate.allowed)

    def test_bad_prediction_preserves_pending_state(self):
        for prediction in (['NOT_AN_INTENT'], [], [42], RuntimeError('failure')):
            model = unittest.mock.Mock()
            if isinstance(prediction, Exception):
                model.predict.side_effect = prediction
            else:
                model.predict.return_value = prediction
            for question, answer in [('영업부 인원은?', '현재 FTE'),
                                     ('영업분 인원은?', '응 현재 FTE'),
                                     ('연구실은?', '영업부 인원은?')]:
                instance = Dialogue(parser(model=self.model))
                instance.reply(question)
                original = deepcopy(instance.current)
                pending = deepcopy(instance.pending)
                instance.nlu.model = model
                result = instance.reply(answer)
                self.assertEqual(result.status, 'MODEL_ERROR')
                self.assertEqual(instance.current, original)
                self.assertEqual(instance.pending, pending)
                self.assertFalse(result.execution_gate.allowed)

    def test_corrupt_missing_untrusted_and_version_rejected(self):
        import model_store
        import joblib
        with tempfile.TemporaryDirectory() as temp:
            external = Path(temp) / 'other.joblib'
            external.write_bytes(b'corrupt')
            for path in (external, ROOT / 'models/missing.joblib'):
                with patch.object(model_store, 'MODEL', path), patch.object(joblib, 'load') as loader:
                    with self.assertRaises(ModelError): load_model()
                    loader.assert_not_called()
            meta = json.loads(MANIFEST.read_text(encoding='utf-8'))
            for key, val in [('artifact_sha256', 'bad'), ('labels', ['UNKNOWN']), ('scikit_learn', '0')]:
                wrong = {**meta, key: val}
                with patch('model_store.json.loads', return_value=wrong), patch.object(joblib, 'load') as loader:
                    with self.assertRaises(ModelError): load_model()
                    loader.assert_not_called()
            with patch.object(joblib, 'load', side_effect=ValueError('corrupt')):
                with self.assertRaises(ModelError): load_model()

    def test_cli_real_model_and_explicit_load_failure(self):
        answers = iter(['영업부 현재 인원수 FTE는?', 'exit'])
        output = []
        self.assertEqual(main(['--model', '--demo', '--debug', '--as-of', '2026-12-10'],
                              input_fn=lambda _: next(answers), output_fn=output.append), 0)
        result = json.loads(output[-1])
        self.assertEqual(result['status'], 'ANALYSIS_READY')
        self.assertIsNotNone(result['interpretation']['first_intent'])
        self.assertFalse(result['execution_gate']['allowed'])
        with patch('model_store.load_model', side_effect=ModelError('missing')):
            output = []
            self.assertEqual(main(['--model'], input_fn=lambda _: self.fail('input started'), output_fn=output.append), 2)
            self.assertIn('MODEL_ERROR', output[0])

    def test_model_rule_conflict_and_unsupported_remain_safe(self):
        # Existing second_stage explicitly resolves COUNT evidence over first-stage LIST.
        model = unittest.mock.Mock()
        model.predict.return_value = ['EMP_LIST']
        result = Dialogue(parser(model=model)).reply('영업부 현재 인원수 FTE는?')
        self.assertEqual(result.interpretation.first_intent, 'EMP_LIST')
        self.assertEqual(result.interpretation.intent_candidate, 'EMP_COUNT')
        self.assertEqual(result.interpretation.operations, ['COUNT'])
        self.assertFalse(result.execution_gate.allowed)
        for question in ('날씨 알려줘', '연구실 위치는?', '영업부 삭제해줘'):
            result = Dialogue(parser(model=self.model)).reply(question)
            self.assertNotEqual(result.status, 'ANALYSIS_READY')
            self.assertFalse(result.execution_gate.allowed)
        # A model-only operation remains a proposal; user must select missing slots.
        result = Dialogue(parser(model=self.model)).reply('영업부 직원 수를 보여줘.')
        if not result.interpretation.operations:
            self.assertIn('operations', result.interpretation.missing_required)
        self.assertFalse(result.execution_gate.allowed)

    def test_no_runtime_training(self):
        from sklearn.pipeline import Pipeline
        with patch.object(Pipeline, 'fit', side_effect=AssertionError('runtime fit prohibited')):
            model = load_model()
            Dialogue(parser(model=model)).reply('영업부 인원 알려줘')
        meta = json.loads(MANIFEST.read_text(encoding='utf-8'))
        self.assertEqual(meta['fit_calls'], 1)
        self.assertTrue(meta['evaluation']['testing.csv']['roundtrip_equal'])


if __name__ == '__main__':
    unittest.main()
