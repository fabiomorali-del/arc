"""Medidas de DISTANCIA AO OTIMO num codigo de cobertura incompleto.

Diagnostico de platô, nao heuristica. Tres numeros independentes:

1. DEFICIT DE COBERTURA (set-cover greedily ponderado)
   Quantas palavras do universo (2^n) seriam necessarias para cobrir os
   descobertos, e quantas das k atuais sao "desperdicio" (podem sair sem
   descubrir nada). Se greedy cobre os descobertos com muito menos que k,
   nao falta palavra: falta ARRANJO.

2. FRACAO DE PONTOS COM cnt==1 (pontos "unicos")
   Um ponto com cnt==1 depende de uma unica palavra; remover essa palavra
   descubrir. Muitos pontos unicos = codigo rigido, sem folga para trocar.

3. DENSIDADE: |C|V / 2^n  (redundancia media). Perfect codes = 1.0.

Leitura honesta: se (1) diz que greedy cobre com ~k palavras e (2) diz que
poucos pontos sao unicos, entao o estado esta perto de viavel e o problema
e' continuo (busca local deveria achar). Se greedy precisa de MUITO mais
que k, a parede e' de contagem e nenhuma busca local fecha.
"""
import sys
import numpy as np


def deficit(st):
    unc = [x for x, c in enumerate(st.cnt) if c == 0]
    if not unc:
        return 0, 0, 0.0
    wset = set(st.words())
    # ganho de cada palavra do universo sobre os descobertos
    un = set(unc)
    cand = set()
    for x in unc:
        for e in st.E:
            cand.add(x ^ e)
    gains = []
    for w in cand:
        g = sum(1 for e in st.E if (w ^ e) in un)
        if g:
            gains.append((g, w))
    gains.sort(reverse=True)
    left = set(unc)
    chosen = 0
    for g, w in gains:
        if g <= 0:
            break
        hit = [e for e in st.E if (w ^ e) in left]
        if hit:
            for e in hit:
                left.discard(w ^ e)
            chosen += 1
        if not left:
            break
    # palavras atuais que podem sair sem descubrir nada
    useless = 0
    for o in wset:
        if all(st.cnt[o ^ e] > 1 for e in st.E):
            useless += 1
    return len(unc), chosen, useless


def rigidity(st):
    uniq = sum(1 for c in st.cnt if c == 1)
    return uniq, st.size


def report(n, k, seed=0, steps=3000, scheme="comp"):
    from sls5 import State
    rr = np.random.default_rng(seed)
    st = State(n, 1, rr.choice(1 << n, size=k, replace=False).tolist(), scheme)
    tabu, it = {}, 0
    while it < steps:
        it += 1
        w = st.hardest(rr)
        if w is None:
            break
        cs = st.cands(w)
        if not cs:
            tabu.clear()
            continue
        vic = [o for o in st.victims(12, rr) if tabu.get(o, 0) <= it]
        if not vic:
            tabu.clear()
            continue
        best, bd = None, 1e18
        for ci in cs[:6]:
            for o in vic:
                d = st.delta([o], [ci])
                if d < bd:
                    bd, best = d, ([o], [ci])
        if best is None:
            tabu.clear()
            continue
        st.apply(*best)
        for o in best[0]:
            tabu[o] = it + 20
    unc, need, useless = deficit(st)
    uniq, size = rigidity(st)
    return {"n": n, "k": k, "unc": unc, "greedy_extra_words": need,
            "useless_words": useless, "unique_points": uniq, "size": size,
            "density": k * len(st.E) / size}


if __name__ == "__main__":
    for n, k in ((9, 62), (9, 52), (10, 120), (10, 107)):
        rows = [report(n, k, seed=s) for s in range(3)]
        r = rows[0]
        print(f"n={n} k={k}: unc={r['unc']:3d} | greedy cobre descobertos com "
              f"+{r['greedy_extra_words']:2d} palavras | palavras inuteis="
              f"{r['useless_words']:3d}/{k} | pontos unicos="
              f"{r['unique_points']:4d}/{r['size']} | densidade={r['density']:.2f}")
        print(f"          outras seeds: " + "  ".join(
            f"unc={x['unc']} +{x['greedy_extra_words']} inut={x['useless_words']}"
            for x in rows[1:]))
