"""Movimento EXATO em microssegundos: Python puro, conjuntos de (n+1) elementos.

POR QUE NAO NUMPY AQUI (medido)
  sls3: delta exato vetorizado, 8-10 passos/s. O custo nao era o delta:
  era overhead de chamada (np.add.at, searchsorted, triu_indices) sobre
  arrays de 44 elementos. numpy ganha em 2^n, perde em n+1.

IDENTIDADES (exatas, nao aproximacoes)
  A = ball(o), B = ball(c), |A|=|B|=V.
  1-swap:  delta = #{x in B\\A : cnt[x]==0} - #{x in A\\B : cnt[x]==1}
  2-swap:  delta = #{x in (B1|B2)\\(A1|A2) : cnt[x]==0}
                 - #{x in (A1|A2)\\(B1|B2) : cnt[x]==r[x]}  (r = multiplicidade)
  Ambas conferidas contra aplicacao+rollback real no autoteste.
"""
import numpy as np

__all__ = ["errors", "State", "sls", "test_delta"]


def errors(n, R=1):
    from itertools import combinations
    out = {0}
    for w in range(1, R + 1):
        for pos in combinations(range(n), w):
            v = 0
            for p in pos:
                v |= 1 << p
            out.add(v)
    return tuple(sorted(out))


class State:
    """cnt[x] = #palavras do codigo que cobrem x. Tamanho fixo."""

    __slots__ = ("n", "R", "size", "E", "V", "cnt", "code", "ball")

    def __init__(self, n, R, words):
        self.n, self.R = n, R
        self.size = 1 << n
        self.E = errors(n, R)
        self.V = len(self.E)
        self.cnt = np.zeros(self.size, dtype=np.int16)
        self.code = np.zeros(self.size, dtype=bool)
        self.ball = {}          # cache de ball[w] como frozenset
        ws = sorted({int(w) for w in words if 0 <= int(w) < self.size})
        for w in ws:
            self.code[w] = True
            for e in self.E:
                self.cnt[w ^ e] += 1

    def ball_of(self, w):
        b = self.ball.get(w)
        if b is None:
            b = frozenset(int(w) ^ e for e in self.E)
            self.ball[w] = b
        return b

    def words(self):
        return np.flatnonzero(self.code).tolist()

    def uncovered(self):
        return int(np.count_nonzero(self.cnt == 0))

    def score(self):
        c = self.cnt
        return (int(np.count_nonzero(c == 0)), int(np.count_nonzero(c >= 3)),
                int(np.sum((np.maximum(c.astype(np.int32) - 1, 0)) ** 2)))

    def apply(self, rem, add):
        E = self.E
        for o in rem:
            self.code[o] = False
            for e in E:
                self.cnt[o ^ e] -= 1
        for c in add:
            self.code[c] = True
            for e in E:
                self.cnt[c ^ e] += 1

    def delta1(self, o, c):
        A, B, cnt = self.ball_of(o), self.ball_of(c), self.cnt
        gain = sum(1 for x in B - A if cnt[x] == 0)
        loss = sum(1 for x in A - B if cnt[x] == 1)
        return loss - gain

    def delta2(self, o1, o2, c1, c2):
        A1, A2 = self.ball_of(o1), self.ball_of(o2)
        B1, B2 = self.ball_of(c1), self.ball_of(c2)
        A, B, cnt = A1 | A2, B1 | B2, self.cnt
        gain = sum(1 for x in B - A if cnt[x] == 0)
        loss = 0
        for x in A - B:
            r = (x in A1) + (x in A2)
            if cnt[x] == r:
                loss += 1
        return loss - gain

    def hardest(self):
        u = np.flatnonzero(self.cnt == 0)
        if u.size == 0:
            return None
        if u.size == 1:
            return int(u[0])
        cov = np.count_nonzero(self.cnt[u[:, None] ^ np.array(self.E)[None, :]] > 0,
                               axis=1)
        return int(u[int(np.argmin(cov))])

    def cands(self, w):
        out = [x for x in range(self.size) if not self.code[x]
               and (x ^ w) in self.E_set]
        return out

    @property
    def E_set(self):
        s = getattr(self, "_Es", None)
        if s is None:
            s = set(self.E)
            object.__setattr__(self, "_Es", s) if False else None
            self.__dict__["_Es"] = s
        return s

    def victims(self, limit):
        E, cnt = self.E, self.cnt
        ws = np.flatnonzero(self.code)
        if ws.size == 0:
            return []
        cov = cnt[ws[:, None] ^ np.array(E)[None, :]]
        loss = np.count_nonzero(cov == 1, axis=1)
        idx = np.argsort(loss)[:limit]
        return [int(ws[i]) for i in idx]


def plan(st, tabu, it, n_cand=5, n_vic=10, use2=True):
    """Escolhe (rem, add) de menor delta. Retorna None se nada livre."""
    w = st.hardest()
    if w is None:
        return None
    cands = [c for c in st.ball_of(w) if not st.code[c]]
    if not cands:
        return None
    vic = [o for o in st.victims(n_vic) if tabu.get(o, 0) <= it]
    if not vic:
        return None
    best, bd = None, 1 << 30
    if use2 and len(vic) >= 2:
        for ci in cands[:n_cand]:
            # segundo alvo: descoberto mais dificil depois de inserir ci
            bi = st.ball_of(ci)
            saved = []
            for x in bi:
                if st.cnt[x] == 0:
                    saved.append(x)
                    st.cnt[x] = 1
            w2 = st.hardest()
            for x in saved:
                st.cnt[x] = 0
            cands2 = [c for c in st.ball_of(w2) if not st.code[c]] if w2 is not None else []
            for cj in cands2[:n_cand]:
                for i in range(len(vic)):
                    for j in range(i + 1, len(vic)):
                        d = st.delta2(vic[i], vic[j], ci, cj)
                        if d < bd:
                            bd, best = d, ([vic[i], vic[j]], [ci, cj])
                            if d <= -2:
                                return best
    for ci in cands[:n_cand]:
        for o in vic:
            d = st.delta1(o, ci)
            if d < bd:
                bd, best = d, ([o], [ci])
    return best


def sls(n, R, k, rng, seconds=30.0, n_cand=5, n_vic=10, use2=True,
        restart_after=500, kicks=3):
    import time
    t0 = time.time()
    st = State(n, R, rng.choice(1 << n, size=k, replace=False).tolist())
    best, best_code = st.score(), st.words()
    tabu, tenure, since, steps = {}, max(3, k // 40 + 4), 0, 0
    hist = [(0, best)]
    while time.time() - t0 < seconds:
        steps += 1
        mv = plan(st, tabu, steps, n_cand, n_vic, use2)
        if mv is None:
            tabu.clear()
            continue
        rem, add = mv
        st.apply(rem, add)
        for o in rem:
            tabu[o] = steps + tenure + int(rng.integers(tenure + 1))
        if st.uncovered() == 0:
            hist.append((steps, st.score()))
            return 0, st.words(), hist, steps, time.time() - t0
        sc = st.score()
        if sc < best:
            best, best_code, since = sc, st.words(), 0
            hist.append((steps, sc))
        else:
            since += 1
        if since >= restart_after:
            base = list(best_code)
            for _ in range(kicks):
                if not base:
                    break
                o = base.pop(int(rng.integers(len(base))))
                cs = [c for c in base if False] or [
                    x for x in (o ^ e for e in st.E) if not st.code[x] and x not in base]
                base.append(int(cs[rng.integers(len(cs))]) if cs else o)
            st = State(n, R, base)
            best, tabu, since = st.score(), {}, 0
    return best[0], best_code, hist, steps, time.time() - t0


def test_delta(n=8, k=32, trials=120, seed=0):
    """Autoteste: plan() previsto vs aplicacao+rollback real."""
    rr = np.random.default_rng(seed)
    st = State(n, 1, rr.choice(1 << n, size=k, replace=False).tolist())
    errs = 0
    for _ in range(trials):
        mv = plan(st, {}, 0, n_cand=3, n_vic=6, use2=True)
        if mv is None:
            break
        rem, add = mv
        pred = st.delta2(*rem, *add) if len(rem) == 2 else st.delta1(rem[0], add[0])
        b = st.uncovered()
        st.apply(rem, add)
        real = st.uncovered() - b
        st.apply(add, rem)
        if pred != real:
            errs += 1
    return errs, trials


if __name__ == "__main__":
    import time
    from covering import cover_ok
    e, t = test_delta()
    print(f"AUTOTESTE delta: {e}/{t} erros  {'OK' if e == 0 else '<<< FALHA'}")
    rng = np.random.default_rng(1)
    for n, k in ((9, 62), (10, 120)):
        u, code, hist, steps, dt = sls(n, 1, k, rng, seconds=20.0)
        ok = cover_ok(code, n, 1) if u == 0 else "n/a"
        print(f"n={n} k={k}: {steps} passos em {dt:.1f}s ({steps/dt:.0f}/s) "
              f"unc={u} cobre={ok} melhorias={len(hist)-1}")
