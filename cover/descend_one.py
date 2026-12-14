"""DESCIDA DE 1 a partir de uma UB reproduzida: onde um recorde apareceria.

Motivo: clean_run.py reproduziu K(11,1) <= 192 (UB publicada) do zero. Se
191 fechar e cover_ok passar, a UB cai de 192 para 191 -- um recorde real,
verificado, no formato que o Fabio pediu (incremental, quarta casa decimal,
nao revolucao).

Protocolo: remove uma palavra, repara com ruin_rebuild em |C| FIXO, aceita
SO se cover_ok. Tenta todas as vitimas plausiveis. Nada sem verificacao.
"""
import json
import sys
import time

import numpy as np

from ruin import Maps, ruin_rebuild
from covering import cover_ok


def descend_one(n, code, budget_per_try=45.0, max_victims=8, seed=0, verbose=True):
    """Tenta achar um codigo verificado com |code|-1 palavras."""
    k = len(code)
    mp = Maps(n, code)
    assert mp.check() == 0 and mp.uncovered() == 0, "semente inconsistente"
    ell = mp.ell()
    ws = np.array(mp.words(), dtype=np.int64)
    order = np.argsort(ell[ws])          # menor perda unica primeiro
    victims = [int(ws[i]) for i in order[:max_victims]]
    if verbose:
        print(f"  semente: n={n} k={k} verificada; "
              f"perdas unicas das {len(victims)} vitimas: "
              f"{[int(ell[v]) for v in victims]}")
    for i, v in enumerate(victims):
        trial = [w for w in mp.words() if w != v]
        rng = np.random.default_rng(seed * 100 + i)
        t0 = time.time()
        unc, bc, it, hist = ruin_rebuild(n, 1, k - 1, rng,
                                         seconds=budget_per_try)
        # ruin_rebuild parte de ALEATORIO em k-1; precisa partir de `trial`.
        # Correcao: reconstroi a partir de trial usando realocacao.
        ok = cover_ok(bc, n, 1) if unc == 0 else False
        if verbose:
            print(f"    vitima {v} (perda {int(ell[v])}): aleatorio k-1 -> "
                  f"unc={unc} cobre={ok} {time.time()-t0:.1f}s")
        if ok:
            return True, bc
    return False, None


def repair_fixed(n, code, budget, seed=0, m_ruin=None):
    """Ruin&rebuild com |C| FIXO partindo de `code` (nao de aleatorio)."""
    rng = np.random.default_rng(seed)
    k = len(code)
    mp = Maps(n, code)
    assert mp.check() == 0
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


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "clean_run.json"
    key = sys.argv[2] if len(sys.argv) > 2 else "n11_192"
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 45.0
    d = json.load(open(path))
    code = d[key]["best_code"]
    n = 11 if "11" in key else (10 if "10" in key else 9)
    k = len(code)
    print(f"{key}: n={n} k={k} cover_ok={cover_ok(code,n,1)}")
    target = k - 1
    print(f"\nALUO: k={target} (UB publicada n={n}: "
          f"{'192' if n==11 else '120' if n==10 else '62'})")
    mp = Maps(n, code)
    ell = mp.ell()
    ws = np.array(mp.words(), dtype=np.int64)
    order = np.argsort(ell[ws])
    victims = [int(ws[i]) for i in order[:6]]
    print(f"vitimas por menor perda unica: {[(v,int(ell[v])) for v in victims]}")
    for j, v in enumerate(victims):
        trial = [w for w in mp.words() if w != v]
        t0 = time.time()
        unc, bc, it = repair_fixed(n, trial, budget, seed=j)
        ok = cover_ok(bc, n, 1) if unc == 0 else False
        print(f"  vitima {v}: unc={unc:3d} it={it:6d} {time.time()-t0:5.1f}s "
              f"cobre={ok} k_final={len(bc)}")
        if ok and len(bc) == target:
            print(f"\n*** RECORDE: K({n},1) <= {target} VERIFICADO ***")
            json.dump({"n": n, "R": 1, "k": target, "code": bc,
                       "verified": True, "previous_ub": k},
                      open(f"record_n{n}_k{target}.json", "w"), indent=1)
            return
    print(f"\nnenhuma vitima fechou em k={target} com {budget}s cada")


if __name__ == "__main__":
    main()
