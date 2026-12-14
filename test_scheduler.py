"""Детерминированные проверки. Запустить командой python3 -m unittest -v."""
import unittest
from scheduler import Job, generate, simulate, RULES


class TestModel(unittest.TestCase):
    def test_manual(self):
        jobs = [Job(1,0,1,12), Job(2,1,1,8), Job(3,2,0,6), Job(4,3,1,9)]
        for rule in RULES:
            s, _, log = simulate(jobs, rule, 1, 2, trace=True)
            self.assertEqual(log[-1][-1], 'reject')
            self.assertEqual(log[2][6], 20 if rule == 'FIFO' else 12)
            self.assertEqual(s['loss'], 25)

    def test_old_job(self):
        jobs = [Job(1,0,1,32), Job(2,1,1,32), Job(3,2,1,32),
                Job(4,3,1,12), Job(5,90,0,8)]
        for rule in RULES:
            log = simulate(jobs, rule, 1, 4, trace=True)[2]
            self.assertEqual(log[3][6], 104 if rule == 'PR' else 96)

    def test_same_time(self):
        jobs = [Job(1,0,1,12), Job(2,1,1,16), Job(3,12,0,6), Job(4,12,0,8)]
        s, _, log = simulate(jobs, 'PR', 1, 1, trace=True)
        self.assertEqual([x[6] for x in log], [0,12,28,None])
        self.assertEqual(s['r0'], 1)

    def test_drain(self):
        s, _, log = simulate([Job(1,3598,1,12), Job(2,3599,0,5)], m=1, trace=True)
        self.assertEqual(s['end'], 3615)
        self.assertAlmostEqual(s['qmean'], 1/3600)
        self.assertAlmostEqual(s['utilization'], 200/3600)
        self.assertEqual(log[1][-1], 'ok')

    def test_late_and_exact(self):
        jobs = [Job(1,0,1,30), Job(2,1,0,6), Job(3,2,0,8)]
        s, _, log = simulate(jobs, m=1, trace=True)
        self.assertEqual([x[-1] for x in log], ['ok','ok','late'])
        self.assertEqual(s['urgent'], 50)

    def test_empty(self):
        s = simulate([], trace=True)[0]
        self.assertEqual(s['qmax'], 0)
        self.assertIsNone(s['loss'])

    def test_equal_deadline(self):
        jobs = [Job(1,0,1,32), Job(2,1,1,32), Job(3,2,1,32),
                Job(4,3,1,12), Job(5,88,0,6)]
        log = simulate(jobs, m=1, trace=True)[2]
        self.assertEqual(log[3][6], 96)

    def test_parallel(self):
        jobs = [Job(i, 0, 0, 8) for i in range(1, 5)]
        log = simulate(jobs, m=2, trace=True)[2]
        self.assertEqual([(x[5], x[6]) for x in log], [(1,0),(2,0),(1,8),(2,8)])

    def test_reproducibility(self):
        self.assertEqual(generate(11), generate(11))
        for rule in RULES:
            for k in (0, 10, 20, 40):
                simulate(generate(11, .34), rule, 4, k, trace=True)


if __name__ == '__main__':
    unittest.main()
