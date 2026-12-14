"""CONSTRUCAO + BUSCA LOCAL no resultado: o teste que decide a hipotese de docs/07.

POR QUE ESTE ARQUIVO
  docs/07 mediu: busca local pura satura (n=10: 22-28 descobertos).
  constructors.py mediu: composicao pura satura (so acha ham7>D>D>D = 128).
  A hipotese que sobra e' a MISTURA: construir (duplicar/estender) e depois
  refinar localmente no resultado. E' o "hybrid" que a literatura de
  covering codes usa e que eu ainda nao tinha testado.

PROTOCOLO (fixo, para ser reprodutivel e falsificavel)
  1. semente = codigo otimo verificado de n=9 (62 palavras).
  2. duplicar para n=10 -> 124 palavras, cover_ok=True.
  3. rodar SLS com |C| FIXO em 124 -> tenta fechar com 124.
  4. se fechar em 124, tentar DESCENT: k=123, 122, ... ate 'cover_ok' falhar.
     Cada k e' tentado `attempts` vezes; nada e' aceito sem cover_ok.

RESULTADO ESPERADO SE A HIPOTESE FOR FALSA
  n=10 nao fecha nem em 124. Se fechar, o numero obtido e' a medida.
"""
import json, sys, time
import numpy as np


def load_seed(path="seed_n9.json"):
    d = json.load(open(path))
    r = d["runs"][0]
    assert r["cover_ok"] and r["n"] == 9
    return r["code"]


def refine(code, n, R, budget, seed=0, scheme="comp", require_cover=False):
    """SLS com |C| FIXO partindo de `code`. Devolve (unc, melhor_code, it)"""
    from sls5 import State
    from covering import cover_ok
    rr = np.random.default_rng(seed)
    k = len(code)
    st = State(n, R, code, scheme)
    if require_cover:
        assert st.uncovered() == 0, f"semente nao cobre: unc={st.uncovered()}"
    k = len(st.words())
    assert k == len(set(code)), "semente tinha duplicatas"
    best_unc, best_code = st.uncovered(), st.words()
    tabu, it = {}, 0
    tenure = max(3, k // 40 + 4)
    t0 = time.time()
    while time.time() - t0 < budget:
        it += 1
        if st.uncovered() == 0:
            return 0, st.words(), it
        w = st.hardest(rr)
        if w is None:
            return 0, st.words(), it
        cs = st.cands(w)
        if not cs:
            tabu.clear()
            continue
        vic = [o for o in st.victims(14, rr) if tabu.get(o, 0) <= it]
        if not vic:
            tabu.clear()
            continue
        bd, bm = 1e18, None
        for ci in cs[:6]:
            for o in vic:
                d = st.delta([o], [ci])
                if d < bd:
                    bd, bm = d, ([o], [ci])
        if bm is None:
            tabu.clear()
            continue
        st.apply(*bm)
        tabu[bm[0][0]] = it + tenure
        u = st.uncovered()
        if u < best_unc:
            best_unc, best_code = u, st.words()
            if u == 0 and cover_ok(best_code, n, R):
                return 0, best_code, it
    return best_unc, best_code, it


def descend(n, R, code, attempts=3, budget=25.0, seed0=0):
    """Tenta reduzir k pela remocao de uma palavra que menos descobre.

    Cada tentativa: remove a palavra de menor perda e refina com |C|=k-1.
    Aceita somente se cover_ok(best, k-1) for True.
    """
    from covering import cover_ok
    from sls5 import State
    cur = list(code)
    k = len(cur)
    log = []
    while True:
        st = State(n, R, cur, "comp")
        assert st.uncovered() == 0, "estado corrente deveria cobrir"
        ws = st.words()
        loss = sorted(ws, key=lambda o: sum(1 for x in st.ball_of(o)
                                            if st.cnt[x] == 1))
        cand_victims = loss[:4]
        got = None
        for v in cand_victims:
            trial = [w for w in ws if w != v]
            for a in range(attempts):
                unc, bc, it = refine(trial, n, R, budget, seed=seed0 + a)
                if unc == 0 and cover_ok(bc, n, R) and len(bc) == k - 1:
                    got = sorted(bc)
                    break
            if got:
                break
        if not got:
            log.append({"k": k - 1, "fechou": False})
            break
        cur = got
        k = k - 1
        log.append({"k": k, "fechou": True})
        print(f"    descida: k={k} FECHOU e verificado")
        if k <= 0:
            break
    return k, cur, log


def main():
    from covering import cover_ok
    from constructors import dupl
    n9 = load_seed()
    print(f"semente n=9: {len(n9)} palavras, cover_ok={cover_ok(n9, 9, 1)}")
    d10, n = dupl(n9, 9)
    print(f"duplicada: n={n} k={len(d10)} cover_ok={cover_ok(d10, n, 1)}")
    assert n == 10 and cover_ok(d10, n, 1)

    print(f"\n[1] SLS com k=124 fixo (o codigo CORRETO segundo a construcao)")
    for seed in range(3):
        t0 = time.time()
        unc, bc, it = refine(d10, 10, 1, 40.0, seed=seed, require_cover=True)
        ok = cover_ok(bc, 10, 1) if unc == 0 else False
        print(f"  seed={seed}: unc={unc:3d} it={it:6d} {time.time()-t0:5.1f}s "
              f"cover_ok={ok}")

    print(f"\n[2] SLS com k=120 fixo (o UB publicado) a partir de semente aleatoria")
    for seed in range(2):
        rr = np.random.default_rng(seed)
        rnd = rr.choice(1024, size=120, replace=False).tolist()
        t0 = time.time()
        unc, bc, it = refine(rnd, 10, 1, 40.0, seed=seed)
        ok = cover_ok(bc, 10, 1) if unc == 0 else False
        print(f"  seed={seed}: unc={unc:3d} it={it:6d} {time.time()-t0:5.1f}s "
              f"cover_ok={ok}")

    print(f"\n[3] descida a partir de 124 (tenta 123, 122, ...)")
    k, code, log = descend(10, 1, d10, attempts=2, budget=20.0)
    print(f"  melhor k alcancado e verificado: {k}")
    json.dump({"n9": n9, "d10": d10, "final_k": k, "final_code": code,
               "log": log}, open("hybrid.json", "w"), indent=1)
    print("  -> hybrid.json")


if __name__ == "__main__":
    main()
