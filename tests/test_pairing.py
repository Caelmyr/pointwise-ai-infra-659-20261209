import unittest
from tailledger.paired_records import Experiment,Report,RecordError,prepare,merge,project


def observed(subject,value):
    return {'subject':subject,'value':value}


def delta(subject,difference):
    return {'subject':subject,'difference':difference}


class TestPairing(unittest.TestCase):
    def setUp(self):
        self.experiment=Experiment.decode(['east','west','ridge'],4)

    def test_prepared_records_pair_by_registered_names(self):
        # TRAP-52
        before=[observed('ridge',1),observed('east',5),observed('west',-4)]
        after=[observed('west',-3),observed('ridge',6),observed('east',2)]
        actual=prepare(self.experiment,'r',before,after)
        expected={'id':'r','differences':[delta('east',-3),delta('west',1),delta('ridge',5)]}
        self.assertEqual(actual,expected|{'observed':3,'paired_count':3})
        self.assertEqual(project(Report.decode(expected,self.experiment),self.experiment),(-3,1,5))
        reversed_result=prepare(self.experiment,'r',before[::-1],after[::-1])
        self.assertEqual(reversed_result,actual)

    def test_pairing_detects_unknown_duplicate_and_unpaired_inputs(self):
        inputs=[([observed('east',1)],[observed('west',2)],'unpaired_measurement'),
                ([observed('east',1),observed('east',2)],[observed('east',3)],'duplicate_subject'),
                ([observed('nowhere',1)],[observed('nowhere',2)],'unknown_subject'),
                ([observed('east',10**12)],[observed('east',-10**12)],'invalid_record')]
        for before,after,code in inputs:
            with self.subTest(before=before,after=after),self.assertRaises(RecordError) as captured:
                prepare(self.experiment,'x',before,after)
            self.assertEqual(captured.exception.code,code)

    def test_partition_receipt_preserves_separate_sources(self):
        parts=[{'source':'south','differences':[delta('west',7)]},
               {'source':'north','differences':[delta('ridge',-2),delta('east',1)]}]
        actual=merge(self.experiment,'joint',parts)
        expected={'id':'joint','differences':[delta('west',7),delta('ridge',-2),delta('east',1)]}
        self.assertEqual(actual,{'report':expected,'source_stats':[{'source':'south','subjects':1,'observed':7},
                                                                   {'source':'north','subjects':2,'observed':-1}],
                                 'observed':6,'missing':[]})
        self.assertEqual(Report.decode(actual['report'],self.experiment).observed,6)

    def test_partitions_must_be_disjoint(self):
        part={'source':'worker-a','differences':[delta('east',8)]}
        duplicate_schema=[([part,part],'duplicate_source'),
                          ([part,part|{'source':'worker-b'}],'duplicate_subject'),
                          ([part|{'differences':[delta('wrong',2)]}],'unknown_subject')]
        for data,code in duplicate_schema:
            with self.subTest(data=data),self.assertRaises(RecordError) as caught:
                merge(self.experiment,'z',data)
            self.assertEqual(caught.exception.code,code)
        self.assertEqual(merge(self.experiment,'z',[part])['missing'],['west','ridge'])
