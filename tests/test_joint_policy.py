import unittest
from tailledger.paired_records import Experiment, Report
from tailledger.certificate_family import Ledger, FamilyError, audit, lookup, retirement_effect
from tailledger.assignment_space import estimate


def build(exp,key,values):
    return Report.decode({'id':key,'differences':[{'subject':s,'difference':v}
                                                   for s,v in zip(exp.subjects,values)]},exp)


class TestJointCapPolicy(unittest.TestCase):
    def setUp(self):
        # 8 sign assignments, cap 2. Tails (n=3, value 3 on two subjects):
        # x=(3,3,0) -> {0,4}, y=(3,0,3) -> {0,2}, z=(0,3,3) -> {0,1}
        # big=(1,1,1) -> {0}. Every pair of x/y/z has a three-assignment union.
        self.exp=Experiment.decode(['a','b','c'],2)
        self.book=Ledger(self.exp)
        self.x=build(self.exp,'x',(3,3,0))
        self.y=build(self.exp,'y',(3,0,3))
        self.z=build(self.exp,'z',(0,3,3))
        self.big=build(self.exp,'big',(1,1,1))

    def test_marginally_fitting_pair_over_cap_issues_only_first_report(self):
        result=self.book.offer((self.x,self.y))
        self.assertEqual(result,{'revision':1,'active':['x'],'pending':['y'],
                                 'family_tail':2,'outcomes':8,'cap':2})
        self.assertEqual(estimate(self.exp,self.x).count,2)
        self.assertEqual(estimate(self.exp,self.y).count,2)

    def test_stable_selection_follows_submission_order(self):
        result=self.book.offer((self.y,self.x))
        self.assertEqual(result['active'],['y'])
        self.assertEqual(result['pending'],['x'])
        self.assertEqual(result['family_tail'],2)

    def test_claim_is_rejudged_against_every_active_report(self):
        self.book.offer((self.x,self.y))
        before=self.book.head
        with self.assertRaises(FamilyError) as caught:
            self.book.claim('y')
        self.assertEqual(caught.exception.code,'family_budget')
        self.assertIs(self.book.head,before)
        self.assertEqual(self.book.get('y').state,'pending')
        self.book.retire('x')
        adopted=self.book.claim('y')
        self.assertEqual(adopted['active'],['y'])
        self.assertEqual(adopted['pending'],[])
        self.assertEqual(adopted['family_tail'],2)

    def test_pair_fitting_jointly_with_active_family_is_both_issued(self):
        first=self.book.offer((self.big,self.x))
        # big {0} union x {0,4} = {0,4}, count 2 within cap.
        self.assertEqual(first['active'],['big','x'])
        self.assertEqual(first['family_tail'],2)

    def test_first_ineligible_alone_does_not_block_a_fitting_second_report(self):
        self.book.offer((self.x,self.z))          # x active, z pending
        # y alone would give {0,2,4} (3, over cap); big alone keeps {0,4} (2).
        result=self.book.offer((self.y,self.big))
        self.assertEqual(result['active'],['big','x'])
        self.assertEqual(sorted(result['pending']),['y','z'])
        self.assertEqual(result['family_tail'],2)

    def test_neither_report_fitting_alone_leaves_both_pending(self):
        self.book.offer((self.x,self.big))        # family occupies {0,4}
        result=self.book.offer((self.y,self.z))
        self.assertEqual(result['active'],['big','x'])
        self.assertEqual(sorted(result['pending']),['y','z'])
        self.assertEqual(result['family_tail'],2)

    def test_retire_releases_only_assignments_no_longer_covered(self):
        self.book.offer((self.x,self.big))        # union {0,4}
        preview=retirement_effect(self.book,'big')
        self.assertEqual(preview['freed_outcomes'],0)
        self.assertEqual(preview['retained_overlap'],1)
        self.assertEqual(self.book.retire('big')['family_tail'],2)
        self.assertEqual(self.book.retire('x')['family_tail'],0)

    def test_audit_counts_real_marginal_shared_and_joint_coverage(self):
        self.book.offer((self.x,self.y))
        page=audit(self.book)
        self.assertEqual(page['covered'],2)
        self.assertEqual(page['shared'],0)
        self.assertEqual(page['exclusive'],2)
        self.assertEqual(page['assignments'],[{'index':0,'reports':['x']},
                                              {'index':4,'reports':['x']}])
        self.book.retire('x')
        self.book.claim('y')
        page=audit(self.book)
        self.assertEqual((page['covered'],page['shared'],page['exclusive']),(2,0,2))
        # Two active reports sharing assignment 0 must report real overlap.
        other=Ledger(self.exp)
        other.offer((self.big,self.x))
        shared=audit(other)
        self.assertEqual((shared['covered'],shared['shared'],shared['exclusive']),(2,1,1))
        self.assertEqual(shared['assignments'],[{'index':0,'reports':['big','x']},
                                                {'index':4,'reports':['x']}])

    def test_failed_offer_leaves_no_partial_state_or_revision(self):
        self.book.offer((self.x,self.y))
        before=self.book.head
        with self.assertRaises(FamilyError) as caught:
            self.book.offer((self.z,self.x))
        self.assertEqual(caught.exception.code,'duplicate_report')
        self.assertIs(self.book.head,before)
        self.assertEqual(lookup(self.book,['z'])['reports'],[{'id':'z','state':'unknown'}])
        self.assertEqual(self.book.revision,1)

    def test_failed_offer_at_report_limit_leaves_family_untouched(self):
        self.book.offer((self.x,self.y))
        self.book.retire('x')
        # Fill the ledger up to its 256-report ceiling using fresh IDs.
        from tailledger.certificate_family.models import MAX_REPORTS
        wide=Experiment.decode([f's{i}' for i in range(10)],1024)
        ledger=Ledger(wide)
        zero=[0]*10
        for index in range(MAX_REPORTS//2):
            ledger.offer((build(wide,f'a{index}',zero),build(wide,f'b{index}',zero)))
        head=ledger.head
        with self.assertRaises(FamilyError) as caught:
            ledger.offer((build(wide,'over-a',zero),build(wide,'over-b',zero)))
        self.assertEqual(caught.exception.code,'report_limit')
        self.assertIs(ledger.head,head)
        self.assertEqual(len(ledger.active),MAX_REPORTS)
        self.assertEqual(lookup(ledger,['over-a','over-b'])['reports'],
                         [{'id':'over-a','state':'unknown'},{'id':'over-b','state':'unknown'}])
