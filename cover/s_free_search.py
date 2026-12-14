"""S LIVRE, 60 CENTROS: o alvo que separa meu 62 do 60 de Ostergard (1991).

HIPOTESE TESTADA
  Minhas tentativas anteriores fixavam S = ball_0(1) U {a} (11 pontos, familia
  k=1 de cosets) e saturaram em 16-21 descobertos com 60 centros.
  Se S for LIVRE (11 pontos quaisquer de F_2^9 contendo 0), o espaco e' muito
  maior. LB de contagem: 512/11 = 46,5 -> 60 tem folga 13,5.

  Se achar 60 centros com S livre tal que os transladados cobrem F_2^9,
  entao  |C10| = 2 * sum = 120  pela duplicacao -- REPRODUZ Ostergard.

VERIFICADOR (independente, nao compartilha codigo)
  cobertura em F_2^9 por transladados de S: contagem direta em Python puro.
  E o codigo final de 10 bits passa por covering.cover_ok.

ESTRATEGIA: annealing conjunto
  estado = (S de 11 pontos contendo 0, 60 centros)
  custo  = #pontos de F_2^9 nao cobertos por  {c ^ s}
  movimento = (a) mover um centro, (b) trocar um elemento de S
"""
import json
import sys
import time

import numpy as np

from covering import cover_ok

DIM = 9
N = 512


def counts(S, centers):
    cnt = np.zeros(N, dtype=np.int64)
    s = np.asarray(sorted(S), dtype=np.int64)
    c = np.asarray(sorted(centers), dtype=np.int64)
    # todos os pares c ^ s
    idx = (c[:, None] ^ s[None, :]).ravel()
    np.add.at(cnt, idx, 1)
    return cnt


def anneal(c_target=60, budget=60.0, seed=0, verbose=False):
    rng = np.random.default_rng(seed)
    S = {0} | set(int(x) for x in rng.choice(N, size=10, replace=False))
    centers = set(int(x) for x in rng.choice(N, size=c_target, replace=False))
    cnt = counts(S, centers)
    unc = int((cnt == 0).sum())
    best = (unc, set(S), set(centers))
    t0 = time.time()
    it = 0
    while time.time() - t0 < budget:
        it += 1
        T = max(0.02, 1.0 - (time.time() - t0) / budget)
        # escolhe movimento
        if rng.random() < 0.75 and unc:
            u = int(rng.choice(np.flatnonzero(cnt == 0)))
            cand = [u ^ s for s in S]
            cand = [v for v in cand if v not in centers]
            if not cand:
                continue
            v = cand[int(rng.integers(len(cand)))]
            out = int(rng.choice(sorted(centers)))
            centers.discard(out); centers.add(v)
            cnt2 = counts(S, centers)
            u2 = int((cnt2 == 0).sum())
            if u2 <= unc or rng.random() < np.exp(-(u2 - unc) / T):
                cnt, unc = cnt2, u2
            else:
                centers.discard(v); centers.add(out)
        else:
            # troca elemento de S (0 nunca sai)
            old = int(rng.choice([s for s in sorted(S) if s != 0]))
            new = int(rng.integers(N))
            if new in S:
                continue
            S2 = (S - {old}) | {new}
            cnt2 = counts(S2, centers)
            u2 = int((cnt2 == 0).sum())
            if u2 <= unc or rng.random() < np.exp(-(u2 - unc) / T):
                S, cnt, unc = S2, cnt2, u2
        if unc < best[0]:
            best = (unc, set(S), set(centers))
            if verbose:
                print(f"    it={it} unc={unc} ({time.time()-t0:.1f}s)")
            if unc == 0:
                return 0, best[1], best[2], round(time.time() - t0, 1)
    return best[0], best[1], best[2], round(time.time() - t0, 1)


def to_code(S, centers):
    """C = U (c ^ s) duplicado em F_2^10 -> 2 * |{c^s}| palavras."""
    out = set()
    for s in S:
        for c in centers:
            w = int(c) ^ int(s)
            out.add(w << 1)
            out.add((w << 1) | 1)
    return sorted(out)


if __name__ == "__main__":
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 70.0
    results = []
    for s in range(seeds):
        print(f"  seed={s} (S livre, 60 centros, {budget:.0f}s)")
        unc, S, centers, secs = anneal(60, budget, seed=s, verbose=True)
        results.append((s, unc, len(S), len(centers), secs))
        print(f"   -> unc={unc} |S|={len(S)} c={len(centers)} ({secs}s)")
        if unc == 0:
            code = to_code(S, centers)
            ok = cover_ok(code, 10, 1)
            print(f"   *** FECHOU: |C|={len(code)} cover_ok={ok}")
            if ok and len(code) <= 120:
                json.dump({"n": 10, "k": len(code), "verified": True,
                           "S": sorted(S), "centers": sorted(centers),
                           "code": code}, open("hit120_free.json", "w"))
                print("   *** 120 REPRODUZIDO *** -> hit120_free.json")
                break
    print("\nresumo:", results)
