"""Полный расчёт таблиц. Запуск из любой папки, без внешних зависимостей."""
import csv
from math import sqrt, factorial
from pathlib import Path
from statistics import mean, stdev
from scheduler import RULES, generate, simulate

OUT = Path(__file__).resolve().parent/'results'
N = 200
METRICS = ['urgent', 'background', 'loss', 'p95u', 'p95b', 'qmean', 'qmax', 'utilization']


def save(name, rows):
    with (OUT/name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def interval(values):
    t = {30: 2.045230, 200: 1.971957}[len(values)]
    a, sd = mean(values), stdev(values)
    h = t*sd/sqrt(len(values))
    return dict(avg=a, sd=sd, low=a-h, high=a+h)


def success(r):
    return r['urgent'] >= 95 and r['background'] >= 90 and r['loss'] <= 3


def plan(peak):
    if peak in (.26, .34):
        for m in range(3, 8):
            for rule in RULES:
                yield m, 20, rule
        for k in (10, 40):
            for m in (4, 5, 6):
                yield m, k, 'EDF'
    else:
        for rule in RULES:
            yield 4, 20, rule


def benchmark():
    # Стационарный ориентир для системы без очереди.
    a = .26*17
    erlang = 100*(a**4/factorial(4))/sum(a**i/factorial(i) for i in range(5))
    rows = []
    for j in range(1001, 1031):
        jobs = generate(j, .26, constant_time=100000)
        s = simulate(jobs, 'FIFO', 4, 0, horizon=100000)[0]
        rows.append(dict(j=j, arrivals=len(jobs), rejected=s['r0']+s['r1'], loss=s['loss']))
    save('erlang.csv', rows)
    print('Эрланг, %', erlang, interval([r['loss'] for r in rows]))


def main():
    OUT.mkdir(exist_ok=True)
    full, summary, pilot, pairs = [], [], [], []
    for peak in (.22, .23, .24, .25, .26, .27, .28, .30, .32, .34):
        variants = {x: [] for x in plan(peak)}
        for j in range(1, N+1):
            jobs = generate(j, peak)
            for (m, k, rule), runs in variants.items():
                detail = j == 1 and k == 20 and peak in (.26, .34) and m in (4, 5, 6)
                result, events, log = simulate(jobs, rule, m, k, trace=detail)
                row = dict(peak=peak, m=m, k=k, rule=rule, j=j, **result)
                runs.append(row)
                full.append(row)
                if detail:
                    suffix = f'{round(100*peak)}_{m}_{rule}.csv'
                    for name, fields, data in [
                        ('events_', 'time queue busy rejected', events),
                        ('jobs_', 'id arrival kind service deadline server start finish status', log)]:
                        save(name+suffix, [dict(zip(fields.split(), r)) for r in data])
        for (m, k, rule), runs in variants.items():
            meta = dict(peak=peak, m=m, k=k, rule=rule)
            record = dict(**meta, passed=sum(map(success, runs)))
            for key in METRICS:
                for stat, x in interval([r[key] for r in runs]).items():
                    record[f'{key}_{stat}'] = x
            summary.append(record)
            if m == 4 and k == 20 and peak in (.26, .34):
                pilot.append(dict(**meta, **{key: mean(x[key] for x in runs[:30])
                                              for key in METRICS}))
        for m in range(3, 8):
            if (m, 20, 'EDF') not in variants:
                continue
            for other in ('FIFO', 'PR'):
                for metric in METRICS:
                    dif = [x[metric]-y[metric] for x, y in
                           zip(variants[m, 20, 'EDF'], variants[m, 20, other])]
                    for n in (30, N):
                        pairs.append(dict(peak=peak, m=m, contrast='EDF-'+other,
                                          metric=metric, n=n, **interval(dif[:n])))
        print('Пик интенсивности, заданий/с', peak, flush=True)
    save('runs.csv', full)
    save('summary.csv', summary)
    save('pilot.csv', pilot)
    save('pairs.csv', pairs)
    benchmark()


if __name__ == '__main__':
    main()
