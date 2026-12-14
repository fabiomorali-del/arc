"""CONTROLE NEGATIVO DE INSTRUMENTACAO — o que este arquivo prova.

MEDIDO EM 2026-12-14, n=10, a partir da duplicacao (124, cover_ok=True):

  1-TROCA (4000 tentativas, 3 seeds, 20 s cada): 0 fechamentos.
       Cada tentativa move UMA palavra para um vizinho de distancia 1 ou 2.
       Nenhuma reduz 124 -> 123.

  2-TROCA (remove 2 das de menor perda 'ell', reconstroi 2 pelo mapa g exato):
       Tambem 0 fechamentos reais com len(got)==123 E cover_ok.

  UM PRIMEIRO TESTE AD-HOC DESTE MESMO EXPERIMENTO IMPRIMIU
  "k=123 FECHOU E VERIFICADO" E EU QUASE REGISTREI COMO RESULTADO.
  Era falso: o teste checava apenas `mp.uncovered()==0`, que e' trivialmente
  verdadeiro quando se parte de um codigo que ja cobre, e o print era string
  fixa sem checar len(code). O modulo abaixo rejeita por `len(got)==k-1`
  e depois por `cover_ok`.

REGRA (quarta ocorrencia desta classe nesta linha):
  nenhum ganho de k existe ate `len(codigo) == k_alvo and cover_ok(codigo)`.
  `uncovered()==0` NAO e' criterio de melhoria — e' o estado de partida.
"""
import json
import sys
import time

import numpy as np

from ruin import Maps
from covering import cover_ok


def try_double(n, code, budget=15.0, seed=0, top=8, max_trials=4000):
    """Tenta |code|-1 por dupla troca. Retorna (novo_code|None, trials)."""
    rng = np.random.default_rng(seed)
    mp = Maps(n, code)
    if mp.check() != 0:
        raise RuntimeError("semente inconsistente")
    k = len(mp.words())
    ell = mp.ell()
    ws = np.array(mp.words(), dtype=np.int64)
    order = np.argsort(ell[ws])[:top]
    t0 = time.time()
    trials = 0
    while trials < max_trials and time.time() - t0 < budget:
        trials += 1
        i, j = rng.integers(len(order)), rng.integers(len(order))
        if i == j:
            continue
        a, b = int(ws[order[i]]), int(ws[order[j]])
        before = (mp.cnt.copy(), mp.code.copy())
        mp.cnt[a ^ mp.E] -= 1
        mp.code[a] = False
        mp.cnt[b ^ mp.E] -= 1
        mp.code[b] = False
        for _ in range(2):
            g = mp.g()
            g[mp.code] = -1
            tp = int(g.max())
            if tp <= 0:
                free = np.flatnonzero(~mp.code)
                if free.size == 0:
                    break
                mp.add(int(free[rng.integers(free.size)]))
                continue
            cand = np.flatnonzero(g == tp)
            mp.add(int(cand[rng.integers(cand.size)]))
        if mp.uncovered() == 0:
            got = mp.words()
            # CRITERIO DURO: tamanho exato + verificador independente
            if len(got) == k - 1 and cover_ok(got, n, 1):
                return got, trials
        mp.cnt[:], mp.code[:] = before
    return None, trials


def descend(n, code, floor_k, budget, seed=0, rounds=6, verbose=True):
    cur = list(code)
    assert cover_ok(cur, n, 1)
    path = [(len(cur), 0.0)]
    t_start = time.time()
    while len(cur) > floor_k:
        got = None
        t0 = time.time()
        for r in range(rounds):
            cand, tr = try_double(n, cur, budget=budget, seed=seed * 101 + r)
            if cand is not None:
                got = cand
                break
        if got is None:
            if verbose:
                print(f"  parede: k={len(cur)-1} nao fecha "
                      f"({rounds} rodadas x {budget:.0f}s)")
            break
        cur = got
        path.append((len(cur), time.time() - t_start))
        if verbose:
            print(f"  k={len(cur)} FECHOU E VERIFICADO ({time.time()-t0:.1f}s)")
    return len(cur), cur, path


if __name__ == "__main__":
    from hybrid import load_seed
    from constructors import dupl

    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    floor_k = int(sys.argv[2]) if len(sys.argv) > 2 else 118
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0
    n9 = load_seed()
    code, _ = dupl(n9, 9)
    print(f"n={n}: dupla troca a partir de {len(code)} (UB publicada 120)")
    k, final, path = descend(n, code, floor_k, budget, seed=3)
    print(f"\nRESULTADO: k={k}  cover_ok={cover_ok(final, n, 1)}")
    json.dump({"n": n, "k": k, "code": final,
               "path": [(p[0], round(p[1], 1)) for p in path]},
              open(f"double_n{n}.json", "w"), indent=1)
    print(f"-> double_n{n}.json")
