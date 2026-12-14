"""Passo 1 da docs/04: o gerador algebrico reproduz a tabela de Brouwer?

Criterio de aceitacao declarado antes de rodar (docs/04 §7): se o gerador nao
redescobre os classicos, nao vai achar nada novo. A metrica e' fracao de
celulas alcancadas e razao media (tamanho alcancado / LB publicado).

Tres bugs de implementacao foram encontrados por esta medicao, todos com o
mesmo cheiro -- contar/gerar errado e so perceber porque o numero saiu
impossivel:
  1. `product` emitia tensores de posto 1 (2^{k1+k2}) em vez do span
     (2^{k1 k2}). Tamanho subestimado por ordem de grandeza.
  2. `product` sem deduplicar inflava tamanho (dizia 8 onde havia 4).
  3. `basis` usava `x = min(x, x^y)`, que nao elimina pivo -> base invalida.
  4. `reach_table` indexava por (n, d_real) em vez de (n, d_declarado), o que
     e' circular: um codigo de d=6 preenchia a celula de d=4.

O que ficou:
  - 0 violacoes (nenhum operador declarou d maior que o medido)
  - 0 sobrepasses (nenhuma celula acima do LB publicado -- seria impossivel)
  - 36/88 = 41% das celulas alcancadas
  - razao media 0,517
"""
import json

r = json.load(open("algebraic_reach.json"))
print("RESUMO:", json.dumps(r["summary"], indent=1))

# Onde falha, por que
miss = [x for x in r["rows"] if not x["reached"]]
print(f"\n{len(miss)} celulas nao alcancadas:")
for x in miss:
    print(f"  n={x['n']:3d} d={x['d']:3d} LB={x['lb_table']:7d} "
          f"alcancado={x['size_reached']:7d} razao={x['ratio']:.3f}")

# Padrao: falha concentra em n>=17 (nada) e em d=6 (metade)
import collections
by_d = collections.defaultdict(lambda: [0, 0])
for x in r["rows"]:
    by_d[x["d"]][0] += 1
    by_d[x["d"]][1] += 1 if x["reached"] else 0
print("\npor d:  [alcancadas/total]")
for d in sorted(by_d):
    a, t = by_d[d][1], by_d[d][0]
    print(f"  d={d:2d}: {a:2d}/{t:2d}")

by_n = collections.defaultdict(lambda: [0, 0])
for x in r["rows"]:
    by_n[x["n"]][0] += 1
    by_n[x["n"]][1] += 1 if x["reached"] else 0
print("\npor n:  [alcancadas/total]")
for n in sorted(by_n):
    a, t = by_n[n][1], by_n[n][0]
    print(f"  n={n:2d}: {a:2d}/{t:2d}")
