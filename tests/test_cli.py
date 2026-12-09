import json
from pathlib import Path
import subprocess
import sys
import unittest
from tailledger.__main__ import MAX_LINE


class TestCLI(unittest.TestCase):
    def replay(self,raw):
        proc=subprocess.run([sys.executable,'-B','-m','tailledger'],input=raw,capture_output=True,check=True)
        self.assertEqual(proc.stderr,b'')
        return [json.loads(line) for line in proc.stdout.splitlines()]

    @staticmethod
    def encode(requests):
        return ''.join(json.dumps(row)+'\n' for row in requests).encode()

    def test_sample_replay_reads_real_reports_and_history(self):
        output=self.replay(Path('sample_data/experiment.jsonl').read_bytes())
        self.assertEqual(len(output),9)
        self.assertEqual(output[1]['active'],['a','b'])
        self.assertEqual(output[2]['observed'],8)
        self.assertTrue(output[2]['within_cap'])
        self.assertEqual(output[3]['shared'],2)
        self.assertEqual(output[4]['freed_outcomes'],0)
        self.assertEqual(output[5]['active'],['b'])
        self.assertEqual(output[6]['family_tail'],2)
        self.assertEqual([row['revision'] for row in output[7]['entries']],[0,1,2])
        self.assertEqual(output[8]['state'],'closed')

    def test_malformed_frames_leave_actual_experiment_alive(self):
        request=b'{"op":"open","subjects":["a","b"],"cap":4}\n'
        request+=b'{"op":"inspect","op":"read"}\n'+b'\xff\n'+b'{"op":"open","cap":NaN}\n'
        request+=b'x'*(MAX_LINE+9)+b'\n'+b'{"op":"inspect"}'
        responses=self.replay(request)
        self.assertEqual([row.get('error') for row in responses],[None,'invalid_json','invalid_encoding','invalid_json','line_limit',None])
        for row in responses[1:5]:
            self.assertEqual(row['revision'],0)
            self.assertEqual(row['outcomes'],4)
        self.assertEqual(responses[-1],responses[0])

    def test_signed_large_reports_retain_exact_full_assignment_statistics(self):
        subjects=[str(index) for index in range(10)]
        values=[10**12,-10**12]*5
        def report(name):
            return {'id':name,'differences':[{'subject':subject,'difference':value} for subject,value in zip(subjects,values)]}
        requests=[{'op':'open','subjects':subjects,'cap':1024},{'op':'offer','reports':[report('a'),report('b')]},
                  {'op':'read','id':'a'},{'op':'distribution','report':report('a')},{'op':'audit','limit':2},
                  {'op':'retirement_effect','id':'a'},{'op':'retire','id':'a'},{'op':'read','id':'b'}]
        output=self.replay(self.encode(requests))
        self.assertEqual(output[1]['family_tail'],638)
        self.assertEqual(output[2]['marginal_tail'],638)
        self.assertEqual(output[3]['maximum'],10**13)
        self.assertEqual(output[3]['variance'],str(10**25))
        self.assertEqual(output[4]['covered'],638)
        self.assertEqual(output[4]['shared'],638)
        self.assertEqual(output[5]['freed_outcomes'],0)
        self.assertEqual(output[6]['family_tail'],638)
        self.assertEqual(output[7]['observed'],0)
