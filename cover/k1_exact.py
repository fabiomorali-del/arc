"""k=1 cosets: reduzir K(10,1)<=120 a um set cover de 512 pontos em 512 conjuntos.

Para k=1, H = [I_9 | a], nucleo L = {0, (a,1)}, e a bola de cobertura em
sindromes e' S = {s : clw(s) <= 1} = ball_0(1) U {a} (F_2^9).
C = U_{i=1..c} (x_i + L), |C| = 2c.
Cobre F_2^10 raio 1  <=>  F_2^9 coberto por transladados de S  <=>  set cover
de 512 pontos por 512 conjuntos (x + S), cada um de tamanho 1+9+1=11.
So o PESO de a importa (S e' invariante por permutacao de coordenadas):
9 casos, peso(a)=1..9. Resolvo EXATO por HiGHS (milp) em cada caso.
min c | |C|=2c | comparacao: c=60 -> 120 (UB), c=59 -> 118 (RECORDE).
"""
import json
import sys
import time

import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix

from cosets import parity_check_from_columns, coset_leaders
from covering import cover_ok


def solve_weight(m, wt, time_limit=60.0):
    """Set cover exato para a = (1<<wt)-1 em F_2^m, k=1."""
    n = m + 1
    k = 1
    a = (1 << wt) - 1
    cols = [1 << i for i in range(m)] + [a]
    H = parity_check_from_columns(cols, m)
    clw = coset_leaders(H, m)
    size = 1 << m
    ar = np.arange(size, dtype=np.int64)
    balls = clw[ar[:, None] ^ ar[None, :]] <= 1          # balls[s, t] = clw(s^t)<=1
    # precisamos: para todo t, existe s escolhido com balls[s,t]
    bsz = int(balls.sum(axis=1)[0])
    A = csr_matrix(balls.T.astype(float))               # 512 restricoes x 512 var
    cons = LinearConstraint(A, lb=np.ones(size), ub=np.full(size, np.inf))
    res = milp(c=np.ones(size),
               integrality=np.ones(size),
               bounds=Bounds(0, 1),
               constraints=cons,
               options={"time_limit": time_limit, "mip_rel_gap": 0.0})
    if res.x is None:
        return {"wt": wt, "status": int(res.status), "c": None,
                "bsz": bsz, "msg": str(res.message)[:80]}
    chosen = [int(i) for i in np.flatnonzero(res.x > 0.5)]
    words, nn = materialize_k1(H, m, chosen)
    ok = cover_ok(words, nn, 1) if len(words) == 2 * len(chosen) else False
    return {"wt": wt, "status": int(res.status), "c": len(chosen),
            "bsz": bsz, "size": 2 * len(chosen), "verified": bool(ok),
            "msg": str(res.message)[:80], "chosen": chosen,
            "bound": int(res.fun) if res.fun is not None else None}


def materialize_k1(H, m, reps):
    """Materializa C = U (s + L) com L = {0, (a,1)} (k=1)."""
    n = m + 1
    a = 0
    for i in range(m):
        if H[i, m]:
            a |= 1 << i
    L = (0, a | (1 << m))
    out = set()
    for s in reps:
        for w in L:
            out.add(int(s) ^ w)
    return sorted(out), n


if __name__ == "__main__":
    m = int(sys.argv[1]) if len(sys.argv) > 1 else 9
    tl = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
    out = []
    print(f"k=1, m={m}: 9 casos de peso(a) (F_2^{m} = {1<<m} pontos)")
    for wt in range(1, m + 1):
        t0 = time.time()
        r = solve_weight(m, wt, time_limit=tl)
        r["time"] = round(time.time() - t0, 1)
        out.append(r)
        if r["c"] is None:
            print(f"  wt={wt}: SEM SOLUCAO status={r['status']} {r['msg']}")
        else:
            print(f"  wt={wt}: c={r['c']:4d} |C|={r['size']:4d} "
                  f"verified={r['verified']} bsz={r['bsz']} ({r['time']}s)")
    good = [r for r in out if r["c"] is not None and r["verified"]]
    if good:
        b = min(good, key=lambda r: r["c"])
        print(f"\nMELHOR k=1 (m={m}): c={b['c']} |C|={b['size']} "
              f"(UB=120, dup=124, cosets k>=2=128)")
        json.dump({"m": m, "best": b, "all": out},
                  open(f"k1_m{m}.json", "w"), indent=1)
    else:
        print("nenhum caso verificado")
