import unittest
from tailledger.paired_records import Experiment,Report
from tailledger.certificate_family import Ledger,FamilyError,audit,lookup,retirement_effect


def build(exp,key,values):
    return Report.decode({'id':key,'differences':[{'subject':s,'difference':v} for s,v in zip(exp.subjects,values)]},exp)


class TestFamily(unittest.TestCase):
    def setUp(self):
        self.exp=Experiment.decode(['x','y','z'],2)
        self.book=Ledger(self.exp)

    def offer(self,a,b,values_a=(4,4,0),values_b=(4,4,0)):
        return self.book.offer((build(self.exp,a,values_a),build(self.exp,b,values_b)))

    def test_joint_identical_evidence_is_issued_and_read(self):
        actual=self.offer('north','south')
        self.assertEqual(actual,{'revision':1,'active':['north','south'],'pending':[],'family_tail':2,'outcomes':8,'cap':2})
        for name in ('north','south'):
            self.assertEqual(self.book.read(name),{'revision':1,'id':name,'observed':8,'marginal_tail':2,
                                                   'family_tail':2,'outcomes':8,'within_cap':True})
        audit_result=audit(self.book)
        self.assertEqual(audit_result['covered'],2)
        self.assertEqual(audit_result['shared'],2)
        self.assertEqual(audit_result['exclusive'],0)
        self.assertEqual(audit_result['assignments'],[{'index':0,'reports':['north','south']},{'index':4,'reports':['north','south']}])

    def test_retiring_one_report_preserves_the_shared_family_tail(self):
        self.offer('first','second')
        preview=retirement_effect(self.book,'first')
        self.assertEqual(preview,{'revision':1,'id':'first','marginal_tail':2,'family_before':2,'family_after':2,
                                  'freed_outcomes':0,'retained_overlap':2,'remaining_cap':0})
        actual=self.book.retire('first')
        self.assertEqual(actual['family_tail'],2)
        self.assertEqual(self.book.read('second')['family_tail'],2)
        self.assertEqual(retirement_effect(self.book,'second')['freed_outcomes'],2)
        self.assertEqual(self.book.retire('second')['family_tail'],0)
        self.assertEqual(self.book.get('first').retired_at,2)
        self.assertEqual(self.book.get('first').state,'retired')
        self.assertEqual(self.book._history[1].wire()['active'],['first','second'])

    def test_individually_ineligible_report_stays_pending(self):
        result=self.offer('eligible','all-zero',values_b=(0,0,0))
        self.assertEqual(result['active'],['eligible'])
        self.assertEqual(result['pending'],['all-zero'])
        before=self.book.head
        with self.assertRaises(FamilyError) as caught:
            self.book.claim('all-zero')
        self.assertEqual(caught.exception.code,'family_budget')
        self.assertIs(self.book.head,before)
        self.assertEqual(self.book.get('all-zero').issued_at,None)
        self.assertEqual(self.book.get('all-zero').tail.count,8)
        self.assertEqual(self.book.read('eligible')['within_cap'],True)
        self.assertEqual(self.book.retire('eligible')['revision'],2)
        with self.assertRaises(FamilyError):
            self.book.claim('all-zero')
        self.assertEqual(self.book.head.pending,('all-zero',))

    def test_duplicate_id_preserves_current_family_and_fresh_id(self):
        # TRAP-14
        self.offer('old','also-old')
        before=self.book.head
        with self.assertRaises(FamilyError) as caught:
            self.offer('new','old')
        self.assertEqual(caught.exception.code,'duplicate_report')
        self.assertIs(self.book.head,before)
        self.assertEqual(lookup(self.book,['new'])['reports'],[{'id':'new','state':'unknown'}])
        result=self.offer('new','another')
        self.assertEqual(result['revision'],2)
        self.assertEqual(result['active'],['also-old','another','new','old'])

    def test_pagination_and_lifecycle_metadata_keep_revisions(self):
        self.offer('a','b',values_b=(0,0,0))
        self.book.retire('a')
        first=self.book.history(-1,2)
        second=self.book.history(first['next_after'],2)
        self.assertEqual([row['revision'] for row in first['entries']+second['entries']],[0,1,2])
        self.assertEqual([row['operation'] for row in first['entries']+second['entries']],['open','offer','retire'])
        self.assertIsNone(second['next_after'])
        states=lookup(self.book,['b','a','missing'])['reports']
        self.assertEqual([r['state'] for r in states],['pending','retired','unknown'])
        self.assertEqual(states[0]['received_at'],1)
        self.assertEqual(states[1]['issued_at'],1)
        self.assertEqual(states[1]['retired_at'],2)
        with self.assertRaises(FamilyError):
            self.book.history(3,5)

    def test_report_capacity_is_atomic_and_full_width_audit_is_paged(self):
        exp=Experiment.decode([f's{i}' for i in range(10)],1024)
        book=Ledger(exp)
        for index in range(128):
            active=book.offer((build(exp,f'a{index}',[0]*10),build(exp,f'b{index}',[0]*10)))
            self.assertEqual(active['revision'],index+1)
        with self.assertRaises(FamilyError) as caught:
            book.offer((build(exp,'excess-a',[0]*10),build(exp,'excess-b',[0]*10)))
        self.assertEqual(caught.exception.code,'report_limit')
        self.assertEqual(len(book.active),256)
        self.assertEqual(book.revision,128)
        page=audit(book,-1,3)
        self.assertEqual(page['covered'],1024)
        self.assertEqual(page['shared'],1024)
        self.assertEqual(page['next_after'],2)
        self.assertEqual([r['index'] for r in page['assignments']],[0,1,2])
        self.assertEqual(len(page['assignments'][0]['reports']),256)
        next_page=audit(book,page['next_after'],3)
        self.assertEqual([r['index'] for r in next_page['assignments']],[3,4,5])
        final=audit(book,1022,3)
        self.assertEqual(final['assignments'][0]['index'],1023)
        self.assertIsNone(final['next_after'])
