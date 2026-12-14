"""MECANISMO NOVO: produto ASSIMETRICO de duas camadas em F_2^9 x {0,1}.

DERIVACAO (verificada por controle: A=B=C9 reproduz 124 exato)
  C = A x {0} U B x {1}, n = 10, d((x,j),(a,i)) = d9(x,a) + [i != j]
  (x,0) coberto por (a,0) sse d9(x,a) <= 1            -> N1(A)
  (x,0) coberto por (b,1) sse d9(x,b) <= 0            -> B
  =>  condicao EXATA:   N1(A) U B = F_2^9   e   N1(B) U A = F_2^9

  Duplicacao (A=B=C9) exige N1(C9)=G nas duas, 124 no total.
  Aqui as camadas se AJUDAM: B pode cobrir o que N1(A) deixou, e vice-versa.

BUG DA 1a VERSAO (medido, nao repetir)
  O reparo pedia `cobrir G \\ ball1(other)`, isto e, N1(A) U A U B. Errado em
  dois sentidos: (i) incluia A, que nao pode cobrir pontos do lado 0 em dist 1
  de si mesmo (so N1(A) vale); (ii) assim B nunca ajuda A, e o alternado
  degenerou em tot=96 com verified=False.
  A condicao e' N1(A) U B, nao N1(A) U A U B.

ESTRATEGIA
  Estado = (A,B). Ganho de inserir b em B = #pontos que passam a ser cobertos
  em N1(A) U B. Remocao com perda exata nos dois lados. Aceita so se o par
  continua fechavel. Verificacao final SEMPRE por cover_ok.
"""
import json
import sys
import time

import numpy as np

from covering import cover_ok

DIM = 9
N = 1 << DIM


def ball1(pts):
    """Mascara de N1(S) U S (raio 1) para S em F_2^9."""
    m = np.zeros(N, dtype=bool)
    if len(pts):
        m[np.asarray(pts, dtype=np.int64)] = True
    ar = np.arange(N, dtype=np.int64)
    res = m.copy()
    for i in range(DIM):
        res |= m[ar ^ (1 << i)]
    return res


def ballmask(pts):
    """(len(pts), N) booleana: bola de raio 1 de cada ponto."""
    pts = np.asarray(pts, dtype=np.int64)
    ar = np.arange(N, dtype=np.int64)
    base = np.zeros((len(pts), N), dtype=bool)
    base[np.arange(len(pts)), pts] = True
    for i in range(DIM):
        base[np.arange(len(pts)), pts ^ (1 << i)] = True
    return base


def feasible_code(A, B):
    mA = np.zeros(N, dtype=bool); mA[np.asarray(A, dtype=np.int64)] = True
    mB = np.zeros(N, dtype=bool); mB[np.asarray(B, dtype=np.int64)] = True
    okA = bool(((ball1(A) | mB)).all())
    okB = bool(((ball1(B) | mA)).all())
    return okA, okB


def code_of(A, B):
    return [int(a) << 1 for a in A] + [(int(b) << 1) | 1 for b in B]


def greedy_pure(seed=0, size=None):
    """Greedy classico de cobertura de G em F_2^9 (uma camada)."""
    rng = np.random.default_rng(seed)
    chosen = []
    cov = np.zeros(N, dtype=bool)
    while not cov.all():
        pool = np.flatnonzero(~np.isin(np.arange(N), chosen))
        if pool.size == 0:
            break
        M = ballmask(pool)
        gains = M[:, ~cov].sum(axis=1)
        b = int(np.argmax(gains))
        if gains[b] <= 0:
            break
        chosen.append(int(pool[b]))
        cov |= M[b]
        if size and len(chosen) >= size:
            break
    return chosen, cov


def build(seed=0, iters=200, target=120, verbose=True):
    rng = np.random.default_rng(seed)
    A, covA = greedy_pure(seed=seed)          # ~72 tipico
    B = []
    best = (10 ** 9, None, None)
    t0 = time.time()
    for it in range(iters):
        mA = np.zeros(N, dtype=bool); mA[np.asarray(A, dtype=np.int64)] = True
        mB = np.zeros(N, dtype=bool); mB[np.asarray(B, dtype=np.int64)] = True
        needA = ~(ball1(A) | mB)              # A precisa destes pontos
        needB = ~(ball1(B) | mA)
        if not needA.any() and not needB.any():
            tot = len(A) + len(B)
            if tot < best[0]:
                best = (tot, list(A), list(B))
            if tot <= target:
                break
        # ---- melhora B contra needA (B cobre pontos do lado 0 em dist 0)
        if needA.any():
            pool = np.flatnonzero(~np.isin(np.arange(N), B) & ~np.isin(np.arange(N), A))
            if pool.size:
                M = ballmask(pool)
                g = M[:, needA].sum(axis=1)
                k = int(np.argmax(g))
                if g[k] > 0:
                    B.append(int(pool[k]))
        # ---- melhora A contra needB
        if needB.any():
            pool = np.flatnonzero(~np.isin(np.arange(N), A) & ~np.isin(np.arange(N), B))
            if pool.size:
                M = ballmask(pool)
                g = M[:, needB].sum(axis=1)
                k = int(np.argmax(g))
                if g[k] > 0:
                    A.append(int(pool[k]))
        # ---- remove redundantes dos dois lados (perda exata 0)
        changed = True
        while changed:
            changed = False
            for v in list(A):
                A.remove(v)
                okA, okB = feasible_code(A, B)
                if okA and okB:
                    changed = True
                    break
                A.append(v)
                A.sort()
            if changed:
                continue
            for v in list(B):
                B.remove(v)
                okA, okB = feasible_code(A, B)
                if okA and okB:
                    changed = True
                    break
                B.append(v)
                B.sort()
        tot = len(A) + len(B)
        if verbose and it % 20 == 0:
            print(f"  it={it:3d} |A|={len(A):3d} |B|={len(B):3d} tot={tot:4d} "
                  f"({time.time()-t0:.1f}s)")
        if tot < best[0]:
            best = (tot, list(A), list(B))
    tot, A, B = best
    code = code_of(A, B)
    ok = cover_ok(code, 10, 1)
    return {"k": len(code), "A": len(A), "B": len(B), "verified": bool(ok),
            "code": code, "time": round(time.time() - t0, 1)}


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    print("produto assimetrico A x {0} U B x {1}  (n=10; UB=120, dup=124)")
    r = build(seed=seed, iters=iters)
    print(f"\n|A|={r['A']} |B|={r['B']} |C|={r['k']} verified={r['verified']} "
          f"({r['time']}s)")
    json.dump(r, open(f"asym_n10_s{seed}.json", "w"), indent=1)
