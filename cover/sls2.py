"""Delta EXATO em O((|R|+|I|)(n+1)|E|) -- o que torna o loop evolutivo viavel.

HISTORICO (cada um medido, nao suposto):
  sls.py v1  objetivo = descobertos. Para |C|=k viavel vale 0 em TODOS os
             codigos de tamanho k -> sem gradiente. Empacou em 124/131
             contra UB 120 em n=10.
  sls.py v2  delta gain-loss, erro medio 3,0 e pior caso predito -4 real +4
             (medido em 40 pares, n=8). A busca PIORAVA (76 -> 143).
  sls.py v3  delta exato por rollback (erro 0,0, verificado em 40 pares):
             funciona, mas e' O(cands^2 * pares * 2^n) por passo. 2->2 com
             rollback estourou 560 s no teste n=9/10. Inutil para ilhas.
  este       delta exato sem rollback, restrito aos pontos afetados.

TEOREMA (o que permite o atalho):
  Para C' = C \\ R + I com |R|=|I|,
      cnt'[x] = cnt[x] - r[x] + i[x],  r[x]=#{o in R : x in ball(o)},
                                        i[x]=#{c in I : x in ball(c)}
  e r[x]=i[x]=0 fora de U = (U_o ball(o)) U (U_c ball(c)).
  Logo  U(C') - U(C) = #{x in U : cnt'[x]==0} - #{x in U : cnt[x]==0}.
  |U| <= (|R|+|I|)(n+1) <= 4(n+1) = 44 para n=10, em vez de 2^n = 1024.

Verificacao: delta() e testado contra aplicacao+rollback real no autoteste.
"""
import numpy as np

__all__ = ["errors", "State", "sls", "sls_islands"]


def errors(n, R=1):
    """Vetores de erro de peso <= R, como array int64."""
    from itertools import combinations
    out = {0}
    for w in range(1, R + 1):
        for pos in combinations(range(n), w):
            v = 0
            for p in pos:
                v |= 1 << p
            out.add(v)
    return np.array(sorted(out), dtype=np.int64)


class State:
    """Codigo de tamanho fixo k; cnt[x] = #palavras cobrindo x."""

    __slots__ = ("n", "R", "size", "E", "V", "k", "cnt", "code")

    def __init__(self, n, R, words):
        self.n, self.R = n, R
        self.size = 1 << n
        self.E = errors(n, R)
        self.V = len(self.E)
        self.cnt = np.zeros(self.size, dtype=np.int16)
        self.code = np.zeros(self.size, dtype=bool)
        ws = np.asarray(sorted(set(int(w) for w in words)), dtype=np.int64)
        self.k = len(ws)
        self.code[ws] = True
        for w in ws:
            self.cnt[w ^ self.E] += 1

    # ---- metricas ----
    def uncovered(self):
        return int(np.count_nonzero(self.cnt == 0))

    def over(self, t=3):
        return int(np.count_nonzero(self.cnt >= t))

    def score(self):
        d = self.cnt.astype(np.int32) - 1
        np.maximum(d, 0, out=d)
        return (self.uncovered(), self.over(3), int(np.sum(d * d)))

    # ---- delta exato restrito aos pontos afetados ----
    def _affected(self, rem, add):
        words = list(rem) + list(add)
        if not words:
            return np.empty(0, dtype=np.int64)
        return np.unique(np.concatenate([np.int64(w) ^ self.E for w in words]))

    def _bump(self, xs, words, sign):
        """cnt[xs] += sign * #palavras de `words` que cobrem x."""
        for w in words:
            hit = np.isin(xs ^ int(w), self.E)
            if hit.any():
                self.cnt[xs[hit]] += sign

    def delta(self, rem, add):
        """Variacao EXATA de descobertos ao trocar rem por add."""
        xs = self._affected(rem, add)
        if xs.size == 0:
            return 0
        before = int(np.count_nonzero(self.cnt[xs] == 0))
        self._bump(xs, rem, -1)
        self._bump(xs, add, +1)
        after = int(np.count_nonzero(self.cnt[xs] == 0))
        self._bump(xs, add, -1)
        self._bump(xs, rem, +1)
        return after - before

    def apply(self, rem, add):
        for o in rem:
            self.cnt[np.int64(o) ^ self.E] -= 1
            self.code[np.int64(o)] = False
        for c in add:
            self.cnt[np.int64(c) ^ self.E] += 1
            self.code[np.int64(c)] = True

    def hardest(self):
        """Descoberto com menor numero de vizinhos ja cobertos."""
        u = np.flatnonzero(self.cnt == 0)
        if u.size == 0:
            return None
        if u.size == 1:
            return int(u[0])
        cov = np.count_nonzero(self.cnt[u[:, None] ^ self.E[None, :]] > 0, axis=1)
        return int(u[int(np.argmin(cov))])

    def cands(self, w, limit=None):
        """Palavras de ball(w) que ainda nao estao no codigo."""
        c = np.unique(np.int64(w) ^ self.E)
        c = c[~self.code[c]]
        return c if limit is None else c[:limit]

    def victims(self, limit):
        """Palavras do codigo de MENOR perda (menos pontos unicos)."""
        o = np.flatnonzero(self.code)
        loss = np.array([np.count_nonzero(self.cnt[np.int64(x) ^ self.E] == 1)
                         for x in o])
        return o[np.argsort(loss)[:limit]]

    def copy_cnt(self):
        return self.cnt.copy()


def _move1(st, rng, tabu, it, tenure, n_cand, n_vic):
    """1-swap de tamanho k -> k."""
    w = st.hardest() if rng.random() < 0.5 else int(
        np.flatnonzero(st.cnt == 0)[rng.integers(int(np.count_nonzero(st.cnt == 0)))])
    cands = st.cands(w)
    if cands.size == 0:
        return False
    vic = st.victims(n_vic)
    best, bd = None, 1 << 20
    for ci in cands[:n_cand]:
        for o in vic:
            if tabu.get(int(o), 0) > it:
                continue
            d = st.delta([int(o)], [int(ci)])
            if d < bd:
                bd, best = d, (int(o), int(ci))
    if best is None:
        return False
    st.apply([best[0]], [best[1]])
    tabu[best[0]] = it + tenure + int(rng.integers(tenure + 1))
    return True


def _move2(st, rng, tabu, it, tenure, n_cand, n_vic):
    """2-swap 2->2 com tamanho preservado e delta exato (sem rollback)."""
    w = st.hardest()
    if w is None:
        return False
    cands = st.cands(w)
    if cands.size == 0:
        return False
    vic = st.victims(n_vic)
    if vic.size < 2:
        return False
    best, bd = None, 1 << 20
    for ci in cands[:n_cand]:
        cnt0 = st.cnt.copy()
        st.cnt[np.int64(ci) ^ st.E] += 1
        w2 = st.hardest()
        st.cnt = cnt0
        if w2 is None:
            st.apply([], [int(ci)])
            return True
        cands2 = st.cands(w2)
        for cj in cands2[:n_cand]:
            for a in range(vic.size):
                if tabu.get(int(vic[a]), 0) > it:
                    continue
                for b in range(a + 1, vic.size):
                    if tabu.get(int(vic[b]), 0) > it:
                        continue
                    o1, o2 = int(vic[a]), int(vic[b])
                    d = st.delta([o1, o2], [int(ci), int(cj)])
                    if d < bd:
                        bd, best = d, (o1, o2, int(ci), int(cj))
    if best is None:
        return False
    o1, o2, ci, cj = best
    st.apply([o1, o2], [ci, cj])
    tabu[o1] = it + tenure + int(rng.integers(tenure + 1))
    tabu[o2] = it + tenure + int(rng.integers(tenure + 1))
    return True


def sls(n, R, k, steps, rng, tense=1.0, n_cand=4, n_vic=8, p2=0.5,
        restart_after=400, kicks=3):
    """SLS com ILS. Devolve (melhor_uncovered, melhor_codigo, historico)."""
    size = 1 << n
    w0 = rng.choice(size, size=k, replace=False)
    st = State(n, R, w0)
    best, best_code = st.score(), sorted(int(x) for x in w0)
    tabu = {}
    tenure = max(3, int(k // 40 * tense) + 4)
    since = 0
    hist = []
    for it in range(1, steps + 1):
        if rng.random() < p2:
            ok = _move2(st, rng, tabu, it, tenure, n_cand, n_vic)
        else:
            ok = _move1(st, rng, tabu, it, tenure, n_cand, n_vic)
        if not ok:
            tabu.clear()
        if st.uncovered() == 0:
            return 0, sorted(int(x) for x in np.flatnonzero(st.code)), hist
        sc = st.score()
        if sc < best:
            best, best_code = sc, sorted(int(x) for x in np.flatnonzero(st.code))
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
    return best[0], best_code, hist


if __name__ == "__main__":
    import time
    from covering import cover_ok

    # AUTOTESTE do delta contra rollback real: precisa ser 0 erros.
    print("=== AUTOTESTE delta() vs aplicacao+rollback ===")
    rr = np.random.default_rng(0)
    st = State(8, 1, rr.choice(256, 32, replace=False))
    errs = 0
    worst = 0
    for _ in range(60):
        o = int(np.flatnonzero(st.code)[rr.integers(32)])
        w = int(np.flatnonzero(st.cnt == 0)[0])
        ci = int(np.unique(np.int64(w) ^ st.E)[0])
        if st.code[ci]:
            continue
        d = st.delta([o], [ci])
        b = st.uncovered()
        st.apply([o], [ci])
        r = st.uncovered() - b
        st.apply([ci], [o])
        errs += (d != r)
        worst = max(worst, abs(d - r))
    print(f"  erros={errs}/60  pior |delta - real|={worst}  "
          f"{'OK' if errs == 0 else '<<< FALHA'}")

    # 2->2 tambem
    errs2 = 0
    for _ in range(40):
        oc = np.flatnonzero(st.code)
        rr.shuffle(oc)
        o1, o2 = int(oc[0]), int(oc[1])
        w = int(np.flatnonzero(st.cnt == 0)[0])
        cc = np.unique(np.int64(w) ^ st.E)
        cc = cc[~st.code[cc]]
        if cc.size < 2:
            continue
        d = st.delta([o1, o2], [int(cc[0]), int(cc[1])])
        b = st.uncovered()
        st.apply([o1, o2], [int(cc[0]), int(cc[1])])
        r = st.uncovered() - b
        st.apply([int(cc[0]), int(cc[1])], [o1, o2])
        errs2 += (d != r)
    print(f"  2->2: erros={errs2}/40  {'OK' if errs2 == 0 else '<<< FALHA'}")

    print("\n=== VELOCIDADE ===")
    rng = np.random.default_rng(1)
    for n, k in ((9, 62), (10, 120)):
        t0 = time.time()
        u, code, hist = sls(n, 1, k, 300, rng)
        dt = time.time() - t0
        print(f"  n={n} k={k}: 300 passos em {dt:.2f}s "
              f"({300/dt:.0f} passos/s) unc={u} cobre={cover_ok(code, n, 1) if u == 0 else 'n/a'}")
