import unittest
from scheduling_models import Job,simulate,inversion
JOBS=[Job('A',0,24),Job('B',0,3),Job('C',0,3)]

class Schedules(unittest.TestCase):
    def test_fcfs_segments(self):self.assertEqual(simulate(JOBS,'FCFS')['segments'],[('A',0,24),('B',24,27),('C',27,30)])
    def test_fcfs_mean(self):self.assertEqual(simulate(JOBS,'FCFS')['mean_waiting'],17)
    def test_sjf_segments(self):self.assertEqual(simulate(JOBS,'SJF')['segments'],[('B',0,3),('C',3,6),('A',6,30)])
    def test_sjf_mean(self):self.assertEqual(simulate(JOBS,'SJF')['mean_waiting'],3)
    def test_rr_segments(self):self.assertEqual(simulate(JOBS,'RR',quantum=4)['segments'],[('A',0,4),('B',4,7),('C',7,10),('A',10,14),('A',14,18),('A',18,22),('A',22,26),('A',26,30)])
    def test_rr_first_dispatch(self):self.assertEqual({k:v['response']for k,v in simulate(JOBS,'RR',quantum=4)['metrics'].items()},{'A':0,'B':4,'C':7})
    def test_rr_completion(self):self.assertEqual({k:v['completion']for k,v in simulate(JOBS,'RR',quantum=4)['metrics'].items()},{'A':30,'B':7,'C':10})
    def test_rr_waiting(self):self.assertEqual({k:v['waiting']for k,v in simulate(JOBS,'RR',quantum=4)['metrics'].items()},{'A':6,'B':4,'C':7})
    def test_burst_conservation(self):
        for p in ('FCFS','SJF','RR'):
            r=simulate(JOBS,p,**({'quantum':4}if p=='RR'else{}));self.assertEqual(sum(b-a for _,a,b in r['segments']),30)
    def test_idle_gap(self):self.assertEqual(simulate([Job('A',2,1),Job('B',7,1)],'FCFS')['segments'],[('A',2,3),('B',7,8)])
    def test_nonpreemptive_sjf_arrival(self):self.assertEqual(simulate([Job('A',0,5),Job('B',1,1)],'SJF')['segments'],[('A',0,5),('B',5,6)])
    def test_arrival_at_rr_boundary(self):self.assertEqual(simulate([Job('A',0,4),Job('B',2,1)],'RR',quantum=2)['segments'],[('A',0,2),('B',2,3),('A',3,5)])
    def test_tie_input_order(self):self.assertEqual(simulate([Job('Z',0,1),Job('A',0,1)],'SJF')['segments'][0][0],'Z')
    def test_rr_long_quantum(self):self.assertEqual(simulate(JOBS,'RR',quantum=100)['segments'],simulate(JOBS,'FCFS')['segments'])
    def test_single_task_slices_are_not_context_switches(self):self.assertEqual(simulate([Job('A',0,5)],'RR',quantum=2)['segments'],[('A',0,2),('A',2,4),('A',4,5)])
    def test_empty(self):self.assertEqual(simulate([],'FCFS')['metrics'],{})
    def test_names_unique(self):
        with self.assertRaises(ValueError):simulate([Job('A',0,1),Job('A',1,1)],'FCFS')
    def test_zero_burst(self):
        with self.assertRaises(ValueError):simulate([Job('A',0,0)],'FCFS')
    def test_negative_arrival(self):
        with self.assertRaises(ValueError):simulate([Job('A',-1,1)],'FCFS')
    def test_boolean_arrival(self):
        with self.assertRaises(ValueError):simulate([Job('A',True,1)],'FCFS')
    def test_fractional_burst(self):
        with self.assertRaises(ValueError):simulate([Job('A',0,1.5)],'FCFS')
    def test_blank_name(self):
        with self.assertRaises(ValueError):simulate([Job('',0,1)],'FCFS')
    def test_unknown_policy(self):
        with self.assertRaises(ValueError):simulate(JOBS,'EEVDF')
    def test_rr_zero_quantum(self):
        with self.assertRaises(ValueError):simulate(JOBS,'RR',quantum=0)
    def test_rr_bool_quantum(self):
        with self.assertRaises(ValueError):simulate(JOBS,'RR',quantum=True)
    def test_quantum_on_fcfs(self):
        with self.assertRaises(ValueError):simulate(JOBS,'FCFS',quantum=2)

class Inversion(unittest.TestCase):
    def test_without_inheritance(self):self.assertEqual(inversion()['segments'],[('Medium',0,3),('Low',3,4),('High',4,5)])
    def test_with_inheritance(self):self.assertEqual(inversion(inherit=True)['segments'],[('Low',0,1),('High',1,2),('Medium',2,5)])
    def test_wait_is_dependency_not_high_runnable(self):self.assertEqual((inversion()['high_wait'],inversion(inherit=True)['high_wait']),(4,1))
    def test_finite_inversion_is_not_deadlock(self):self.assertEqual(inversion()['finish'],5)
    def test_long_interference(self):self.assertEqual(inversion(medium_work=100)['high_wait'],101)
    def test_inherited_long_interference(self):self.assertEqual(inversion(inherit=True,medium_work=100)['high_wait'],1)
    def test_no_medium_work(self):self.assertEqual(inversion(medium_work=0)['high_wait'],1)
    def test_invalid_work(self):
        with self.assertRaises(ValueError):inversion(medium_work=-1)
    def test_invalid_inheritance(self):
        with self.assertRaises(ValueError):inversion(inherit=1)

if __name__=='__main__':unittest.main()
