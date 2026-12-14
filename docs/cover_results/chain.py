"""Construcao de duplicacao + descida.  [a peca que faltava]

TEOREMA (trivial, mas e' o gerador que faltava):
  Se C cobre {0,1}^n no raio R, entao C x {0,1}^t cobre {0,1}^{n+t} no raio R,
  com 2^t |C| palavras.
  Prova: dado w = (u,v) com u in {0,1}^n, existe c in C com d(c,u) <= R;
         entao d((c,v),(u,v)) = d(c,u) <= R.
  Consequencia: K(n+1,1) <= 2 K(n,1).  (Hamming perfeito realiza igualdade.)

Por que isso importa: a busca aleatoria em k=UB falha (medido: n=10 k=120 fica
42 palavras descobertas). A duplicacao chega em 124 VERIFICADO, a 4 do UB, e
a descida com warm start parte da estrutura certa em vez do vazio.

Cadeia: n=9 (62, otimo) -> n=10 (124) -> descida -> n=11 (2x) -> descida ...
Cada elo passa por cover_ok antes de virar semente.
"""
import json
import random
import sys
import time

from covering import TABLE_K, cover_ok
from descent import _counts, _mk, repair


def double(code, n_old):
    """C x {0,1}: palavras de n_old bits viram 2 palavras de n_old+1 bits."""
    out = []
    for c in code:
        out.append(c)                 # bit novo = 0
        out.append(c | (1 << n_old))  # bit novo = 1
    return out


def descend_from(n, R, code, iters, cap, rng, max_fail=4):
    """Warm-start descent a partir de um codigo VIAVEL e verificado."""
    t0 = time.time()
    best, fails = list(code), 0
    size, errs, ball = _mk(n, R)
    while time.time() - t0 < cap and len(best) > 1:
        cnt = _counts(best, ball, size)
        victim = min(best, key=lambda c: sum(1 for x in ball[c] if cnt[x] == 1))
        trial = [c for c in best if c != victim]
        unc, cand = repair(n, R, trial, iters, rng)
        if unc == 0 and cover_ok(cand, n, R) and len(cand) < len(best):
            best, fails = list(cand), 0
        else:
            fails += 1
            if fails >= max_fail:
                break
    return best, round(time.time() - t0, 1)


def chain(n_start, n_end, seed_code, iters, cap, rng):
    """Sobe por duplicacao, descendo em cada nivel. Grava incremental."""
    out = dict(chain=[])
    code, n = list(seed_code), n_start
    out["chain"].append(dict(n=n, size=len(code), source="seed",
                             cover_ok=cover_ok(code, n, 1)))
    while n < n_end:
        up = double(code, n)
        n += 1
        lb, ub = TABLE_K.get(n, (None, None))
        assert cover_ok(up, n, 1), f"duplicacao invalida em n={n}"
        t0 = time.time()
        better, secs = descend_from(n, 1, up, iters, cap, rng)
        rec = dict(n=n, size=len(better), doubled=len(up), lb=lb, ub=ub,
                   cover_ok=cover_ok(better, n, 1), seconds=secs,
                   beats_ub=bool(ub and len(better) < ub),
                   equals_ub=bool(ub and len(better) == ub),
                   below_lb=bool(lb and len(better) < lb), code=better)
        out["chain"].append(rec)
        with open("chain.json", "w") as f:
            json.dump(out, f, indent=1)
        mark = ("ABAIXO DO LB (BUG!)" if rec["below_lb"] else
                "SUPEROU UB PUBLICADO" if rec["beats_ub"] else
                "empatou UB" if rec["equals_ub"] else "pior que UB")
        print(f"n={n:2d} R=1 duplicado={len(up):7d} -> {len(better):7d} "
              f"tabela=[{lb},{ub}] cobre={rec['cover_ok']} "
              f"{secs:6.1f}s  {mark}", flush=True)
        code = better
    return out


if __name__ == "__main__":
    seed_json = sys.argv[1]
    n_end = int(sys.argv[2])
    iters = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
    cap = float(sys.argv[4]) if len(sys.argv) > 4 else 90.0
    d = json.load(open(seed_json))
    run = d["runs"][0] if "runs" in d else d["chain"][0]
    seed_code, n0 = run["code"], run["n"]
    print(f"semente: n={n0} |C|={len(seed_code)} ", flush=True)
    out = chain(n0, n_end, seed_code, iters, cap, random.Random(99))
    print(json.dumps(dict(
        n_levels=len(out["chain"]) - 1,
        all_verified=all(r["cover_ok"] for r in out["chain"]),
        n_beats=sum(1 for r in out["chain"] if r.get("beats_ub")),
        n_equals=sum(1 for r in out["chain"] if r.get("equals_ub")),
        n_below_lb=sum(1 for r in out["chain"] if r.get("below_lb")),
    ), indent=1))
