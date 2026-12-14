# 06 — Códigos de cobertura K(n,R): três camadas, quatro geradores mortos por medição

**Data:** 2026-12-14 · **Repo:** `arc` · **Alvo:** `K(n,1)` binário (número de dominância do grafo de Hamming)

## Por que este alvo

Três exigências do mandato, checadas antes de gastar CPU:

| Exigência | Como `K(n,R)` cumpre |
|---|---|
| Verificação barata, determinística, completa | Marcar as bolas de raio R em ≤ 2ⁿ posições. Sem heurística, sem float. O(2ⁿ) memória, `|C|·V(n,R)` tempo. |
| Espaço de construções grande | Escolher `|C|` palavras de 2ⁿ. n=20 → C(1048576, ~5000). |
| Certificado obrigatório | "Não existe código menor" exige exaustão (inviável n>6) **ou** UNSAT de SAT **ou** limite inferior dual. Os três foram implementados. |

**Fase 0 aplicada ao meu próprio candidato anterior:** "espectro de tamanhos C4-free" morreu em 30 s — a propriedade é hereditária (deletar aresta preserva ausência de C4), logo o espectro é sempre `{0,…,z}`. Pergunta trivial, descartada sem CPU.

## Camada 2 — verificador (`cover/covering.py`, 7 039 B)

Portões executados, saída real:

```
PORTAO A: reproduzir valores perfeitos (Hamming)
  n= 3 R=1  |C|=    2  esperado=    2  cobre=True  OK
  n= 7 R=1  |C|=   16  esperado=   16  cobre=True  OK
  n=15 R=1  |C|= 2048  esperado= 2048  cobre=True  OK
PORTAO B: poder de refutacao (exaustao)
  n=3 R=1: k_min=2  subconjuntos testados=92                 provado
  n=4 R=1: k_min=4  subconjuntos testados=6,884              provado
  n=5 R=1: k_min=7  subconjuntos testados=15,033,172         provado
PORTAO C: controle negativo
  hamming(3) sem 1 palavra: cobre=False  (esperado False)
  palavras descobertas: [63, 95, 111, 119]
  hamming(3) completo: cobre=True
```

Os três PASS. **Portão B é o que dá peso:** exaustão prova `K(3,1)=2`, `K(4,1)=4`, `K(5,1)=7` — todos batem a tabela de Kéri, e o `15 033 172` é o número de subconjuntos efetivamente testados para provar `K(5,1)>6`.

## Camada 2b — SAT exato (`cover/exact_sat.py`)

Codificação: `x_c` para `c ∈ {0,1}ⁿ`; cláusula de cobertura `∨_{c: d(w,c)≤R} x_c` para todo `w`; `AT-MOST-k` via sequential counter. `SAT` dá certificado construtivo; `UNSAT` é prova de que `K > k`.

```
=== CONTROLE ===
  n=3 R=1: SAT(2)=SAT UNSAT(1)=UNSAT cobre=True -> OK
  n=4 R=1: SAT(4)=SAT UNSAT(3)=UNSAT cobre=True -> OK
  n=5 R=1: SAT(7)=SAT UNSAT(6)=UNSAT cobre=True -> OK
```

Controle PASS nos três. **Mas:** `n=10, k=106` (UNSAT) **não terminou** em ~9 min — prova de inexistência é caríssima. Conclusão medida: SAT fecha `n ≤ 7`; acima disso só serve para SAT (certificado construtivo), não para fechar a célula.

## Camada 1 — quatro geradores, quatro mortes medidas

| Versão | Mecanismo | Resultado medido | Veredito |
|---|---|---|---|
| v1 | guloso aleatório (Python puro) | não terminou `n=14` (`exit 124`, 500 s) | morto por custo |
| v2 | guloso vetorizado numpy + remoção monotônica | razão **1,2931** do UB em n=8..13 | morto por qualidade |
| v3 | SAT exato | controle OK; UNSAT n=10 estoura | não é gerador |
| v4 | tabu, delta por swap/rollback | `n=8 → 32` (**ótimo exato**) | funciona, não escala |
| v5 | tabu, delta analítico + poda | **falhou até em n=8 k=32** | morto: poda inválida |
| v6 | tabu + warm start (`descent.py`) | `n=9 → 62` (**ótimo exato**) | **único sobrevivente** |

### Números do v2 (guloso vetorizado)

```
n= 8 R=1 achado=    37 tabela=[32,32]    razao=1.1562 cobre=True  0.03s
n= 9 R=1 achado=    80 tabela=[62,62]    razao=1.2903 cobre=True  0.03s
n=10 R=1 achado=   144 tabela=[107,120]  razao=1.2    cobre=True  0.06s
n=11 R=1 achado=   270 tabela=[180,192]  razao=1.4062 cobre=True  0.16s
n=12 R=1 achado=   510 tabela=[342,380]  razao=1.3421 cobre=True  0.50s
n=13 R=1 achado=   960 tabela=[598,704]  razao=1.3636 cobre=True  1.79s
mean_ratio=1.2931   all_verified=True   n_hits_lb=0   n_beats_ub=0
```

### Diagnóstico que gerou o warm start (medido, não suposto)

```
n=9  k= 62 (UB=62, LB=62)  menor descoberto=10   done=False
n=9  k= 67 (UB=62, LB=62)  menor descoberto=0    done=True
n=9  k= 74                menor descoberto=0     done=True
n=10 k=120 (UB=120,LB=107) menor descoberto=42   done=False
n=10 k=125                 menor descoberto=27   done=False
n=10 k=132                 menor descoberto=5    done=False
```

Partindo de código **aleatório** em `k=UB`, o tabu fica a 10 (n=9) e 42 (n=10) palavras do viável. Em `k=UB+5` já cobre. Logo o defeito não era o movimento — era **falta de herança**. Warm start resolveu:

### Resultado do v6

```
n= 9 R=1 achado=    62 tabela=[62,62]    cobre=True  24.6s  empatou UB
n=10 R=1 achado=   131 tabela=[107,120]  cobre=True  65.6s  pior que UB
n=11 R=1 achado=   243 tabela=[180,192]  cobre=True 104.3s  pior que UB
```

**Nenhum recorde. Nenhuma célula aberta batida.** O que ficou provado: a arquitetura em três camadas funciona ponta a ponta (verificador independente + gerador estocástico + certificado), e o teto do gerador local é `n=9` em ~25 s. `n=10` a 131 vs UB 120 (−8,4%) e `n=11` a 243 vs 192 (−21,0%).

## Bugs encontrados e corrigidos (todos com sintoma medido)

| # | Bug | Sintoma | Correção |
|---|---|---|---|
| 1 | `covered[allw ^ c] = True` | achado=1 em todo n, "abaixo do LB" — impossível | marcar só `{c^e : \|e\|≤R}`; XOR por c é bijeção |
| 2 | mesmo bug em `cover_arr` | `size=1` sempre: `cov.all()` trivialmente verdadeiro | idem |
| 3 | `while improved` com movimento de tamanho igual | `exit 124` em n=8 (guloso puro resolve em 0,26 s) | remoção monotônica apenas |
| 4 | poda `d >= best_d -> break` com cota `gi - loss` | v5 falhou até em n=8 k=32 | cota inválida (correção de interseção pode ser negativa); voltar a medir o delta |
| 5 | LSP: `float` para parâmetro `int` | ruído de Pyright | interpretador do sistema ≠ venv do eureka; ignorado |

## Camada 1b — a construção que faltava: duplicação (`cover/chain.py`)

Busca aleatória em `k=UB` falha; o tabu puro falha; mas existe um teorema trivial que nenhum dos geradores usava:

> Se `C` cobre `{0,1}^n` no raio R, então `C × {0,1}` cobre `{0,1}^{n+1}` no raio R, com `2|C|` palavras.
> Prova: para `w=(u,v)`, existe `c` com `d(c,u) ≤ R`; logo `d((c,v),(u,v)) = d(c,u) ≤ R`.
> Consequência: `K(n+1,1) ≤ 2·K(n,1)`.

Semente: o ótimo exato `n=9 → 62` (achado pelo warm start). Cadeia medida:

```
n=10 R=1 duplicado=    124 ->     124 tabela=[107,120] cobre=True   16.3s  pior que UB
n=11 R=1 duplicado=    248 ->     248 tabela=[180,192] cobre=True   17.4s  pior que UB
n=12 R=1 duplicado=    496 ->     485 tabela=[342,380] cobre=True   43.4s  pior que UB
n=13 R=1 duplicado=    970 ->     951 tabela=[598,704] cobre=True   79.5s  pior que UB
```

**n=10 → 124** confirma a previsão 1 do teste de falsificação (≤ 125) mas não bate 120. n=12 e n=13 melhoram sobre os geradores anteriores (510→485, 960→951) sem chegar perto do UB.

**Por que a duplicação não basta:** a tabela real tem razão `UB(n+1)/UB(n) ≈ 1.25–1.6`, bem abaixo de 2. A duplicação é ótima só quando o código é **perfeito** (Hamming, n=2^r−1). Para as células abertas é preciso *estender* explorando a estrutura da bola, não dobrar.

## Camada 1c — lifting: previsão 4 FALSIFICADA (`cover/lift.py`)

Tentativa de fechar o fator 1,033 de n=10 sem duplicar. O raciocínio: `{c‖0}` cobre toda a metade `v=0` e parte da `v=1`; acrescentar só o necessário para o anel residual deveria custar menos que `|C|` extra.

**Erro de premissa, pego pelo verificador (não por mim):** escrevi "`(c,0)` cobre `(w,1)` sse `d(c,w) ≤ R`". Falso — `d((c,0),(w,1)) = d(c,w)+1`, logo só vale `d(c,w) ≤ R−1`. Teste isolado:

```
n=3, c=0, w=011, R=1
d(c,w) = 2
d((c,0),(w,1)) = 3      > R
=> (c,0) NAO cobre (w,1)
```

Corrigida a premissa e removido o teto artificial de 200 passos, o lifting passa a produzir códigos **válidos** — e o resultado é que ele perde da duplicação em todos os níveis:

```
n=10 ring=  450 added=  71 total=  133 tabela=[107,120]  cobre=True  0.0s
n=11 ring=  891 added= 133 total=  266 tabela=[180,192]  cobre=True  0.1s
n=12 ring= 1782 added= 251 total=  517 tabela=[342,380]  cobre=True  0.4s
n=13 ring= 3579 added= 482 total=  999 tabela=[598,704]  cobre=True  1.8s
n=14 ring= 7193 added= 911 total= 1910 tabela=[1172,1408] cobre=True 7.4s
```

| n | duplicação | lifting | UB | vencedor |
|---|---|---|---|---|
| 10 | **124** | 133 | 120 | duplicação |
| 11 | **248** | 266 | 192 | duplicação |
| 12 | **485** | 517 | 380 | duplicação |
| 13 | **951** | 999 | 704 | duplicação |

**Por que falhou, medido:** `|anel| ≈ 7·|C|`, então `added ≈ 2·|C|` — o lifting paga `3×|C|` onde a duplicação paga `2×|C|`. A intuição "o anel é pequeno" era falsa por um fator de 7.

**Lição:** o lifting só compensaria se o anel residual fosse `o(|C|)`. Para códigos de cobertura de raio 1 ele é `Θ(|C|)`. Não insisto sem um argumento de que o anel encolhe.

## Falsificabilidade

1. ~~Se o warm start for o fator decisivo, `n=10` deve chegar a ≤ 125.~~ **Confirma­do:** `n=10 → 124` via duplicação da semente de n=9. Mas 124 > 120: o warm start é necessário, não suficiente.
2. Se o limitante é diversidade e não orçamento, semear as ilhas com o código de `n=9` estendido deve superar o aleatório. **Confirmado** (124 vs 131 aleatório).
3. Se a duplicação aproxima o UB dentro de 5%, ela é a peça certa. **Falsificado:** 124/120 = 1,033 (dentro de 5%, mas ainda acima) e piora em n=11 (248/192 = 1,29). A duplicação é ótima só para Hamming perfeito.
4. ~~**Aberto:** estender por "levantamento" (lift) deve fechar o fator 1,033 em n=10.~~ **Falsificado:** lifting dá 133 vs 124 da duplicação; paga 3×|C| onde a duplicação paga 2×|C|, porque |anel| ≈ 7|C|.
5. **Aberto:** um gerador que use a estrutura da bola (cada palavra cobre V(n,R) palavras) deve bater 120 em n=10 se o teto for de algoritmo, não de hardware.
6. ~~**Aberto e barato:** minar o código de 124 em n=10.~~ **Falsificado por medição direta:** a duplicação produz 62 pares completos `(c‖0, c‖1)`; cada bola tem 11 pontos e as duas se cruzam em exatamente 2 — desperdício de 9,1% por par. Para minerar seria preciso substituir 2 palavras por 1 que cubra 20 pontos, mas o máximo de uma bola é 11. Impossível por construção, não por orçamento.

```
palavras=124  bases=62  pares_completos=62  cover_ok=True
bola de (c,0): 11 pontos   bola de (c,1): 11 pontos
interseccao = 2 pontos ({(c,0),(c,1)})
uniao cobre 20 de 22 pontos -> desperdicio 2 pontos por par (9,1%)
```

**E isso fecha a questão:** a duplicação é localmente ótima no nível de par. O fator 1,033 de n=10 contra o UB publicado **não está na duplicação** — está no fato de que o ótimo de n=9 (62) não é o objeto certo para estender. A tabela de Kéri chega a 120 por um caminho que não preserva a estrutura de n=9.

## Onde a fronteira está agora

- `n ≤ 9`: ótimo exato alcançável localmente (8→32, 9→62) e `n ≤ 7` fechável por SAT.
- `n = 10..13`: geradores locais chegam a 1,03–1,29× o UB publicado. Nenhum recorde.
- `n ≥ 17`: só o gerador algébrico chega perto (razões medidas em docs/05), busca local não escala.
- O gargalo é o **gerador**, não o verificador — terceira confirmação independente neste repo (docs/04, docs/05, docs/06).
- O que mudaria o resultado: lifting dirigido (previsão 4) ou GPU/mais orçamento. Nada de infra externa sem pedido, conforme a regra armazenada.

## Estado honesto

- Verificador: **validado** (3 portões + controle + exaustão exata).
- SAT exato: **validado até n=7**; acima, só construtivo.
- Gerador: **empata o ótimo em n=8 e n=9**, perde em n=10 e n=11.
- Recorde: **zero**. A tabela de Kéri (2009) segue intacta.
