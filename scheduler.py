"""Дискретно-событийная модель общей очереди. Время в секундах."""
from typing import NamedTuple
from heapq import heappush, heappop
from random import Random
from math import ceil, isclose
import argparse

RULES = ('FIFO', 'PR', 'EDF')
HOUR = 3600


class Job(NamedTuple):
    id: int
    arrival: float
    kind: int  # 0 — срочное, 1 — фоновое
    service: float

    @property
    def deadline(self):
        return self.arrival + (35, 120)[self.kind]


def generate(j, peak=.26, constant_time=None):
    """Три независимых потока. Интервал, пересекший границу, отбрасываем."""
    arrivals, kinds, times = [Random(10*j+i) for i in (1, 2, 3)]
    periods = [(0, 1200, .12), (1200, 2400, peak), (2400, HOUR, .12)]
    if constant_time is not None:
        periods = [(0, constant_time, peak)]
    jobs = []
    for left, right, rate in periods:
        t = left
        while rate > 0:
            t += arrivals.expovariate(rate)
            if t >= right:
                break
            c = int(kinds.random() >= .25)
            lo, mode, hi = ((4, 8, 12), (8, 20, 32))[c]
            jobs.append(Job(len(jobs)+1, t, c, times.triangular(lo, hi, mode)))
    return jobs


def simulate(jobs, rule='EDF', m=4, k=20, horizon=HOUR, trace=False):
    """Вход упорядочен по (arrival, id). При равенстве времён первыми идут завершения."""
    if m < 1 or k < 0 or rule not in RULES or horizon <= 0:
        raise ValueError('Проверьте параметры модели')
    free = list(range(1, m+1))
    busy, queue, events, log = [], [], [], []
    total, refused, done, good = ([0, 0] for _ in range(4))
    waiting = [[], []]
    present = [0, 0]
    t = aq = ab = 0.
    pos = qmax = 0
    boundary = horizon
    inf = float('inf')

    def launch(job):
        server = heappop(free)
        finish = t + job.service
        heappush(busy, (finish, server, job, t))
        waiting[job.kind].append(t-job.arrival)

    while pos < len(jobs) or busy or boundary != inf:
        arrival = jobs[pos].arrival if pos < len(jobs) else inf
        nxt = min(arrival, busy[0][0] if busy else inf, boundary)
        assert nxt >= t
        dt = min(nxt, horizon)-min(t, horizon)
        aq += len(queue)*dt
        ab += len(busy)*dt
        t = nxt
        if t == boundary:
            boundary = inf
        while busy and busy[0][0] == t:
            finish, server, job, start = heappop(busy)
            c = job.kind
            assert job.arrival <= start <= finish
            assert isclose(finish-start, job.service, abs_tol=1e-8)
            heappush(free, server)
            done[c] += 1
            present[c] -= 1
            good[c] += int(t <= job.deadline)
            if trace:
                log.append((*job, job.deadline, server, start, finish,
                            'ok' if t <= job.deadline else 'late'))
        while queue and free:
            launch(heappop(queue)[-1])
        while pos < len(jobs) and jobs[pos].arrival == t:
            job = jobs[pos]
            assert t < horizon and job.service > 0
            assert pos == 0 or jobs[pos-1].arrival < t or jobs[pos-1].id < job.id
            pos += 1
            c = job.kind
            total[c] += 1
            if not free and len(queue) == k:
                refused[c] += 1
                if trace:
                    log.append((*job, job.deadline, None, None, None, 'reject'))
                continue
            present[c] += 1
            if free:
                launch(job)
            else:
                key = 0 if rule == 'FIFO' else c if rule == 'PR' else job.deadline
                heappush(queue, (key, t, job.id, job))
        qmax = max(qmax, len(queue))
        assert qmax <= k and len(busy)+len(free) == m and not (queue and free)
        assert sum(present) == len(queue)+len(busy)
        for c in (0, 1):
            assert total[c] == refused[c]+done[c]+present[c]
        if trace:
            events.append((t, len(queue), len(busy), sum(refused)))
    assert not queue and not busy and not any(present)

    def percent(a, b):
        return 100*a/b if b else None

    def p95(w):
        return sorted(w)[ceil(.95*len(w))-1] if w else None

    stats = dict(n0=total[0], n1=total[1], r0=refused[0], r1=refused[1],
                 ok0=good[0], ok1=good[1], urgent=percent(good[0], total[0]),
                 background=percent(good[1], total[1]), loss=percent(sum(refused), pos),
                 p95u=p95(waiting[0]), p95b=p95(waiting[1]), qmean=aq/horizon,
                 qmax=qmax, utilization=100*ab/(m*horizon), end=t)
    if trace:
        log.sort()
        assert len(log) == pos
        assert isclose(aq, sum(min(row[6], horizon)-row[1] for row in log
                               if row[6] is not None), abs_tol=1e-7)
        assert isclose(ab, sum(min(row[7], horizon)-min(row[6], horizon)
                               for row in log if row[6] is not None), abs_tol=1e-7)
    return stats, events, log


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=int, default=1)
    p.add_argument('--peak', type=float, default=.26)
    p.add_argument('--m', type=int, default=4)
    p.add_argument('--k', type=int, default=20)
    p.add_argument('--rule', choices=RULES, default='EDF')
    a = p.parse_args()
    if a.peak < 0:
        p.error('Интенсивность не может быть отрицательной')
    result = simulate(generate(a.run, a.peak), a.rule, a.m, a.k, trace=True)[0]
    for key, value in result.items():
        print(key, round(value, 5) if value is not None else '—')
