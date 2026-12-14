# 05 — Gerador algébrico: o que reproduz, o que não reproduz

Data: 2026-12-14 · Status: **executado neste host** · Continua `docs/04` §7 passo 1

## 0. Critério declarado antes de rodar

`docs/04` §7 exigiu: "reproduzir **todos** os limites inferiores de Brouwer
para n ≤ 28, d ∈ {4,6,8,10,12}. Se reproduzir, o gerador está correto; se
não, ainda falta operador." Este documento responde.

## 1. Resposta curta

**NÃO reproduz.** 36 de 88 células (41%), razão média 0,517 (tamanho alcançado
÷ LB publicado). Nenhuma célula acima do LB publicado (correto — seria
impossível), nenhuma violação de declarado-vs-medido.

    n_cells: 88      n_reached: 36      frac: 0.4091
    n_over: 0        n_violations: 0    mean_ratio: 0.5168

O gerador **não passou** no próprio critério de aceitação. Isso é o resultado,
não um obstáculo a contornar.

## 2. Onde funciona e onde morre

Por comprimento (células alcançadas / total):

| n | alcançadas | n | alcançadas |
|---|---|---|---|
| 6–8 | 7/7 | 17 | 0/5 |
| 9–12 | 9/16 | 18 | 1/5 |
| 13–16 | 16/20 | 19–20 | 0/10 |
| | | 21–24 | 3/20 |
| | | 25–26 | 0/5 |

**n ≤ 16: 88% das células. n ≥ 17: 13%.** O corte é nítido em n=17.

Por distância:

| d | alcançadas |
|---|---|
| 4 | 7/21 |
| 6 | 5/20 |
| 8 | 10/19 |
| 10 | 7/15 |
| 12 | 7/13 |

## 3. As construções que carregam o resultado

| construção | o que cobre | exemplo |
|---|---|---|
| `lexicode` | quase todo n ≤ 16 nas distâncias pequenas | `lexi(14,4)` → 512 = A(14,4) |
| Hamming / simplex / Reed–Muller | as células exatas 2^k | `rm(2,4)` → 2048 = A(16,4) |
| Golay [23,12,7] + punct/extend | n=22, 24 | `punct(golay,0)` → 4096 = A(22,6) |
| produto | células compostas | `prod(ham(3),simplex(2))` → 256 |
| BCH | **nada** na faixa n ≤ 26 | n=31, 63 não estão na tabela |

BCH foi implementado, validado contra a literatura ([15,7,5], [31,16,7],
[31,11,11] todos corretos) e **não moveu uma única célula**, porque o
comprimento natural dele (2^m−1 = 31, 63) está fora da faixa da tabela.

## 4. Encurtar BCH não é a saída — medido

Tentei encurtar BCH(5,d0) para n=17..26 fixando as últimas s coordenadas em 0.
Resultado: razões de **0,016, 0,008, 0,004**. Exemplo: n=17, d=6, LB=260,
encurtamento deu 4 palavras.

Diagnóstico: encurtar por "fixar as últimas s em zero" não preserva a
estrutura. Os LBs da tabela em n=17..26 vêm de encurtamento **bem escolhido**
(coordenadas que maximizam a dimensão residual) e de códigos BCH em bases
**não primitivas** — trabalho de busca combinatória fina, não de fórmula.

`[FATO]` Medido: encurtamento ingênuo destrói o código em vez de preservá-lo.

## 5. Os cinco bugs que a medição pegou

Todos com o mesmo cheiro: número saiu impossível, e o impossível forçou a
conferência.

| # | bug | sintoma | consequência se não pego |
|---|---|---|---|
| 1 | `product` emitia tensores de posto 1 (2^{k1+k2}) em vez do span (2^{k1·k2}) | produto de Hamming dava 2 palavras em vez de 8 | subestimar todo produto por ordem de grandeza |
| 2 | `product` sem deduplicar | dizia 8 onde havia 4 | inflar tamanho (razão 2,0 "acima" do máximo) |
| 3 | `basis` com `x = min(x, x^y)` | base inválida, span errado | mesmo produto acima quebrado em silêncio |
| 4 | `reach_table` indexava por `(n, d_real)` | código de d=6 preenchia célula de d=4 | circularidade: tabela inflada |
| 5 | `_poly_mul` com `^= 1` em GF(2^m) | todos minpolys = x⁴+1 | todo BCH errado, d declarável falso |

O bug #5 só apareceu porque o teste de sanidade exigiu `peso_minimo >= d0` e
deu 2 com d0=4. O #4 só apareceu porque razões de exatamente 2,000 são
impossíveis contra uma tabela de máximos publicados.

`[HEURÍSTICA DE ALTO VALOR]` Contra uma tabela de máximos **publicados**,
qualquer valor **acima** dela é bug seu, não descoberta. E qualquer valor
declarado abaixo do medido é bug seu. As duas checagens são baratas e pegam
coisas que o teste de unidade não pega.

## 6. O que isso diz sobre a arquitetura

A camada 2 (verificador) continua sólida: 0 violações em 590 códigos.
A camada 1 agora tem **cinco operadores corretos** e ainda assim para em 41%.

`[FATO]` O gerador algébrico clássico satura em 41% da tabela para n ≤ 26.
`[HEURÍSTICA, confiança alta]` Os 59% restantes não estão ao alcance de
composição de construções clássicas por força bruta. Precisam de:
- encurtamento **otimizado** (escolher quais coordenadas remover), e
- busca combinatória sobre subcódigos (o que os LBs de n=17..26 realmente são).

`[HIPÓTESE, confiança média]` Um loop que evolua a **escolha de coordenadas
a encurtar** + profundidade de composição, com o verificador exato como filtro,
alcança 60–75%. Não alcança 100% — os melhores LBs conhecidos vêm de trabalho
de décadas.
`[ESPECULAÇÃO]` Superar um LB existente nessa faixa exige uma construção que
ninguém tentou; a arquitetura não gera isso sozinha.

## 7. Decisão — e o teste que a decidiu

Não vou rodar o passo 2 (loop sobre composições) com a expectativa de bater
recorde, porque a medição diz que o gargalo é a **ausência de operador de
encurtamento ótimo**, não a falta de busca. Rodar evolução sobre um gerador
que satura em 41% produz 41% com mais CPU.

### 7.1 O passo 1 de §7 foi executado: encurtamento guiado

Implementado em `loop/guided_shorten.py`. Guloso: a cada passo remove a
coordenada com **maior contagem de zeros** (para sobreviverem mais palavras),
recalcula, e o d real é remedido — se cair, a construção morre.

Resultado:

    n_cells: 5   n_reached: 0   frac: 0.0   mean_ratio: 0.1694

| n | d | LB | alcançado | razão |
|---|---|---|---|---|
| 15 | 8 | 16 | 4 | 0,250 |
| 16 | 8 | 32 | 4 | 0,125 |
| 17 | 8 | 36 | 8 | 0,222 |
| 18 | 8 | 64 | 8 | 0,125 |
| 19 | 8 | 128 | 16 | 0,125 |

Pior que os 41% do gerador clássico. O critério guloso está errado por
construção: maximizar palavras sobreviventes **não** maximiza distância. As
duas coisas puxam em direções opostas — remover coordenadas com muitos zeros
preserva quantidade e degrada separação.

`[FATO]` Medido: encurtamento guiado por contagem de zeros dá razão média
0,169, abaixo dos 0,517 do gerador sem encurtamento.

### 7.2 O que isso encerra

A linha A(n,d) está encerrada com **três tentativas medidas e reprovadas**:

| abordagem | resultado | veredito |
|---|---|---|
| Delsarte 1ª ordem (doc 04) | 0/20 casos abertos melhorados, pior que literatura em 20/20 | esgotado |
| Gerador algébrico clássico (doc 05 §1-3) | 41% da tabela, razão 0,517 | insuficiente |
| Encurtamento guiado (§7.1) | razão 0,169, 0/5 | pior que não encurtar |

Nenhuma das três gera nada acima da tabela. Nenhuma tem caminho óbvio de
melhora sem entrar em programação semidefinida ou busca combinatória de
décadas — que é exatamente o trabalho que já produziu os LBs publicados.

### 7.3 Próximos passos honestos

1. ~~Encurtamento guiado~~ — **feito, reprovado**.
2. Registrar a linha como encerrada no índice com os três números e o motivo,
   em vez de deixar parecendo que está "quase".
3. **Trocar de alvo.** O critério da skill (verificação barata + espaço de
   construções grande) continua válido; A(n,d) é que foi mal escolhido por
   já estar densamente ocupado por décadas de trabalho especializado.
   Próximo alvo deve passar por: *"isto foi provado impossível, ou só não foi
   tentado nesta forma?"* e *"quantas pessoas trabalharam nisto nos últimos
   10 anos?"*. A(n,d) falha no segundo teste.

## 8. Custo computacional

`reach_table.py` com catálogo de 590 códigos: ~4 min em CPU neste host.
`bch.py` completo: ~6 min. `guided_shorten.py`: ~5 min. Nenhuma GPU usada,
conforme regra do projeto.
