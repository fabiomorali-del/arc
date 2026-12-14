"""DESCIDA VERIFICADA EM K: comeca com folga M, desce ate onde cover_ok permitir.

Protocolo (o que docs/08 recomenda, e o que a literatura 2026 usa):
  M0 = alvo + folga.  Enquanto |C| > alvo:
     remove a palavra de menor perda unica, repara com ruin&rebuild em |C|-1
     (realocacao, mapas g e l exatos), aceita SO se cover_ok.
  Cada k atingido e' registrado com o codigo e o tempo.

Nada e' afirmado sem cover_ok. Se nao descer, o numero E' a parede medida.
"""
import json
import sys
import time

import numpy as np

from ruin import Maps
from covering import cover_ok


def repair(n, code, budget, seed=0, m_ruin=None):
    """ruin&rebuild com |C| FIXO partindo de `code`. Retorna (unc, code, it)."""
    from ruin import ruin_rebuild

    rng = np.random.default_rng(seed)
    k = len(code)
    mp = Maps(n, code)
    if mp.check() != 0:
        raise RuntimeError("semente inconsistente")
    if m_ruin is None:
        m_ruin = max(3, k // 16)
    best_unc, best_code = mp.uncovered(), mp.words()
    t0 = time.time()
    it = 0
    while time.time() - t0 < budget:
        it += 1
        if mp.uncovered() == 0:
            return 0, mp.words(), it
        m = min(m_ruin, len(mp.words()) - 1)
        if m < 1:
            break
        ell = mp.ell()
        ws = np.array(mp.words(), dtype=np.int64)
        order = np.argsort(ell[ws])
        n_rand = max(1, int(round(m * 0.4)))
        n_low = max(0, m - n_rand)
        chosen = list(ws[order[:n_low]])
        rest = list(ws[order[n_low:]])
        if rest and n_rand:
            rng.shuffle(rest)
            chosen += rest[:n_rand]
        chosen = [int(c) for c in chosen]
        before = (mp.cnt.copy(), mp.code.copy())
        for w in chosen:
            mp.remove(w)
        for _ in range(len(chosen)):
            gv = mp.g()
            gv[mp.code] = -1
            top = int(gv.max())
            if top <= 0:
                free = np.flatnonzero(~mp.code)
                if free.size == 0:
                    break
                mp.add(int(free[rng.integers(free.size)]))
                continue
            cand = np.flatnonzero(gv == top)
            mp.add(int(cand[rng.integers(cand.size)]))
        u = mp.uncovered()
        if u < best_unc:
            best_unc, best_code = u, mp.words()
            if u == 0:
                return 0, best_code, it
        elif u > best_unc:
            mp.cnt[:], mp.code[:] = before
    return best_unc, best_code, it


def descend(n, M0, target, budget, seed=0, verbose=True):
    rng = np.random.default_rng(seed)
    code = rng.choice(1 << n, size=M0, replace=False).tolist()
    t_start = time.time()
    # fase 1: fechar em M0 (se possivel); se nao, usar M0 como esta
    unc, code, it = repair(n, code, max(20.0, budget), seed=seed)
    if verbose:
        print(f"  M={M0}: unc={unc} ({time.time()-t_start:.1f}s)")
    if unc != 0:
        print(f"  M={M0} nao fecha; tentando M menor e' necessario")
        return None, None, []
    path = [(M0, code, time.time() - t_start)]
    cur = code
    while len(cur) > target:
        got = None
        st = Maps(n, cur)
        ell = st.ell()
        ws = np.array(st.words(), dtype=np.int64)
        order = np.argsort(ell[ws])
        for j, idx in enumerate(order[:4]):
            v = int(ws[idx])
            trial = [w for w in st.words() if w != v]
            t0 = time.time()
            u, c2, it = repair(n, trial, budget, seed=seed * 31 + j)
            if u == 0 and cover_ok(c2, n, 1) and len(c2) == len(trial):
                got = c2
                break
        if got is None:
            if verbose:
                print(f"  parede: k={len(cur)-1} nao fecha (4 vitimas x "
                      f"{budget:.0f}s)")
            break
        cur = got
        path.append((len(cur), cur, time.time() - t_start))
        if verbose:
            print(f"  k={len(cur)} FECHOU e verificado "
                  f"({time.time()-t_start:.1f}s)")
    return len(cur), cur, path


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 11
    M0 = int(sys.argv[2]) if len(sys.argv) > 2 else 210
    target = int(sys.argv[3]) if len(sys.argv) > 3 else 185
    budget = float(sys.argv[4]) if len(sys.argv) > 4 else 40.0
    print(f"n={n}: M0={M0} -> alvo {target}, reparo {budget}s por passo")
    t0 = time.time()
    k, code, path = descend(n, M0, target, budget, seed=5)
    print(f"\nRESULTADO: k={k}  {time.time()-t0:.1f}s")
    if code:
        print(f"cover_ok = {cover_ok(code, n, 1)}")
        json.dump({"n": n, "R": 1, "M0": M0, "k": k, "code": code,
                   "path": [(p[0], p[2]) for p in path]},
                  open(f"desc_{n}_from{M0}.json", "w"), indent=1)
        print(f"-> desc_{n}_from{M0}.json")
