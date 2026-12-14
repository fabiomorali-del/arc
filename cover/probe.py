import random
from tabu import tabu_run
from covering import TABLE_K

for n in (9, 10):
    lb, ub = TABLE_K[n]
    for k in (ub, ub + 5, ub + 12):
        best = 10**9
        for seed in range(3):
            unc, code, done = tabu_run(n, 1, k, 400, random.Random(seed))
            best = min(best, unc)
        print(f"n={n} k={k:4d} (UB={ub}, LB={lb})  menor descoberto={best} done={done}")
