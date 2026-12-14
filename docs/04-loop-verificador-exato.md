# 04 — Arquitetura de descoberta com verificador exato: o que rodou, o que falhou

Data: 2026-12-14 · Status: **executado neste host** · Autor: sessão arc

## 0. A tese que foi testada

Gerador propõe construções, nunca conclusões. Verificador determinístico e
completo decide. Loop evolutivo com ilhas. O valor não está em "achar" um
número — está em **construir o certificado** que prova o número, e checar
esse certificado em aritmética exata.

Escolhi códigos binários `A(n,d)` porque é onde as três exigências são
satisfeitas de forma barata:

| exigência | status no problema A(n,d) |
|---|---|
| verificação determinística | sim — distância de Hamming é inteira |
| verificação completa | sim — O(M²) comparações, sem heurística |
| espaço de construção grande | sim — subconjuntos de 2ⁿ vetores |
| certificado obrigatório | sim — o limite superior exige ponto dual explícito |

## 1. O que foi construído

`loop/delsarte.py` — certificador do limite de Delsarte.

Duas metades assimétricas:

- **Inferior (construtiva).** `verify_code(n, palavras, d)`: checa distância
  mínima par a par. Exato, inteiro, completo.
- **Superior (dual).** Para `f(x) = Σ_{k≥0} f_k K_k(x)` com `f_k ≥ 0`, `f_0 > 0`
  e `f(x) ≤ 0` para `x ≥ d`:

  $$A(n,d) \le \frac{f(0)}{f_0} = \sum_{k\ge 0} y_k \binom{n}{k},\qquad y_0 := 1,\ y_k := f_k/f_0 \ge 0.$$

  Normalizando `y_0 = 1`, a variável de decisão é `z_k = y_k`, `k = 1..n`:

  $$\sum_{k=1}^{n} z_k K_k(i) \le -1 \quad \forall i \in [d,n], \qquad A(n,d) \le 1 + \sum_{k=1}^{n} \binom{n}{k} z_k .$$

  `check_dual_certificate` verifica isso **em `fractions.Fraction`**. Nenhum
  float no caminho da prova. Se o LP em float disser 40.0000001 e o racional
  disser 41, manda o racional.

## 2. O bug que o teste de falsificação pegou (e não era o teste)

Primeira versão: somava `k = 0..n` na restrição **e** usava
`1 + Σ_{k=0}^{n} C(n,k) y_k` no limite. São **duas normalizações diferentes
misturadas**. Resultado: certificou `A(8,4) ≤ 16` enquanto eu tinha construído
na mão um código de 20 palavras com d=4.

Um limite superior abaixo de um código verificado é **impossível**. Logo:
ou o certificador ou a minha referência estava errada.

Investiguei os dois lados em vez de escolher o que me agradava:

1. Corrigi a normalização (`y_0` fixo, soma de `k=1..n`) — não resolveu.
2. Rodei **SAT exato** (CaDiCaL, `pysat`, `records-lab/.venv`) para
   `A(8,4)`: `k≥16` SAT, `k≥17` UNSAT. Portanto `A(8,4) = 16`.
3. Consultei a tabela de A. E. Brouwer (`aeb.win.tue.nl/codes/binary-1.html`,
   consultada nesta sessão): **A(8,4) = 16**.

Veredito: **o certificador estava certo; o meu número de referência estava
errado** — eu tinha escrito `A(8,4)=20` de cabeça. O bug de normalização era
real mas não era a causa daquela violação específica.

`[FATO]` A(8,4)=16 (SAT exato + tabela publicada, duas fontes independentes).
`[HEURÍSTICA]` Toda tabela de referência escrita de memória neste projeto
precisa passar por SAT ou por fonte citada antes de virar critério de teste.

## 3. Validação do certificador

`loop/test_delsarte.py` — 41 casos contra a tabela de Brouwer:

    n_constructions: 5
    n_certificates: 41
    n_certified: 41
    n_violations: 0
    n_tight: 19

19 de 41 certificados são **apertados** (`UB = A(n,d)` exato). Os 22 restantes
são frouxos, com folga de 1 a 256. Zero violações.

Sanidades internas no módulo:
- Ortogonalidade de Krawtchouk: `Σ_i C(n,i) K_k(i) K_l(i) = 2ⁿ C(n,k) δ_kl` — assert.
- Simetria **pesada**: `C(n,i) K_k(i) = C(n,k) K_i(k)` — assert.
  A versão sem peso (`K_k(i) = K_i(k)`) é **falsa**; é o erro clássico. Foi
  assertado errado na primeira escrita e caiu no teste.

## 4. Onde o Delsarte puro NÃO morde

`loop/probe_open.py` sobre os 20 intervalos **abertos** da tabela de Brouwer
(`OPEN_GAPS` em `test_delsarte.py`), certificador exato, cache em disco:

    n_cases: 20
    n_certified: 20
    n_closes: 0
    n_improves_lit: 0
    tight_vs_lit: 1
    best_gain: 0

| n | d | LB lit | UB lit | UB Delsarte | ganho | residual |
|---|---|---|---|---|---|---|
| 17 | 4 | 3072 | 3276 | 3641 | −365 | 569 |
| 18 | 4 | 6144 | 6551 | 6554 | −3 | 410 |
| 19 | 4 | 12288 | 13102 | 13108 | −6 | 820 |
| 20 | 4 | 24576 | 26168 | 26215 | −47 | 1639 |
| 21 | 4 | 40960 | 43688 | 47663 | −3975 | 6703 |
| 17 | 6 | 260 | 340 | 426 | −86 | 166 |
| 18 | 6 | 512 | 673 | 683 | −10 | 171 |
| 21 | 10 | 42 | 47 | 64 | −17 | 22 |
| 22 | 10 | 64 | 84 | 96 | −12 | 32 |
| 25 | 12 | 52 | 55 | 76 | −21 | 24 |
| 28 | 12 | 192 | 288 | 288 | 0 | 96 |

(11 de 20 linhas; completa em `loop/open_gaps.json`.)

Leitura dura: **o Delsarte exato que implementei é pior que os limites
superiores já publicados em 20 de 20 casos, e nunca melhora nenhum.** Os
valores publicados vêm de LP com restrições de tripla/distância adicional,
Delsarte em grafos de associação mais finos, e programação semidefinida —
não do LP linear de ordem simples que montei.

`[FATO]` Medido. `[HEURÍSTICA]` O LP linear de 1ª ordem está esgotado para
esses `(n,d)`; qualquer ganho exige hierarquia mais alta (Lasserre/SDP ou
restrições de tripla), que é onde o custo deixa de ser barato.

## 5. O loop evolutivo: verifica tudo, alcança nada

`loop/evolve.py` — 4 ilhas, 120 iterações, mutação estrutural (flip, troca,
injeção), elitismo 4, crossover por corte, migração da melhor ilha.

    n=10 d=3  evoluido=  39  conhecido=  72  verificado=True  abaixo  1.47s
    n=11 d=3  evoluido=  62  conhecido= 144  verificado=True  abaixo  3.32s
    n=12 d=4  evoluido=  41  conhecido= 144  verificado=True  abaixo  1.35s
    n=13 d=4  evoluido=  50  conhecido= 256  verificado=True  abaixo  2.27s

    n_runs: 4   n_reached: 0   all_verified: true

Dois fatos:

1. **A camada 2 funciona.** Todos os 4 resultados passaram pela verificação
   exata — nenhum "resultado" inválido vazou. O loop nunca reportou um código
   que não fosse um código.
2. **A camada 1 é o gargalo.** Busca local sobre palavras-código cruas fica
   em **54%** do valor ótimo em (10,3), **43%** em (11,3), **28%** em (12,4),
   **20%** em (13,4). Em (13,4) o loop acha 50; o código de Hamming encurtado
   dá 256.

Tradução: em 1950, Hamming e Golay construíram esses códigos com estrutura
algébrica. Mutação cega em 2026 chega a um quinto disso. **O gerador precisa
ser sensível a estrutura** — semear com construções algébricas (Hamming,
simplex, Reed-Muller, produto, encurtamento, perfuração, concatenação) e
deixar o loop evoluir **a composição** dessas operações, não os bits.

`[FATO]` Medido. `[HIPÓTESE, confiança média]` Busca sobre o espaço de
composições de operações algébricas (profundidade ≤ 6) recupera os valores
ótimos conhecidos e tem chance de melhorar os intervalos abertos, porque o
espaço de composições contém as construções que geraram os LBs publicados.
`[ESPECULAÇÃO]` Melhorar um LB aberto em (21,6) ou (23,10) é plausível nessa
arquitetura; fechar um intervalo é improvável sem SDP.

## 6. O que NÃO foi feito (dito explicitamente)

- Não rodei LLM como gerador. Regra do projeto: nada de LLM em CPU; a GPU
  local tem 6 GB e não comporta modelo útil. `[FATO]` sobre a regra;
  `[HEURÍSTICA]` que busca estrutural substitui bem nesse regime.
- Não implementei SDP nem hierarquia de Lasserre. O LP de 1ª ordem está
  medido e é insuficiente (§4).
- Não toquei nos casos abertos com gerador algébrico ainda. É o próximo passo
  e a única coisa nesta linha que ainda pode dar número novo.
- `A(8,4)` e todos os `KNOWN_A` foram corrigidos para a tabela de Brouwer.
  Os intervalos abertos foram lidos da mesma página nesta sessão e podem
  mudar; quem for usar precisa reconferir a fonte e a data.

## 7. Próximos 3 passos (48 h)

1. Gerador algébrico: implementar `hamming`, `simplex`, `reed_muller`,
   `produto`, `encurtar`, `perfurar`, `concatenar` como operadores fechados
   sobre `(n, palavras, d)`. Objetivo verificável: reproduzir **todos** os
   LBs de Brouwer para `n ≤ 28, d ∈ {4,6,8,10,12}`. Se reproduzir, o
   gerador está correto; se não, ainda falta operador.
2. Loop sobre composições (profundidade ≤ 6) com o verificador deste módulo,
   rodando em background com cache. Métrica: LBs acima da tabela em qualquer
   casela aberta, cada um com certificado construtivo verificado.
3. Registrar cada resultado em `docs/` com número, comando e caminho do JSON.
   Se o passo 2 não produzir nada em 24 h de CPU, encerrar a linha e dizer
   isso no índice — não deixar rodando como se estivesse "quase".
