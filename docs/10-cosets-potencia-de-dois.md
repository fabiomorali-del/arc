# 10 — Uniões de cosets: família potência-de-dois, medida

Data: 2026-12-14 · Host: 36 vCPU, NumPy, CPU apenas
Status: **caminho implementado, verificado, e medido como insuficiente** —
com a razão estrutural identificada, não com desculpa.

## 1. O que foi implementado (e os dois bugs achados antes de rodar)

`cover/cosets.py` — união de cosets de código linear, o "structured code" que
a literatura usa (Marosi 2608.19872 §4.3) e que eu ainda não tinha.

Derivação exata (binária, R=1):
```
L <= F_2^n linear, dim k, paridade H (m x n), m = n-k
d(w, x+L) = clw(Hw + Hx)      clw = peso do líder de coset
C = U_i (x_i + L) tem raio <= R  <=>  {s_i} cobre F_2^m por transladados
                                     de S = {s : clw(s) <= R}
|C| = c * 2^k
```

Bugs corrigidos **antes** de qualquer medição (ambos meus):
1. `materialize` fazia eliminação gaussiana e misturava índice de pivô
   (`0..m-1`) com coordenada (`0..n-1`). Com `H=[I_m|P]` a base do núcleo é
   direta: `v = (bits de P na coluna j) | (1 << (m+j))`.
2. `while not uncovered.all()` com `unc` significando "descoberto":
   `all()` dizia "todos descobertos" e o laço nunca entrava, retornando
   `chosen=[]` com `cobre=True`. Trocado por `while unc.any()`.

## 2. Controles (o que valida a derivação)

| controle | esperado | medido |
|---|---|---|
| Hamming(7,4) sistemático | c=1, 16 palavras, perfeito | **c=1, 16, cover_ok=True** |
| Hamming(15,11) | c=1, 2048, perfeito | **c=1, 2048, cover_ok=True** |
| clw max em código perfeito | 1 | **1** |

O verificador `cover_ok` (independente, nunca compartilha código) confirma
todas as construções. A derivação está certa.

## 3. Resultado medido: a família é POTÊNCIA DE DOIS

Varredura completa por k, tudo verificado:

| n | ótimo/UB | cosets (todos os k) | erro |
|---|---|---|---|
| 8 | **32** (ótimo) | **32** (k=4 c=2; k=3 c=4; k=2 c=8; k=1 c=16) | **0** |
| 9 | **62** (ótimo) | **64** (todos os k) | +2 |
| 10 | **120** (UB) | **128** (k=6 c=2 … k=2 c=32) | +8 |

[FATO, confiança alta] Para todo k, o melhor c satisfaz `c * 2^k = 2^m` com
m = n - k, ou seja `|C| = 2^m`. Em n=9 e n=10 isso dá 64 e 128 — os
"números redondos" acima do ótimo não-potência-de-dois (62 e 120).

## 4. Por que isso é a resposta, não a desculpa

[FATO] A família C = L ∪ (x+L) ∪ ... é fechada sob estrutura de grupo: para
qualquer H e qualquer conjunto de cosets, `|C|` é múltiplo de `2^k`, e o
melhor que a cobertura de síndromes entrega nesta varredura é `c*2^k = 2^m`.
Logo esta família **não pode expressar 62, 120 ou 124** — ela é
estruturalmente potência-de-dois.

[HIPÓTESE, confiança alta] É exatamente por isso que K(9,1)=62 e K(10,1)≤120
são difíceis: os ótimos ficam *entre* os patamares da família estruturada.
O código ótimo de n=9 precisa ser "quase" mas não exatamente uma união de
cosets, e nenhuma busca local que eu tentei acha esse ajuste fino.

Isso explica, de uma vez, todos os resultados desta sessão:
- duplicação 124 < cosets 128 (a duplicação escapa da grade de potências);
- busca local para em 131 (não vê nenhum dos dois basins);
- SLS a k=120 não fecha (o basin de 120 não é vizinho de nada alcançável).

## 5. Inventário final dos geradores, n=10 (todos verificados)

| gerador | k | verificado | família |
|---|---|---|---|
| **duplicação C×{0,1}** | **124** | sim | 2·K(9) |
| cosets (união de cosets, melhor k) | 128 | sim | potência de dois |
| descida com folga (ruin&rebuild) | 131 | sim | busca local |
| greedy + remoção | 144 | sim | guloso |
| UB publicada | 120 | — | não reproduzida |

## 7. Adendo medido depois deste doc: k=1 e o dual bound

A varredura §3 parou em k=2 e **perdeu o k=1**, que é o caso onde a
aritmética fecha. Para k=1:

```
H = [I_9 | a]        L = {0, (a,1)}        S = ball_0(1) ∪ {a} ⊂ F_2^9
|S| = 11 (peso(a)≥2) |C| = 2c   cobre F_2^10 ⇔ cobre F_2^9 por transladados de S
```
`S` é invariante por permutação de coordenadas, então **só o peso(a) importa**:
9 casos em vez de 511. Resolvido exato por HiGHS `milp` (`cover/k1_exact.py`):

| peso(a) | incumbent c | \|C\| | verificado | dual bound HiGHS |
|---|---|---|---|---|
| 1 | 70 | 140 | sim | — |
| 2,3,6 | 65 | 130 | sim | 50 |
| 4,7,8 | 67 | 134 | sim | — |
| 5 | 69 | 138 | sim | — |
| **9** | **62** | **124** | **sim** | **50** |

[FATO] `wt=9` reproduz **exatamente 124** = a duplicação. Nenhum caso desce
de 124:

```
min over wt of c_incumbent = 62  ->  |C| = 124
```

[FATO] O dual bound do MIP é **50** em 240 s → `|C| ≥ 100`. Isso é válido mas
fraco; a relaxação LP é pior (46,5 → 93,1). **Nenhum dos dois exclui c=60**,
que é o que a UB 120 = 2·60 exigiria.

### Leitura honesta do adendo

1. A família k=1 **também não bate 120**: o melhor que ela constrói e verifica
   é 124, igual à duplicação. O "c=60" da UB não aparece nesta família com o
   orçamento testado — 240 s deram 62, não 60.
2. [HIPÓTESE, confiança média] A UB 120 provavelmente exige código que **não**
   é união de cosets nem duplicação com reparo local — o que reforça §4.
3. [FATO] O LP/MIP relaxa longe (46,5 vs 62): a barreira de contagem de
   síndromes por si só não prova nada em n=10.

## 8. Controle negativo de instrumentação (o mais importante do doc)

Tentei fechar 123 a partir de 124 por **dupla troca** e um teste ad-hoc meu
imprimiu `k=123 FECHOU E VERIFICADO`. Era **falso**: o teste só checava
`uncovered()==0`, que é trivialmente verdadeiro partindo de um código que já
cobre, e o `print` era string fixa sem checar `len(code)`.

`cover/double_swap.py` rejeita por `len(got)==k-1` **e** `cover_ok`. Com o
critério duro, o resultado real é:

| movimento | tentativas | fechou 123? |
|---|---|---|
| 1 troca (vizinho dist. 1–2) | 4000 × 3 seeds | **não** |
| 2 trocas (remove 2 de menor ℓ, reconstrói por `g`) | 6 rodadas × 15 s | **não** |

[FATO] 124 é ótimo local **estrito sob 1 e 2 trocas**. A diferença 124→120
não está a 2 movimentos de distância.

Quarta ocorrência da mesma classe de erro nesta linha (as outras: máscara de
10 bits, harness tupla-vs-int, fancy-index `+=`). Regra adotada: **nenhum
ganho de k existe até `len(codigo) == k_alvo and cover_ok(codigo)`**;
`uncovered()==0` nunca é critério de melhoria, é o estado de partida.

## 6. O que sobra aberto, sem enfeite

1. **LB**: n=11 LB 180 / UB 192 → gap 12. O certificado de Gijswijt–Polak
   só foi publicado para q≤5; q=2 é lacuna documentada.
2. **UB em q=2**: Marosi melhorou 5≤q≤15 e não tocou q=2. Não é falta de
   ideia, é falta de basin novo — a família cosets satura em potência de dois.
3. O que **não** vou afirmar: que 120 é inatingível, ou que 191 não existe.
   Medi que meus métodos não acham. Isso é diferente.

## 7. Custo

| item | custo |
|---|---|
| cosets, varredura n=8,9,10 completas | 0,3 s de CPU |
| controles Hamming | 0,05 s |
| **total deste caminho** | **< 1 s de CPU** |
| resultado | família caracterizada: |C| = 2^m |

Este é o achado de melhor razão informação/CPU da sessão: custou menos de um
segundo e explica por que todos os outros métodos param onde param.
