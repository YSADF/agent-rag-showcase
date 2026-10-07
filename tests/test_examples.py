import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from examples.rrf import fuse
from examples.citation_guard import validate
from examples.approval_gate import ApprovalGate

class Examples(unittest.TestCase):
    def test_shared_evidence_outranks_single_source(self):
        self.assertEqual(fuse([['a','b'],['b','c']])[0]['source_id'],'b')
    def test_duplicate_does_not_boost_rank(self):
        r=fuse([['a','a']]); self.assertEqual(len(r),1); self.assertAlmostEqual(r[0]['score'],1/61)
    def test_unknown_and_missing_citations_rejected(self):
        for ids in [[],['invented']]:
            with self.subTest(ids=ids),self.assertRaises(ValueError): validate({'answer_type':'grounded','text':'12','citation_ids':ids},{'s1':{'text':'12'}})
    def test_whitelist_is_not_a_semantic_judge(self):
        r=validate({'answer_type':'grounded','text':'Incorrect claim: 999','citation_ids':['s1']},{'s1':{'text':'12'}})
        self.assertIn('999',r['text'])
    def test_refusal_requires_consistent_flag(self):
        with self.assertRaises(ValueError): validate({'answer_type':'insufficient','text':'Unknown'}, {})
        self.assertEqual(validate({'answer_type':'insufficient','text':'Unknown','insufficient_evidence':True}, {})['sources'],[])
    def test_approval_persists_and_duplicate_write_is_reused(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.sqlite'; g=ApprovalGate(path); g.request('call1',{'quantity':12})
            with self.assertRaises(PermissionError): g.execute('call1')
            g.decide('call1',True); self.assertEqual(g.execute('call1'),{'quantity':12}); g.close()
            g=ApprovalGate(path); self.assertEqual(g.execute('call1'),{'quantity':12})
            self.assertEqual(g.db.execute('SELECT COUNT(*) FROM reports').fetchone()[0],1); g.close()
    def test_denied_call_and_changed_payload_rejected(self):
        g=ApprovalGate(':memory:'); g.request('call1',{'quantity':12}); g.decide('call1',False)
        with self.assertRaises(PermissionError): g.execute('call1')
        with self.assertRaises(ValueError): g.request('call1',{'quantity':13})
        g.close()

if __name__=='__main__':unittest.main()
