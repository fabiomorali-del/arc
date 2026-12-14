"""Varredura de simetria por subespaco: qual (n,d) admite c pequeno?

Mede, para cada d, o menor numero de cosetas que cobre o quociente.
Referencias: |C| = c * 2^d. Para bater o alvo, c_alvo = alvo / 2^d.
  n=9  (otimo 62):   d=1 -> c=31
  n=10 (UB 120):     d=1 -> 60 | d=2 -> 30 | d=3 -> 15
  n=11 (UB 192):     d=1 -> 96 | d=2 -> 48 | d=3 -> 24 | d=4 -> 12
"""
import json
import sys
import time
from multiprocessing import Pool

from invariant import try_invariant


def job(args):
    n, d, target_c, tries, seed = args
    t0 = time.time()
    try:
        r = try_invariant(n, d, target_c, tries=tries, seed=seed, verbose=False)
    except Exception as e:
        return {"n": n, "d": d, "target_c": target_c,
                "error": f"{type(e).__name__}: {e}"[:80]}
    out = {"n": n, "d": d, "target_c": target_c,
           "hit": r is not None}
    if r:
        out.update({"c": r["c"], "size": r["size"], "verified": r["verified"]})
    else:
        out["size"] = None
    out["time"] = round(time.time() - t0, 1)
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    target = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    tries = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    dmax = int(sys.argv[4]) if len(sys.argv) > 4 else 4

    jobs = []
    for d in range(1, dmax + 1):
        if (target % (1 << d)) == 0:
            c_alvo = target // (1 << d)
            for s in range(2):
                jobs.append((n, d, c_alvo, tries, s))
    print(f"n={n}, alvo={target}: {len(jobs)} tarefas "
          f"({len(jobs)} processos em paralelo)")
    t0 = time.time()
    with Pool(min(len(jobs), 32)) as p:
        res = p.map(job, jobs)
    print(f"parede: {time.time()-t0:.1f}s\n")
    best = None
    for r in res:
        if "error" in r:
            print(f"  d={r['d']}: ERRO {r['error']}")
            continue
        tag = "HIT " if r["hit"] else "    "
        sz = r["size"] if r["size"] else "-"
        print(f"  {tag}d={r['d']} c_alvo={r['target_c']:3d} "
              f"-> |C|={sz} ({r['time']}s)")
        if r["hit"]:
            if best is None or r["size"] < best["size"]:
                best = r
    if best:
        print(f"\nMELHOR: d={best['d']} |C|={best['size']} "
              f"(alvo {target}, dup/refs conhecidas)")
    else:
        print(f"\nNENHUM d <= {dmax} atinge |C|={target} em {tries} subespacos")
    json.dump(res, open(f"sweep_n{n}.json", "w"), indent=1)
