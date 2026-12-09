from fractions import Fraction
import unittest
from tailledger.paired_records import Experiment,Report,RecordError
from tailledger.assignment_space import distribution,joint_distribution,threshold_count,percentile,assignments


def report(exp,name,values):
    return Report.decode({'id':name,'differences':[{'subject':key,'difference':value} for key,value in zip(exp.subjects,values)]},exp)


class TestDistributions(unittest.TestCase):
    def setUp(self):
        self.exp=Experiment.decode(['u','v','w'],4)

    def test_distribution_has_exact_counts_zero_mean_and_second_moment(self):
        actual=distribution(self.exp,report(self.exp,'signed',[2,-3,0]))
        self.assertEqual(actual['outcomes'],8)
        self.assertEqual(actual['observed'],-1)
        self.assertEqual(actual['mean'],'0')
        self.assertEqual(actual['variance'],'13')
        self.assertEqual(actual['frequencies'],[{'statistic':-5,'frequency':2,'cumulative':2},
                                               {'statistic':-1,'frequency':2,'cumulative':4},
                                               {'statistic':1,'frequency':2,'cumulative':6},
                                               {'statistic':5,'frequency':2,'cumulative':8}])
        self.assertEqual((actual['minimum'],actual['maximum']),(-5,5))

    def test_large_signed_values_never_lose_integer_precision(self):
        # TRAP-09
        exp=Experiment.decode([f'a{index}' for index in range(10)],1024)
        values=[10**12,-10**12]*5
        actual=distribution(exp,report(exp,'r',values))
        self.assertEqual(actual['mean'],'0')
        self.assertEqual(actual['variance'],str(10*(10**12)**2))
        self.assertEqual(actual['maximum'],10**13)
        self.assertEqual(actual['minimum'],-10**13)
        self.assertEqual(actual['frequencies'][-1]['cumulative'],1024)
        self.assertEqual(sum(item['frequency'] for item in actual['frequencies']),1024)

    def test_joint_distribution_preserves_cross_moment(self):
        a=report(self.exp,'a',[5,-3,2]); b=report(self.exp,'b',[5,2,-3])
        joint=joint_distribution(self.exp,a,b)
        self.assertEqual(joint['left_tail'],3)
        self.assertEqual(joint['right_tail'],3)
        self.assertEqual(joint['intersection'],2)
        self.assertEqual(joint['union'],4)
        self.assertEqual(joint['covariance'],'13')
        self.assertEqual(sum(row['frequency'] for row in joint['frequencies']),8)
        self.assertEqual(sum(row['frequency']*row['left']*row['right'] for row in joint['frequencies'])//8,13)

    def test_threshold_counts_and_quantiles_use_defined_ties(self):
        data=report(self.exp,'z',[2,-3,0])
        actual=threshold_count(self.exp,data,-1)
        self.assertEqual(actual,{'id':'z','threshold':-1,'above':4,'equal':2,'below':2,'at_least':6,'outcomes':8})
        for percent,expected in [(0,-5),(1,-5),(25,-5),(26,-1),(50,-1),(51,1),(75,1),(100,5)]:
            with self.subTest(percent=percent):
                self.assertEqual(percentile(self.exp,data,percent)['statistic'],expected)
        with self.assertRaises(RecordError):
            percentile(self.exp,data,101)

    def test_assignment_lookup_decodes_indices_and_keeps_order(self):
        data=report(self.exp,'n',[4,2,0])
        actual=assignments(self.exp,data,[7,0,2,1,4])['assignments']
        self.assertEqual([row['index'] for row in actual],[7,0,2,1,4])
        self.assertEqual(actual[0]['negated'],['u','v','w'])
        self.assertEqual(actual[2]['negated'],['v'])
        self.assertEqual(actual[4]['statistic'],6)
        self.assertTrue(actual[4]['tail'])
        for query in ([8],[-1],[True],[],[0]*129):
            with self.subTest(query=query),self.assertRaises(RecordError):
                assignments(self.exp,data,query)
