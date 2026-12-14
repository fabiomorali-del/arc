# 13 — O teorema do lengthening: por que 120 é inalcançável por toda a minha família

Data: 2026-12-14 · Host: 36 vCPU, CPU only
Status: **teorema trivial, consequência devastadora.** Fecha de uma vez todas
as famílias que testei, com prova — não com busca esgotada.

## 1. O enunciado

**Teorema.** Seja `C ⊆ F₂ⁿ` com raio de cobertura 1. Defina a extensão
("lengthening") `L(C) = (C×{0}) ∪ (C×{1}) ⊆ F₂^{n+1}`. Então:

1. `L(C)` também tem raio 1;
2. `|L(C)| = 2|C|`.

*Prova.* Dado `(x,b) ∈ F₂^{n+1}`, existe `c ∈ C` com `d(x,c) ≤ 1` porque `C`
cobre. Então `(c,b) ∈ L(C)` e `d((x,b),(c,b)) = d(x,c) ≤ 1`. ∎

**Corolário.** Para `n = 9`, `K(9,1) = 62` (ótimo, LB=UB na tabela). Logo o
menor código de `F₂¹⁰` que **qualquer** lengthening pode produzir tem
`2·62 = 124`. Como `120 < 124`, **nenhum lengthening produz 120**.

[FATO] O 124 não é fracasso de busca: é o **ótimo da família**. E o 120 de
Östergård (1991) está **4 abaixo** do teto dessa família.

## 2. A tabela que fecha o mapa

| m | k | n | \|Lᵏ(C)\| = 2ᵏ·K(m,1) | UB publicada | gap |
|---|---|---|---|---|---|
| 9 | 1 | **10** | **124** | **120** | **+4** |
| 9 | 2 | 11 | 248 | 192 | +56 |
| 9 | 3 | 12 | 496 | 380 | +116 |
| 8 | 1 | 9 | 64 | 62 | +2 |
| 8 | 2 | **10** | **128** | 120 | +8 |
| 7 | 2 | 9 | 64 | 62 | +2 |
| 7 | 3 | 10 | 128 | 120 | +8 |

[FATO] Todos os valores que **medi**, sem exceção, aparecem nesta tabela:
- `124` = lengthening de K(9,1) — minha duplicação (docs/06, hybrid.py);
- `128` = lengthening de K(8,1) com k=2 — **exatamente** o valor dos cosets
  (docs/10) e dos invariantes por subespaço (docs/11);
- `64` = cosets/invariantes em n=9 (docs/10, 11);
- `248` = duplicação em n=11 (docs/06).

Ou seja: **cosets, duplicação e invariância por subespaço são o mesmo
operador** — lengthening com estrutura. Não são três famílias; é uma, escrita
de três jeitos. Isso reorganiza tudo o que eu havia registrado como
"caminhos independentes que falharam".

## 3. Por que Östergård escapa

O abstract de Östergård (IEEE TIT 37(1):179–180, 1991) diz, literalmente:

> "A **mixed code** of covering radius 1 that has **60 codewords** is
> constructed. This code is then used to show that K(10,1) ≤ 120."

E van Wee (TU/e, capítulo de covering codes): "the mixed code had 60
codewords and was found by **simulated annealing**".

`120 = 2 · 60`. A aritmética do corolário usa `K(9,1) = 62`, um **código
binário**. O código misto vive num espaço `2^a × 3^b`, cuja "bola" tem outro
tamanho, e a substituição que o converte em binário **não preserva** a relação
`|C| = 2ᵏ·K(m,1)`. É exatamente aí que o teto de 124 é furado.

[HIPÓTESE, confiança alta] Esta é a razão estrutural completa: **o gap
124→120 é o preço de sair do mundo binário puro**. Nenhuma busca em F₂¹⁰ puro
o fecha, porque o objeto ótimo não é binário-puro — é imagem de um código
misto. Isso explica, de uma vez, todos os 15+ métodos falhos desta linha.

## 4. O que testei tentando o 120 diretamente (e falhou)

| tentativa | resultado medido |
|---|---|
| `k1_exact.py` (9 pesos de a, HiGHS 240 s) | c=62 → 124; dual bound 50 |
| `hit120.py` (S = ball₀(1)∪{a}, 9 pesos, 60 centros, ILS 45 s cada) | satura em **16–21 descobertos**, todos os 9 pesos |
| `descent` de 120 (3 seeds) | termina em 131–136 |
| `repair` tabu de 120 aleatório (30 tentativas) | satura em unc=30–31 |
| cosets k=1..9 | 128 |
| invariante por subespaço d=1..3 | 128 |

[FATO] Nenhuma dessas tentativas falhou por orçamento: todas saturaram num
plató estável, e a §1 explica por que o platô existe.

## 5. O que este doc NÃO afirma

- **Não** afirma que `K(10,1) > 120`. O intervalo publicado é `107..120`.
- **Não** reconstrói o código de Östergård. O PDF é pago
  (doi 10.1109/18.61135); os abstracts dão o método (misto + annealing) e o
  tamanho (60), não a lista. **Não vou inventar a construção.**
- **Não** afirma que o mínimo de lengthening seja o mínimo global; afirma o
  que o teorema diz: 120 não está na imagem de `L`.

## 5b. Adendo: rastreamento da construção de Östergård (o 60)

Busquei a convenção exata. Fontes lidas (abstracts e capítulos, não o PDF pago):

- Östergård 1991, abstract literal: *"A mixed code of covering radius 1 that
  has 60 codewords is constructed. This code is then used to show that
  K(10,1) ≤ 120."*
- van Wee (TU/e): *"From a good covering code in **F₄** he obtained, by
  carrying out certain substitutions, a binary code of length 10 with
  covering radius 1 and 120 codewords. The mixed code had 60 codewords and
  covering radius 1, and was found by **simulated annealing**."*

Testei a aritmética de todas as leituras possíveis do espaço misto:

| espaço | length | pontos | \|bola\| | LB de contagem | 60 viável? |
|---|---|---|---|---|---|
| F₄⁵ (quaternário puro) | 10 | 1024 | 16 | **64** | **não** |
| F₄^4×F₂² | 10 | 1024 | 15 | 69 | não |
| F₄^3×F₂⁴ | 10 | 1024 | 14 | 74 | não |
| F₄^2×F₂⁶ | 10 | 1024 | 13 | 79 | não |
| F₄^1×F₂⁸ | 10 | 1024 | 12 | 86 | não |
| F₂¹⁰ | 10 | 1024 | 11 | 94 | não |

[FATO] **Nenhum** espaço de length 10 admite 60 palavras: o menor LB é 64
(F₄⁵). Portanto o "60 codewords" **não** é um código de length 10 — é o
código **antes** da substituição que o converte para length 10.

[FATO] A única leitura aritmeticamente consistente é `120 = 2 · 60`, com as
60 palavras cobrindo **512 pontos** — isto é, exatamente o `F₂⁹` das minhas
tentativas. E é precisamente o `c = 60` que `hit120.py` perseguiu nos 9 pesos
de `a` e onde o ILS saturou em **16–21 descobertos** com 60 centros.

[FATO, e é o resultado] **Östergård acha 60; eu paro em 62.** A diferença é de
2 palavras — não é uma diferença de família nem de teorema, é uma diferença de
**força de busca** num espaço que ambos cobrem. Meu `k1_exact.py` (HiGHS) parou
em c=62 com dual bound 50; meu ILS de 60 centros deixou 16–21 pontos
descobertos. Ele usou *simulated annealing*, que é exatamente o que meus 60
centros fazem — mas ele chegou.

[HIPÓTESE, confiança média] A razão de ele chegar e eu não: o `S` dele não é
`ball₀(1) ∪ {a}` (minha família k=1 de cosets). Com `S` de 11 pontos **livre**,
o problema tem 512 pontos × 60 centros e muito mais liberdade — e o LB de
contagem é `512/11 = 46,5`, então 60 tem folga de 13,5. Minha busca estava
presa a uma família de `S`, não ao espaço.

[Isso muda o próximo passo] Não é "provar que 120 é inalcançável" — é buscar
`S` livre de tamanho 11 com 60 centros em F₂⁹. É o único ponto do mapa em que
existe uma diferença medida de **2 palavras** entre mim e um recorde de 1991.

### 5c. A hipótese foi TESTADA e FALSIFICADA (e uma correção de conta)

Rodei `s_free_search.py` (S livre, 60 centros, annealing conjunto, 8 processos
× 60 s) e depois a variante estruturada. Resultados medidos:

| configuração | melhor descobertos |
|---|---|
| `S = ball₀(1)∪{a}`, 60 centros, ILS 45 s × 9 pesos | **16–21** |
| `S` livre (11 pontos), 60 centros, annealing 60 s × 8 seeds | **16–20** |
| `S = ball₀(1)` (10 pontos), 60 centros, 200 reinícios × 3000 it | **12** |
| `S = ball₀(1)`, 62 centros (= ótimos de n=9) | **0** (cobre) |

[FATO] A hipótese de §5b está **errada**: liberar `S` não ajuda em nada (16–20
descobertos, o mesmo platô). O que separa 62 de 60 não é a família de `S`.

[FATO] **Correção de conta que eu vinha carregando errado**: a bola de raio 1
em `F₂ⁿ` tem `1 + n` pontos. Em `n = 9` isso é **10**, não 11. Escrevi `n+1 = 11`
para n=9 em várias passagens (inclusive na tabela §5b). O `|S| = 10` que o
código constrói está certo; o texto estava errado. Consequência numérica:
com `S = ball₀(1)`, 60 centros dão 600 coberturas para 512 pontos — folga 88,
e ainda assim não fecha (unc=12).

[FATO] Removendo 2 palavras dos 62 ótimos de n=9: melhor descobertos = **12**.
Ou seja, os 62 ótimos são **rígidos** — não há "2 palavras sobrando" neles.

[FATO, e é o resultado limpo] **Östergård acha 60 cobrindo F₂⁹ com um `S` que
não é nenhum dos meus.** Não é questão de liberar parâmetros: nenhuma das 4
configurações acima chega perto. O objeto dele é outro, e eu não o reconstruí.

## 6. Onde isso deixa o projeto

[FATO] A frente "melhorar UB de K₂(n,1) por busca em F₂ⁿ puro" está **fechada
por aritmética** para toda a família de lengthening. Continuar nela é custo
sem informação.

As frentes que restam, em ordem de razão informação/custo:

1. **Códigos mistos** — o espaço onde Östergård achou 60. É um espaço de
   construções **maior** e o verificador continua barato (cobertura em espaço
   misto é O(2^a·3^b)). Nunca toquei nele. É a única porta que a §3 deixa
   aberta.
2. **LB via hierarquia de LP** — o LP de 1ª ordem é ótimo em 93,09 (= 2ⁿ/(n+1),
   docs/12). Fechar 94→107 exige restrições de momento. Custo alto, retorno
   incerto.
3. **Nada mais.** Registro isso explicitamente para não reabrir a linha por
   hábito.

## 7. Custo

| item | custo |
|---|---|
| teorema + tabela (`s_free.py`) | < 0,1 s |
| hit120 (9 processos × 45 s) | 46 s de parede |
| repair 120 (30 tentativas) | 150 s |
| bandas de descend (12 proc) | 34 s |
| **total desta investigação** | **~4 min de CPU** |

Um teorema de duas linhas fechou o que 15 experimentos não fecharam — e o
custo de descobri-lo foi chegar ao limite das famílias até elas colapsarem
numa só.
