import unittest
from tailledger.paired_records import Experiment, Report
from tailledger.paired_records.pairing import project
from tailledger.assignment_space import estimate, compare, distribution, assignments, joint_distribution


def row(subject,difference):
    return {'subject':subject,'difference':difference}


def decode(exp,key,rows):
    return Report.decode({'id':key,'differences':rows},exp)


class TestNamedAlignment(unittest.TestCase):
    def setUp(self):
        self.exp=Experiment.decode(['east','west','ridge'],4)

    def test_projection_aligns_registered_names_and_zeroes_missing_subjects(self):
        # Missing terms are zero and are placed at the subject's own slot,
        # regardless of where the rows appear in the report.
        shuffled=decode(self.exp,'r',[row('ridge',5),row('east',-3)])
        ordered=decode(self.exp,'s',[row('east',-3),row('ridge',5)])
        middle=decode(self.exp,'m',[row('west',7)])
        self.assertEqual(project(shuffled,self.exp),(-3,0,5))
        self.assertEqual(project(ordered,self.exp),(-3,0,5))
        self.assertEqual(project(middle,self.exp),(0,7,0))

    def test_row_order_never_changes_the_assignment_ensemble(self):
        a=decode(self.exp,'a',[row('east',5),row('west',-3),row('ridge',2)])
        b=decode(self.exp,'b',[row('ridge',2),row('east',5),row('west',-3)])
        sparse=decode(self.exp,'c',[row('ridge',2),row('east',5)])
        sparse_shuffled=decode(self.exp,'d',[row('east',5),row('ridge',2)])
        self.assertEqual(estimate(self.exp,a).bits,estimate(self.exp,b).bits)
        self.assertEqual(estimate(self.exp,sparse).bits,estimate(self.exp,sparse_shuffled).bits)

    def test_missing_subject_is_a_zero_term_not_a_repositioned_value(self):
        report=decode(self.exp,'r',[row('west',3)])
        tail=estimate(self.exp,report)
        # Flipping a missing zero subject ('east', 'ridge') never changes the
        # statistic; only the named 'west' subject can move it out of the tail.
        self.assertEqual({i for i in range(8) if tail.contains(i)},{0,1,4,5})
        self.assertEqual(tail.observed,3)
        detail=assignments(self.exp,report,[0,1,2,3])['assignments']
        self.assertEqual([item['statistic'] for item in detail],[3,3,-3,-3])
        self.assertEqual([item['negated'] for item in detail],[[],['east'],['west'],['east','west']])

    def test_analysis_surfaces_identical_marginal_overlap_and_joint_tails(self):
        left=decode(self.exp,'l',[row('east',3),row('west',3)])
        right_shuffled=decode(self.exp,'r',[row('west',3),row('east',3)])
        other=decode(self.exp,'o',[row('east',3),row('ridge',3)])
        replica=compare(estimate(self.exp,left),estimate(self.exp,right_shuffled))
        self.assertEqual((replica['intersection'],replica['union']),(2,2))
        apart=compare(estimate(self.exp,left),estimate(self.exp,other))
        self.assertEqual((apart['intersection'],apart['union']),(1,3))
        joint=joint_distribution(self.exp,left,right_shuffled)
        self.assertEqual(joint['left_tail'],joint['right_tail'])
        self.assertEqual((joint['intersection'],joint['union']),(2,2))

    def test_distribution_and_assignments_use_registered_subject_positions(self):
        report=decode(self.exp,'r',[row('ridge',4),row('east',2)])
        table=distribution(self.exp,report)
        self.assertEqual(table['observed'],6)
        self.assertEqual(sum(row['frequency'] for row in table['frequencies']),8)
        detail=assignments(self.exp,report,[1,4])['assignments']
        # Index 1 flips 'east' (2), index 4 flips 'ridge' (4).
        self.assertEqual([item['statistic'] for item in detail],[2,-2])
        self.assertEqual([item['negated'] for item in detail],[['east'],['ridge']])
