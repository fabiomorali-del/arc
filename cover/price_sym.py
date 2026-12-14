"""PRECO DA SIMETRIA: quanto custa exigir invariância por subespaco.

Motivacao medida: K(9,1)=62 e' IMPAR. Um codigo invariante por translacao de
v != 0 tem |C| par (pares w, w^v); divisivel por 2^d se V tem dim d.
Logo 62 nao admite d>=1 (62=2*31, d=1 exigiria 31 cosetas e falhou).
=> o otimo da fronteira ROMPE toda simetria. Este script mede o preco disso:
   para cada d, o menor |C| = c * 2^d alcancavel, contra a referencia conhecida.
"""
import json
import sys
import time
from multiprocessing import Pool

import numpy as np

from invariant import random_subspace, quotient
from covering import cover_ok


def best_for_d(args):
    n, d, tries, seed, restarts = args
    rng = np.random.default_rng(seed)
    best = None
    for t in range(tries):
        rows = random_subspace(n, d, rng)
        V = [0]
        for b in rows:
            V += [v ^ b for v in V]
        cid, ids, idx, ball = quotient(V, n)
        q = len(ids)
        # greedy + redundantes, varias reordenacoes
        chosen = []
        cov = np.zeros(q, dtype=bool)
        while not cov.all():
            gain = ball[:, ~cov].sum(axis=1).astype(int)
            gain[chosen] = -1
            m = gain.max()
            if m <= 0:
                break
            cand = np.flatnonzero(gain == m)
            chosen.append(int(cand[rng.integers(cand.size)]))
            cov |= ball[chosen[-1]]
        changed = True
        while changed and len(chosen) > 1:
            changed = False
            for v in list(chosen):
                rest = [u for u in chosen if u != v]
                if rest and ball[rest].any(axis=0).all():
                    chosen.remove(v)
                    changed = True
                    break
        if not cov.all():
            continue
        c = len(chosen)
        if best is None or c < best[0]:
            best = (c, [int(ids[i]) for i in chosen])
    if best is None:
        return {"n": n, "d": d, "c": None}
    c, cs = best
    size = c * (1 << d)
    return {"n": n, "d": d, "c": c, "size": size, "q": q}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 9
    ref = int(sys.argv[2]) if len(sys.argv) > 2 else 62
    tries = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    dmax = int(sys.argv[4]) if len(sys.argv) > 4 else 4

    jobs = [(n, d, tries, s, 3) for d in range(1, dmax + 1) for s in (0, 1)]
    print(f"n={n} (referencia {ref}): preco da simetria, d=1..{dmax}, "
          f"{len(jobs)} tarefas")
    t0 = time.time()
    with Pool(min(len(jobs), 32)) as p:
        res = p.map(best_for_d, jobs)
    print(f"parede {time.time()-t0:.1f}s\n")
    by_d = {}
    for r in res:
        if r["c"] is None:
            continue
        if r["d"] not in by_d or r["size"] < by_d[r["d"]]["size"]:
            by_d[r["d"]] = r
    print(f"{'d':>2} {'q':>6} {'c':>5} {'|C|=c*2^d':>10} {'vs ref':>8}")
    for d in sorted(by_d):
        r = by_d[d]
        print(f"{d:>2} {r['q']:>6} {r['c']:>5} {r['size']:>10} "
              f"{r['size']-ref:>+8}")
    if by_d:
        best = min(by_d.values(), key=lambda r: r["size"])
        print(f"\nmelhor invariante: |C|={best['size']} (d={best['d']}), "
              f"referencia {ref}, preco {best['size']-ref:+d}")
    print("\nOBS: |C| multiplo de 2^d por construcao. Se a referencia nao e'\n"
          "divisivel por 2^d, essa d e' ESTRUTURALMENTE incapaz de atingi-la.")
    json.dump({str(k): v for k, v in by_d.items()},
              open(f"price_sym_n{n}.json", "w"), indent=1)
