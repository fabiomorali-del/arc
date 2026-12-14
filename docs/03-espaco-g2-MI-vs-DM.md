# 03 — Espaço g2: a inércia modificada prediz área zero? (SPARC)

Data: 2026-12-14 · Dado e hash: os mesmos do docs/01 · Script: `scripts/g2_space_test.py`

## A previsão

Ghari, Haghi & Amiri (arXiv:1710.03096v3) mostram que, no plano
`(g_N, g_tot)` — aceleração newtoniana dos bárions contra aceleração
observada — as curvas de rotação desenham um laço fechado.

- **Inércia modificada (MI):** o laço tem **área zero**; os ramos interno
  (r < r_N) e externo (r ≥ r_N) **coincidem**. `r_N` é o raio onde `g_N` é máximo.
- **Matéria escura com core:** laço fechado com **área ≠ 0**.

É uma previsão de **forma**, não de normalização: não depende de M/L, desde
que o mesmo Υ seja usado nos dois ramos. É mais dura que um ajuste global,
porque exige que a mesma função descreva dois pedaços diferentes da curva.

## Resultado

Medida: ajuste `log g_tot = a + b log g_N` no ramo **interno**, previsão do
ramo **externo**, resíduo normalizado pelo erro de `V_obs` (dlog g = 2dV/V).

36 galáxias do SPARC com ≥8 pontos e ≥3 pontos internos / ≥2 externos.

| teste | mediana do resíduo | q16 | q84 | fração <3σ |
|---|---|---|---|---|
| **interno → externo (previsão de MI)** | **3,45σ** | 1,11σ | 14,15σ | 0,47 |
| invertido: externo → interno | 1,48σ | 0,50σ | 4,85σ | 0,78 |
| pareamento radial embaralhado | 9,59σ | 4,03σ | 80,39σ | 0,14 |

Em dex: real 0,387, embaralhado 1,633.

## Leitura

**O controle negativo funciona** — embaralhar piora por fator 2,8 em dex e
2,8× em sigma. Existe estrutura nos dados, e a medida a captura.

**A previsão de área zero não é cumprida**, mas a assimetria é o achado real:

- interno→externo dá 3,45σ; externo→interno dá 1,48σ. **Fator 2,3.**
- Se MI valesse, os dois seriam ~0 e simétricos. Não são.
- Se o laço fosse apenas ruidoso, os dois seriam iguais. Não são.

**[HIPÓTESE, confiança média]** A assimetria tem causa geométrica, não física:
o ramo interno é curto e quase reto em log-log (2–4 pontos), então o ajuste
de 2 parâmetros sobre 3 pontos é quase interpolação, e extrapola mal. O ramo
externo é longo e amostrado, então ajustá-lo é mais estável. Isso significa
que **a medida tem viés conhecido de direção** e o número 3,45σ não é puro
sinal de DM.

Isso é exatamente o tipo de coisa que invalida uma conclusão apressada: se eu
tivesse rodado só a direção que dá 3,45σ e reportado "MI refutada a 3,45σ",
seria um erro — o teste invertido derruba a interpretação.

## O que sobra de testável

O próximo passo honesto é aumentar o ramo interno sem perder o externo, o
que exige outra amostra: curvas com amostragem radial alta na região interna
(THINGS, LITTLE THINGS, ou o próprio SPARC com os pontos de HI incluídos em
vez dos pontos de Hα apenas). Com 3 pontos internos não se ajusta uma reta
sem que a extrapolação seja dominada por 2 parâmetros livres.

**Kill criteria:** se com ≥6 pontos internos por galáxia a assimetria
persistir em fator >2, ela é física e a MI cai na forma que 1710.03096
descreve. Se a assimetria desaparecer, era o viés de ajuste e a MI sobrevive
a esse teste — o que não a valida, apenas não a refuta por aqui.

## Registro de erro

Duas iterações antes de rodar: `np.polyfit(..., w=1.0)` levanta `TypeError`
(weights têm que ser array 1-D), e a primeira versão reportava só RMS em dex,
sem sigma. Normalizar pelo erro de `V_obs` é o que faz o número ser
comparável entre galáxias de qualidade diferente — sem isso, uma galáxia com
`eV/V = 0,01` domina a mediana e a estatística é ficção.
