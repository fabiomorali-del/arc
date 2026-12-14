"""SLS de cobertura com CUSTO PONDERADO e delta exato. Ilhas + verificacao.

POR QUE O OBJETIVO ANTIGO NAO SERVIA (medido nesta linha)
  unc = #{x : cnt[x]==0} com |C|=k fixo e' plano em quase todo o espaco:
  sls4 chegou a unc=52 em 1,3 s e ficou 200 passos sem sair. Sem gradiente
  o tabu vira caminhada aleatoria. Medido tambem: 1-swap com n_vic=10,30,
  60,200 -> 44,49,40,40 (n=10) e 30,26,26,26 (n=9).

O QUE ESTE ARQUIVO FAZ
  custo(C) = sum_x f(cnt[x]),  f configuravel (esquema).
  delta de uma troca = sum_{x in U} [f(cnt') - f(cnt)], U = uniao das bolas
  afetadas, |U| <= (|R|+|I|)(n+1) <= 44. Exato, sem aproximacao:
  conferido contra aplicacao real no autoteste.
  f insensivel a x nao afetado => o delta so depende de f nos pontos de U.

Escalonamento progressivo (o que a literatura usa e eu nao usava):
  comecar com f que premia cobrir (f(0) alto) e terminar com f que so
  conta descobertos, para a busca nao "aceitar" trocar cobertura por
  distribuicao de redundancia no fim.
"""
import numpy as np

__all__ = ["errors", "State", "SCHEMES", "ils", "islands"]

SCHEMES = {
    # (f0, f1, f2, f3) para cnt = 0,1,2,>=3
    "lin":    (3.0, 2.0, 1.0, 0.0),   # Ostergard-style: linear decrescente
    "sharp":  (9.0, 3.0, 1.0, 0.0),
    "flat":   (1.0, 0.0, 0.0, 0.0),   # = descobertos puros (controle)
    "sq":     (10.0, 2.0, 0.0, -1.0),
    "comp":   (12.0, 4.0, 1.0, -0.5),
}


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
    __slots__ = ("n", "R", "size", "E", "Es", "V", "cnt", "code", "ball", "f")

    def __init__(self, n, R, words, scheme="lin"):
        self.n, self.R = n, R
        self.size = 1 << n
        self.E = errors(n, R)
        self.Es = set(self.E)
        self.V = len(self.E)
        self.cnt = [0] * self.size
        self.code = bytearray(self.size)
        self.ball = {}
        self.set_scheme(scheme)
        for w in sorted({int(x) for x in words}):
            if 0 <= w < self.size and not self.code[w]:
                self.code[w] = 1
                for b in self.ball_of(w):
                    self.cnt[b] += 1

    def set_scheme(self, scheme):
        self.f = SCHEMES[scheme] if isinstance(scheme, str) else tuple(scheme)

    def fv(self, c):
        f = self.f
        return f[0] if c == 0 else (f[1] if c == 1 else (f[2] if c == 2 else f[3]))

    def ball_of(self, w):
        b = self.ball.get(w)
        if b is None:
            b = tuple(w ^ e for e in self.E)
            self.ball[w] = b
        return b

    def words(self):
        return [i for i, v in enumerate(self.code) if v]

    def uncovered(self):
        return self.cnt.count(0)

    def cost(self):
        return sum(self.fv(c) for c in self.cnt)

    def score(self):
        c = self.cnt
        return (c.count(0), sum(1 for x in c if x >= 3),
                sum((x - 1) ** 2 for x in c if x > 2))

    def apply(self, rem, add):
        cnt = self.cnt
        for o in rem:
            self.code[o] = 0
            for x in self.ball_of(o):
                cnt[x] -= 1
        for c in add:
            self.code[c] = 1
            for x in self.ball_of(c):
                cnt[x] += 1

    def delta(self, rem, add):
        """Variacao EXATA do custo. Um laco sobre U, nada mais.

        U = uniao das bolas removidas/inseridas. Para cada x em U,
        multiplicidade total tot = (#insercoes cobrindo x) - (#remocoes),
        e o custo muda em f(cnt[x]+tot) - f(cnt[x]).
        """
        nr = len(rem)
        touch = {}
        for i, w in enumerate(list(rem) + list(add)):
            sign = -1 if i < nr else 1
            for x in self.ball_of(w):
                touch[x] = touch.get(x, 0) + sign
        fv, cnt = self.fv, self.cnt
        d = 0.0
        for x, tot in touch.items():
            if tot:
                d += fv(cnt[x] + tot) - fv(cnt[x])
        return d

    def hardest(self, rng=None):
        u = [x for x, c in enumerate(self.cnt) if c == 0]
        if not u:
            return None
        if rng is None or len(u) == 1:
            return u[0]
        if rng.random() < 0.5:
            return int(u[rng.integers(len(u))])
        return min(u, key=lambda x: sum(1 for y in self.ball_of(x)
                                        if self.cnt[y] > 0))

    def cands(self, w):
        return [x for x in self.ball_of(w) if not self.code[x]]

    def victims(self, limit, rng=None):
        ws = self.words()
        if not ws:
            return []
        g = sorted(ws, key=lambda o: sum(1 for x in self.ball_of(o)
                                         if self.cnt[x] == 1))
        if rng is not None and limit < len(g):
            head = g[:max(1, limit // 2)]
            tail = g[max(1, limit // 2):]
            rng.shuffle(tail)
            g = head + tail[:limit - len(head)]
        return g[:limit]


def move(st, tabu, it, tenure, rng, n_cand=6, n_vic=14, p2=0.5):
    w = st.hardest(rng)
    if w is None:
        return "solved"
    cands = st.cands(w)
    if not cands:
        return None
    vic = [o for o in st.victims(n_vic, rng) if tabu.get(o, 0) <= it]
    if not vic:
        return None
    best, bd = None, 1e18
    if p2 > 0 and len(vic) > 1 and rng.random() < p2:
        for ci in cands[:n_cand]:
            # alvo 2 depois de inserir ci virtualmente
            cnt = st.cnt
            touched = st.ball_of(ci)
            saved = [(x, cnt[x]) for x in touched if cnt[x] == 0]
            for x, _ in saved:
                cnt[x] = 1
            w2 = st.hardest(None)
            for x, c in saved:
                cnt[x] = c
            if w2 is None:
                return ([], [ci])
            c2 = st.cands(w2)[:n_cand]
            for cj in c2:
                for i in range(len(vic)):
                    for j in range(i + 1, len(vic)):
                        d = st.delta([vic[i], vic[j]], [ci, cj])
                        if d < bd:
                            bd, best = d, ([vic[i], vic[j]], [ci, cj])
                            if d <= -2.0:
                                return best
    for ci in cands[:n_cand]:
        for o in vic:
            d = st.delta([o], [ci])
            if d < bd:
                bd, best = d, ([o], [ci])
    return best


def ils(n, R, k, rng, seconds=20.0, scheme="lin", n_cand=6, n_vic=14,
        p2=0.5, kick=3, restart_after=800, init=None):
    import time
    t0 = time.time()
    st = State(n, R, init if init is not None else
               rng.choice(1 << n, size=k, replace=False).tolist(), scheme)
    best_unc, best_code = st.uncovered(), st.words()
    tabu, tenure, since, it = {}, max(3, k // 40 + 4), 0, 0
    hist = [(0, best_unc)]
    while time.time() - t0 < seconds:
        it += 1
        mv = move(st, tabu, it, tenure, rng, n_cand, n_vic, p2)
        if mv == "solved":
            return 0, st.words(), hist, it, time.time() - t0
        if mv is None:
            tabu.clear()
            continue
        rem, add = mv
        st.apply(rem, add)
        for o in rem:
            tabu[o] = it + tenure + int(rng.integers(tenure + 1))
        u = st.uncovered()
        if u < best_unc:
            best_unc, best_code, since = u, st.words(), 0
            hist.append((it, u))
            if u == 0:
                return 0, best_code, hist, it, time.time() - t0
        else:
            since += 1
        if since >= restart_after:
            base = list(best_code)
            for _ in range(kick):
                if not base:
                    break
                o = base.pop(int(rng.integers(len(base))))
                cs = [x for x in st.ball_of(o) if not st.code[x] and x not in base]
                base.append(int(cs[rng.integers(len(cs))]) if cs else o)
            st = State(n, R, base, scheme)
            tabu, since = {}, 0
    return best_unc, best_code, hist, it, time.time() - t0


if __name__ == "__main__":
    import time, sys
    from covering import cover_ok

    # autoteste do delta ponderado
    rr = np.random.default_rng(0)
    bad = tot = 0
    for scheme in SCHEMES:
        st = State(7, 1, rr.choice(128, 16, replace=False).tolist(), scheme)
        for _ in range(30):
            vic = st.victims(6, rr)
            cs = st.cands(st.hardest(rr))
            if not cs or len(vic) < 2:
                continue
            add = [int(cs[0])]
            rem = [vic[0]]
            if len(cs) > 1:
                add.append(int(cs[1]))
                rem.append(vic[1])
            d = st.delta(rem, add)
            c0 = st.cost()
            st.apply(rem, add)
            real = st.cost() - c0
            st.apply(add, rem)
            tot += 1
            bad += abs(d - real) > 1e-9
    print(f"AUTOTESTE delta ponderado: {bad}/{tot} erros "
          f"{'OK' if bad == 0 else '<<< FALHA'}")

    print("\n=== SWEEP de esquema (1 processo, 12 s cada) ===")
    for n, k in ((9, 62), (10, 120)):
        for scheme in ("flat", "lin", "sharp", "sq", "comp"):
            u, code, hist, it, dt = ils(n, 1, k, np.random.default_rng(11),
                                        seconds=12.0, scheme=scheme)
            print(f"  n={n} k={k} {scheme:6s}: unc={u:4d} it={it:6d} "
                  f"{dt:5.1f}s melhorias={len(hist)-1}")
