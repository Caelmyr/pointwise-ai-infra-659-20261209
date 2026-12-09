import unittest
from tailledger.console import Console


def report(key,subjects,values):
    return {'id':key,'differences':[{'subject':subject,'difference':value}
                                    for subject,value in zip(subjects,values)]}


class TestConsoleJointWorkflow(unittest.TestCase):
    def setUp(self):
        self.console=Console()
        self.subjects=['a','b','c']
        self.console.run({'op':'open','subjects':self.subjects,'cap':2})

    def execute(self,op,**kwargs):
        return self.console.run({'op':op,**kwargs})

    def test_offer_claim_retire_reclaim_uses_real_joint_tails(self):
        x=report('x',self.subjects,(3,3,0))
        y=report('y',self.subjects,(3,0,3))
        offered=self.execute('offer',reports=[x,y])
        self.assertEqual(offered['active'],['x'])
        self.assertEqual(offered['pending'],['y'])
        self.assertEqual(offered['family_tail'],2)

        # Same rows in a different order describe the same named evidence.
        y_shuffled={'id':'y','differences':[{'subject':'c','difference':3},
                                            {'subject':'a','difference':3}]}
        estimate=self.execute('estimate',report=y_shuffled)
        self.assertEqual(estimate['marginal_tail'],2)
        compare=self.execute('compare',reports=[x,y_shuffled])
        self.assertEqual((compare['intersection'],compare['union']),(1,3))

        rejected=self.execute('claim',id='y')
        self.assertEqual(rejected['error'],'family_budget')
        self.assertEqual(rejected['revision'],1)
        self.assertEqual(self.execute('status',id='y')['state'],'pending')

        self.execute('retire',id='x')
        adopted=self.execute('claim',id='y')
        self.assertEqual(adopted['active'],['y'])
        self.assertEqual(adopted['pending'],[])
        reading=self.execute('read',id='y')
        self.assertEqual((reading['marginal_tail'],reading['family_tail']),(2,2))
        self.assertTrue(reading['within_cap'])
        audit=self.execute('audit')
        self.assertEqual((audit['covered'],audit['shared']),(2,0))

    def test_malformed_offer_pair_preserves_active_family(self):
        good=report('good',self.subjects,(1,1,1))
        unknown=report('bad',self.subjects,(1,1,1))
        unknown['differences'][0]['subject']='ghost'
        failure=self.execute('offer',reports=[good,unknown])
        self.assertEqual(failure['error'],'unknown_subject')
        self.assertEqual(failure['revision'],0)
        self.assertEqual(self.execute('lookup',ids=['good','bad'])['reports'],
                         [{'id':'good','state':'unknown'},{'id':'bad','state':'unknown'}])
        self.assertEqual(self.execute('inspect')['family_tail'],0)
