"""Multi-reinicio + semente estendida. Testa as previsoes 1 e 2 do docs/06.

Previsao 1: warm start e' o fator decisivo -> n=10 com reinicios chega <= 125.
Previsao 2: o limitante e' diversidade, nao orcamento -> semear as ilhas com
            o codigo de n=9 estendido (c||0, c||1) supera o aleatorio.

Uso: python multi.py n iters cap_por_restart n_restarts [seed_json]
Grava incremental em multi_<n>.json para sobreviver a timeout.
"""
import json
import random
import sys
import time

from covering import TABLE_K, cover_ok
from descent import _mk, _counts, repair


def extend_code(code, n_new, n_old):
    """Estende palavras de n_old bits para n_new bits (prefixa zeros)."""
    return [c for c in code]          # bits altos; n cresce, bola muda


def run_seed(n, R, ub, iters, cap, rng, seed_code=None):
    t0 = time.time()
    size, errs, ball = _mk(n, R)
    if seed_code:
        base = set(seed_code)
        need = ub - len(base)
        if need > 0:
            base |= set(rng.sample([x for x in range(size) if x not in base],
                                   need))
        start = sorted(base)[:ub]
    else:
        start = rng.sample(range(size), ub)
    unc, code = repair(n, R, start, iters, rng)
    # descida gulosa de 1 em 1 a partir do que temos
    best = list(code) if unc == 0 else None
    fails = 0
    while best and time.time() - t0 < cap and len(best) > 1:
        cnt = _counts(best, ball, size)
        victim = min(best, key=lambda c: sum(1 for x in ball[c] if cnt[x] == 1))
        trial = [c for c in best if c != victim]
        unc2, cand = repair(n, R, trial, iters, rng)
        if unc2 == 0 and cover_ok(cand, n, R):
            best, fails = list(cand), 0
        else:
            fails += 1
            if fails >= 3:
                break
    return best, round(time.time() - t0, 1)


if __name__ == "__main__":
    n = int(sys.argv[1])
    iters = int(sys.argv[2])
    cap = float(sys.argv[3])
    nres = int(sys.argv[4])
    seed_file = sys.argv[5] if len(sys.argv) > 5 else None
    R = 1
    lb, ub = TABLE_K[n]
    seed_code = None
    if seed_file:
        d = json.load(open(seed_file))
        prev = d["runs"][0].get("code")
        if prev:
            seed_code = prev
    out = dict(n=n, lb=lb, ub=ub, seed_used=bool(seed_code), results=[])
    best_overall = None
    for i in range(nres):
        rng = random.Random(hash((n, i, seed_file)) & 0xFFFF)
        code, secs = run_seed(n, R, ub, iters, cap, rng, seed_code)
        s = len(code) if code else None
        ok = cover_ok(code, n, R) if code else False
        out["results"].append(dict(restart=i, size=s, cover_ok=ok, seconds=secs,
                                   code=code))
        with open(f"multi_{n}.json", "w") as f:
            json.dump(out, f, indent=1)
        print(f"  restart {i}: size={s} cobre={ok} {secs}s", flush=True)
        if ok and (best_overall is None or s < best_overall[0]):
            best_overall = (s, code)
    print(json.dumps(dict(n=n, lb=lb, ub=ub, best=best_overall[0] if
                          best_overall else None,
                          beats_ub=bool(best_overall and best_overall[0] < ub),
                          seed_used=out["seed_used"],
                          n_verified=sum(1 for r in out["results"]
                                         if r["cover_ok"])), indent=1))
