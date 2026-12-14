"""RUIN & REBUILD: o LNS documentado (Marosi 2608.19872 §5.2), em q=2.

O QUE EU ERRAVA
  Meu lns.py trocava UMA palavra por vez (substituicao 1->1). O algoritmo
  publicado APAGA UM CONJUNTO de palavras (as de menor perda l + aleatorias)
  e RECONSTROI gulosamente, colocando cada palavra no maximizador de
      g(x) = #{palavras descobertas que uma palavra em x cobriria}
  que e' exatamente a minha ballsum. Depois repete em M-1.

  Diferenca de forca: uma reconstrucao de m palavras explora composicoes de
  m mudancas simultaneas, nao uma por vez. E' o que escapa do otimo local
  estrito que medi em hybrid.py (124 nao descia).

MAPAS EXATOS (Proposition 4 deles, caso q=2, R=1)
  g(x) = sum_{e in E} descoberto[x ^ e]     -> ballsum
  l(c) = sum_{e in E} [cnt[x^e] == 1]       -> ballsum de "pontos unicos"
  Ambos custam n deslocamentos de 2^n. Nada de aproximacao.
"""
import json
import sys
import time

import numpy as np

__all__ = ["Maps", "ruin_rebuild", "solve"]


class Maps:
    __slots__ = ("n", "size", "E", "cnt", "code", "ar")

    def __init__(self, n, words, size=None):
        self.n = n
        self.size = 1 << n
        self.E = np.array([0] + [1 << i for i in range(n)], dtype=np.int64)
        self.cnt = np.zeros(self.size, dtype=np.int32)
        self.code = np.zeros(self.size, dtype=bool)
        self.ar = np.arange(self.size, dtype=np.int64)
        ws = np.asarray(sorted({int(w) for w in words}), dtype=np.int64)
        self.code[ws] = True
        # np.add.at e' obrigatorio aqui: indices da bola podem repetir
        # (w ^ 0 == w) e fancy-index += SOBRESCREVE, nao soma -- foi o bug
        # que fez cnt=1 onde a recontagem dizia 2, em n=6 real.
        np.add.at(self.cnt, ws[:, None] ^ self.E[None, :], 1)

    # ---- estado ----
    def uncovered(self):
        return int(np.count_nonzero(self.cnt == 0))

    def words(self):
        return np.flatnonzero(self.code).tolist()

    def add(self, w):
        w = int(w)
        if self.code[w]:
            raise RuntimeError(f"add() de palavra ja presente: {w}")
        self.cnt[w ^ self.E] += 1
        self.code[w] = True

    def remove(self, w):
        w = int(w)
        if not self.code[w]:
            raise RuntimeError(f"remove() de palavra ausente: {w}")
        self.cnt[w ^ self.E] -= 1
        self.code[w] = False

    def check(self):
        """Recontagem independente em Python puro: cnt tem que bater com code."""
        ref = [0] * self.size
        E = [int(e) for e in self.E]
        for w in np.flatnonzero(self.code).tolist():
            for e in E:
                ref[int(w) ^ e] += 1
        return sum(1 for a, b in zip(ref, self.cnt.tolist()) if a != b)

    # ---- mapas exatos ----
    def _ballsum(self, z):
        out = z.copy()
        for i in range(self.n):
            out += z[self.ar ^ (1 << i)]
        return out

    def g(self):
        """g(x) = #descobertos que uma palavra em x cobriria."""
        return self._ballsum((self.cnt == 0).astype(np.int32))

    def ell(self):
        """ell(c) = #pontos que so a palavra c cobre (= perda ao remover)."""
        return self._ballsum((self.cnt == 1).astype(np.int32))


def ruin_rebuild(n, R, k, rng, seconds=60.0, m_ruin=None, rand_frac=0.4,
                 verbose=False):
    """LNS por destruicao/reconstrucao com REALOCACAO (nao reconstrucao de zero).

    MEDIDO (por que nao reconstruir de zero): guloso puro em n=6 precisa de
    16 palavras (otimo 12) e em n=7 precisa de 22 (otimo 16). Reconstrucao
    gulosa e' ESTRITAMENTE pior que o otimo, entao ela so serve como
    reparador dentro de um codigo que ja e' bom -- nunca como construtor.
    Aqui: remove m palavras, depois REALOCA cada uma no maximizador de g,
    mantendo as k-m restantes intactas.
    """
    assert R == 1
    if m_ruin is None:
        m_ruin = max(3, k // 16)
    mp = Maps(n, rng.choice(1 << n, size=k, replace=False).tolist())
    best_unc, best_code = mp.uncovered(), mp.words()
    hist = [(0.0, best_unc)]
    t0 = time.time()
    it = 0
    while time.time() - t0 < seconds:
        it += 1
        kk = len(mp.words())
        m = min(m_ruin, kk - 1)
        if m < 1:
            break
        ell = mp.ell()
        ws = np.array(mp.words(), dtype=np.int64)
        order = np.argsort(ell[ws])
        n_rand = max(1, int(round(m * rand_frac)))
        n_low = max(0, m - n_rand)
        chosen = list(ws[order[:n_low]])
        rest = list(ws[order[n_low:]])
        if rest and n_rand:
            rng.shuffle(rest)
            chosen += rest[:n_rand]
        # guarda o estado antes de destruir
        before = (mp.cnt.copy(), mp.code.copy(), list(mp.words()))
        for w in chosen:
            mp.remove(int(w))
        for _ in range(len(chosen)):
            gv = mp.g()
            gv[mp.code] = -1
            top = int(gv.max())
            if top <= 0:
                free = np.flatnonzero(~mp.code)
                if free.size == 0:
                    break
                mp.add(int(free[rng.integers(free.size)]))
                continue
            cand = np.flatnonzero(gv == top)
            mp.add(int(cand[rng.integers(cand.size)]))
        u = mp.uncovered()
        if u < best_unc:
            best_unc, best_code = u, mp.words()
            hist.append((time.time() - t0, best_unc))
            if u == 0:
                return 0, best_code, it, hist
        elif u > best_unc:
            # restaura: a destruicao nao compensou
            mp.cnt[:], mp.code[:] = before[0], before[1]
    return best_unc, best_code, it, hist


def solve(n, k, seconds, seed=0, verbose=True):
    from covering import cover_ok
    rng = np.random.default_rng(seed)
    unc, code, it, hist = ruin_rebuild(n, 1, k, rng, seconds=seconds,
                                       verbose=verbose)
    ok = cover_ok(code, n, 1) if unc == 0 else False
    if verbose:
        print(f"  n={n} k={k} seed={seed}: unc={unc} it={it} "
              f"cobre={ok} melhorias={len(hist)-1}")
        if len(hist) > 1:
            print("    trajetoria:", [(round(t), u) for t, u in hist[:12]])
    return unc, code, ok, it, hist


if __name__ == "__main__":
    print("=== controle: celulas com otimo conhecido ===")
    for n, k in ((6, 12), (7, 16), (8, 32)):
        solve(n, k, 15.0, seed=1)

    print("\n=== alvos ===")
    for n, k in ((9, 62), (10, 120), (10, 124), (11, 192)):
        solve(n, k, 60.0, seed=1)
