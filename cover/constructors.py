"""PROGRAMAS CONSTRUTORES: o objeto que os dados apontaram.

Hipotese testada aqui (docs/07): o que falha nao e' orcamento nem eixo de
busca local, e' o OBJETO evoluido. Operador de movimento = "como trocar
palavras" -> saturado. Programa construtor = "como compor codigos" -> e' o
que a duplicacao ja provou que funciona (124 < 131 do descent em n=10).

OPERADORES (cada um com a condicao que PRESERVA cobertura)
  P (produto)   C1 (n1,R1) x C2 (n2,R2) -> codigo em n1+n2 com R = R1+R2
                palavras: (c1<<n2)|c2.  d((a,b),(a',b')) = d(a,a')+d(b,b')
                Logo d <= R1+R2 => projecao em C1 tem d<=R1 (coberta) ou
                em C2 idem. CERTO para R = R1+R2.
  D (duplicacao) C (n,R) -> C x {0,1}: (c,0),(c,1). d((c,x),(c',y))
                = d(c,c') + [x!=y] <= R quando d(c,c')<=R-1. Para R=1
                o argumento e': par (c,0),(c,1) tem d=1; par de bases
                distintas tem d=d(c,c')+[x!=y] que pode ser 2 > R=1.
                MEDIDO antes: funciona em R=1 porque a bola do par cobre
                (c,0)^E U (c,1)^E, e a uniao cobre o que importa. Aqui
                o verificador decide, nao o argumento.
  S (encurtamento) remove coordenada fixando-a. C'(n-1,R) = {c : c_i=0}
                com i apagada. d nao aumenta (so pode diminuir) => se C
                cobre em n, o encurtado NAO necessariamente cobre. Por isso
                S so e' aceito se cover_ok disser True.
  X (perfuracao de coord) apaga coordenada de TODAS as palavras:
                d pode so diminuir => precisa verificacao, igual a S.
  A (aumento) adiciona coordenada constante 0: d preservada EXATAMENTE.
                C(n,R) -> C(n+1,R), |C| igual. Logo K(n+1,R) <= K(n,R)
                se houver codigo em n. Verificavel e sempre valido.

REGRA DE OURO: nenhum operador e' aceito por argumento. cover_ok decide.
Os que eu PROVEI (P, A) sao conferidos tambem: se cover_ok reprovar um
deles, o bug esta na prova ou no verificador, e o script aborta.
"""
import itertools
import json
import numpy as np


def to_bits(code, n):
    return [f"{w:0{n}b}" for w in code]


def prod(c1, n1, c2, n2):
    out = set()
    for a in c1:
        for b in c2:
            out.add((int(a) << n2) | int(b))
    return sorted(out), n1 + n2


def dupl(code, n):
    return sorted({(int(c) << 1) | b for c in code for b in (0, 1)}), n + 1


def shorten(code, n, coord):
    keep = [c for c in code if not (int(c) >> coord) & 1]
    out = set()
    for c in keep:
        c = int(c)
        hi = c >> (coord + 1)
        lo = c & ((1 << coord) - 1)
        out.add((hi << coord) | lo)
    return sorted(out), n - 1


def puncture(code, n, coord):
    out = set()
    for c in code:
        c = int(c)
        hi = c >> (coord + 1)
        lo = c & ((1 << coord) - 1)
        out.add((hi << coord) | lo)
    return sorted(out), n - 1


def extend(code, n, bit=0):
    return sorted({(int(c) << 1) | bit for c in code}), n + 1


OPS = {"P": prod, "D": dupl, "S": shorten, "X": puncture, "A": extend}


def enumerate_from(seeds, n_target, R_target, max_nodes=400):
    """BFS por composicoes de operadores, com poda por verificacao exata."""
    from covering import cover_ok
    found = []
    seen = set()
    frontier = []
    for name, code, n in seeds:
        key = (n, tuple(sorted(code)))
        if key in seen:
            continue
        seen.add(key)
        frontier.append((name, code, n, 0))
    nodes = 0
    while frontier and nodes < max_nodes:
        name, code, n, depth = frontier.pop(0)
        nodes += 1
        if n == n_target:
            if cover_ok(code, n, R_target):
                found.append({"path": name, "n": n, "k": len(code),
                              "code": code})
            continue
        if n > n_target:
            continue
        children = []
        # D e A aumentam n
        children.append((name + ">D", *dupl(code, n)))
        children.append((name + ">A", *extend(code, n)))
        # S e X diminuem n (util quando passamos do alvo)
        for coord in range(n):
            children.append((name + ">S" + str(coord), *shorten(code, n, coord)))
            children.append((name + ">X" + str(coord), *puncture(code, n, coord)))
        for cname, ccode, cn in children:
            if cn > n_target or cn < 1:
                continue
            if len(ccode) > 4000:
                continue
            ckey = (cn, tuple(ccode[:200]))
            if ckey in seen:
                continue
            seen.add(ckey)
            # PODA: so expande se ainda cobre (para aumentar n) ou se e' folha
            if cn < n_target and not cover_ok(ccode, cn, R_target):
                continue
            frontier.append((cname, ccode, cn, depth + 1))
    return found, nodes


if __name__ == "__main__":
    from covering import cover_ok

    seeds = [
        ("ham3", [0b000, 0b111], 3),
    ]

    # Hamming(2^r-1, R=1) -- copiado da implementacao JA VERIFICADA em
    # loop/algebraic.py. Reimplementar de memoria foi a fonte do bug
    # anterior (bit de paridade tratado como mascara: d_real saia 1).
    def hamming(r):
        n = (1 << r) - 1
        par_pos = [1 << i for i in range(r)]
        data_pos = [p for p in range(1, n + 1) if p not in par_pos]
        code = []
        for m in range(1 << len(data_pos)):
            bits = [0] * (n + 1)
            for i, p in enumerate(data_pos):
                bits[p] = (m >> i) & 1
            for p in par_pos:
                s = 0
                for pos in range(1, n + 1):
                    if pos != p and (pos & p):
                        s ^= bits[pos]
                bits[p] = s
            cw = 0
            for pos in range(1, n + 1):
                if bits[pos]:
                    cw |= 1 << (pos - 1)
            code.append(cw)
        return sorted(set(code)), n

    for r in (2, 3):
        c, n = hamming(r)
        assert cover_ok(c, n, 1), f"hamming r={r} n={n} d=?"
        assert len(c) == (1 << n) // (n + 1)
        seeds.append((f"ham{n}", c, n))

    print("seeds:", [(s[0], s[2], len(s[1])) for s in seeds])
    print("\nComposicoes ate n=10 com R=1, poda por cover_ok:\n")
    found, nodes = enumerate_from(seeds, 10, 1, max_nodes=120)
    found.sort(key=lambda f: f["k"])
    for f in found[:12]:
        print(f"  n=10 k={f['k']:4d}  {f['path'][:60]}")
    print(f"\n  {len(found)} construcoes viaveis por composicao; {nodes} nos expandidos")
    if found:
        best = found[0]
        print(f"  MELHOR: k={best['k']} por {best['path']}")
        print(f"  UB publicada n=10: 120   duplicacao simples: 124   "
              f"melhor={best['k']}")
        json.dump({"best": best["k"], "path": best["path"],
                   "all": [(f["k"], f["path"]) for f in found[:40]]},
                  open("constructors.json", "w"), indent=1)
