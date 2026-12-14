"""UNIAO DE COSETS DE UM CODIGO LINEAR: a construcao estruturada que falta.

MOTIVO (medido)
  docs/09: em n=10 a duplicacao constroi 124 e toda busca local que tentei
  para em 131+. A construcao bate o basin de busca. A literatura (Marosi
  2608.19872 §4.3) diz o que reproduz isso: C = uniao de c cosets x_i + L de
  um codigo linear [n,k]. Eu nunca implementei isso. constructors.py so fazia
  produto/duplicacao/perfuracao (raso).

MATEMATICA (exata, binaria)
  L <= F_2^n linear, dim k, matriz de paridade H ((n-k) x n).
  Coset x+L tem sindrome s(x) = H x.
  d(w, x+L) = peso do lider de coset da sindrome s(w) + s(x).
  Logo C = U_i (x_i + L) tem raio de cobertura <= R
      <=> para TODA sindrome s existe i com clw(s + s_i) <= R
      onde clw = peso do lider de coset de L.
  Para R=1: clw(s) <= 1 <=> s = 0 ou s = h_j (coluna j de H).
  Entao o problema vira: cobrir F_2^(n-k) por transladados de
      S = {0} U {colunas de H}.
  Se L e' Hamming (colunas = todos os vetores nao nulos de F_2^m, m=n-k),
  S = bola de raio 1 e o otimo e' exato (codigo perfeito).

TAMANHO: |C| = c * 2^k. Minimizar c*2^k sobre k e H.

VERIFICACAO: o codigo final e' MATERIALIZADO em 2^n palavras e passa por
cover_ok, que nao compartilha codigo com esta derivacao.
"""
import json
import sys
import time

import numpy as np

from covering import cover_ok


def parity_check_from_columns(cols, m):
    """H = matriz m x n com colunas dadas (cada coluna um int de m bits)."""
    n = len(cols)
    H = np.zeros((m, n), dtype=np.uint8)
    for j, c in enumerate(cols):
        for i in range(m):
            H[i, j] = (c >> i) & 1
    return H


def coset_leaders(H, m):
    """clw[s] = peso minimo de e com H e = s, via BFS (m <= ~14)."""
    size = 1 << m
    INF = 255
    clw = np.full(size, INF, dtype=np.uint8)
    clw[0] = 0
    # colunas de H como vetores de sindrome
    n = H.shape[1]
    hs = []
    for j in range(n):
        s = 0
        for i in range(m):
            if H[i, j]:
                s |= 1 << i
        if s:
            hs.append(s)
    # BFS em GF(2)^m pelos geradores {h_j} (peso 1) e depois nao precisa mais
    from collections import deque
    q = deque([0])
    while q:
        s = q.popleft()
        for h in hs:
            t = s ^ h
            if clw[t] > clw[s] + 1:
                clw[t] = clw[s] + 1
                q.append(t)
    return clw


def covers_syndromes(H, m, clw, R, cosets):
    """True se {s : clw(s + s_i) <= R para algum i} = todo F_2^m."""
    size = 1 << m
    ar = np.arange(size, dtype=np.int64)
    hit = np.zeros(size, dtype=bool)
    for s in cosets:
        for e in range(size):
            pass
        # vetorizado: sindromes t com clw[t ^ s] <= R
        hit |= clw[ar ^ int(s)] <= R
    return bool(hit.all()), int(np.count_nonzero(~hit))


def materialize(H, m, k, cosets, rep_vectors):
    """Constroi C = U (x_i + L) como palavras de n bits.

    H = [I_m | P] (a construcao de search_cell garante isso: as m primeiras
    colunas sao e_0..e_{m-1}). Entao:
      - representante do sindrome s: a propria palavra s (bits baixos), pois
        H·s = s quando s so tem coordenadas 0..m-1.
      - base do nucleo de H: para cada coordenada livre f = m+j (j=0..k-1),
        o vetor  (bits de P na coluna j) | (1 << f).
    A versao anterior fazia eliminacao gaussiana e misturava indices de pivo
    (0..m-1) com coordenadas (0..n-1): free = [c for c in range(n)...] com
    piv em range(m). Bug.
    """
    n = H.shape[1]
    assert n == m + k, f"H nao e' sistematica: n={n}, m+k={m + k}"
    basis = []
    for j in range(k):
        v = 1 << (m + j)
        for i in range(m):
            if H[i, m + j]:
                v |= 1 << i
        basis.append(v)
    # L = subespaco gerado pela base, por XOR
    L = {0}
    for b in basis:
        L |= {x ^ b for x in L}
    assert len(L) == (1 << k), f"nucleo com {len(L)} palavras, esperado {1 << k}"
    out = set()
    for s in rep_vectors:
        for w in L:
            out.add(int(w) ^ int(s))
    return sorted(out), n


def search_cell(n, R, k, seconds=20.0, seed=0, top_up=False):
    """Para um dado k, busca o menor numero c de cosets que cobre as sindromes.

    H sistematica: [I_m | P] com P aleatoria. Para m pequeno, tenta varias P.
    """
    m = n - k
    if m <= 0:
        return {"n": n, "k": k, "m": m, "feasible": False, "why": "m<=0"}
    rng = np.random.default_rng(seed)
    ncols = n
    best = None
    t_all = time.time()
    for trial in range(24):
        # H = [I_m | P]: as m primeiras colunas sao e_0..e_{m-1}; depois
        # k colunas livres ALEATORIAS E DISTINTAS das anteriores (coluna
        # repetida ou nula degrada o codigo e foi a causa de k=9 falhar).
        base_cols = [1 << i for i in range(m)]
        pool = [c for c in range(1, 1 << m) if c not in base_cols]
        if len(pool) < ncols - m:
            continue
        free_cols = list(rng.choice(pool, size=ncols - m, replace=False))
        cols = base_cols + [int(c) for c in free_cols]
        H = parity_check_from_columns(cols, m)
        clw = coset_leaders(H, m)
        # NAO filtrar por clw.max() <= R: o raio de L pode ser grande e e'
        # exatamente papel dos cosets compensar. O que importa e' cobrir as
        # sindromes por transladados de S = {s : clw(s) <= R}.
        size = 1 << m
        ar = np.arange(size, dtype=np.int64)
        balls = clw[ar[:, None] ^ ar[None, :]] <= R
        if not balls.any():
            continue
        unc = np.ones(size, dtype=bool)      # True = AINDA descoberto
        chosen = []
        while unc.any():                     # BUG ANTIGO: `not unc.all()`
            gains = balls[:, unc].sum(axis=1)
            gains[chosen] = -1
            b = int(np.argmax(gains))
            if gains[b] <= 0:
                break
            chosen.append(b)
            unc &= ~balls[b]
        if unc.any():
            continue
        # remove redundantes e tenta 1-por-1
        changed = True
        while changed:
            changed = False
            for i in range(len(chosen)):
                trial_c = chosen[:i] + chosen[i + 1:]
                cov = np.zeros(size, dtype=bool)
                for s in trial_c:
                    cov |= balls[s]
                if cov.all():
                    chosen, changed = trial_c, True
                    break
        c = len(chosen)
        if best is None or c < best[0]:
            best = (c, chosen, H)
        if time.time() - t_all > seconds:
            break
    if best is None:
        return {"n": n, "k": k, "m": m, "feasible": False,
                "why": "nenhuma H cobertura de sindromes"}
    c, chosen, H = best
    words, nn = materialize(H, m, k, chosen, chosen)
    assert nn == n
    ok = cover_ok(words, n, R) if len(words) == c * (1 << k) else False
    return {"n": n, "k": k, "m": m, "c": c, "size": len(words),
            "verified": bool(ok), "code": words if ok else None,
            "time": round(time.time() - t_all, 1)}


if __name__ == "__main__":
    print("=== CONTROLE: kodigos de Hamming tem que sair perfeitos ===")
    for n, k, R in ((7, 4, 1), (15, 11, 1), (31, 26, 1)):
        r = search_cell(n, R, k, seconds=5.0)
        print(f"  Hamming n={n} k={k}: c={r.get('c')} tamanho={r.get('size')} "
              f"verificado={r.get('verified')}  (perfeito = {1 << (n - k)})")

    print("\n=== VARREDURA por k em n=10, R=1 (UB publicada 120) ===")
    best = None
    for k in range(10, 1, -1):
        r = search_cell(10, 1, k, seconds=12.0, seed=k)
        if r.get("verified"):
            print(f"  k={k} (m={r['m']}): c={r['c']} |C|={r['size']:5d} VERIFICADO")
            if best is None or r["size"] < best["size"]:
                best = r
        else:
            print(f"  k={k} (m={r.get('m')}): {r.get('why', 'sem verificacao')}")
    if best:
        print(f"\nMELHOR por cosets em n=10: |C|={best['size']} "
              f"(UB publicada 120; duplicacao 124)")
        json.dump({"n": 10, "best": {"k": best["k"], "c": best["c"],
                                     "size": best["size"],
                                     "code": best["code"]}},
                  open("cosets_n10.json", "w"), indent=1)
