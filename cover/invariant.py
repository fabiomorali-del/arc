"""MECANISMO NOVO: codigos invariantes por SUBESPACO (translation-invariant).

Idea: C = uniao de cosetas de um subespaco V <= F_2^n de dimensao d.
|C| = c * 2^d.  No quociente G = F_2^n / V (dim n-d), a condicao fica:

  uma coseta c e' coberta por w in c' sse d_H(p, w) <= 1
  -> p+V coberto  <=>  coseta(p) in coseta(c') + D,  D = {0} U {e_i + V}

Nenhuma construcao desta linha tinha usado simetria de subespaco; todas
trabalhavam palavra a palavra.  A aritmetica motiva:
  n=10: 120 = 8 * 15 -> V de dim 3 (quociente F_2^7 = 128 pontos, |D|<=11,
        15 * 11 = 165 >= 128: LUCRO de cobertura!)
  n=11: 192 = 64 * 3 -> V dim 6 (quociente F_2^5 = 32 pontos, 3*12=36>=32)
  n=11: 192 = 32 * 6 -> V dim 5 (quociente 64, 6*11=66>=64)
  etc.
"""
import json
import sys
import time

import numpy as np

from covering import cover_ok


def random_subspace(n, d, rng):
    """Basis (em RREF) de um subespaco d-dim aleatorio de F_2^n."""
    while True:
        raw = list(rng.integers(1, 1 << n, size=d, dtype=np.int64))
        rows = []
        for v in raw:
            x = int(v)
            for r in rows:
                x = min(x, x ^ r)
            if x == 0:
                break
            rows.append(x)
            rows.sort(reverse=True)
        if len(rows) == d:
            # reduzir completamente
            changed = True
            while changed:
                changed = False
                for i in range(len(rows)):
                    for j in range(len(rows)):
                        if i != j and (rows[i] ^ rows[j]) < rows[i]:
                            rows[i] ^= rows[j]
                            changed = True
            return rows


def quotient(V, n):
    N = 1 << n
    cid = np.full(N, -1, dtype=np.int64)
    ids = []
    for w in range(N):
        if cid[w] >= 0:
            continue
        c = w
        for v in V:
            c = min(c, w ^ v)
        for v in V:
            cid[w ^ v] = c
        ids.append(c)
    ids = np.array(ids)
    idx = {int(c): i for i, c in enumerate(ids)}
    # D-array por coseta: posicao no indice de cosetas
    q = len(ids)
    ball = np.zeros((q, q), dtype=bool)
    for i, c in enumerate(ids):
        ball[i, i] = True
        for k in range(n):
            ball[i, idx[int(cid[int(c) ^ (1 << k)])]] = True
    return cid, ids, idx, ball


def solve_cover(ball, target, rng, restarts=8):
    """Greedy + remocao de redundantes; retorna centros (indices do quociente)."""
    q = ball.shape[0]
    best = None
    for _ in range(restarts):
        chosen = []
        cov = np.zeros(q, dtype=bool)
        while not cov.all():
            gain = ball[:, ~cov].sum(axis=1).astype(int)
            gain[chosen] = -1
            m = gain.max()
            if m <= 0:
                break
            cand = np.flatnonzero(gain == m)
            chosen.append(int(rng.choice(cand)))
            cov |= ball[chosen[-1]]
        # remocao redundante
        changed = True
        while changed and len(chosen) > 1:
            changed = False
            for v in list(chosen):
                rest = [u for u in chosen if u != v]
                if ball[rest].any(axis=0).all():
                    chosen.remove(v)
                    changed = True
                    break
        if cov.all() and len(chosen) <= target:
            return chosen
        if cov.all() and (best is None or len(chosen) < len(best)):
            best = chosen
    return best


def try_invariant(n, d, target_c, tries=60, seed=0, verbose=True):
    rng = np.random.default_rng(seed)
    t0 = time.time()
    for t in range(tries):
        rows = random_subspace(n, d, rng)
        V = [0]
        for b in rows:
            V += [v ^ b for v in V]
        cid, ids, idx, ball = quotient(V, n)
        q = len(ids)
        bsz = int(ball.sum(axis=1).max())
        ch = solve_cover(ball, target_c, rng)
        if ch is not None and len(ch) <= target_c:
            cs = [int(ids[i]) for i in ch]
            code = []
            for c in cs:
                base = c
                for v in V:
                    code.append(base ^ v)
            ok = cover_ok(code, n, 1)
            if ok and len(code) <= target_c * (1 << d):
                print(f"  ACHADO n={n} d={d} q={q} |D|={bsz}: "
                      f"|C|={len(code)} verified={ok} ({time.time()-t0:.1f}s)")
                return {"n": n, "d": d, "q": q, "bsz": bsz, "c": len(ch),
                        "size": len(code), "verified": bool(ok), "code": code}
        if verbose and (t + 1) % 20 == 0:
            print(f"  n={n} d={d} t={t+1}/{tries} q={q} |D|={bsz} "
                  f"greedy={len(ch) if ch else None} ({time.time()-t0:.1f}s)")
    print(f"  n={n} d={d}: {tries} subespacos aleatorios, nenhum c<={target_c}")
    return None


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    d = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    target_c = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    tries = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    r = try_invariant(n, d, target_c, tries=tries)
    if r:
        json.dump({k: v for k, v in r.items() if k != "code"},
                  open(f"inv_n{n}_d{d}.json", "w"), indent=1)
        print("  -> inv_n%d_d%d.json" % (n, d))
