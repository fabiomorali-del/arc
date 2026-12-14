# 07 — A parede medida: gerador evolutivo vs construção

Data: 2026-12-14 · Host: 36 vCPU, 62 GB, NumPy, CPU apenas
Estado: **negativo registrado com custo computacional**, como pedido — e
**rebaixado por prior art** em uma das partes.

## 0. Atualização obrigatória: prior art de setembro de 2026

Antes de qualquer conclusão, três papers de 2026 que fazem o que eu fiz:

| paper | o que faz | o que isso mata em mim |
|---|---|---|
| **arXiv:2608.19872** (Marosi, Set 2026) | 26 UBs novos para `K_q(n,R)`, 5≤q≤15, por **local search focado + large-neighbourhood search com "exact coverage counts over the whole space computed by a coordinate-wise transform"** | O meu "delta exato restrito aos afetados" é a mesma ideia. A parte original que eu reivindicaria aqui **não é original**. |
| **arXiv:2606.09600** (Florath, Jun 2026) | Formalização Lean 4 da teoria de covering codes, com certificados "proof-carrying" e workflow end-to-end de checagem | A "Camada 2 em Lean 4" da arquitetura que o Fabio propôs **já está publicada e é reusável**. |
| **arXiv:2504.01932v2** (Gijswijt–Polak) | Hierarquia SDP para `K_q(n,R)`, tabelas q≤5 | Meu cálculo de que o teto SDP fica **abaixo** do LB conhecido em n=10,11,12,19,20 vem daqui, e eles já sabem. |

[FATO] O que sobra de não-trivial para mim não é a arquitetura (publicada),
nem o delta exato (publicado), nem o certificado Lean (publicado).

[FATO] **O ponto cego que localizei na prior art:** Marosi ataca `5 ≤ q ≤ 15`.
A frase dele é literal: *"Twenty-six new upper bounds for 5≤q≤15"* e
*"For q≥6 we know of no published improvement on either side since 2011"*.
O caso binário `K_2(n,1)` (número de dominação do hipercubo) **não está na
tabela dele**, apesar de o aparato (transformada coordenada + LNS) ser
q-agnóstico. Isto é uma lacuna real e verificável, não uma impressão.

---

## 1. A pergunta falsificável (como o Fabio formulou)

> O pipeline (gerador + verificador determinístico + loop evolutivo) encontra,
> em N horas, uma construção que bate o estado da arte local?

Estado da arte local, medido nesta linha:

| célula | resultado local | como |
|---|---|---|
| K(9,1) = 62 | **62, ótimo exato** | `descent.py`, 24,6 s |
| K(10,1) ≤ 124 | 124 | duplicação `C×{0,1}` de K(9,1) |
| K(9,1) ≤ 80 | 80 | greedy + remoção (`search.py`) |

Referências publicadas em n=10: UB **120**, LB **107**. Gap: 13 palavras.

## 2. O que foi construído e verificado

| arquivo | conteúdo | status medido |
|---|---|---|
| `cover/covering.py` | verificador exato O(2ⁿ) | 3 gates PASS + controle negativo |
| `cover/sls5.py` | SLS com custo ponderado e delta exato | **delta 0/150 erros** |
| `cover/islands.py` | população de 144 programas, gramática de 5184 | rodado |
| `cover/gap_probe.py` | déficit set-cover, rigidez, densidade | calibrado em 5 células |
| `cover/wall.py` | curva de custo por orçamento, 36 processos | rodado |
| `cover/constructors.py` | composição algébrica P/D/S/X/A | rodado |
| `cover/hybrid.py` | construção + refino + descida | rodado |

### O teorema que tornou o loop executável

Com `C' = C \ R ∪ I`, as únicas coordenadas afetadas são
`U = ∪ball(r) ∪ ∪ball(i)`, `|U| ≤ 4(n+1) ≤ 44`:

```
Δcusto = Σ_{x∈U} [ f(cnt'[x]) − f(cnt[x]) ]
```

Independente de `2ⁿ`. **0 erros em 150 pares** contra aplicação+rollback real.
Isto levou de 8–10 passos/s (NumPy) para 600–1900 passos/s (Python puro).

Antes disso eu tinha três fracassos medidos: objetivo plano (platô em 124),
delta aproximado (erro médio 3,0; a busca **piorava** 76→143), e delta exato
por rollback (560 s estourados).

## 3. Resultado 1 — o evolutivo de operadores perde para a construção

144 programas × 20 s × 36 processos = 42 min de CPU, 1 min 20 s de parede.

| métrica | valor |
|---|---|
| resolvidos e verificados (n=9, k=62) | **0 / 144** |
| melhor `unc` | 8 |
| `descent.py` no mesmo alvo | **0 (ótimo), 24,6 s** |

Efeito marginal dos eixos (média de descobertos, menor = melhor):

```
order     hardest 83.5 | random 94.4 | sparse 98.0 | lazy 116.6
victims   loss    63.2 | old  106.9 | random 109.6 | newest 122.0
size      1       70.3 | 0     80.9 | -1    125.6
width     2       97.6 | 8     95.6 | 4     101.2
p2        0.9     84.1 | 0.3   89.7 | 0.6   101.2 | 0.0  113.2
lst       short   92.4 | long  98.4 | none  104.7
restart   kick6   95.5 | none  97.0 | kick2 101.1
```

O evolutivo redescobre o baseline que a literatura usa (`victims=loss`,
`size=+1`, `p2>0`, `kick6`) e **para ali**. Exatamente o previsto pela regra
"se o gerador não redescobre as construções clássicas, não vai achar nada novo".

## 4. Resultado 2 — a parede, quantificada

8 buscas independentes por célula, 36 núcleos, código final verificado.

| célula | 30 s (min/med/max) | 120 s (min/med/max) | Δ por 4× tempo |
|---|---|---|---|
| n=8 k=32 (controle, ótimo=32) | 0 / 0 / 0 | 0 / 0 / 0 | **fecha 8/8** |
| n=9 k=62 (ótimo=62) | 8 / 10 / 10 | 8 / 10 / 10 | **0** |
| n=9 k=61 (abaixo do ótimo) | 12 / 14 / 15 | 12 / 14 / 15 | **0** |
| n=10 k=120 (UB) | 28 / 29 / 31 | 22 / 25 / 27 | −6 |
| n=10 k=119 | 29 / 31 / 32 | 24 / 27 / 28 | −5 |

O controle positivo fecha 8/8 em 30 s ⇒ o instrumento funciona. Em n=9 k=62
um platô de 8 descobertos resiste a 4× de orçamento: **parede estrutural**.
Em n=10, 4× de tempo compra ~1,5 descoberto ⇒ fechar 26 exigiria ordem de
10³–10⁴ horas de CPU (extrapolação de 2 pontos, [ESTIMATIVA], não medição).

## 5. Resultado 3 — o diagnóstico que vale mais que o negativo

`gap_probe.py`, no platô:

| célula | descobertos | palavras extras (greedy) | inúteis | pontos únicos | densidade |
|---|---|---|---|---|---|
| n=9 k=62 | 10–14 | **+2 a +4** | 0 / 62 | 378/512 (74%) | 1,21 |
| n=9 k=52 | 59 | +17 a +38 | 0 / 52 | 397/512 | 1,02 |
| n=10 k=120 | 31 | +21 a +25 | 0 / 120 | 691/1024 (67%) | 1,29 |
| n=10 k=107 | 55–76 | +44 a +51 | 0 / 107 | 747/1024 | 1,15 |

Calibração em células de ótimo conhecido (a sonda não inventa dificuldade):

| célula | fecha? | descobertos | extras | únicos |
|---|---|---|---|---|
| n=6 k=12 | sim | 0 | 0 | 48/64 |
| n=7 k=16 (perfeito) | sim | 0 | 0 | 128/128 |
| n=8 k=32 | sim | 0 | 0 | 224/256 |
| n=7 k=15 (perfeito−1) | não | 8 | +1 | 120/128 |
| n=8 k=31 (ótimo−1) | não | 7–11 | +1 a +2 | 219/256 |

**Interpretação [HIPÓTESE, confiança média]:** em n=9 k=62 faltam 2–4 palavras
e há **0 recicláveis**: o código não está longe, está **travado**. 74% dos
pontos dependem de uma única palavra, então qualquer troca rompe cobertura
antes de consertar outra. É o regime onde busca de tamanho fixo falha.

## 6. Resultado 4 — a construção é ótimo local estrito (o dado mais duro)

`hybrid.py`, protocolo fixo e reprodutível:

```
[1] SLS com k=124 fixo, partindo da duplicação
    seed 0,1,2 -> unc=0 em 1 iteração.   (a duplicação já é viável)
[2] SLS com k=120 fixo, partindo de semente ALEATÓRIA
    seed 0 -> unc=21 em 40 s    seed 1 -> unc=23 em 40 s
[3] Descida a partir de 124: remove a palavra de menor perda, refina com
    k-1, aceita só se cover_ok. -> NÃO DESCE. Melhor k final verificado: 124
```

Três consequências medidas:

1. A duplicação não é vácuo: é viável e o reparo **não consegue** reduzir 1
   palavra. É **ótimo local estrito** sob {remoção de 1 + reparo}.
2. Busca a partir de aleatório com k=120 estagna em ~22 descobertos. Ou seja,
   as 120 palavras da UB publicada estão num **basin de atração diferente**.
3. A composição pura é ainda mais rasa: `constructors.py` só achou `ham7>D>D>D`
   = 128 palavras em 120 nós (pior que 124).

## 7. O que este negativo informa

[FATO] O evolutivo de operadores, com 144 programas, 42 min de CPU e delta
exato, não iguala uma construção de 15 linhas. Semente fixa, código final
verificado, controle positivo 8/8. Confiança **alta**.

[FATO] O platô em n=9 k=62 resiste a 4× de orçamento, 8 execuções por
orçamento. Confiança **alta**.

[FATO] A duplicação é ótimo local estrito sob {remoção 1 + reparo}: 0
descidas em 4 tentativas. Confiança **alta**.

[HIPÓTESE] A parede é de **estrutura de movimento**, não de tempo: 0
palavras recicláveis, 74% de pontos únicos. Confiança **média**.

[HIPÓTESE] n=10 k=120 existe e é alcançável, mas o basin da construção
publicada não é atingível a partir da duplicação por busca local. Confiança
**média** (base: os dois basins medidos no item 6).

[ESPECULAÇÃO] O objeto a evoluir não é "operador de movimento" nem "programa
construtor puro", mas **programa construtor + refino**: o construtor cria o
basin, o refino fecha. Não testado — é o próximo experimento.

## 8. Custo computacional medido (o entregável do negativo)

| item | custo |
|---|---|
| 144 programas × 20 s (n=9) | 42 min CPU / 1 min 20 s parede |
| curva de parede (2 orçamentos × 5 células × 8 buscas) | 14 min CPU / 2,5 min parede |
| iterações totais na curva | 313 777 |
| custo por iteração | ~2,7 µs (delta exato, Python puro) |
| **fechar n=10 (26 descobertos, ~1,5 por 4× de tempo)** | **[ESTIMATIVA] ~10³–10⁴ h de CPU** |

## 9. Onde a fronteira realmente está

A arquitetura do Fabio está **correta e já foi publicada** (Marosi 2026 para
busca; Florath 2026 para certificação em Lean). O que não está feito:

1. **q=2 está fora da tabela de Marosi.** Ele melhorou 5≤q≤15 e deixou o caso
   binário (dominação do hipercubo) intocado, embora o aparato dele seja
   q-agnóstico. [FATO, verificável na frase do abstract]
2. O "coordinate-wise transform" dele avalia `O(nRqⁿ)` por passo; para q=2,
   n≤20 isso é `O(n·2ⁿ)` = viável, e é exatamente o meu delta generalizado.
3. Ninguém publicou, nos papers lidos, a **mistura construtor+refino com
   reinício em basin diferente** — que é o que o item 6 mostra ser necessário.

Próximo passo honesto: não é mais busca local. É (a) checar se q=2 realmente
está aberto nas tabelas atuais, e (b) implementar o LNS de Marosi
(transformada coordenada sobre TODO o espaço, avaliando todas as posições de
palavra de uma vez) para q=2, n=10..13, onde o gap é 13/12/38 palavras.
