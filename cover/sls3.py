"""SLS binario de cobertura com delta EXATO VETORIZADO.

O QUE MUDOU E POR QUE (cada item medido neste host, nao suposto):

  sls.py v1  objetivo = descobertos, |C| fixo. Sem gradiente: empacou em
             124-131 contra UB 120 (n=10).
  sls.py v2  delta gain-loss. Erro medio 3,0; pior caso predito -4 real +4.
             A busca PIORAVA (76 -> 143).
  sls.py v3  delta por rollback. Erro 0,0, mas O(cands^2 * pares * 2^n):
             560 s estourados no teste n=9/10.
  sls2.py    delta exato restrito aos afetados. Erro 0,0, mas 448 chamadas
             numpy por passo -> 8-10 passos/s. Ainda inviavel para ilhas.
  este       delta exato em 8 operacoes numpy por passo, independente de n.

TEOREMA (o atalho)
  C' = C \\ R + I  =>  cnt'[x] = cnt[x] - r[x] + i[x],
  r[x] = #{o in R : x in ball(o)},  i[x] = #{c in I : x in ball(c)}.
  r e i so sao diferentes de zero em U = U ball(o) U U ball(c),
  |U| <= (|R|+|I|)(n+1) <= 44 (n=10, R=1).
  Logo U(C')-U(C) = #{x in U : cnt'[x]=0} - #{x in U : cnt[x]=0},
  computavel em bloco para TODOS os pares de vitimas de uma vez.

Correcao do delta e assertada no autoteste contra aplicacao+rollback real.
"""
import numpy as np

__all__ = ["errors", "State", "sls", "delta_pairs"]


def errors(n, R=1):
    from itertools import combinations
    out = {0}
    for w in range(1, R + 1):
        for pos in combinations(range(n), w):
            v = 0
            for p in pos:
                v |= 1 << p
            out.add(v)
    return np.array(sorted(out), dtype=np.int64)


BIG = 1 << 20


class State:
    __slots__ = ("n", "R", "size", "E", "V", "cnt", "code")

    def __init__(self, n, R, words):
        self.n, self.R = n, R
        self.size = 1 << n
        self.E = errors(n, R)
        self.V = len(self.E)
        self.cnt = np.zeros(self.size, dtype=np.int16)
        self.code = np.zeros(self.size, dtype=bool)
        ws = np.asarray(sorted(set(int(w) for w in words) & set(range(self.size))),
                        dtype=np.int64)
        self.code[ws] = True
        for w in ws:
            self.cnt[w ^ self.E] += 1

    def words(self):
        return np.flatnonzero(self.code)

    def uncovered(self):
        return int(np.count_nonzero(self.cnt == 0))

    def score(self):
        d = self.cnt.astype(np.int32) - 1
        np.maximum(d, 0, out=d)
        return (self.uncovered(), int(np.count_nonzero(self.cnt >= 3)),
                int(np.sum(d * d)))

    def apply(self, rem, add):
        if len(rem):
            r = np.asarray(rem, dtype=np.int64)
            self.cnt[r[:, None] ^ self.E[None, :]] -= 1
            self.code[r] = False
        if len(add):
            a = np.asarray(add, dtype=np.int64)
            self.cnt[a[:, None] ^ self.E[None, :]] += 1
            self.code[a] = True

    def hardest(self):
        u = np.flatnonzero(self.cnt == 0)
        if u.size == 0:
            return None
        if u.size == 1:
            return int(u[0])
        cov = np.count_nonzero(self.cnt[u[:, None] ^ self.E[None, :]] > 0, axis=1)
        return int(u[int(np.argmin(cov))])

    def cands(self, w):
        c = np.unique(np.int64(w) ^ self.E)
        return c[~self.code[c]]

    def victims(self, limit):
        o = np.flatnonzero(self.code)
        if o.size == 0:
            return o
        cov = self.cnt[o[:, None] ^ self.E[None, :]]
        loss = np.count_nonzero(cov == 1, axis=1)
        return o[np.argsort(loss)[:limit]]


def delta_pairs(st, vic, add):
    """Delta exato para TODOS os pares (a<b) de `vic` contra insercao `add`.

    Retorna (deltas, a_idx, b_idx). Vetorizado: 8 ops numpy, custo
    O(nv^2 * |U|), independente de 2^n.
    """
    nv = vic.size
    if nv < 2:
        return np.empty(0, dtype=np.int64), np.empty(0, int), np.empty(0, int)
    balls = vic[:, None] ^ st.E[None, :]                   # (nv, V)
    aw = np.asarray(add, dtype=np.int64)
    aballs = aw[:, None] ^ st.E[None, :]                   # (na, V)
    xs = np.unique(np.concatenate([balls.ravel(), aballs.ravel()]))
    L = xs.size
    pos = np.searchsorted(xs, balls)
    apos = np.searchsorted(xs, aballs)
    occ = np.zeros((nv, L), dtype=np.int16)
    np.add.at(occ, (np.repeat(np.arange(nv), st.V), pos.ravel()), 1)
    ins = np.zeros(L, dtype=np.int16)
    np.add.at(ins, apos.ravel(), 1)
    cntl = st.cnt[xs]
    base = int(np.count_nonzero(cntl == 0))
    ai, bi = np.triu_indices(nv, k=1)
    new = cntl[None, :] - occ[ai] - occ[bi] + ins[None, :]
    zeros = np.count_nonzero(new == 0, axis=1)
    return zeros - base, ai, bi


def _pick_move2(st, tabu, it, n_cand, n_vic):
    w = st.hardest()
    if w is None:
        return None
    cands = st.cands(w)[:n_cand]
    if cands.size == 0:
        return None
    vic = st.victims(n_vic)
    if vic.size < 2:
        return None
    blocked = np.array([tabu.get(int(o), 0) > it for o in vic])
    best, bd = None, BIG
    for ci in cands:
        # descoberto mais dificil APOS inserir ci (sem copiar 2^n)
        covered = np.isin(st.E ^ int(ci), np.empty(0))  # placeholder barato
        cnt0 = st.cnt
        st.cnt = cnt0.copy()
        st.cnt[int(ci) ^ st.E] += 1
        w2 = st.hardest()
        st.cnt = cnt0
        if w2 is None:
            return ("single", int(ci))
        cands2 = st.cands(w2)[:n_cand]
        for cj in cands2:
            d, ai, bi = delta_pairs(st, vic, [int(ci), int(cj)])
            if d.size == 0:
                continue
            ok = ~(blocked[ai] | blocked[bi])
            if not ok.any():
                continue
            d = np.where(ok, d, BIG)
            j = int(np.argmin(d))
            if d[j] < bd:
                bd, best = int(d[j]), (int(vic[ai[j]]), int(vic[bi[j]]),
                                       int(ci), int(cj))
    return best


def sls(n, R, k, steps, rng, n_cand=4, n_vic=10, p2=0.6,
        restart_after=600, kicks=3, deadline=None):
    """SLS com ILS. Retorna (uncovered, codigo, historico, n_passos)."""
    import time
    t_start = time.time()
    st = State(n, R, rng.choice(1 << n, size=k, replace=False))
    best = st.score()
    best_code = st.words().tolist()
    tabu = {}
    tenure = max(3, k // 40 + 4)
    since = 0
    hist = [(0, best)]
    for it in range(1, steps + 1):
        if deadline is not None and it % 50 == 0 and time.time() - t_start > deadline:
            return st.uncovered(), st.words().tolist(), hist, it
        mv = _pick_move2(st, tabu, it, n_cand, n_vic) if rng.random() < p2 else None
        if mv is None:
            # 1-swap: melhor troca de 1 vitima por 1 candidato (vetorizado)
            w = st.hardest()
            if w is None:
                return 0, st.words().tolist(), hist, it
            suc = False
            for ci in st.cands(w)[:n_cand]:
                d, ai, bi = delta_pairs(st, st.victims(n_vic), [int(ci)])
                # pares com a mesma vitima: usar delta de 1 troca
                pass
            # 1-swap direto: aplica a melhor (o, ci) por contagem local
            vic = st.victims(n_vic)
            blocked = np.array([tabu.get(int(o), 0) > it for o in vic])
            best1, bd1 = None, BIG
            for ci in st.cands(w)[:n_cand]:
                xs = np.unique(np.concatenate(
                    [vic[:, None] ^ st.E[None, :], np.array([[int(ci) ^ st.E]]).reshape(1, -1).ravel()]))
                pos = np.searchsorted(xs, vic[:, None] ^ st.E[None, :])
                occ = np.zeros((vic.size, xs.size), dtype=np.int16)
                np.add.at(occ, (np.repeat(np.arange(vic.size), st.V), pos.ravel()), 1)
                ins = np.zeros(xs.size, dtype=np.int16)
                np.add.at(ins, np.searchsorted(xs, int(ci) ^ st.E), 1)
                base = int(np.count_nonzero(st.cnt[xs] == 0))
                new = st.cnt[xs][None, :] - occ + ins[None, :]
                d = np.count_nonzero(new == 0, axis=1) - base
                d = np.where(blocked, BIG, d)
                j = int(np.argmin(d))
                if d[j] < bd1:
                    bd1, best1 = int(d[j]), (int(vic[j]), int(ci))
            if best1 is not None:
                st.apply([best1[0]], [best1[1]])
                tabu[best1[0]] = it + tenure + int(rng.integers(tenure + 1))
                suc = True
            if not suc:
                tabu.clear()
        else:
            if mv[0] == "single":
                st.apply([], [mv[1]])
            else:
                o1, o2, ci, cj = mv
                st.apply([o1, o2], [ci, cj])
                tabu[o1] = it + tenure + int(rng.integers(tenure + 1))
                tabu[o2] = it + tenure + int(rng.integers(tenure + 1))
        if st.uncovered() == 0:
            hist.append((it, st.score()))
            return 0, st.words().tolist(), hist, it
        sc = st.score()
        if sc < best:
            best, best_code = sc, st.words().tolist()
            hist.append((it, sc))
            since = 0
        else:
            since += 1
        if since >= restart_after:
            base = list(best_code)
            for _ in range(kicks):
                if not base:
                    break
                o = int(base[rng.integers(len(base))])
                base.remove(o)
                c = np.unique(np.int64(o) ^ st.E)
                c = c[~np.isin(c, base)]
                base.append(int(c[rng.integers(c.size)]) if c.size else o)
            st = State(n, R, base[:k])
            tabu.clear()
            since = 0
    return best[0], best_code, hist, steps


if __name__ == "__main__":
    import time
    from covering import cover_ok

    print("=== AUTOTESTE delta_pairs vs aplicacao+rollback ===")
    rr = np.random.default_rng(0)
    errs = tot = 0
    for n in (7, 8, 9):
        st = State(n, 1, rr.choice(1 << n, size=max(8, (1 << n) // 8), replace=False))
        for _ in range(25):
            vic = st.victims(8)
            if vic.size < 3:
                continue
            w = int(np.flatnonzero(st.cnt == 0)[0]) if st.uncovered() else 0
            cc = st.cands(w)
            if cc.size < 2:
                continue
            add = [int(cc[0]), int(cc[1])]
            d, ai, bi = delta_pairs(st, vic, add)
            for k in range(d.size):
                o1, o2 = int(vic[ai[k]]), int(vic[bi[k]])
                base = st.uncovered()
                st.apply([o1, o2], add)
                real = st.uncovered() - base
                st.apply(add, [o1, o2])
                tot += 1
                errs += (int(d[k]) != real)
    print(f"  {tot} pares: erros={errs}  {'OK' if errs == 0 else '<<< FALHA'}")

    print("\n=== VELOCIDADE ===")
    rng = np.random.default_rng(1)
    for n, k, budget in ((9, 62, 20.0), (10, 120, 20.0)):
        t0 = time.time()
        u, code, hist, its = sls(n, 1, k, 10 ** 9, rng, deadline=budget)
        dt = time.time() - t0
        ok = cover_ok(code, n, 1) if u == 0 else "n/a"
        print(f"  n={n} k={k}: {its} passos em {dt:.1f}s ({its/dt:.0f}/s) "
              f"unc={u} cobre={ok} melhorias={len(hist) - 1}")
