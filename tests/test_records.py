import unittest
from tailledger.paired_records import Experiment,Difference,Report,RecordError,describe,pair
from tailledger.paired_records.contracts import MAX_DIFFERENCE


class TestRecords(unittest.TestCase):
    def setUp(self):
        self.experiment=Experiment.decode(['s1','s2','s3'],4)

    def test_experiment_orders_names_and_counts_outcomes(self):
        self.assertEqual(self.experiment.subjects,('s1','s2','s3'))
        self.assertEqual(self.experiment.outcomes,8)
        self.assertEqual(self.experiment.export(),{'subjects':['s1','s2','s3'],'outcomes':8,'cap':4})
        for size in range(1,11):
            names=[str(index) for index in range(size)]
            experiment=Experiment.decode(names,1<<size)
            self.assertEqual(experiment.outcomes,1<<size)
            self.assertEqual(experiment.cap,experiment.outcomes)

    def test_experiment_validation_rejects_wrong_shape_bounds_and_names(self):
        for subjects,cap,code in [([],0,'invalid_record'),(['x']*11,0,'invalid_record'),
                                  (['x','x'],1,'duplicate_subject'),(['!'],1,'invalid_record'),
                                  (['x'],True,'invalid_record'),(['x'],3,'invalid_record'),
                                  (['x'],-1,'invalid_record'),('x',1,'invalid_record')]:
            with self.subTest(subjects=subjects,cap=cap),self.assertRaises(RecordError) as captured:
                Experiment.decode(subjects,cap)
            self.assertEqual(captured.exception.code,code)

    def test_signed_report_retains_exact_terms_and_missing_names(self):
        raw={'id':'a.3','differences':[{'subject':'s3','difference':-MAX_DIFFERENCE},
                                     {'subject':'s1','difference':MAX_DIFFERENCE-1}]}
        report=Report.decode(raw,self.experiment)
        self.assertEqual(report.wire(),raw)
        self.assertEqual(report.observed,-1)
        self.assertEqual(report.by_subject(),{'s3':-MAX_DIFFERENCE,'s1':MAX_DIFFERENCE-1})
        details=describe(self.experiment,report)
        self.assertEqual(details['sum_absolute'],2*MAX_DIFFERENCE-1)
        self.assertEqual(details['missing'],['s2'])
        self.assertEqual(details['paired_rows'],[{'subject':'s1','difference':MAX_DIFFERENCE-1},
                                                {'subject':'s2','difference':0},{'subject':'s3','difference':-MAX_DIFFERENCE}])

    def test_report_preserves_empty_and_explicit_zero_records(self):
        empty=Report.decode({'id':'empty','differences':[]},self.experiment)
        self.assertEqual(empty.observed,0)
        self.assertEqual(describe(self.experiment,empty)['missing'],['s1','s2','s3'])
        present=Report.decode({'id':'present','differences':[{'subject':'s1','difference':0}]},self.experiment)
        self.assertEqual(describe(self.experiment,present)['supplied'],1)
        self.assertEqual(describe(self.experiment,present)['nonzero'],0)
        self.assertEqual(describe(self.experiment,present)['missing'],['s2','s3'])

    def test_report_rejects_bad_values_without_partial_decode(self):
        base={'id':'ok','differences':[{'subject':'s1','difference':3}]}
        cases=[(base|{'id':'*'},'invalid_record'),(base|{'differences':{}},'invalid_record'),
               (base|{'extra':1},'invalid_record'),(base|{'differences':base['differences']*2},'duplicate_subject'),
               (base|{'differences':[{'subject':'absent','difference':1}]},'unknown_subject'),
               (base|{'differences':[{'subject':'s1','difference':True}]},'invalid_record'),
               (base|{'differences':[{'subject':'s1','difference':MAX_DIFFERENCE+1}]},'invalid_record')]
        for value,code in cases:
            with self.subTest(value=value),self.assertRaises(RecordError) as captured:
                Report.decode(value,self.experiment)
            self.assertEqual(captured.exception.code,code)

    def test_two_reports_need_distinct_ids(self):
        a={'id':'a','differences':[]}; b={'id':'b','differences':[]}
        result=pair([a,b],self.experiment)
        self.assertEqual([item.key for item in result],['a','b'])
        for rows in ([a,a],[a],[a,b,b],{}):
            with self.subTest(rows=rows),self.assertRaises(RecordError):
                pair(rows,self.experiment)
