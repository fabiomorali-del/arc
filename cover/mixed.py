"""CODIGO MISTO: o espaco onde 60 palavras dao 120 binarias (Ostergard 1991).

ESPACO MISTO
  H_{a,b} = F_2^a x F_3^b.  Metrica de Hamming.  Raio 1.
  Bola em (x,y): 1 ponto (a propria) + a vizinhos binarios + 2b ternarios
                = 1 + a + 2b  pontos.

  Um codigo misto M <= H_{a,b} de raio 1 e' uma cobertura de 2^a*3^b pontos
  por |M| bolas.  Requisito de contagem: |M| >= 2^a*3^b/(1+a+2b).

  Lengthening MISTO:  de M <= H_{a,b}, trocando cada coordenada ternaria por
  duas binarias ha' conversoes (van Wee / Ostergard), e K_2(10,1) <= 120 vem
  de |M| = 60.

O QUE ESTE SCRIPT MEDE (nao afirma)
  1. A melhor (a,b) com a+b tamanho tal que a contagem PERMITA 60.
  2. Busca local nesse espaco: o minimo pratico de |M| e' 60?
  Se sim, tenho o mecanismo do 120.  Se nao, e' negativo com custo.

VERIFICADOR: cobertura exata do espaco misto.  Deterministico e completo.
Nao compartilha codigo com covering.cover_ok -- mas para o codigo BINARIO
final a verificacao e' sempre cover_ok (nunca a contagem misto).
"""
import itertools
import json
import sys
import time

import numpy as np


def enumerate_space(a, b):
    """Todos os pontos de H_{a,b} como inteiros: i = x * 3^b + y."""
    pts = []
    cubes = [tuple(t) for t in itertools.product(range(3), repeat=b)]
    for x in range(1 << a):
        for y, t in enumerate(cubes):
            pts.append((x, y, t))
    return pts


def ball_size(a, b):
    return 1 + a + 2 * b


def count_lb(a, b):
    import math
    return math.ceil((1 << a) * (3 ** b) / ball_size(a, b))


def cover_counts(a, b, centers):
    """cnt[i] = #centros cuja bola contem o ponto i (i = x*3^b+y)."""
    size = (1 << a) * (3 ** b)
    cnt = np.zeros(size, dtype=np.int64)
    yadd = [(0, 0)] + [(d, 0) for d in (1, 2)]
    for cx, cy in centers:
        cnt[cx * (3 ** b) + cy] += 1
        for i in range(a):
            cnt[(cx ^ (1 << i)) * (3 ** b) + cy] += 1
        for j in range(b):
            base = cx * (3 ** b) + cy
            cnt[base + ((1 if False else 0))] += 0        # no-op
            for d in (1, 2):
                # muda digit j de cy para (digit+d)%3
                p3 = 3 ** j
                digit = (cy // p3) % 3
                ny = cy + (((digit + d) % 3) - digit) * p3
                cnt[cx * (3 ** b) + ny] += 1
    return cnt


def greedy(a, b, rng):
    size = (1 << a) * (3 ** b)
    cov = np.zeros(size, dtype=bool)
    centers = []
    while not cov.all():
        best, bg = None, -1
        pool = [(x, y) for x in range(1 << a) for y in range(3 ** b)]
        rng.shuffle(pool)
        for c in pool[:min(len(pool), 400)]:
            if c in centers:
                continue
            # ganho rapido
            cnt = cover_counts(a, b, [c])
            g = int((cnt > 0).sum() - (cov & (cnt > 0)).sum())
            if g > bg:
                bg, best = g, c
        if best is None or bg <= 0:
            break
        centers.append(best)
        cov |= (cover_counts(a, b, [best]) > 0)
    return centers


def ils(a, b, target, budget, seed=0):
    rng = np.random.default_rng(seed)
    size = (1 << a) * (3 ** b)
    allpts = [(x, y) for x in range(1 << a) for y in range(3 ** b)]
    t0 = time.time()
    best = None
    while time.time() - t0 < budget:
        centers = list(rng.choice(len(allpts), size=target, replace=False))
        pts = [allpts[i] for i in centers]
        cnt = cover_counts(a, b, pts)
        unc = int((cnt == 0).sum())
        for _ in range(20000):
            if time.time() - t0 > budget:
                break
            if unc == 0:
                return len(pts), round(time.time() - t0, 1), pts
            u = int(rng.choice(np.flatnonzero(cnt == 0)))
            i = u // (3 ** b)
            y = u % (3 ** b)
            cand = [(i, y)]
            for k in range(a):
                cand.append((i ^ (1 << k), y))
            for j in range(b):
                p3 = 3 ** j
                d = (y // p3) % 3
                for dd in (1, 2):
                    cand.append((i, y + (((d + dd) % 3) - d) * p3))
            cand = [c for c in cand if c not in pts]
            if not cand:
                break
            v = cand[int(rng.integers(len(cand)))]
            ci = int(rng.integers(len(pts)))
            out = pts[ci]
            pts[ci] = v
            cnt2 = cover_counts(a, b, pts)
            u2 = int((cnt2 == 0).sum())
            if u2 <= unc:
                cnt, unc = cnt2, u2
            else:
                pts[ci] = out
        if best is None or unc < best[1]:
            best = (unc, list(pts))
    return None, round(time.time() - t0, 1), best


if __name__ == "__main__":
    print(f"{'a':>2} {'b':>2} {'pontos':>8} {'|bola|':>7} {'LB cnt':>7} "
          f"{'c':>4} {'unc':>4} {'s':>5}")
    out = []
    for a in range(0, 11):
        for b in range(0, 7):
            if a + b < 4 or a + b > 12:
                continue
            lb = count_lb(a, b)
            if lb > 62:
                continue
            c, secs, r = ils(a, b, max(lb, 20), 6.0)
            if c:
                tag = f"{c:>4} {0:>4}"
                print(f"{a:>2} {b:>2} {(1<<a)*3**b:>8} {ball_size(a,b):>7} "
                      f"{lb:>7} {tag} {secs:>5}  ACHOU")
                out.append(dict(a=a, b=b, c=c))
            else:
                unc, pts = r
                print(f"{a:>2} {b:>2} {(1<<a)*3**b:>8} {ball_size(a,b):>7} "
                      f"{lb:>7} {'-':>4} {unc:>4} {secs:>5}")
    print()
    print("[LEITURA] |M|=60 exige espaco 2^a*3^b <= 60*(1+a+2b).")
    print("  60 * |bola| precisa cobrir o espaco: candidatos (a,b):")
    for a in range(0, 12):
        for b in range(0, 8):
            sz = (1 << a) * 3 ** b
            if sz <= 60 * ball_size(a, b) and sz > 60:
                print(f"   (a={a},b={b}): {sz} pontos, bola {ball_size(a,b)}, "
                      f"LB={count_lb(a,b)}")
    json.dump(out, open("mixed.json", "w"), indent=1)
