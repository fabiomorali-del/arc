"""Quanto falta para fechar? Mede o RANK da cobertura incompleta.

Pergunta medida: quando o SLS estaciona em unc=8, quao longe esta de uma
cobertura de tamanho k? Um AUGMENTING PATH (Hopcroft-Karp no grafo
descobertos x bolas) diz qual o maximo de descobertos que podem ser
cobertos mantendo todas as palavras atuais. Se o maximo for 8, o codigo
esta "bloqueado" e precisa mudar palavras (o que o SLS ja faz). Se for
muito menos, ha redundancia exploravel.

Isto e' diagnostico, nao heuristica: nao altera o estado, so relata.
"""
import sys
import numpy as np


def augmenting(st, max_pairs=4000):
    """Max matching descobertos -> palavras via Hopcroft-Karp simples (BFS/DFS)."""
    from collections import deque
    unc = [x for x, c in enumerate(st.cnt) if c == 0]
    if not unc:
        return 0, 0
    ws = st.words()
    wset = set(ws)
    # arestas: descoberto x -> palavras c tais que x in ball(c)
    adj = {}
    for x in unc[:max_pairs]:
        nb = [w for w in (x ^ e for e in st.E) if w in wset]
        adj[x] = nb
    match_w = {}   # palavra -> descoberto

    def bfs():
        q, dist = deque(), {}
        for x in adj:
            if x not in match_x:
                dist[x] = 0
                q.append(x)
            else:
                dist[x] = 1 << 30
        found = False
        while q:
            x = q.popleft()
            for w in adj[x]:
                y = match_w.get(w)
                if y is None:
                    found = True
                elif dist[y] == 1 << 30:
                    dist[y] = dist[x] + 1
                    q.append(y)
        return found

    def dfs(x):
        for w in adj[x]:
            y = match_w.get(w)
            if y is None or (dist.get(y, 1 << 30) == dist[x] + 1 and dfs(y)):
                match_x[x] = w
                match_w[w] = x
                return True
        dist[x] = 1 << 30
        return False

    match_x, dist = {}, {}
    m = 0
    while bfs():
        for x in list(adj):
            if x not in match_x and dfs(x):
                m += 1
    return len(unc), m


def report(path, n, k):
    import json
    d = json.load(open(path))
    r = d["results"][0]
    from sls5 import State
    rr = np.random.default_rng(0)
    print(f"{path}: melhor unc={r['unc']} it={r['it']}")
    print("  prog:", {kk: vv for kk, vv in r["prog"].items()})
    # reconstrucao: repetir a busca com a semente registrada nao e' possivel
    # (nao salvei o codigo). Diagnostico no estado tipico do plato:
    st = State(n, 1, rr.choice(1 << n, size=k, replace=False).tolist(), "comp")
    for _ in range(4000):   # descida rapida ate o plato (com tabu)
        w = st.hardest(None)
        if w is None:
            break
        cs = st.cands(w)
        if not cs:
            break
        vic = st.victims(10, rr)
        best, bd = None, 1e18
        for ci in cs:
            for o in vic:
                dd = st.delta([o], [ci])
                if dd < bd:
                    bd, best = dd, ([o], [ci])
        if best is None:
            break
        st.apply(*best)
    u, m = augmenting(st)
    print(f"  estado tipico: unc={u}  matching_max={m}  "
          f"folga={u-m} ({100*(u-m)/max(u,1):.0f}% dos descobertos sao "
          f"'culpa' de falta de palavra, nao de escolha)")


if __name__ == "__main__":
    report(sys.argv[1] if len(sys.argv) > 1 else "islands_n9_k62_gen4.json",
           int(sys.argv[2]) if len(sys.argv) > 2 else 9,
           int(sys.argv[3]) if len(sys.argv) > 3 else 62)
