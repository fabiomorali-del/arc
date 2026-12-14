"""Mina o codigo de n=10 (124, vindo da duplicacao): tenta remover 1 ou 2
palavras e reparar. Previsao 6 do docs/06.

Analise previa (a conferir): ball((c,0)) e ball((c,1)) se cruzam so em
{(c,0),(c,1)} -- 2 de n+2 elementos. Se for verdade, a duplicacao NAO tem
redundancia e nao se mina. O teste mede, nao argumenta.
"""
import json
import random
import sys
import time

from covering import TABLE_K, cover_ok
from descent import _counts, _mk, repair
from chain import descend_from


def mine(n, R, code, iters, cap, rng, depth=2):
    size, errs, ball = _mk(n, R)
    best = list(code)
    t0 = time.time()
    improved = True
    while improved and time.time() - t0 < cap:
        improved = False
        cnt = _counts(best, ball, size)
        # ordena vitimas por perda (as que menos custam remover)
        order = sorted(best, key=lambda c: sum(1 for x in ball[c]
                                               if cnt[x] == 1))
        for i in range(min(len(order), 40)):
            if improved:
                break
            vic = order[i]
            trial = [c for c in best if c != vic]
            if depth >= 2:
                cnt2 = _counts(trial, ball, size)
                order2 = sorted(trial, key=lambda c: sum(1 for x in ball[c]
                                                         if cnt2[x] == 1))
                for j in range(min(len(order2), 20)):
                    trial2 = [c for c in trial if c != order2[j]]
                    unc, cand = repair(n, R, trial2, iters, rng)
                    if unc == 0 and cover_ok(cand, n, R) and \
                            len(cand) < len(best):
                        best, improved = list(cand), True
                        break
            else:
                unc, cand = repair(n, R, trial, iters, rng)
                if unc == 0 and cover_ok(cand, n, R) and len(cand) < len(best):
                    best, improved = list(cand), True
    return best, round(time.time() - t0, 1)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
    cap = float(sys.argv[3]) if len(sys.argv) > 3 else 240.0
    d = json.load(open("chain.json"))
    rec = next(r for r in d["chain"] if r["n"] == n and r.get("code"))
    code = rec["code"]
    lb, ub = TABLE_K[n]
    print(f"semente n={n} |C|={len(code)} tabela=[{lb},{ub}] "
          f"ok={cover_ok(code, n, 1)}", flush=True)
    best, secs = mine(n, 1, code, iters, cap, random.Random(777))
    ok = cover_ok(best, n, 1)
    print(json.dumps(dict(
        n=n, start=len(code), end=len(best), cover_ok=ok,
        beats_ub=bool(len(best) < ub), equals_ub=bool(len(best) == ub),
        below_lb=bool(len(best) < lb), seconds=secs), indent=1), flush=True)
    json.dump(dict(n=n, size=len(best), cover_ok=ok, code=best),
              open(f"mined_{n}.json", "w"), indent=1)
