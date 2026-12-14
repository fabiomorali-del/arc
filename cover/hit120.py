"""BUSCA DO 120 REAL: cobrir F_2^9 com 60 transladados de um conjunto de 11.

POR QUE ESTE E' O ALVO CERTO
  Ostergard 1991 (IEEE TIT 37(1):179-180), abstract literal:
    "A mixed code of covering radius 1 that has 60 codewords is constructed.
     This code is then used to show that K(10,1) <= 120."
  van Wee: "the mixed code had 60 codewords and was found by simulated
  annealing".

  120 = 2 * 60. A construcao k=1 (H=[I_9|a], |C|=2c) exige c=60.
  Minha analise anterior (k1_exact.py) parou em c=62 -> 124 porque o MIP
  rodou 240 s com incumbent 62 e dual bound 50.

FOLGA DISPONIVEL (isto e' o argumento decisivo)
  60 transladados * 11 pontos = 660 coberturas para 512 pontos.
  Excesso 148. NAO e' apertado: 60 e' plausivel, nao e' absurdo.
  A busca anterior nao falhou por impossibilidade; falhou por orcamento.

ESTRATEGIA
  Busca local dedicada: estado = conjunto de 60 centros em F_2^9; custo =
  #descobertos; movimento = mover 1 centro para um vizinho (dist 1 ou 2) do
  ponto descoberto mais dificil. Reinicio com perturbacao (ILS). Tudo em
  numpy sobre 512 bits. Verificacao final SEMPRE por cover_ok em n=10.
"""
import json
import sys
import time

import numpy as np

from covering import cover_ok

DIM = 9
N = 512
ERRS = [0] + [1 << i for i in range(DIM)]


def cover_count(centers):
    """cnt[x] = numero de centros cujo conjunto S (|S|=11) cobre x."""
    m = np.zeros(N, dtype=np.int64)
    c = np.asarray(centers, dtype=np.int64)
    for e in ERRS:
        m += np.bincount(c ^ e, minlength=N)
    return m


def build_S(a):
    """S = ball_0(1) U {a}."""
    s = list(ERRS)
    if a not in s:
        s.append(a)
    return s


def uncovered(cnt):
    return np.flatnonzero(cnt == 0)


def search(a, c_target=60, budget=60.0, seed=0, restarts=6):
    """ILS: minimiza descobertos com exatamente c_target centros."""
    rng = np.random.default_rng(seed)
    S = build_S(a)
    t0 = time.time()
    best_global = None
    for r in range(restarts):
        if time.time() - t0 > budget:
            break
        centers = list(rng.choice(N, size=c_target, replace=False))
        cnt = cover_count(centers)
        unc = len(uncovered(cnt))
        for it in range(200000):
            if time.time() - t0 > budget:
                break
            if unc == 0:
                return centers, 0, round(time.time() - t0, 1)
            u = uncovered(cnt)
            # ponto descoberto mais dificil: menos vizinhos ja cobertos
            x = int(u[rng.integers(len(u))])
            # candidato: mover um centro para um ponto que cobre x
            cands = [x ^ e for e in S]
            cands = [v for v in cands if v not in centers]
            if not cands:
                break
            v = cands[rng.integers(len(cands))]
            # vitima: centro cuja remocao cobre menos pontos unicos
            ci = rng.integers(c_target)
            out = centers[ci]
            # aplica
            centers[ci] = v
            cnt2 = cover_count(centers)
            unc2 = int((cnt2 == 0).sum())
            if unc2 <= unc:
                cnt, unc = cnt2, unc2
            else:
                centers[ci] = out          # desfaz
        if best_global is None or unc < best_global[1]:
            best_global = (list(centers), unc)
        # perturbacao
        for _ in range(3):
            ci = rng.integers(c_target)
            centers[ci] = int(rng.integers(N))
    return (best_global[0] if best_global else None,
            best_global[1] if best_global else None,
            round(time.time() - t0, 1))


def materialize(centers, a):
    """C = U_i (center_i + {0,(a,1)}) como palavras de 10 bits."""
    out = set()
    for s in centers:
        out.add(int(s))
        out.add(int(s) ^ ((a << 1) | 1) if False else int(s) ^ (a | (1 << 9)))
    return sorted(out)


if __name__ == "__main__":
    weights = [int(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1
                                else ["9"])]
    c_target = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
    print(f"alvo: 60 centros (=120 palavras), pesos de a: {weights}")
    for wt in weights:
        a = (1 << wt) - 1
        centers, unc, secs = search(a, c_target, budget, seed=wt)
        if centers is None:
            print(f"  wt={wt}: sem resultado")
            continue
        if unc == 0:
            code = materialize(centers, a)
            ok = cover_ok(code, 10, 1)
            print(f"  wt={wt}: FECHOU c={len(centers)} |C|={len(code)} "
                  f"cover_ok={ok} ({secs}s)")
            if ok and len(code) <= 120:
                json.dump({"n": 10, "k": len(code), "verified": True,
                           "code": code, "a": a, "c": len(centers)},
                          open("hit120.json", "w"), indent=1)
                print("   *** 120 REPRODUZIDO E VERIFICADO *** -> hit120.json")
                break
        else:
            print(f"  wt={wt}: c={len(centers)}, descobertos={unc} ({secs}s)")
