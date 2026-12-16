"""Offline APTO design tests. All examples are synthetic and use memory only.

Run with python3 -B test_contracts.py -v. SQLite 3.37 or newer is required.
"""
from pathlib import Path
import sqlite3
import unittest


class Contracts(unittest.TestCase):
    def setUp(self):
        self.assertGreaterEqual(sqlite3.sqlite_version_info, (3, 37, 0))
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript(Path(__file__).with_name('contracts.sql').read_text(encoding='utf-8'))
        self.q = db.execute
        self.q("INSERT INTO snapshot VALUES ('s','2025-02-01','test','v1',?,'passed')", ('a'*64,))
        self.q("INSERT INTO scenario VALUES ('s','a','USA','CHN',2023,2035,100,'test')")
        for kind in ['national', 'jump', 'model_m', 'conditional', 'milestone']:
            self.q("""INSERT INTO event VALUES
              (?,'s',?,'entity','v1',?,'test','rule','2025-04-01','2030-12-31','2031-06-01')""",
              (kind,kind,'a' if kind=='conditional' else None))
        for name,layer,share,day in [('t','trade','approved','2025-04-01'),
                                      ('f','frontier','public','2025-01-01'),
                                      ('r','research','public','2025-02-01'),
                                      ('p','trade','private','2025-01-01'),
                                      ('x','trade','public','2025-04-02'),
                                      ('u','trade','public',None)]:
            self.q("INSERT INTO evidence VALUES ('s',?,'entity',?,?,'ref','text','limits',?)",
                   (name,layer,day,share))

    def bad(self, sql, *args):
        with self.assertRaises(sqlite3.IntegrityError):
            self.q(sql,args)

    def draft(self, arm, event='national', rep=1):
        key=arm+str(rep)
        self.q("""INSERT INTO run
          (run_id,event_id,snapshot_id,arm,replicate,mode,request_hash,idempotency_key)
          VALUES (?,?,'s',?,?,'prospective',?,?)""",
          (key,event,arm,rep,'b'*64,None if arm in ('H','M') else key))
        return key

    def test_trade(self):
        sql="INSERT INTO country_product_year VALUES ('s','USA','HS07',?,2023,'export',?,?,?,0.2,1.5)"
        self.q(sql,('001230',0,0,1))
        self.q(sql,('101234',None,None,0))
        self.bad(sql,'1234',0,0,1)
        self.bad(sql,'001230',1,1,1)
        self.bad(sql,'001231',0,0,0)
        self.assertEqual(self.q("SELECT hs6 FROM country_product_year WHERE observed=1").fetchone()[0],'001230')
        scores="INSERT INTO model_m VALUES ('s','USA','HS07','001230',2023,'export',?,?,?,?)"
        self.q(scores,('v1',0.2,0.3,0.5))
        self.bad(scores,'v2',0.2,0.4,0.8)
        self.bad(scores,'v3',-0.1,0.3,0.8)

    def test_frontier(self):
        sql="INSERT INTO capability_year VALUES ('s','test',?,'group','kpi','unit','higher',?,?,?,?,?)"
        self.q(sql,(2018,42,10,None,None,None))
        self.q(sql,(2019,40,12.589254,2018,0.1,0))
        self.bad(sql,2020,41,15.848932,2019,0.10,1)
        self.bad(sql,2021,39,17,2019,0.13,1)
        self.q(sql,(2023,44,19.952623,2019,0.2,1))
        self.bad(sql,2024,45,20,2022,0.1,0)

    def test_scenario(self):
        sql="INSERT INTO scenario_item VALUES ('s','a','HS07','123456',?)"
        self.q(sql,('extra_entry',))
        self.bad(sql,'prevented_exit')
        self.bad("UPDATE event SET scenario_id='a' WHERE kind='national'")
        self.bad("UPDATE event SET scenario_id=NULL WHERE kind='conditional'")

    def test_local_baselines(self):
        for a,k in [('M','national'),('M','jump'),('H','model_m')]:
            with self.assertRaises(sqlite3.IntegrityError):
                self.draft(a,k)
        self.draft('M','model_m')
        self.draft('H','jump')

    def test_evidence_and_consent(self):
        p0,p1,p2=[self.draft(a) for a in ['P0','P1','P2']]
        link="INSERT INTO run_evidence VALUES (?,'s',?)"
        self.bad(link,p0,'t')
        for code in 'rfpxu':
            self.bad(link,p1,code)
        submit="UPDATE run SET status='submitted' WHERE run_id=?"
        self.bad(submit,p1)
        self.q(link,(p1,'t'))
        self.q("UPDATE evidence SET share='private' WHERE evidence_id='t'")
        self.bad(submit,p1)
        self.q("UPDATE evidence SET share='approved' WHERE evidence_id='t'")
        self.q(submit,(p1,))
        self.q(link,(p2,'t'))
        self.bad(submit,p2)
        self.q(link,(p2,'r'))
        self.q(submit,(p2,))
        self.bad("DELETE FROM run_evidence WHERE run_id=?",p2)
        self.bad("UPDATE run SET arm='P0' WHERE run_id=?",p2)

    def test_question_isolation_and_completion(self):
        a,b=self.draft('P0'),self.draft('P1')
        self.q("INSERT INTO run_evidence VALUES (?,'s','t')",(b,))
        queued="UPDATE run SET status='queued',question_id=?,task_id=? WHERE run_id=?"
        self.q(queued,('q1','t1',a))
        self.bad(queued,'q1','t2',b)
        self.bad(queued,'q2','t1',b)
        self.q(queued,('q2','t2',b))
        self.bad("UPDATE run SET probability=0.3 WHERE run_id=?",a)
        done="""UPDATE run SET status='completed',partial=?,probability=?,
           generated_at='2025-04-02T00:00:00Z',result_ref='test' WHERE run_id=?"""
        self.bad(done,1,0.2,a)
        self.bad(done,None,0.2,a)
        self.bad(done,0,1.5,a)
        self.q(done,(0,0.2,a))
        self.bad(done,0,0.3,a)
        self.assertFalse(self.q('PRAGMA foreign_key_check').fetchall())

    def test_resolution(self):
        sql="INSERT INTO resolution VALUES (?,'v1',?,?,'test','test',?)"
        self.bad(sql,'national','2031-05-01',0,None)
        self.q(sql,('national','2031-05-01',None,None))
        self.bad(sql,'conditional','2031-06-01',1,None)
        self.q(sql,('conditional','2031-06-01',1,'confirmed'))
        self.bad("UPDATE resolution SET observed_label=1 WHERE event_id='national'")

if __name__ == '__main__':
    unittest.main()
