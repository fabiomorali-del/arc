"""LNS por TRANSFORMADA COORDENADA (tecnica de Marosi 2608.19872, adaptada q=2).

DIFERENCA CRUCIAL PARA O DELTA DO SLS
  delta() avalia 6 candidatos que EU escolho por alvo. A transformada
  coordenada avalia TODAS as 2^n posicoes de uma vez, em O(n * 2^n):
  o passo passa a ser "otimize 1 palavra com as outras k-1 FIXAS",
  resolvido EXATAMENTE. E' vizinhanca grande de verdade.

DERIVACAO (binario, R=1)
  Fixe C\\{o}. Para posicao candidata c:
      cnt_c[x] = cnt[x] - [x in ball(o)] + [x in ball(c)]
  Seja d[x] = cnt[x] - [x in ball(o)]. Entao
      #cobertos(c) = #{x : d[x] > 0} + #{x in ball(c) : d[x] == 0}
  O 1o termo e' CONSTANTE em c. Maximizar equivale a maximizar
      G(c) = sum_{e in E} zero[c ^ e],   zero[x] = [d[x] == 0]
  que e' uma convolucao da bola, calculavel para TODO c de uma vez.
  Para R=1: G(c) = zero[c] + sum_i zero[c ^ (1<<i)]  -> n deslocamentos.
"""
import numpy as np

__all__ = ["LNS", "lns"]


class LNS:
    __slots__ = ("n", "R", "size", "E", "V", "cnt", "code", "ar")

    def __init__(self, n, R, words):
        if R != 1:
            raise ValueError("a derivacao acima e' para R=1")
        self.n, self.R = n, R
        self.size = 1 << n
        self.E = np.array([0] + [1 << i for i in range(n)], dtype=np.int64)
        self.V = len(self.E)
        self.cnt = np.zeros(self.size, dtype=np.int32)
        self.code = np.zeros(self.size, dtype=bool)
        self.ar = np.arange(self.size, dtype=np.int64)
        ws = np.asarray(sorted({int(w) for w in words}), dtype=np.int64)
        self.code[ws] = True
        for w in ws:
            self.cnt[w ^ self.E] += 1

    def uncovered(self):
        return int(np.count_nonzero(self.cnt == 0))

    def words(self):
        return np.flatnonzero(self.code).tolist()

    def ballsum(self, z):
        """z[c ^ e] somado sobre e in E, para todo c. n deslocamentos."""
        out = z.copy()
        for i in range(self.n):
            out += z[self.ar ^ (1 << i)]
        return out

    def without(self, o):
        d = self.cnt.copy()
        d[o ^ self.E] -= 1
        return d

    def trial(self, o, c):
        """#descobertos se o sair e c entrar (contagem exata, O(n))."""
        d = self.without(o)
        d[c ^ self.E] += 1
        return int(np.count_nonzero(d == 0))

    def best_position(self, o):
        """Melhor c para substituir o, EXATO sobre as 2^n posicoes."""
        d = self.without(o)
        zero = (d == 0).astype(np.int32)
        G = self.ballsum(zero)                  # pontos descobertos que c cobre
        G[o] = -1                               # nao devolver a mesma
        # empate: prefere cuja insercao nao cria redundancia excessiva
        best_c = int(np.argmax(G))
        return best_c, int(np.count_nonzero(d == 0)) - int(G[best_c])


def lns(n, R, k, rng, seconds=20.0, mode="best", kicks=3):
    import time
    t0 = time.time()
    st = LNS(n, R, rng.choice(1 << n, size=k, replace=False).tolist())
    best_unc, best_code = st.uncovered(), st.words()
    it = 0
    stale = 0
    while time.time() - t0 < seconds:
        it += 1
        ws = st.words()
        rng.shuffle(ws)
        moved = False
        for o in ws:
            cur = st.uncovered()
            c, pred = st.best_position(o)
            real = st.trial(o, c)
            if real < cur or (mode == "best" and real <= cur + 1):
                st.cnt[o ^ st.E] -= 1
                st.code[o] = False
                st.cnt[c ^ st.E] += 1
                st.code[c] = True
                moved = True
            if st.uncovered() == 0:
                return 0, st.words(), it, time.time() - t0
        u = st.uncovered()
        if u < best_unc:
            best_unc, best_code, stale = u, st.words(), 0
        else:
            stale += 1
        if stale >= 3:
            # reinicia do melhor com perturbacao
            st = LNS(n, R, best_code)
            for _ in range(kicks):
                ws = st.words()
                o = int(ws[rng.integers(len(ws))])
                c = int(rng.integers(st.size))
                if not st.code[c]:
                    st.cnt[o ^ st.E] -= 1
                    st.code[o] = False
                    st.cnt[c ^ st.E] += 1
                    st.code[c] = True
            stale = 0
    return best_unc, best_code, it, time.time() - t0


if __name__ == "__main__":
    import time
    from covering import cover_ok

    print("=== correcao: best_position vs forca bruta (2^n posicoes) ===")
    rr = np.random.default_rng(3)
    ok_all = True
    for n in (6, 7, 8):
        st = LNS(n, 1, rr.choice(1 << n, size=max(8, (1 << n) // 8),
                                 replace=False).tolist())
        for o in st.words()[:3]:
            c, pred = st.best_position(o)
            best = min((st.trial(o, cc), cc) for cc in range(st.size)
                       if not st.code[cc] or cc == o)
            same = (pred == best[0])
            ok_all &= same
            print(f"  n={n} o={o}: transformada unc={pred} (c={c}) | "
                  f"forca bruta unc={best[0]} (c={best[1]}) "
                  f"{'OK' if same else '<<< DIVERGE'}")
    print("RESULTADO:", "OK" if ok_all else "FALHA")

    print("\n=== desempenho ===")
    for n, k in ((9, 62), (10, 120)):
        for mode in ("first", "best"):
            u, code, it, dt = lns(n, 1, k, np.random.default_rng(1),
                                  seconds=25.0, mode=mode)
            print(f"  n={n} k={k} {mode:5s}: unc={u:3d} it={it:5d} {dt:5.1f}s "
                  f"cobre={cover_ok(code, n, 1) if u == 0 else 'n/a'}")
