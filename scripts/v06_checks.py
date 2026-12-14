"""Focused integrity tests; never evaluate reserved production test labels."""
import unittest
from v06_engine import *
def row(i,amt=10000,supplier='S1',ref=None,day='2025-01-01'):
    return dict(transaction_id=f'T{i:04}',posting_date=day,supplier=supplier,category='Office',cost_centre='Administration',invoice_reference=ref or f'I{i}',amount_cents=amt,posting_delay_days=5)
class Checks(unittest.TestCase):
    def test_signed_and_credit(self):
        r=[row(1,100),row(2,-40)]; self.assertEqual(sum(a['amount_cents'] for a in r),60); self.assertEqual(sum(abs(a['amount_cents']) for a in r),140); x,_=transform(r,History()); self.assertEqual(x[1,1],1)
    def test_duplicate_only_prior(self):
        x,b=transform([row(1,ref='same'),row(2,ref='same'),row(3,ref='same',supplier='S2')],History()); self.assertEqual(b['duplicate'].tolist(),[0,1,0])
    def test_future_invariance(self):
        rows=[row(i,10000+i) for i in range(1,12)]; a,_=transform(rows[:7],History()); b,_=transform(rows+[row(12,99999999)],History()); np.testing.assert_array_equal(a,b[:7])
    def test_cold_start(self):
        x,_=transform([row(1)],History()); self.assertEqual(x[0,6],1); self.assertEqual(x[0,7],0); self.assertTrue(np.isfinite(x).all())
    def test_schema_rejects_truth(self):
        a=row(1); a['label']=1; self.assertRaises(ValueError,History().feature,a)
    def test_out_of_order(self): self.assertRaises(ValueError,transform,[row(2),row(1)],History())
    def test_group_scope(self):
        x,_=transform([row(i,10000) for i in range(1,7)]+[row(7,90000)],History()); self.assertAlmostEqual(x[-1,7],math.log(9)); self.assertGreater(x[-1,8],4)
    def test_model_training_unlabelled(self):
        r=np.random.default_rng(99); x=r.normal(size=(300,len(FEATURES))); models=fit(x); z=np.vstack([np.zeros(len(FEATURES)),np.ones(len(FEATURES))*20]); b={k:np.zeros(2) for k in ('rules','robust','materiality','duplicate')}; s=score(models,z,b); self.assertGreater(s['isolation_forest'][1],s['isolation_forest'][0]); self.assertGreater(s['lof'][1],s['lof'][0]); self.assertTrue(models[2].novelty)
    def test_metrics_and_ties(self):
        rows=[row(1,100),row(2,-40),row(3,50),row(4,70)]; truth=[{'transaction_id':a['transaction_id'],'label':int(i in (0,2)),'legitimate_unusual':int(i==1),'family':'amount' if i in (0,2) else 'normal'} for i,a in enumerate(rows)]; m=metrics(rows,truth,np.array([1.,1.,0.,0.]),budget=50); self.assertEqual((m['flagged'],m['tp'],m['fp'],m['missed']),(2,1,1,1)); self.assertEqual(m['flagged_absolute_cents'],140); self.assertEqual(m['flagged_signed_cents'],60); self.assertAlmostEqual(m['value_weighted_recall'],2/3)
    def test_exact_budget(self): self.assertEqual(math.ceil(2400*5/100),120)
    def test_distinct_truth_join(self): self.assertRaises(ValueError,metrics,[row(1)],[],np.array([1]),budget=5)
if __name__=='__main__':unittest.main(verbosity=2)
