import json
import resource
import subprocess
import sys
import time
import unittest

# Required envelope for 128 complete 10-subject experiments over the normal
# JSON Lines terminal entry point.
EXPERIMENTS=128
SUBJECTS=10
TIME_BUDGET_SECONDS=0.75
RSS_BUDGET_KIB=32*1024


def build_stream():
    subjects=[f'subject-{index}' for index in range(SUBJECTS)]

    def make_report(identifier,support):
        return {'id':identifier,
                'differences':[{'subject':subjects[index],'difference':1} for index in support]}

    requests=[]
    for number in range(EXPERIMENTS):
        prefix=f'exp{number}'
        requests.append({'op':'open','subjects':subjects,'cap':300})
        # Two marginally fitting reports whose joint union exceeds the cap:
        # the first is issued, the second remains pending.
        requests.append({'op':'offer','reports':[make_report(prefix+'-a',[0,1]),
                                                 make_report(prefix+'-b',[2,3])]})
        # A claim judged against every currently active report must fail.
        requests.append({'op':'claim','id':prefix+'-b'})
        # Second submission: first report alone would exceed the cap, the
        # second (single-assignment tail) fits and is issued instead.
        requests.append({'op':'offer','reports':[make_report(prefix+'-c',[4,5]),
                                                 make_report(prefix+'-big',list(range(SUBJECTS)))]})
        requests.append({'op':'retire','id':prefix+'-a'})
        # Re-claim after retirement frees the assignments previously covered.
        requests.append({'op':'claim','id':prefix+'-b'})
        # Still over cap against the live family.
        requests.append({'op':'claim','id':prefix+'-c'})
        requests.append({'op':'read','id':prefix+'-b'})
        requests.append({'op':'audit','limit':4})
        requests.append({'op':'inspect'})
        requests.append({'op':'close'})
    return ''.join(json.dumps(request)+'\n' for request in requests).encode(),subjects


class TestThroughputBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload,cls.subjects=build_stream()
        before=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        start=time.perf_counter()
        cls.proc=subprocess.run([sys.executable,'-B','-m','tailledger'],
                                input=cls.payload,capture_output=True,check=True)
        cls.elapsed=time.perf_counter()-start
        after=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        cls.peak_rss_kib=max(after-before,after)
        cls.responses=[json.loads(line) for line in cls.proc.stdout.splitlines()]

    def test_stream_processes_every_request_without_network_or_stderr(self):
        self.assertEqual(self.proc.stderr,b'')
        self.assertEqual(len(self.responses),self.payload.count(b'\n'))

    def test_workflow_semantics_hold_across_all_experiments(self):
        width=11
        self.assertEqual(len(self.responses),EXPERIMENTS*width)
        for number in range(EXPERIMENTS):
            with self.subTest(experiment=number):
                page=self.responses[number*width:(number+1)*width]
                prefix=f'exp{number}'
                self.assertEqual(page[0]['revision'],0)
                self.assertEqual(page[1]['active'],[prefix+'-a'])
                self.assertEqual(page[1]['pending'],[prefix+'-b'])
                self.assertEqual(page[1]['family_tail'],256)
                self.assertEqual(page[2]['error'],'family_budget')
                self.assertEqual(page[2]['revision'],1)
                self.assertEqual(page[3]['active'],[prefix+'-a',prefix+'-big'])
                self.assertEqual(sorted(page[3]['pending']),[prefix+'-b',prefix+'-c'])
                self.assertEqual(page[4]['family_tail'],1)
                self.assertEqual(page[5]['active'],[prefix+'-b',prefix+'-big'])
                self.assertEqual(page[5]['pending'],[prefix+'-c'])
                self.assertEqual(page[6]['error'],'family_budget')
                self.assertEqual(page[7]['marginal_tail'],256)
                self.assertEqual(page[7]['family_tail'],256)
                self.assertEqual(page[8]['covered'],256)
                self.assertEqual(page[9]['revision'],4)
                self.assertEqual(page[10]['state'],'closed')

    def test_single_process_time_budget(self):
        self.assertLessEqual(self.elapsed,TIME_BUDGET_SECONDS)

    def test_peak_rss_budget(self):
        self.assertLessEqual(self.peak_rss_kib,RSS_BUDGET_KIB)


if __name__=='__main__':
    unittest.main()
