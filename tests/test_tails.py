import itertools
import unittest
from random import Random
from tailledger.paired_records import Experiment,Report
from tailledger.assignment_space import Tail,estimate,mask_union,compare,subset_sums,assignments


def build(exp,key,values):
    return Report.decode({'id':key,'differences':[{'subject':s,'difference':d} for s,d in zip(exp.subjects,values)]},exp)


class TestTail(unittest.TestCase):
    def test_small_signed_tail_matches_independent_direct_formula(self):
        exp=Experiment.decode(['a','b','c'],3)
        report=build(exp,'r',[5,-3,2])
        result=estimate(exp,report)
        expected={0,2,6}
        self.assertEqual(result.wire(),{'id':'r','observed':4,'marginal_tail':3,'outcomes':8,'tail_fraction':'3/8'})
        self.assertEqual({index for index in range(8) if result.contains(index)},expected)
        readings=assignments(exp,report,[0,2,6,7])['assignments']
        self.assertEqual([row['statistic'] for row in readings],[4,10,6,-4])
        self.assertEqual([row['tail'] for row in readings],[True,True,True,False])

    def test_all_zero_and_empty_reports_have_full_tail(self):
        # TRAP-43
        exp=Experiment.decode(['a','b','c'],8)
        for report in (build(exp,'zero',[0,0,0]),Report.decode({'id':'empty','differences':[]},exp)):
            outcome=estimate(exp,report)
            self.assertEqual(outcome.count,8)
            self.assertEqual(outcome.observed,0)
            self.assertEqual(outcome.wire()['tail_fraction'],'1')
            self.assertEqual(outcome.bits,255)

    def test_independent_full_sign_enumeration_on_random_complete_rows(self):
        rng=Random(501)
        for size in range(1,8):
            exp=Experiment.decode([f's{i}' for i in range(size)],1<<size)
            for _ in range(9):
                values=[rng.randint(-5,5) for _ in range(size)]
                current=estimate(exp,build(exp,'r',values))
                expected=0
                for assignments_bits in itertools.product((0,1),repeat=size):
                    actual=sum(value*(-1 if flag else 1) for value,flag in zip(values,assignments_bits))
                    index=sum(flag<<rank for rank,flag in enumerate(assignments_bits))
                    if actual>=sum(values):
                        expected|=1<<index
                self.assertEqual(current.bits,expected)
                self.assertEqual(current.outcomes,1<<size)

    def test_subset_sum_order_preserves_assignment_numbers(self):
        self.assertEqual(subset_sums([2,5,-1]),[0,2,5,7,-1,1,4,6])
        zeros=subset_sums([0,0,0])
        self.assertEqual(len(zeros),8)
        self.assertEqual(set(zeros),{0})
        self.assertEqual(subset_sums([]),[0])

    def test_comparison_uses_overlapping_actual_mask_not_marginal_sum(self):
        exp=Experiment.decode(['a','b','c'],4)
        first=estimate(exp,build(exp,'first',[3,3,0]))
        same=estimate(exp,build(exp,'same',[3,3,0]))
        apart=estimate(exp,build(exp,'apart',[3,0,3]))
        known=compare(first,same)
        self.assertEqual((known['intersection'],known['union'],known['joint_fraction']),(2,2,'1/4'))
        overlap=compare(first,apart)
        self.assertEqual((overlap['intersection'],overlap['union'],overlap['joint_fraction']),(1,3,'3/8'))
        self.assertEqual(mask_union([first,apart]).bit_count(),3)
        self.assertEqual(mask_union([]),0)
