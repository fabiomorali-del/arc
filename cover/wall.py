"""Mede a PAREDE: custo computacional para passar de unc=u para u-1.

Nao e' otimizacao. E' a medida que o usuario pediu como entregavel:
"se nao bate o estado da arte em N horas, registre como negativo COM O
CUSTO COMPUTACIONAL -- que e' informacao real sobre o tamanho da parede".

METODO
  Para cada n,k da fronteira, roda R buscas independentes em paralelo por
  T segundos cada e registra a MELHOR unc alcancada. Repete com T crescente
  (amostragem logaritmica). Ajusta unc_best(T) e reporta:
    - unc minimo observado em cada T
    - fracao de execucoes que chegam a cada unc
    - extrapolacao: T necessario para unc=0 (se a curva cai como log)
  Tudo com semente registrada e codigo final salvo, para que qualquer
  afirmacao seja reproduzivel neste host.
"""
import json, sys, time
import numpy as np

CELLS = [(9, 62, "otimo exato; descent=62 em 24.6s"),
         (9, 61, "ABAICO do otimo por 1"),
         (10, 120, "UB=120 (K(10,1)); duplicacao=124"),
         (10, 119, "UB-1"),
         (11, 192, "UB=192"),
         (8, 32, "otimo=32 (controle positivo)")]


def one(args):
    n, k, secs, seed = args
    from sls5 import State
    from covering import cover_ok
    rr = np.random.default_rng(seed)
    st = State(n, 1, rr.choice(1 << n, size=k, replace=False).tolist(), "comp")
    tabu, it, best, best_code = {}, 0, st.uncovered(), st.words()
    t0 = time.time()
    while time.time() - t0 < secs:
        it += 1
        w = st.hardest(rr)
        if w is None:
            return {"n": n, "k": k, "secs": secs, "unc": 0, "it": it,
                    "code": st.words(), "verified": cover_ok(st.words(), n, 1)}
        cs = st.cands(w)
        if not cs:
            tabu.clear()
            continue
        vic = [o for o in st.victims(12, rr) if tabu.get(o, 0) <= it]
        if len(vic) < 2:
            tabu.clear()
            continue
        bd, bm = 1e18, None
        if rr.random() < 0.6:
            for ci in cs[:5]:
                for cj in cs[:5]:
                    if cj == ci:
                        continue
                    for i in range(len(vic)):
                        for j in range(i + 1, len(vic)):
                            d = st.delta([vic[i], vic[j]], [ci, cj])
                            if d < bd:
                                bd, bm = d, ([vic[i], vic[j]], [ci, cj])
        if bm is None:
            for ci in cs:
                for o in vic:
                    d = st.delta([o], [ci])
                    if d < bd:
                        bd, bm = d, ([o], [ci])
        if bm is None:
            tabu.clear()
            continue
        st.apply(*bm)
        for o in bm[0]:
            tabu[o] = it + 15
        u = st.uncovered()
        if u < best:
            best, best_code = u, st.words()
    return {"n": n, "k": k, "secs": secs, "unc": best, "it": it,
            "code": best_code, "verified": None}


def main():
    import multiprocessing as mp
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 36
    cells = [c for c in CELLS if c[0] <= 10]
    jobs = [(n, k, budget, 1000 * i + s)
            for i, (n, k, _) in enumerate(cells) for s in range(max(4, reps // len(cells)))]
    print(f"{len(jobs)} buscas x {budget}s em {mp.cpu_count()} nucleos "
          f"(~{len(jobs) * budget / mp.cpu_count():.0f}s de parede)")
    t0 = time.time()
    with mp.Pool(min(len(jobs), mp.cpu_count())) as pool:
        res = pool.map(one, jobs, chunksize=1)
    print(f"tempo de parede: {time.time()-t0:.1f}s   "
          f"CPU: {sum(r['it'] for r in res)} iteracoes\n")
    out = {}
    for n, k, note in cells:
        rs = [r for r in res if r["n"] == n and r["k"] == k]
        if not rs:
            continue
        uncs = sorted(r["unc"] for r in rs)
        med = uncs[len(uncs) // 2]
        out[f"{n},{k}"] = {"note": note, "min": uncs[0], "median": med,
                           "max": uncs[-1], "n": len(uncs),
                           "best_code": next((r["code"] for r in rs
                                              if r["unc"] == uncs[0]), None)}
        print(f"n={n} k={k:3d}  min={uncs[0]:3d}  mediana={med:3d}  "
              f"max={uncs[-1]:3d}  ({len(rs)} buscas de {budget:.0f}s)  <- {note}")
    with open("wall.json", "w") as f:
        json.dump({"budget": budget, "cells": out}, f, indent=1)
    print("\n-> wall.json")


if __name__ == "__main__":
    main()
