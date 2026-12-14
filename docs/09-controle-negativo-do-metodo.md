# 09 — Controle negativo do próprio método: ele para ACIMA do ótimo

Data: 2026-12-14 · mesma sessão, após docs/08

## O teste que eu precisava ter feito primeiro

Se o meu pipeline "acha o ótimo", ele tem que reproduzir o ótimo em células
onde o ótimo é conhecido. Testei a descida com folga (`descend_k.py`) em n=10:

```
M0=140 -> desceu: 139,138,...,132,131 -> parede em 130
RESULTADO: k=131  (118.7 s, cover_ok=True)
```

**Mas K(10,1) ≤ 120 é publicado, e minha própria duplicação constrói 124.**

[FATO] O método produz 131 onde existe 124 (e provavelmente 120).
[FATO] Erro do meu método: **+11 palavras** em n=10.
Confiança: **alta** (código final verificado, semente registrada, reprodutível).

## O que isso invalida, e o que não invalida

**Invalida** a leitura forte de docs/08 §4. As 10 paradas em k=191 para n=11
não são evidência de que K(11,1)=192. São o mesmo platô local que para em 131
em n=10. Se o método erra +11 em n=10, não posso usar a parada dele como
limite inferior em n=11.

**Não invalida**:
- O pipeline reproduz UBs partindo do zero (n=11 192, n=10 131 ≤ 140).
- O verificador é independente e correto (3 gates + controle negativo).
- 3× de tempo não melhora nada (medido limpo em 12 corridas).
- O lifting foi falsificado por medição, não por argumento.
- A duplicação constrói 124 verificável em n=10.

## A hierarquia real dos meus geradores em n=10 (medida)

| gerador | k alcançado | verificado | observação |
|---|---|---|---|
| **duplicação de K(9,1)=62** | **124** | sim | construção, 1 linha |
| descida com folga (ruin&rebuild) | 131 | sim | 118,7 s |
| SLS a k=120 fixo | 22 descobertos | — | não fecha |
| ruin&rebuild aleatório k=124 | 11 descobertos | — | não fecha |
| greedy + remoção | 144 | sim | baseline |
| UB publicada | **120** | — | não reproduzida |

A construção **bate** toda busca que tentei por 7 palavras. Isso é
consistente com tudo que medi hoje: busca local não vê o basin da construção.

## Consequência honesta para o objetivo do Fabio

O que este experimento entrega não é recorde. É a **topologia medida** do
espaço: existe um basin construtivo (duplicação, 1 linha, ótimo local por
construção) separado do basin de busca local (131 com 118 s de CPU). O que
falta—e é o próximo experimento real—é **atravessar entre basins**, que é
exatamente o que a literatura chama de "structured codes" e o que eu ainda
implementei de forma rasa (`constructors.py` só achou ham7>D>D>D=128).

## Regra que fica (a lição de método)

Antes de declarar "parede" numa célula aberta, o MESMO pipeline precisa
parar em cima do ótimo em pelo menos uma célula fechada vizinha. Meu
pipeline para em 131 em n=10 (ótimo 124/120). Logo o "parede em 191" de
n=11 não é parede: é a mesma cegueira. Sem esse controle, eu teria escrito
um resultado falso com números verdadeiros — o pior tipo de erro.
