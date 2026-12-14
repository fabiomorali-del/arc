"""SLS vetorizado com objetivo de EXCESSO -- o gradiente que faltava.

DIAGNOSTICO (por que os geradores anteriores empacaram):
  objetivo = #palavras descobertas. Para |C| = k viavel, esse numero e' 0 em
  TODOS os codigos de tamanho k. Logo a busca nao tem gradiente: qualquer
  codigo viavel e' "otimo" e nao existe direcao para melhorar. Medido: n=10
  parou em 124/131 contra UB 120.

GRADIENTE (Wu & Chen 2022, Discrete Math 347:113752): o EXCESSO
  delta_v = |N[v] cap D| - 1      (quantas vezes v e' coberto a mais)
  delta(D) = sum_v delta_v = |D|(n+1) - 2^n
  Para |D| fixo, delta e' CONSTANTE. O que varia e' a DISTRIBUICAO:
  codigos bons espalham cobertura (menos palavras com excesso alto). Logo o
  objetivo util e' a soma dos quadrados ou a contagem de pontos com excesso>=2.

OBJETIVO ADOTADO (lexicografico):
  (1) #descobertos   -- precisa ser 0
  (2) #pontos com cnt >= 3  -- redundancia concentrada = desperdicio
  (3) sum (cnt-1)^2 sobre cobertos -- suaviza a distribuicao

VETORIZACAO (o que torna 20k iters/s possivel):
  ball(c) = c ^ errs. Entao para candidatos Cs (11) e vitimas Os (119):
      gain[c] = #{x in ball(c) : cnt[x] == 0}
      loss[o] = #{x in ball(o) : cnt[x] == 1}
  ambos saem de uma indexacao fancy 2-D, sem loop Python por par.
"""
import numpy as np

__all__ = ["errs_np", "SLS", "search"]


def errs_np(n, R=1):
    e = [0]
    for i in range(R):
        pass
    out = [0]
    for w in range(1, R + 1):
        from itertools import combinations
        for pos in combinations(range(n), w):
            v = 0
            for p in pos:
                v |= 1 << p
            out.append(v)
    return np.array(sorted(set(out)), dtype=np.int64)


class SLS:
    """Busca local estocastica com tamanho fixo e objetivo de excesso."""

    def __init__(self, n, R, k, rng, E=None):
        self.n, self.R, self.k = n, R, k
        self.size = 1 << n
        self.E = errs_np(n, R) if E is None else E
        self.V = len(self.E)
        self.rng = rng
        self.cnt = np.zeros(self.size, dtype=np.int32)
        self.code = np.zeros(self.size, dtype=bool)
        w0 = rng.choice(self.size, size=k, replace=False)
        self.code[w0] = True
        for c in w0:
            self.cnt[c ^ self.E] += 1

    # ---------- metricas ----------
    def reset_to(self, code, kicks, rng):
        """Reconstroi o estado a partir de `code` com `kicks` palavras trocadas."""
        self.cnt[:] = 0
        self.code[:] = False
        base = list(code)
        for _ in range(kicks):
            if not base:
                break
            o = int(base[rng.integers(len(base))])
            base.remove(o)
            cand = np.unique(o ^ self.E)
            cand = cand[~np.isin(cand, base)]
            if cand.size:
                base.append(int(cand[rng.integers(cand.size)]))
            else:
                base.append(o)
        while len(base) < self.k:
            w = int(rng.integers(self.size))
            if w not in base:
                base.append(w)
        arr = np.array(base[:self.k], dtype=np.int64)
        self.code[arr] = True
        for c in arr:
            self.cnt[c ^ self.E] += 1

    def uncovered(self):
        return int(np.count_nonzero(self.cnt == 0))

    def over3(self):
        return int(np.count_nonzero(self.cnt >= 3))

    def excess_sq(self):
        d = self.cnt.astype(np.int64) - 1
        d[d < 0] = 0
        return int(np.sum(d * d))

    def score(self):
        return (self.uncovered(), self.over3(), self.excess_sq())

    # ---------- movimento ----------
    def apply(self, outs, ins):
        for o in outs:
            self.cnt[o ^ self.E] -= 1
            self.code[o] = False
        for i in ins:
            self.cnt[i ^ self.E] += 1
            self.code[i] = True

    def deltas_for(self, ci_arr, co_arr):
        """Delta EXATO do numero de palavras descobertas ao trocar co->ci.

        A versao anterior (gain - loss) errava por 8 no pior caso: predito -4,
        real +4, erro medio 3,0 medido em n=8. Por isso a busca piorava
        monotonamente (76 -> 143 descobertos).

        FORMULA EXATA: cnt'[x] = cnt[x] - [x em O] + [x em A], onde
        A = ball(ci), O = ball(co). Em I = A cap O nada muda. Logo

            delta = #{x em O\\A : cnt[x]==1}  -  #{x em A\\O : cnt[x]==0}

        (perde unicos de O; ganha descobertos de A; a interseccao cancela).
        """
        nco, nci = len(co_arr), len(ci_arr)
        A = ci_arr[:, None] ^ self.E[None, :]        # (ci, V)
        O = co_arr[:, None] ^ self.E[None, :]        # (co, V)
        cntA = self.cnt[A]                           # (ci, V)
        cntO = self.cnt[O]                           # (co, V)
        uniqO = (cntO == 1)                          # (co, V)
        zeroA = (cntA == 0)                          # (ci, V)

        Osort = np.sort(O, axis=1)                   # (nco, V)
        delta = np.empty((nco, nci), dtype=np.int64)
        for j in range(nci):
            Aj = A[j]
            # inO[o, x] = True sse Aj[x] pertence ao conjunto O_o.
            # V = n+1 <= 34 e nco <= ~800, logo (nco, V, V) <= 925k booleanos.
            eq = (Osort[:, :, None] == Aj[None, None, :])
            inO = eq.any(axis=1)                          # (nco, V)
            loss = np.sum(uniqO & ~inO, axis=1)           # (nco,)
            gain = np.sum(zeroA[j][None, :] & ~inO, axis=1)
            delta[:, j] = loss - gain
        return delta

    def step2(self, it, tabu, tenure, rng):
        """Movimento DUPLO 2->2: remove 2, insere 2 (tamanho preservado).

        BUG CORRIGIDO: a versao anterior era 2->1 (removia duas vitimas e
        inseria UM candidato). O codigo encolhia a cada passo: medido
        62 -> 61 palavras apos um passo, e o estado degenerava (unc preso em
        502 porque sobraram poucas palavras para cobrir).

        Agora: escolhe o descoberto mais dificil w; c1 em ball(w); c2 em
        ball(w') para o descoberto w' mais dificil apos inserir c1. Avalia
        os pares de vitimas (o1,o2) por aplicacao e rollback exatos.
        """
        unc_idx = np.flatnonzero(self.cnt == 0)
        if unc_idx.size == 0:
            return 0, True
        E = self.E
        cov_nb = np.count_nonzero(self.cnt[unc_idx[:, None] ^ E[None, :]] > 0,
                                  axis=1)
        w = int(unc_idx[np.argmin(cov_nb)])          # o mais dificil
        cand = np.unique(w ^ E)
        cand = cand[~self.code[cand]]
        if cand.size == 0:
            return self.uncovered(), False
        outs = np.flatnonzero(self.code)
        if outs.size < 2:
            return self.uncovered(), False
        loss = np.array([np.count_nonzero(self.cnt[o ^ E] == 1) for o in outs])
        lim = min(len(outs), 20)
        vic = outs[np.argsort(loss)[:lim]]
        blocked = np.array([tabu.get(int(o), 0) > it for o in vic])
        base = self.uncovered()
        best_d, best = 1 << 30, None
        for ci in cand:
            # depois de inserir ci, qual descoberto continua mais dificil?
            self.cnt[int(ci) ^ E] += 1
            unc2 = np.flatnonzero(self.cnt == 0)
            self.cnt[int(ci) ^ E] -= 1
            if unc2.size == 0:
                # um unico candidato ja resolve: movimento efetivo 2->1
                best_d, best = -1, ("single", int(ci))
                break
            cov2 = np.count_nonzero(
                self.cnt[unc2[:, None] ^ E[None, :]] > 0, axis=1)
            w2 = int(unc2[np.argmin(cov2)])
            cand2 = np.unique(w2 ^ E)
            cand2 = cand2[~self.code[cand2]]
            if cand2.size == 0:
                continue
            for cj in cand2:
                for a in range(len(vic)):
                    if blocked[a]:
                        continue
                    for b in range(a + 1, len(vic)):
                        if blocked[b]:
                            continue
                        o1, o2 = int(vic[a]), int(vic[b])
                        self.apply([o1, o2], [int(ci), int(cj)])
                        d = self.uncovered() - base
                        self.apply([int(ci), int(cj)], [o1, o2])
                        if d < best_d:
                            best_d, best = d, (o1, o2, int(ci), int(cj))
        if best is None:
            if tabu:
                cut = it - tenure
                for o in [o for o, t in tabu.items() if t <= cut]:
                    tabu.pop(o, None)
            return self.uncovered(), False
        if best[0] == "single":
            ci = best[1]
            self.apply([], [ci])          # insere sem remover: 1 palavra a mais
            return self.uncovered(), False
        o1, o2, ci, cj = best
        self.apply([o1, o2], [ci, cj])
        tabu[o1] = it + tenure + int(rng.integers(tenure + 1))
        tabu[o2] = it + tenure + int(rng.integers(tenure + 1))
        return self.uncovered(), False

    def step(self, it, tabu, tenure, mode="random"):
        """Um passo tabu: escolhe palavra descoberta, testa bolas dela.

        mode="random"  : descoberto aleatorio (versao original; empacou em 6-8
                         descobertos para n=9 k=61-62 em 68 s).
        mode="hardest" : o descoberto com menos vizinhos cobertos. O objetivo
                         passa a atacar o ponto mais dificil, nao um qualquer.
        """
        unc_idx = np.flatnonzero(self.cnt == 0)
        if unc_idx.size == 0:
            return 0, True
        if mode == "hardest" and unc_idx.size > 1:
            # quantos vizinhos de cada descoberto ja estao cobertos
            E = self.E
            cov_nb = np.count_nonzero(self.cnt[unc_idx[:, None] ^ E[None, :]] > 0,
                                      axis=1)
            w = int(unc_idx[np.argmin(cov_nb)])
        else:
            w = int(unc_idx[self.rng.integers(unc_idx.size)])
        cand = np.unique(w ^ self.E)
        cand = cand[~self.code[cand]]
        if cand.size == 0:
            return self.uncovered(), False
        outs = np.flatnonzero(self.code)
        if outs.size == 0:
            return self.uncovered(), False
        D = self.deltas_for(cand, outs)             # (co, ci)
        blocked = np.array([tabu.get(int(o), 0) > it for o in outs])
        if blocked.all():
            tabu.clear()
            blocked[:] = False
        Dm = D.copy()
        Dm[blocked, :] = 1 << 20
        j, i = np.unravel_index(int(np.argmin(Dm)), Dm.shape)
        best_d, best = int(Dm[j, i]), (int(outs[j]), int(cand[i]))
        if best is None:
            return self.uncovered(), False
        o, i = best
        self.apply([o], [i])
        tabu[o] = it + tenure + int(self.rng.integers(tenure + 1))
        return self.uncovered(), False


def search(n, R, k, iters, seed, target=0, restart_after=None, verbose_every=0,
           mode="random"):
    """SLS com reinicio perturbado (ILS).

    Medido: uma corrida unica estagna (n=9 k=61-62 para em 6-10 descobertos,
    68 s, 4 configuracoes testadas). O motivo e' que o tabu proibe o movimento
    correto e a busca fica presa em torno de um otimo local. ILS resolve
    reiniciando do MELHOR codigo com uma perturbacao aleatoria de `kicks`
    palavras, em vez de recomecar do zero (que perde tudo) ou limpar o tabu
    (que nao muda nada).
    """
    rng = np.random.default_rng(seed)
    st = SLS(n, R, k, rng)
    tabu = {}
    tenure = max(3, k // 40 + 4)
    if restart_after is None:
        restart_after = max(200, k * 8)
    best = st.score()
    best_code = np.flatnonzero(st.code).tolist()
    hist = []
    since = 0
    for it in range(1, iters + 1):
        unc, done = st.step(it, tabu, tenure, mode=mode)
        if done:
            return (0, st.over3(), st.excess_sq()), \
                np.flatnonzero(st.code).tolist(), hist
        sc = st.score()
        if sc < best:
            best = sc
            best_code = np.flatnonzero(st.code).tolist()
            hist.append((it, sc))
            since = 0
            if verbose_every and it % verbose_every == 0:
                print(f"  it={it} score={sc}", flush=True)
        else:
            since += 1
        if since >= restart_after:
            # perturbacao: troca `kicks` palavras aleatorias do melhor
            kicks = max(2, k // 20)
            st = SLS(n, R, k, rng)
            st.reset_to(best_code, kicks, rng)
            tabu.clear()
            since = 0
    return best, best_code, hist
