# 00 — arc: análise de teorias

Projeto de 2026-12-14. Objetivo: pegar teorias heterodoxas publicadas no arXiv,
passá-las por testes que o próprio autor não fez (ou fez favoravelmente), e
separar o que sobrevive do que morre — com números, não com opinião.

## Regra do laboratório

Nenhuma afirmação do tipo "esta teoria é promissora" sem um dos três:

1. um número rodado neste host, sobre dado público com hash registrado;
2. uma refutação precisa com o número de sigma e o teste que a produz;
3. declaração explícita de que é leitura de abstract, sem execução.

Validado = rodou, com log. Não validado = registro de leitura, marcado.

## Estado

| # | Documento | O que contém |
|---|---|---|
| 01 | [01-teste-piso-aceleracao-SPARC](01-teste-piso-aceleracao-SPARC.md) | **RESULTADO.** QMI de Gillot (2507.11524) refutada como descrição da RAR: piso rígido em 1,8e-11 excluído por 124 pontos a >3σ (pior 38σ); ajuste QMI perde para MOND por Δχ²=12 088 |
| 02 | [02-triagem-candidatas](02-triagem-candidatas.md) | 289 papers triados: 11 passam nos quatro critérios, com fila ordenada e motivo de exclusão dos outros |
| 03 | [03-espaco-g2-MI-vs-DM](03-espaco-g2-MI-vs-DM.md) | **RESULTADO.** Área zero em g2 (MI, 1710.03096) não se cumpre: 3,45σ interno→externo. Mas a assimetria com o teste invertido (1,48σ) mostra que o número é dominado por viés de extrapolação com 3 pontos internos. Kill criteria definido |
| 04 | [04-loop-verificador-exato](04-loop-verificador-exato.md) | **RESULTADO.** Arquitetura gerador/verificador exato/loop com ilhas sobre códigos binários A(n,d). Certificador dual em aritmética racional: 41/41 válidos, 19/41 apertados, 0 violações. Delsarte de 1ª ordem é pior que a literatura publicada em 20/20 casos abertos. Loop evolutivo verifica tudo e alcança 20–54% do ótimo: o gargalo é o gerador, não o verificador |
| 05 | [05-gerador-algebrico](05-gerador-algebrico.md) | **RESULTADO.** Passo 1 executado e **reprovado no próprio critério**: 5 operadores algébricos corretos (Hamming, simplex, Reed–Muller, Golay, produto) + BCH validado, reproduzem 36/88 = 41% da tabela de Brouwer, razão média 0,517. n ≤ 16: 88%; n ≥ 17: 13%. BCH não move nada (n=31 fora da faixa). Encurtamento ingênuo destrói o código (razão 0,016). 5 bugs de implementação encontrados pela própria medição |
| 06 | [06-codigos-cobertura-K](06-codigos-cobertura-K.md) | **RESULTADO.** K₂(n,1): verificador exato O(2ⁿ) com 3 gates PASS; 4 geradores medidos sem recorde. Duplicação constrói 124 em n=10 (UB publicada 120) |
| 07 | [07-parede-medida](07-parede-medida.md) | **NEGATIVO.** 35–40 buscas × 30s/120s em 36 núcleos: 4× de orçamento compra 8 descobertos em n=10 e **zero** em n=9 (platô imóvel em 8). Parede é o objeto evoluído, não o tempo |
| 08 | [08-bug-e-resultado-limpo](08-bug-e-resultado-limpo.md) | **CORREÇÃO.** Fancy-index `+=` subnotificava descobertos (contador menor que a verdade). Antes/depois medido; n=11 k=192 fecha e verifica, 2/3 sementes |
| 09 | [09-controle-negativo-do-metodo](09-controle-negativo-do-metodo.md) | **AUTORREFUTAÇÃO.** O pipeline para em 131 em n=10 onde existe ≤124: erra +11 palavras. Seu platô não é limite inferior — invalida a leitura forte do doc 08 |
| 10 | [10-cosets-potencia-de-dois](10-cosets-potencia-de-dois.md) | **RESULTADO ESTRUTURAL.** União de cosets é família fechada: \|C\| = c·2^k = 2^m. n=8 → 32 (=ótimo), n=9 → 64, n=10 → 128. Não expressa 62, 120 nem 124 — razão pela qual todos os métodos param. k=1 exato (HiGHS): melhor 124, dual bound 50. Custo < 1 s de CPU |
| — | [PROMPT-ARQUITETO](PROMPT-ARQUITETO.md) | Prompt-mestre "arquiteto de descoberta verificável" adaptado, com os três buracos que a sessão de 2026-12-14 mediu (instrumento também é candidato; curva de orçamento; prior art antes do 1º cálculo) |

## Tripé de validação (`scripts/tripe.py`)

Todo instrumento passa por três portões antes de medir qualquer coisa:

| portão | pergunta | como falha |
|---|---|---|
| A — reprodução | o instrumento recupera um número que a literatura já mediu? | se não reproduz, o estimador está errado e nada abaixo vale |
| B — poder | o instrumento derruba o que deveria morrer? | se não derruba um caso sabidamente falso, ele não distingue nada |
| C — controle negativo | com a estrutura destruída, sobra sinal? | se "acha" estrutura onde não há, o achado é do estimador |

Estado em 2026-12-14, com SPARC:

- A: **PASS** — a0 de MOND recuperado em 8,34e-11 contra 1,20e-10 da literatura (razão 0,70)
- B: **PASS** — 124 pontos excluem o piso rígido a >3σ
- C: **PASS** — trocar g_obs entre pontos aleatoriamente piora o χ² 13,8×,
  e o a0 "ajustado" ao ruído sai 1,98e-10, longe do real

O portão C é o que dá sentido ao A: sem ele, "reproduziu a0" pode ser
propriedade de qualquer conjunto de pontos com a dispersão certa.

## Método

Fases 0–8 (auditoria → formalização → gargalos → exploração divergente →
filtro de novidade → estresse → síntese → falsificabilidade → fronteira).
Classificação epistêmica em toda afirmação: [FATO] / [HEURÍSTICA] /
[HIPÓTESE] / [ESPECULAÇÃO].

## Como reproduzir

```bash
# dado (269 KB)
curl -sL -o data/SPARC_Lelli2016c.mrt https://astroweb.case.edu/SPARC/MassModels_Lelli2016c.mrt
sha256sum data/SPARC_Lelli2016c.mrt   # 9108994b12cc401b94a1768beca61c53ec354779385c9c9cc571049f3043244c

# tripé (11 s)
python scripts/tripe.py
# experimento 01
python scripts/sparc_rar_test.py data/SPARC_Lelli2016c.mrt

# experimento 04 — verificador exato e loop (numpy/scipy necessários)
cd loop
python delsarte.py                    # sanidades de Krawtchouk
python test_delsarte.py               # 41 certificados vs tabela de Brouwer
python probe_open.py                  # 20 intervalos abertos
python evolve.py evolve_result.json 4 120
```

Dependências: numpy, scipy (experimentos 01–04). Nada de GPU nesta linha.

## Fonte externa citada

Tabela de limites para códigos binários: A. E. Brouwer,
"Table of general binary codes", `aeb.win.tue.nl/codes/binary-1.html`,
consultada em 2026-12-14. É contra ela que `loop/test_delsarte.py` valida —
e foi ela que revelou que o `A(8,4)=20` que eu tinha escrito de cabeça estava
errado (é 16).
