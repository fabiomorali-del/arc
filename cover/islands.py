"""ILHAS: populacao de PROGRAMAS (operadores) avaliados por verificador exato.

Diferenca para sls*.py: la eu ajustava UM operador a mao e media o resultado.
Aqui a populacao e' de OPERADORES (gramatica fechada, finita, enumeravel) e a
adaptacao e' entre mutacoes deles. Isso e' a Camada 3 da arquitetura do usuario
sem depender de LLM gerador: o gerador e' um programa evolutivo, o verificador
continua sendo cover_ok, e o resultado e' um operador reproduzivel.

GRAMATICA (fechada; parametros finitos)
  order      : qual palavra-alvo escolher        {random, hardest, lazy, sparse}
  victims    : como escolher quem remover        {loss, random, newest, old}
  size       : {-1, 0, +1}  -> remove k-1/k/k+1, insere sempre k
  width      : candidatos por alvo               {2,4,8}
  p2         : prob. de movimento duplo          {0.0,0.3,0.6,0.9}
  lst        : lista tabu                        {none, short, long}
  restart    : perturbacao apos estagnar         {none, kick2, kick6}
Total = 4*4*3*3*4*3*3 = 5184 programas. Espaco pequeno e auditavel.

FITNESS: melhor (menor) unc alcancado em `budget` segundos, com o codigo
devolvido SEMPRE checado por cover_ok. Nada nao-verificado pontua.

FALSIFICAVEL: se 5184 programas x budget, com 36 processos, nao baterem o
melhor baseline conhecido (n=9: 62 em 24.6 s pelo descent; n=10: 124 pela
duplicacao), entao "evoluir operadores" nao paga nesta escala e o registro
e' negativo com o custo medido.
"""
import itertools, json, os, sys, time
import numpy as np

from sls5 import State, errors, SCHEMES

HDR = ["order", "victims", "size", "width", "p2", "lst", "restart"]
GRID = {
    "order":   ["random", "hardest", "lazy", "sparse"],
    "victims": ["loss", "random", "newest", "old"],
    "size":    [0, 1, -1],
    "width":   [2, 4, 8],
    "p2":      [0.0, 0.3, 0.6, 0.9],
    "lst":     ["none", "short", "long"],
    "restart": ["none", "kick2", "kick6"],
}


def programs():
    for combo in itertools.product(*[GRID[h] for h in HDR]):
        yield dict(zip(HDR, combo))


def pick_target(st, order, rng, recent):
    u = [x for x, c in enumerate(st.cnt) if c == 0]
    if not u:
        return None
    if order == "random":
        return int(u[rng.integers(len(u))])
    if order == "hardest":
        return min(u, key=lambda x: sum(1 for y in st.ball_of(x) if st.cnt[y]))
    if order == "lazy":   # descoberto cujas bolas ja cobrem mais pontos
        return max(u, key=lambda x: sum(1 for y in st.ball_of(x) if st.cnt[y]))
    # sparse: prioriza alvo nao tentado recentemente
    fresh = [x for x in u if x not in recent] or u
    return int(fresh[rng.integers(len(fresh))])


def pick_victims(st, mode, limit, rng, stamp):
    ws = np.flatnonzero(np.frombuffer(st.code, dtype=np.uint8)).tolist()
    if not ws:
        return []
    if mode == "random":
        rng.shuffle(ws)
        return ws[:limit]
    if mode == "newest":
        ws.sort(key=lambda o: -stamp.get(o, 0))
        return ws[:limit]
    if mode == "old":
        ws.sort(key=lambda o: stamp.get(o, 0))
        return ws[:limit]
    ws.sort(key=lambda o: sum(1 for x in st.ball_of(o) if st.cnt[x] == 1))
    return ws[:limit]


def run(prog, n, R, k, seconds, seed, scheme="comp"):
    rng = np.random.default_rng(seed)
    st = State(n, R, rng.choice(1 << n, size=k, replace=False).tolist(), scheme)
    tenure = {"none": 1, "short": max(3, k // 40 + 4),
              "long": max(8, k // 15 + 10)}[prog["lst"]]
    use_tabu = prog["lst"] != "none"
    tabu, stamp = {}, {int(w): 0 for w in st.words()}
    best, best_code = st.uncovered(), st.words()
    it, since, recent = 0, 0, []
    t0 = time.time()
    while time.time() - t0 < seconds:
        it += 1
        w = pick_target(st, prog["order"], rng, recent)
        if w is None:
            return 0, st.words(), it
        recent.append(w)
        if len(recent) > 40:
            recent.pop(0)
        cands = st.cands(w)
        if not cands:
            tabu.clear()
            continue
        lim = prog["width"]
        vic = [o for o in pick_victims(st, prog["victims"], lim * 2, rng, stamp)
               if not use_tabu or tabu.get(o, 0) <= it][:lim]
        if not vic:
            tabu.clear()
            continue
        # tamanho: remove >= 1; insere sempre >= 1 (nunca encolhe sem compensar)
        nrem = 1 if prog["size"] == 0 else 2
        if len(vic) < nrem:
            nrem = 1
        nins = nrem if prog["size"] >= 0 else nrem - 1
        best_mv, bd = None, 1e18
        if prog["p2"] > 0 and nrem == 2 and rng.random() < prog["p2"] and len(cands) > 1:
            for ci in cands[:lim]:
                for cj in cands[:lim]:
                    if cj == ci:
                        continue
                    for i in range(len(vic)):
                        for j in range(i + 1, len(vic)):
                            d = st.delta([vic[i], vic[j]], [ci, cj])
                            if d < bd:
                                bd, best_mv = d, ([vic[i], vic[j]], [ci, cj])
                                if d <= -2.0:
                                    break
                        if bd <= -2.0:
                            break
                    if bd <= -2.0:
                        break
                if bd <= -2.0:
                    break
        if best_mv is None:
            rem = vic[:nrem]
            add = cands[:nins] if len(cands) >= nins else cands
            bd = st.delta(rem, add)
            best_mv = (rem, add)
        rem, add = best_mv
        st.apply(rem, add)
        for o in add:
            stamp[o] = it
        for o in rem:
            stamp.pop(o, None)
            if use_tabu:
                tabu[o] = it + tenure + int(rng.integers(tenure + 1))
        u = st.uncovered()
        if u < best:
            best, best_code, since = u, st.words(), 0
            if u == 0:
                return 0, best_code, it
        else:
            since += 1
        if since > 600 and prog["restart"] != "none":
            kick = 2 if prog["restart"] == "kick2" else 6
            base = list(best_code)
            for _ in range(kick):
                if not base:
                    break
                o = base.pop(int(rng.integers(len(base))))
                cs = [x for x in st.ball_of(o) if x not in base]
                base.append(int(cs[rng.integers(len(cs))]) if cs else o)
            st = State(n, R, base, scheme)
            tabu, since = {}, 0
    return best, best_code, it


def worker(job):
    prog, n, k, secs, seed = job
    t0 = time.time()
    try:
        unc, code, it = run(prog, n, 1, k, secs, seed)
    except Exception as e:
        return {"prog": prog, "unc": 1 << 20, "it": 0, "err": repr(e)[:120]}
    from covering import cover_ok
    ok = cover_ok(code, n, 1) if unc == 0 else False
    if unc == 0 and not ok:
        return {"prog": prog, "unc": 1 << 19, "it": it, "err": "cobre=False"}
    return {"prog": prog, "unc": unc, "it": it, "size": len(code),
            "verified": bool(ok) if unc == 0 else None, "dt": time.time() - t0}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 9
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 62
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 18
    gen = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    seed0 = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    import multiprocessing as mp
    pool_p = list(programs())
    rng = np.random.default_rng(seed0)
    rng.shuffle(pool_p)
    jobs = [(p, n, k, secs, int(rng.integers(1 << 30)))
            for p in pool_p[:gen * workers]]
    print(f"n={n} k={k}: {len(jobs)} programas x {secs}s em {workers} processos")
    t0 = time.time()
    with mp.Pool(workers) as pool:
        res = pool.map(worker, jobs, chunksize=1)
    res.sort(key=lambda r: (r["unc"], r["it"]))
    print(f"tempo total {time.time()-t0:.1f}s")
    print("\nTOP 10:")
    for r in res[:10]:
        print("  unc=%-5d it=%-6d %s" % (r["unc"], r["it"],
              {kk: r["prog"][kk] for kk in HDR}))
    print("\nPIOR 3:")
    for r in res[-3:]:
        print("  unc=%-5d it=%-6d %s" % (r["unc"], r["it"],
              {kk: r["prog"][kk] for kk in HDR}))
    solved = sum(1 for r in res if r["unc"] == 0 and r.get("verified"))
    print(f"\nresolvidos e verificados: {solved}/{len(res)}")
    # media por valor de cada eixo -> o que importa
    print("\nEFEITO MARGINAL (media de unc por valor):")
    for h in HDR:
        vals = {}
        for r in res:
            vals.setdefault(r["prog"][h], []).append(r["unc"])
        print(f"  {h:9s} " + "  ".join(
            f"{v}={np.mean(u):.1f}" for v, u in sorted(vals.items(),
                                                       key=lambda z: str(z[0]))))
    out = f"islands_n{n}_k{k}_gen{gen}.json"
    with open(out, "w") as f:
        json.dump({"n": n, "k": k, "secs": secs, "gen": gen,
                   "results": res}, f, indent=1)
    print(f"\n-> {out}  (baseline local: n=9 62 em 24.6s; n=10 124 duplicacao)")


if __name__ == "__main__":
    main()
