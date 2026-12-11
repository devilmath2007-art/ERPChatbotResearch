"""Serve protocol tests: no training/model replacement or ERP access."""
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from erp_interpret import serve


class ServeTests(unittest.TestCase):
    def execute(self,raw):
        output=io.StringIO()
        with patch('erp_interpret.load_model',return_value=object()) as load, \
             patch('erp_interpret.interpret',side_effect=lambda request,model:{'requestId':request['requestId'],'gate_allowed':False}) as interpret, \
             patch('sys.stdin',SimpleNamespace(buffer=io.BytesIO(raw))),patch('sys.stdout',output):
            code=serve()
        return code,[json.loads(line) for line in output.getvalue().splitlines()],load,interpret

    def test_model_loaded_once_and_each_frame_parsed_independently(self):
        ids=['11111111-1111-4111-8111-111111111111','22222222-2222-4222-8222-222222222222']
        code,frames,load,interpret=self.execute(b''.join(json.dumps({'requestId':value}).encode()+b'\n' for value in ids))
        self.assertEqual(code,0);load.assert_called_once();self.assertEqual(interpret.call_count,2)
        self.assertEqual(frames[0],{'apiVersion':1,'status':'READY'})
        self.assertEqual([f['requestId'] for f in frames[1:]],ids)
        self.assertIsNot(interpret.call_args_list[0].args[0],interpret.call_args_list[1].args[0])

    def test_bad_or_oversized_frame_closes_protocol_without_echo(self):
        for raw in (b'private-invalid\n',b'x'*65537,b'{}\n'):
            with self.subTest(size=len(raw)):
                code,frames,load,interpret=self.execute(raw)
                self.assertEqual(code,2);self.assertEqual(frames[-1],{'code':'INTERPRETATION_UNAVAILABLE'})
                self.assertNotIn('private',str(frames));interpret.assert_not_called()

    def test_eof_is_normal_shutdown(self):
        code,frames,load,interpret=self.execute(b'')
        self.assertEqual(code,0);self.assertEqual(len(frames),1);load.assert_called_once();interpret.assert_not_called()


if __name__=='__main__':unittest.main()
