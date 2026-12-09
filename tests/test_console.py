import unittest
from tailledger.console import Console


class TestConsole(unittest.TestCase):
    def setUp(self):
        self.console=Console()
        self.console.run({'op':'open','subjects':['u','v','w'],'cap':2})

    def execute(self,op,**kwargs):
        return self.console.run({'op':op,**kwargs})

    def full_report(self,key,values):
        return {'id':key,'differences':[{'subject':s,'difference':v} for s,v in zip(['u','v','w'],values)]}

    def test_invalid_open_and_report_do_not_replace_existing_experiment(self):
        self.assertEqual(self.execute('open',subjects=['u','u'],cap=2)['error'],'duplicate_subject')
        self.assertEqual(self.execute('experiment')['subjects'],['u','v','w'])
        invalid=self.full_report('bad',[1,2,0]); invalid['differences'][1]['subject']='outside'
        valid=self.full_report('good',[1,2,0])
        error=self.execute('offer',reports=[valid,invalid])
        self.assertEqual(error['error'],'unknown_subject')
        self.assertEqual(error['revision'],0)
        self.assertEqual(self.execute('lookup',ids=['good'])['reports'],[{'id':'good','state':'unknown'}])
        recovered=self.execute('offer',reports=[valid,self.full_report('bad',[1,2,0])])
        self.assertEqual(recovered['active'],['bad','good'])

    def test_analysis_preparation_and_source_queries_do_not_mutate_ledger(self):
        data=self.full_report('test',[3,4,0])
        before=[{'subject':'w','value':9},{'subject':'v','value':1},{'subject':'u','value':2}]
        after=[{'subject':'u','value':5},{'subject':'w','value':9},{'subject':'v','value':5}]
        prepared=self.execute('prepare',id='test',before=before,after=after)
        self.assertEqual(prepared['differences'],data['differences'])
        self.assertEqual(prepared['observed'],7)
        marginal=self.execute('estimate',report=data)
        self.assertEqual(marginal['tail_fraction'],'1/4')
        self.assertEqual(self.execute('compare',reports=[data,self.full_report('replica',[3,4,0])])['intersection'],2)
        self.assertEqual(self.execute('inspect')['revision'],0)
        self.assertEqual(self.execute('source',id='test')['error'],'unknown_report')
        self.execute('offer',reports=[data,self.full_report('replica',[3,4,0])])
        source=self.execute('source',id='test')
        self.assertEqual(source['report'],data)
        self.assertEqual(source['receipt']['issued_at'],1)
        self.assertEqual(self.execute('audit')['covered'],2)
        self.assertEqual(self.execute('retirement_effect',id='test')['freed_outcomes'],0)
        self.assertEqual(self.execute('inspect')['revision'],1)

    def test_request_shapes_have_clear_error_codes(self):
        for raw,code in [([], 'invalid_request'),({'op':False},'invalid_request'),({'op':'recenter'},'unknown_operation'),
                         ({'op':'open','subjects':['u'],'cap':1,'extra':1},'invalid_request'),
                         ({'op':'retire'},'invalid_request'),({'op':'history','limit':129},'invalid_request'),
                         ({'op':'read','id':'a'},'not_active'),({'op':'lookup','ids':[]},'invalid_request')]:
            with self.subTest(raw=raw):
                result=self.console.run(raw)
                self.assertEqual(result['error'],code)
                self.assertEqual(result['revision'],0)
                self.assertEqual(result['family_tail'],0)

    def test_close_and_reopen_are_independent_sessions(self):
        self.execute('offer',reports=[self.full_report('a',[3,4,0]),self.full_report('b',[3,4,0])])
        self.execute('retire',id='a')
        closed=self.execute('close')
        self.assertEqual(closed['retired'],['a'])
        self.assertEqual(closed['active'],['b'])
        self.assertEqual(closed['state'],'closed')
        self.assertEqual(self.execute('inspect')['error'],'no_experiment')
        self.execute('open',subjects=['z'],cap=2)
        self.assertEqual(self.execute('inspect')['active'],[])
        self.assertEqual(self.execute('inspect')['revision'],0)
        self.assertEqual(self.execute('lookup',ids=['a'])['reports'],[{'id':'a','state':'unknown'}])

    def test_report_merge_and_distribution_query_remains_read_only(self):
        parts=[{'source':'A','differences':[{'subject':'u','difference':3}]},
               {'source':'B','differences':[{'subject':'v','difference':-4},{'subject':'w','difference':0}]}]
        merged=self.execute('merge',id='m',parts=parts)
        self.assertEqual(merged['observed'],-1)
        self.assertEqual(self.execute('threshold_count',report=merged['report'],threshold=0)['at_least'],4)
        self.assertEqual(self.execute('distribution',report=merged['report'])['variance'],'25')
        self.assertEqual(self.execute('percentile',report=merged['report'],percentile=100)['statistic'],7)
        self.assertEqual(self.execute('inspect')['revision'],0)
