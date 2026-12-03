---
title: "LC: uma linguagem para planear compras com orçamento"
subtitle: "Engenharia Gramatical 2026/27 — Projeto, Partes 1 e 2"
author: "Sungo Vicente"
date: "Dezembro de 2026"
lang: pt-PT
toc: true
toc-depth: 2
---

# 1. Introdução

Neste relatório descrevo a linguagem que desenhei para a Parte 1 do projeto de Engenharia Gramatical. A linguagem chama-se **LC**, de "lista de compras com controlo de orçamento".

A ideia é simples. Uma lista de compras normal é só texto solto, e por isso ninguém verifica se as contas fazem sentido. Com a LC, escrevo a lista como um pequeno programa: declaro valores, organizo os produtos por categorias com um limite de gastos e uso condições e ciclos quando preciso. Depois, o computador consegue verificar erros, por exemplo usar uma variável que nunca foi declarada ou somar uma quantidade com um preço.

O trabalho tem quatro partes, que correspondem às tarefas do enunciado:

1. o desenho da linguagem (secção 2);
2. a especificação léxica e sintática (secções 3 e 4);
3. a especificação semântica com uma gramática de atributos (secção 5);
4. a avaliação da qualidade da linguagem e da gramática (secção 7).

Usei o **Lark** para a análise sintática e o **LarkAG** para a gramática de atributos, que são as ferramentas da unidade curricular. O código e os testes estão na pasta do projeto (secção 6).

Este relatório é a versão estendida do da Parte 1. As secções 1 a 7 são as da Parte 1, sem alterações, e a Parte 2 (grafo de fluxo de controlo, análises estáticas, transformação e ferramenta) está nas secções 8 a 15.

# 2. Desenho da linguagem

## 2.1. Domínio e objetivo

O domínio são as **compras com orçamento**. A LC serve para descrever o que vou comprar, organizado por categorias (mercearia, limpeza, etc.), com a quantidade e o preço de cada produto e um limite de dinheiro para cada categoria.

- **Problema que resolve:** planear compras sem me esquecer do orçamento, e apanhar erros de contas antes de ir às compras.
- **Quem usa:** uma pessoa que quer organizar as suas compras, ou uma família que divide o orçamento por categorias.
- **Conceitos principais:** variáveis e constantes, três tipos de valores (`int`, `dinheiro` e `bool`), categorias com limite, itens com quantidade e preço, condições e ciclos.

## 2.2. Como as construções servem o objetivo

| Construção | Para que serve na LC |
|:------------------|:--------------------------------------------------|
| `categoria "X" limite 40.00eur { ... }` | Agrupa produtos e define quanto posso gastar nesse grupo. Pode ter categorias dentro de categorias. |
| `item "Arroz" qtd 2 preco 1.20eur;` | Um produto, com a quantidade e o preço por unidade. |
| `var meta : dinheiro = 5.00eur;` | Um valor que posso alterar, por exemplo uma meta de poupança. |
| `const teto : dinheiro = 100.00eur;` | Um valor fixo, por exemplo o orçamento total do mês. |
| `se ... senao ...` | Decide o que fazer conforme uma condição, por exemplo avisar se ultrapassei uma meta. |
| `repetir i de 1 ate 3 { ... }` e `enquanto ... { ... }` | Repete produtos ou cálculos. |
| `aviso "texto";` | Deixa uma mensagem para mim. |

O tipo `dinheiro` existe de propósito: um valor em euros escreve-se com o sufixo `eur` (por exemplo `1.20eur`) e não se mistura com números inteiros. Assim, a linguagem consegue detetar contas sem sentido, como somar 2 unidades com 3 euros.

## 2.3. Exemplo de um programa válido

```
// Compras do mes
const teto : dinheiro = 100.00eur;
var alertas : int = 0;

categoria "Mercearia" limite 40.00eur {
    var meta : dinheiro = 5.00eur;
    item "Arroz" qtd 2 preco 1.20eur;
    item "Leite" qtd 6 preco 0.85eur;

    repetir i de 1 ate 3 {
        item "Iogurte" qtd i preco 0.50eur;
    }

    se meta > 3.00eur {
        aviso "Meta alta";
    } senao {
        alertas = alertas + 1;
    }

    categoria "Limpeza" limite 10.00eur {
        item "Detergente" qtd 1 preco 2.50eur;
    }
}
```

## 2.4. Exemplos de programas inválidos

Estes programas estão certos na sintaxe, mas errados no significado, e é a gramática de atributos que os deteta:

| Programa | Porque é inválido |
|:----------------------------------|:------------------------------------|
| `x = 1;` | A variável `x` nunca foi declarada. |
| `var x : int = 1; var x : int = 2;` | `x` foi declarada duas vezes no mesmo sítio. |
| `const c : int = 1; c = 2;` | Uma constante não pode ser alterada. |
| `item "A" qtd 1 preco 2;` | O preço tem de ser `dinheiro`, e `2` é um `int`. |
| `categoria "A" limite 10 { }` | O limite tem de ser `dinheiro`. |
| `se 1 { }` | A condição de um `se` tem de ser `bool`. |
| `var x : dinheiro = 1.00eur * 2.00eur;` | Não se multiplica dinheiro por dinheiro. |

# 3. Especificação léxica

A linguagem tem os seguintes tipos de palavras (tokens). Os espaços, as mudanças de linha e os comentários não contam.

| Token | Descrição | Exemplos |
|:-------|:------------------------------------|:----------------------|
| `NAME` | Nome de uma variável: começa por uma letra ou `_`, seguido de letras, números ou `_` | `meta`, `total_1` |
| `INT` | Número inteiro | `0`, `12` |
| `MONEY` | Valor em dinheiro: um número seguido de `eur` | `1.20eur`, `100eur` |
| `STRING` | Texto entre aspas, numa só linha | `"Arroz"` |
| `CMP` | Operador de comparação | `<`, `<=`, `>`, `>=`, `==`, `!=` |
| Palavras-chave | 22 palavras reservadas | `var`, `const`, `categoria`, `item`, `se`, `senao`, `repetir`, `enquanto`, `e`, `ou`, `nao`, ... |
| Símbolos | 11 símbolos | `( ) { } * + - / : ; =` |
| Comentário | Começa por `//` e vai até ao fim da linha | `// compras do mes` |

As palavras-chave são: `ate`, `aviso`, `bool`, `categoria`, `const`, `de`, `dinheiro`, `e`, `enquanto`, `falso`, `int`, `item`, `limite`, `nao`, `ou`, `preco`, `qtd`, `repetir`, `se`, `senao`, `var` e `verdade`. Não podem ser usadas como nomes de variáveis.

# 4. Especificação sintática

A gramática livre de contexto (em BNF) tem 12 símbolos não terminais e 37 produções. A palavra "vazio" significa que a regra pode não ter nada.

```text
start  ::= stmts
stmts  ::= stmts stmt | vazio

stmt   ::= "var" NAME ":" tipo "=" expr ";"
         | "const" NAME ":" tipo "=" expr ";"
         | NAME "=" expr ";"
         | "categoria" STRING "limite" expr bloco
         | "item" STRING "qtd" expr "preco" expr ";"
         | "aviso" STRING ";"
         | "se" expr bloco ramo
         | "enquanto" expr bloco
         | "repetir" NAME "de" expr "ate" expr bloco

bloco  ::= "{" stmts "}"
ramo   ::= "senao" bloco | vazio
tipo   ::= "int" | "dinheiro" | "bool"

expr   ::= expr "ou" conj | conj
conj   ::= conj "e" rel | rel
rel    ::= soma CMP soma | soma
soma   ::= soma "+" prod | soma "-" prod | prod
prod   ::= prod "*" atomo | prod "/" atomo | atomo
atomo  ::= INT | MONEY | "verdade" | "falso" | NAME
         | "nao" atomo | "(" expr ")"
```

**Prioridade dos operadores.** Do que liga menos para o que liga mais: `ou`, depois `e`, depois as comparações, depois `+` e `-`, depois `*` e `/`, e por fim `nao` e os parênteses. Esta ordem vem de a gramática ter um nível para cada grupo (`expr`, `conj`, `rel`, `soma`, `prod`, `atomo`), por isso não precisei de regras extra para resolver ambiguidades.

**Estruturas aninhadas.** Um `bloco` pode conter outras instruções, incluindo outros blocos e categorias. É isto que permite uma categoria dentro de outra e um `se` dentro de um ciclo.

Escrevi a gramática em Lark e usei-a para gerar a árvore sintática do programa. Para o exemplo da secção 2.3, a árvore tem um nó por cada construção (`const_decl`, `var_decl`, `categoria`, `item`, `repeat_stmt`, `if_stmt`, ...) e confirmei à mão que a estrutura estava certa. Os programas com erros de sintaxe, como `var x : int = ;`, são recusados e o erro indica a linha e a coluna.

# 5. Especificação semântica (gramática de atributos)

## 5.1. O que a sintaxe não consegue verificar

Há regras da linguagem que não dependem só da forma do texto, mas do seu significado. Por exemplo, `x = 1;` está bem escrito, mas só faz sentido se `x` já tiver sido declarada. Estas são as propriedades que verifiquei:

1. Uma variável tem de estar **declarada** antes de ser usada.
2. Não se pode declarar duas vezes o mesmo nome **no mesmo âmbito**.
3. Uma `const`, e a variável de um `repetir`, **não podem ser alteradas**.
4. Os **tipos** têm de ser compatíveis:
    - a quantidade de um `item` é `int` e o preço é `dinheiro`;
    - o limite de uma categoria é `dinheiro`;
    - as condições de `se` e `enquanto` são `bool`;
    - os limites do `repetir` são `int`;
    - `+` e `-` só funcionam com dois valores do mesmo tipo (`int` ou `dinheiro`);
    - `*` aceita `int * int`, `dinheiro * int` e `int * dinheiro`, mas não `dinheiro * dinheiro`;
    - `/` aceita `int / int` e `dinheiro / int`;
    - `e`, `ou` e `nao` só funcionam com `bool`.

## 5.2. Regra de âmbito

Escolhi âmbito **por blocos**, com as seguintes regras:

- Cada `categoria` e cada bloco de `se`, `senao`, `enquanto` e `repetir` abre um novo âmbito.
- Uma variável vale desde a linha onde é declarada até ao fim do bloco onde está.
- Um bloco vê as variáveis dos blocos de fora.
- Dentro de um bloco posso declarar uma variável com o mesmo nome de uma de fora (a de dentro "esconde" a de fora). Mas não posso declarar o mesmo nome duas vezes no mesmo bloco.
- A variável do `repetir` só existe dentro do ciclo e é constante.

## 5.3. Os atributos

Usei dois tipos de atributos, tal como no NB06:

- **Herdados** (a informação desce pela árvore): `env` é a tabela de símbolos, com o nome, o tipo, se é constante e a profundidade do âmbito onde foi declarada; `depth` é a profundidade do âmbito atual.
- **Sintetizados** (a informação sobe pela árvore): `ty` é o tipo de uma expressão; `out` é a tabela de símbolos depois de uma instrução ou de uma lista de instruções.

| Atributo | Tipo | Onde existe | Significado |
|:--------|:-----------|:--------------------------------------|:------------------------------------|
| `env` | herdado | `stmts`, `stmt`, `bloco`, `ramo`, `expr`, `conj`, `rel`, `soma`, `prod`, `atomo` | Tabela de símbolos visível neste ponto |
| `depth` | herdado | `stmts`, `stmt`, `bloco`, `ramo` | Profundidade do âmbito atual |
| `out` | sintetizado | `stmts`, `stmt` | Tabela de símbolos depois da instrução |
| `ty` | sintetizado | `tipo`, `expr`, `conj`, `rel`, `soma`, `prod`, `atomo` | Tipo do valor (`int`, `dinheiro` ou `bool`) |

## 5.4. Como funciona

A tabela de símbolos começa vazia no `start`. Numa lista de instruções, cada instrução recebe a tabela que a anterior deixou (`stmt.env = stmts[2].out`), e devolve-a com a sua própria declaração, se tiver uma. Cada bloco passa a tabela para dentro e aumenta a profundidade em 1. Por isso, o que se declara dentro de um bloco não existe fora dele.

Dois exemplos das regras. A declaração de uma variável acrescenta o nome à tabela e verifica que ainda não existe no mesmo âmbito e que o tipo bate certo:

```text
stmt : "var" NAME ":" tipo "=" expr ";"
ER { expr.env = stmt.env;
     stmt.out = stmt.env mais (NAME -> tipo, nao constante, depth) }
CC { NAME nao existe em stmt.env com a mesma profundidade;
     expr.ty == tipo.ty }
```

E o uso de uma variável vai buscar o tipo à tabela, e dá erro se ela não existir:

```text
atomo : NAME
ER { atomo.ty = tipo de NAME em atomo.env }
CC { NAME existe em atomo.env -> "Variavel nao declarada" }
```

As **regras de avaliação** (`ER`) calculam os atributos. As **condições de contexto** (`CC`) são as verificações: se uma falhar, o programa é recusado com uma mensagem. A gramática completa, com todas as regras, está no Anexo A.

# 6. Implementação e testes

**Ferramentas.** Usei o Lark (versão 1.3.1) e o LarkAG (1.0.3), em Python. A gramática de atributos está no ficheiro `lc_ag.py`, a gramática de sintaxe isolada em `lc_gramatica.py`, e o programa de exemplo em `exemplo.lc`.

**Testes.** Escrevi 22 testes automáticos (`testes_lc.py`), e todos passam. 7 testam programas válidos e 15 testam programas inválidos: variável não declarada, redeclaração, alteração de constante, vários erros de tipos, variável fora do âmbito e variável do ciclo usada fora do ciclo.

**Um problema que encontrei.** Ao início, o programa de exemplo era recusado com "Variável não declarada", mesmo estando certo. Fui isolando casos pequenos e vi que só falhava quando havia `senao`. A causa era que o LarkAG usa por omissão um modo de leitura em que as palavras-chave não são palavras inteiras, e lia `senao` como `se` seguido da variável `nao`. Resolvi trocando o parser por um LALR, que lê cada palavra-chave como um todo. Depois disso passaram todos os testes.

**Aviso sobre o uso do LarkAG.** Quando uma condição de contexto falha, o LarkAG pára no primeiro erro. Por isso o programa só mostra um erro de cada vez.

# 7. Avaliação da qualidade

## 7.1. Métricas da gramática livre de contexto

Calculei estas métricas com um script (`metricas.py`), seguindo o NB07.

| Grupo | Métrica | Valor |
|:--------|:------------------------------------|:-----------|
| Tamanho | Terminais | 39 (inclui os espaços ignorados) |
| | Não-terminais | 12 |
| | Produções | 37 |
| | Produções unitárias (A → B) | 6 |
| | Comprimento do lado direito: médio / máximo | 2,54 / 7 |
| | Produções por não-terminal: média / máximo | 3,08 / 9 |
| Dependências | Arestas entre não-terminais | 20 |
| | Grau de entrada / saída médio | 1,67 / 1,67 |
| Parser | Estados LALR | 88 |
| | Entradas nas tabelas | 666 |
| | Conflitos | 0 |
| Forma | Recursão direta | sim, em 6 não-terminais |
| | Recursão indireta | sim (por exemplo `stmt -> bloco -> stmts -> stmt`) |
| | Tipo de recursão direta | à esquerda em 5 (`stmts`, `expr`, `conj`, `soma`, `prod`) e à direita em 1 (`atomo`) |
| | Notação | BNF puro (sem `*`, `+` nem `?`) |
| Léxico | Terminais flexíveis / fixos | 6 / 33 |
| | Palavras-chave / símbolos | 22 / 11 |
| | Comentários | de linha (`//`), sem blocos nem meta-informação |

**Como leio estes números.** A gramática é pequena e fácil de ler: 12 não-terminais e 37 produções, com regras curtas. O parser foi construído sem conflitos, o que quer dizer que a gramática é LALR(1) e que não há ambiguidades que o parser não consiga resolver. A recursão à esquerda nas listas e nos operadores é a que se dá bem com o LALR. A recursão indireta é necessária para a linguagem ter estruturas aninhadas. Usar só BNF puro é consistente em toda a gramática.

## 7.2. Métricas da gramática de atributos

| Métrica | Valor |
|:------------------------------------|:-----------|
| Atributos | 23 |
| Atributos herdados / sintetizados | 14 / 9 |
| Regras de avaliação (ER) | 84 |
| Condições de contexto (CC) | 24 |
| Atributos de tipo atómico (`int`, `str`) | 11 |
| Atributos de tipo estruturado (`dict`) | 12 |

Há mais atributos herdados do que sintetizados porque a tabela de símbolos tem de **descer** pela árvore até onde é usada. Os atributos estruturados são o `env` e o `out`, que são a tabela de símbolos. As 24 condições de contexto concentram as verificações, por isso as regras de avaliação ficam só com o cálculo dos valores. A especificação é declarativa: descreve as relações entre os atributos, e é o LarkAG que decide a ordem de avaliação.

## 7.3. Qualidade da linguagem

Avalio a LC segundo os fatores internos do NB07.

- **Expressividade.** A LC tem construções do próprio domínio (`categoria`, `limite`, `item`, `qtd`, `preco`) e o tipo `dinheiro`, e por isso uma lista de compras escreve-se de forma direta. Fora do domínio é pouco expressiva: não tem funções nem listas.
- **Documentação.** Tem comentários de linha com `//`. Não tem comentários de bloco nem documentação estruturada. As regras da linguagem estão escritas de forma formal na gramática de atributos, e isso também funciona como documentação que se consegue verificar.
- **Unicidade.** Há mais do que uma forma de repetir, com `repetir` (um número fixo de vezes) e `enquanto` (enquanto uma condição for verdadeira). Mas servem casos diferentes. Para o resto há uma só forma de escrever, por exemplo um `item` tem sempre `qtd` e depois `preco`, pela mesma ordem.
- **Consistência.** Todas as palavras-chave são minúsculas e sem acentos, e as instruções acabam todas com `;` ou com um bloco `{ }`. Há uma pequena exceção: os valores em dinheiro levam o sufixo `eur`, mas as quantidades não têm unidade.
- **Extensibilidade.** É fácil acrescentar novas instruções ou tipos: basta uma nova produção e as respetivas regras de atributos. Por exemplo, unidades (`kg`, `un`) ou novas categorias de aviso.
- **Escalabilidade.** Os blocos e as categorias aninhadas permitem organizar listas grandes. Os âmbitos evitam conflitos de nomes.
- **Fiabilidade.** É o ponto mais forte. A verificação de declarações, de constantes e de tipos apanha erros antes de a lista ser usada. A limitação é que só mostra o primeiro erro.
- **Modularidade.** É o ponto mais fraco: a linguagem não tem ficheiros nem módulos, e todos os programas são um único bloco de texto.

## 7.4. Limitações

- Só é mostrado o primeiro erro semântico de cada vez.
- Os comentários `//` são tirados do texto antes da análise semântica, em vez de serem tratados pela gramática de atributos.
- **Ainda não verifico se o custo dos itens ultrapassa o limite da categoria.** Isto precisa de calcular valores durante o programa, e é a ideia principal que quero tratar na Parte 2, com análise estática. **Na Parte 2 resolvi isto** com a análise de custos (secção 10).
- Não há unidades de medida (quilos, litros), funções nem listas.
- Não verifica se há categorias ou itens repetidos.

# 8. Parte 2: o que fiz

Na Parte 2 o enunciado pede quatro coisas: construir o **grafo de fluxo de controlo** dos programas, fazer pelo menos uma **análise estática**, fazer pelo menos uma **transformação** de programas, e juntar tudo numa **ferramenta** que se possa usar. Fiz as quatro, e acrescentei uma experiência que testa se as análises e a transformação estão certas.

**Não mudei a Parte 1.** A gramática, a gramática de atributos e a linguagem LC ficaram como estavam. A Parte 2 usa a árvore sintática que o Lark já produz, por isso é uma camada nova por cima do que já existia.

| O que o enunciado pede | O que fiz | Ficheiro |
|:---------------------------|:------------------------------------------|:----------------|
| Grafo de fluxo de controlo | Grafo com blocos e setas, desenhado em Mermaid e Graphviz | `lc_cfg.py` |
| Análise estática (1) | Deteção de código que nunca é executado | `lc_cfg.py` |
| Análise estática (2) | Custo de cada categoria contra o seu limite | `lc_custos.py` |
| Transformação | Otimizador: faz as contas com números e remove código morto | `lc_otimiza.py` |
| Ferramenta integrada | Comando `lc.py` e suporte para o VS Code | `lc.py`, `vscode-lc` |
| Validação | Testes automáticos e experiência com programas aleatórios | `testes_*.py`, `experiencia.py` |

# 9. Grafo de fluxo de controlo

## 9.1. O que é

O grafo de fluxo de controlo (CFG, do inglês *control-flow graph*) mostra **por que ordem o programa pode executar as instruções**. É feito de duas coisas:

- **blocos**: sequências de instruções que correm sempre seguidas, sem desvios no meio;
- **setas**: os caminhos possíveis de um bloco para outro. Nas decisões (`se`, `enquanto`, `repetir`) saem duas setas, uma para "verdadeiro" e outra para "falso".

Há sempre um bloco de **ENTRADA** e um de **SAÍDA**. Um ciclo aparece como uma seta que volta para trás.

## 9.2. Como o construí

Percorro a árvore sintática do programa e vou juntando as instruções simples no bloco atual. Quando encontro uma decisão ou um ciclo, abro blocos novos:

- `se` cria um bloco para o ramo "verdadeiro", outro para o "falso" (se houver `senao`) e um bloco onde os dois se juntam;
- `enquanto` cria um bloco para a condição, um para o corpo (com uma seta que volta à condição) e um para depois do ciclo;
- `repetir i de a ate b` funciona como um `enquanto i <= b`, com `i = a` antes e `i = i + 1` no fim do corpo. **Escolhi que os dois extremos contam**, ou seja, `repetir i de 1 ate 3` corre com i = 1, 2 e 3;
- `categoria` não cria blocos novos, porque não muda o fluxo. Marquei só o início e o fim da categoria dentro do bloco.

## 9.3. Exemplo

O programa `exemplo.lc` dá um grafo com 9 blocos e 10 setas:

![CFG do programa de exemplo](figuras/cfg_exemplo.png){ width=50% }

Repara no ciclo `repetir` (a seta que volta para a condição `i <= 3`) e na decisão `se meta > 3.00eur`, que se divide em dois ramos e volta a juntar-se.

## 9.4. Primeira análise estática: código que nunca é executado

Quando a condição de um `se` ou de um `enquanto` é uma **constante**, uma das setas é impossível. Marco essa seta como "inviável" (a tracejado) e depois procuro os blocos que já não se conseguem alcançar a partir da entrada. Esses blocos são código morto e ficam a vermelho.

Detetei estes casos: `se falso`, `se verdade ... senao` (o ramo `senao` morre), comparações como `1 > 2`, `enquanto falso`, `repetir i de 3 ate 1` e tudo o que vem depois de um `enquanto verdade`.

![CFG com código que nunca corre (a vermelho)](figuras/cfg_codigo_morto.png){ width=40% }

# 10. Análise estática do custo por categoria

## 10.1. A pergunta

Uma análise estática responde a uma pergunta **sem correr o programa**. A minha pergunta, que vem do domínio das compras, é:

> *O custo dos itens de cada categoria pode passar o limite dessa categoria?*

## 10.2. A ideia

Em vez de calcular um número, calculo um **intervalo**: o custo mínimo e o custo máximo possíveis. Quando tudo é conhecido, o intervalo é um só número (por exemplo 13.00). Quando algo é desconhecido, o intervalo é mais largo.

- O custo de um item é `qtd * preco`, com as contas feitas sobre intervalos.
- Num `se` cuja condição não se conhece, analiso os dois ramos e junto os resultados. Se a condição é constante, só conta o ramo que corre.
- Um `repetir` com limites constantes é "desdobrado": calculo volta a volta, com o valor certo de `i` em cada uma.
- Um `enquanto` (ou um `repetir` com limites desconhecidos) tem um número de voltas desconhecido. Por isso, as variáveis que mudam dentro do ciclo passam a poder ter qualquer valor, e o número de voltas fica entre zero e infinito.
- O custo de uma categoria inclui o das categorias que estão dentro dela.

## 10.3. O resultado

Comparo o custo com o limite e cada categoria fica num de três estados:

| Estado | Quando acontece | Significado |
|:--------|:------------------------------------------------|:-----------------------------|
| **OK** | o custo máximo é menor ou igual ao limite | cabe sempre |
| **AVISO** | o custo pode passar o limite, mas depende de valores desconhecidos | pode passar |
| **ERRO** | o custo mínimo já é maior que o limite | passa sempre |

Para o programa de exemplo:

```
[OK] categoria "Mercearia" (linha 5): custo 13.00 eur, limite 40.00 eur
  [OK] categoria "Limpeza" (linha 20): custo 2.50 eur, limite 10.00 eur
```

A Mercearia custa 13.00 (2.40 do arroz, 5.10 do leite, 3.00 dos iogurtes e 2.50 da Limpeza, que está lá dentro). Como o ciclo dos iogurtes é desdobrado, a análise sabe que a quantidade é 1, 2 e 3.

## 10.4. Porque é que a análise é segura

Esta análise **nunca diz "OK" quando o limite pode ser ultrapassado**, e nunca diz "ERRO" quando o programa pode caber. Em troca, pode dar avisos a mais: diz "pode passar" em casos onde na prática nunca passa. A isto chama-se uma **sobreaproximação**, e é a troca normal numa análise estática: prefere-se um aviso a mais a um problema que passa sem ser visto.

Um erro que encontrei nos testes mostra porque isto é importante. Eu estava a assumir que, depois de um ciclo, o corpo tinha corrido pelo menos uma vez. Mas um ciclo pode correr zero vezes, e então uma variável pode manter o valor antigo. Corrigi isto fazendo com que as variáveis alteradas num ciclo passem a "qualquer valor" também à saída.

# 11. Transformação: o otimizador

## 11.1. O que faz

O otimizador recebe um programa LC e devolve **outro programa LC mais simples que faz exatamente o mesmo**. Faz três coisas:

1. **Faz as contas que só têm números**: `2 + 1` passa a `3`, `10.00eur + 5.00eur` passa a `15.00eur` e `1 > 2` passa a `falso`.
2. **Remove o código que nunca corre**: `se falso`, `enquanto falso` e `repetir i de 3 ate 1`.
3. **Quando uma condição é sempre verdadeira, fica só o ramo que corre**: de um `se verdade {...} senao {...}` fica só o primeiro bloco.

Exemplo, com o ficheiro `exemplo_otimizar.lc`. Antes:

```
const teto : dinheiro = 100.00eur;
categoria "Festa" limite 10.00eur + 5.00eur {
    item "Bolo" qtd 2 + 1 preco 3.00eur;
    se 1 > 2 { aviso "isto nunca acontece"; }
    se verdade { item "Sumo" qtd 2 * 3 preco 0.50eur; }
    senao { aviso "nunca"; }
    enquanto falso { item "Fantasma" qtd 1 preco 1.00eur; }
    repetir i de 3 ate 1 { aviso "nunca corre"; }
}
```

Depois:

```
const teto : dinheiro = 100.00eur;
categoria "Festa" limite 15.00eur {
    item "Bolo" qtd 3 preco 3.00eur;
    item "Sumo" qtd 6 preco 0.50eur;
}
```

A árvore sintática passa de 41 para 13 nós.

## 11.2. Cuidados para não mudar o significado

Há casos em que simplificar seria perigoso, e por isso o otimizador não os toca:

- **Resultados negativos**: a linguagem não tem sinal de menos, por isso `1 - 3` fica como está em vez de virar `-2`.
- **Divisões**: não as calculo, para não depender de como se arredonda.
- **Blocos com declarações**: um bloco só é "aberto" para o nível de fora se não declarar variáveis, porque senão uma variável podia passar a esconder outra.
- **Números muito grandes**: se a conta não cabe, o otimizador deixa-a como está.

Implementei a transformação com um *Transformer* do Lark, que percorre a árvore de baixo para cima e substitui cada parte pela versão simplificada. Para escrever o resultado, fiz um conversor de árvore para texto que põe os parênteses só onde são precisos.

## 11.3. Como sei que está certo

Uma transformação só vale a pena se não mudar o comportamento. Verifico isso de três maneiras:

- o texto que o otimizador escreve volta a ser lido pelo Lark e dá **a mesma árvore**;
- otimizar duas vezes dá o mesmo resultado que otimizar uma (é **idempotente**);
- **corro o programa antes e depois** com um interpretador simples e comparo o custo real de cada categoria. Têm de ser iguais. Faço isto com programas aleatórios (secção 13).

Depois de otimizar, a ferramenta ainda verifica que o programa novo continua válido para a gramática de atributos.

# 12. Ferramenta integrada

## 12.1. O comando `lc.py`

Juntei tudo num só comando, que se usa na linha de comandos:

| Comando | O que faz |
|:----------------------------|:--------------------------------------------------------|
| `python lc.py verificar f.lc` | Verifica a sintaxe e as regras da linguagem |
| `python lc.py custos f.lc` | Mostra o custo de cada categoria contra o limite |
| `python lc.py cfg f.lc` | Gera o grafo (`f_cfg.md` e `f_cfg.dot`) e diz se há código morto |
| `python lc.py otimizar f.lc` | Gera `f_otimizado.lc` |
| `python lc.py diagnosticos f.lc` | Lista erros e avisos no formato que o VS Code entende |
| `python lc.py tudo f.lc` | Faz tudo o que é seguro, por ordem |
| `python lc.py testes` | Corre todos os testes automáticos |

Os erros aparecem com ficheiro, linha e coluna. Por exemplo:

```
erro_semantico.lc:7:1: erro: Variavel nao declarada
erro_limite.lc:2:1: error: A categoria "Festa" passa sempre o limite (custo 6.00 eur, limite 5.00 eur)
```

## 12.2. Saber a linha de um erro semântico

A gramática de atributos diz qual foi o erro, mas não diz em que linha. Para descobrir a linha, **corto o programa depois de cada instrução e verifico o pedaço**. A primeira instrução cujo pedaço já falha é a que tem o erro. Se essa instrução tem blocos lá dentro, repito o processo dentro deles. Isto dá a linha da instrução com o erro, mesmo quando está dentro de uma categoria dentro de outra.

## 12.3. VS Code

Fiz uma pequena extensão para o VS Code (pasta `vscode-lc`) que dá:

- **cores** nos ficheiros `.lc`: palavras-chave, tipos, valores em euros, textos e comentários;
- **erros e avisos sublinhados** na linha certa, através de uma tarefa que corre `lc.py diagnosticos` (atalho Ctrl+Shift+B).

Não fiz um servidor de linguagem completo (LSP). O que fiz cobre o essencial, que é ver os problemas enquanto escrevo.

## 12.4. Arquitetura

A ideia é simples: **o programa é lido uma só vez** e todas as partes trabalham sobre a mesma árvore sintática.

![Arquitetura da ferramenta](figuras/arquitetura.png){ width=75% }

- O **Lark** (`lc_gramatica.py`) lê o programa e constrói a árvore sintática. Se houver erro de sintaxe, a ferramenta pára aqui e diz a linha e a coluna.
- A **gramática de atributos** (`lc_ag.py`, com o LarkAG) verifica as regras que a sintaxe não apanha: tipos, âmbitos e constantes. Se houver erro, a ferramenta diz a linha da instrução.
- Com o programa válido, três módulos **independentes** usam a mesma árvore: o grafo de fluxo de controlo (`lc_cfg.py`), a análise de custos (`lc_custos.py`) e o otimizador (`lc_otimiza.py`). Nenhum depende dos outros, por isso posso mudar ou acrescentar um sem mexer nos restantes.
- O **`lc.py`** é a porta de entrada: lê o ficheiro uma vez, trata dos erros e chama o módulo certo. O VS Code usa o mesmo comando (`diagnosticos`), por isso o que vejo no editor é igual ao que vejo na linha de comandos.

Como o otimizador devolve uma árvore, o programa otimizado pode voltar a passar por qualquer módulo. Faço isso com a verificação semântica: o texto novo é verificado outra vez, para ter a certeza de que continua válido.

# 13. Testes e validação

## 13.1. Testes automáticos

| Ficheiro | O que testa | Testes |
|:--------------------|:---------------------------------------------|:-----:|
| `testes_lc.py` | Programas válidos e inválidos (Parte 1) | 22 |
| `testes_cfg.py` | Construção do grafo e código morto | 18 |
| `testes_custos.py` | Análise de custos, incluindo a experiência de segurança | 13 |
| `testes_otimiza.py` | Otimizador, incluindo a experiência de equivalência | 14 |
| `testes_ferramenta.py` | Localização de erros e formato das mensagens | 11 |
| **Total** | | **78** |

Todos passam. Corro-os todos com `python lc.py testes`.

## 13.2. Experiência com programas aleatórios

Os testes de exemplos escritos à mão só apanham os erros em que eu pensei. Por isso escrevi um gerador de programas LC aleatórios, com condições, ciclos, atribuições e categorias aninhadas, e um interpretador simples que **corre os programas de verdade**. Com isso verifico duas coisas:

1. **A análise de custos é segura**: o custo real de cada categoria cai sempre dentro do intervalo previsto, os "OK" nunca passam o limite e os "ERRO" nunca cabem nele.
2. **O otimizador está certo**: o custo real de cada categoria é igual antes e depois de otimizar.

Corri a experiência (`python experiencia.py`) com 2000 programas:

```
Programas gerados:            2000  (corridos: 1992, demasiado longos: 8)
Execucoes de categorias:      11872  -> todas dentro do intervalo previsto
Programas alterados pelo otimizador: 1354  -> todos com o mesmo resultado
  expressoes calculadas: 4827   instrucoes removidas: 230   'se' simplificados: 265
Nenhuma falha encontrada.
```

Esta experiência já me ajudou a encontrar um erro verdadeiro (o dos ciclos, na secção 10.4), que os meus exemplos escritos à mão não apanhavam. Também não prova que a análise está certa para todos os programas possíveis, mas dá-me muita confiança.

# 14. Limitações e trabalho futuro

- **O grafo só vê condições constantes.** Em `exemplo.lc`, a variável `meta` vale sempre 5.00eur, por isso o ramo `senao` do `se meta > 3.00eur` nunca corre. A análise de custos percebe isto, mas o grafo não marca esse ramo como morto, porque a condição tem uma variável. Uma melhoria era o grafo usar os valores conhecidos das variáveis.
- **O otimizador não propaga variáveis** (por exemplo, trocar `teto` pelo seu valor) nem calcula divisões. Também **perde os comentários** do programa original, porque o texto é reescrito a partir da árvore.
- **A análise de custos assume que as quantidades e preços podem ter qualquer sinal.** Um `enquanto` que muda variáveis dá um intervalo largo e, por isso, um aviso que pode ser a mais.
- **Só mostro o primeiro erro semântico**, porque o LarkAG pára no primeiro.
- **No VS Code** não há completação nem ir-para-a-definição, só cores e sublinhados.

# 15. Conclusão

Na Parte 1 desenhei a LC e especifiquei-a com uma gramática e uma gramática de atributos. Na Parte 2 usei essa base para três coisas: construir o **grafo de fluxo de controlo**, fazer duas **análises estáticas** (código que nunca corre e custo por categoria) e uma **transformação** (o otimizador), tudo integrado num comando `lc.py` e numa extensão para o VS Code.

O que mais me ajudou foi gerar programas aleatórios e corrê-los: encontrou um erro que os meus exemplos não apanhavam e dá-me uma prova prática de que a análise é segura e de que o otimizador não muda o significado. As limitações principais são que o grafo ainda só vê condições constantes e que o otimizador perde os comentários.

\newpage

# Anexo A — Gramática de atributos completa

Este é o conteúdo do ficheiro `lc_ag.py`. As linhas `IA` e `SA` declaram os atributos herdados e sintetizados. `ER` são as regras de avaliação e `CC` as condições de contexto, onde cada condição é seguida da mensagem de erro.

```text
IA(stmts) { env : dict, depth : int }
SA(stmts) { out : dict }
IA(stmt)  { env : dict, depth : int }
SA(stmt)  { out : dict }
IA(bloco) { env : dict, depth : int }
IA(ramo)  { env : dict, depth : int }
SA(tipo)  { ty : str }

IA(expr)  { env : dict }
SA(expr)  { ty : str }
IA(conj)  { env : dict }
SA(conj)  { ty : str }
IA(rel)   { env : dict }
SA(rel)   { ty : str }
IA(soma)  { env : dict }
SA(soma)  { ty : str }
IA(prod)  { env : dict }
SA(prod)  { ty : str }
IA(atomo) { env : dict }
SA(atomo) { ty : str }

start : stmts
ER {
    stmts.env = dict();
    stmts.depth = 0;
}

stmts : stmts stmt
ER {
    stmts[2].env = stmts[1].env;
    stmts[2].depth = stmts[1].depth;
    stmt.env = stmts[2].out;
    stmt.depth = stmts[1].depth;
    stmts[1].out = stmt.out;
}
|
ER {
    stmts.out = stmts.env;
}

stmt : "var" NAME ":" tipo "=" expr ";"
ER {
    expr.env = stmt.env;
    stmt.out = dict(list(stmt.env.items()) + [(str(NAME), dict(ty=tipo.ty, const=False, depth=stmt.depth))]);
}
CC {
    not (str(NAME) in stmt.env and stmt.env[str(NAME)]["depth"] == stmt.depth) -> "Variavel ja declarada neste ambito";
    expr.ty == tipo.ty -> "O tipo da expressao nao corresponde ao tipo declarado";
}
| "const" NAME ":" tipo "=" expr ";"
ER {
    expr.env = stmt.env;
    stmt.out = dict(list(stmt.env.items()) + [(str(NAME), dict(ty=tipo.ty, const=True, depth=stmt.depth))]);
}
CC {
    not (str(NAME) in stmt.env and stmt.env[str(NAME)]["depth"] == stmt.depth) -> "Constante ja declarada neste ambito";
    expr.ty == tipo.ty -> "O tipo da expressao nao corresponde ao tipo declarado";
}
| NAME "=" expr ";"
ER {
    expr.env = stmt.env;
    stmt.out = stmt.env;
}
CC {
    str(NAME) in stmt.env -> "Variavel nao declarada";
    stmt.env[str(NAME)]["const"] == False -> "Nao se pode alterar uma constante";
    expr.ty == stmt.env[str(NAME)]["ty"] -> "Tipo incompativel na atribuicao";
}
| "categoria" STRING "limite" expr bloco
ER {
    expr.env = stmt.env;
    bloco.env = stmt.env;
    bloco.depth = stmt.depth;
    stmt.out = stmt.env;
}
CC {
    expr.ty == "dinheiro" -> "O limite de uma categoria tem de ser do tipo dinheiro";
}
| "item" STRING "qtd" expr "preco" expr ";"
ER {
    expr[1].env = stmt.env;
    expr[2].env = stmt.env;
    stmt.out = stmt.env;
}
CC {
    expr[1].ty == "int" -> "A quantidade de um item tem de ser int";
    expr[2].ty == "dinheiro" -> "O preco de um item tem de ser dinheiro";
}
| "aviso" STRING ";"
ER {
    stmt.out = stmt.env;
}
| "se" expr bloco ramo
ER {
    expr.env = stmt.env;
    bloco.env = stmt.env;
    bloco.depth = stmt.depth;
    ramo.env = stmt.env;
    ramo.depth = stmt.depth;
    stmt.out = stmt.env;
}
CC {
    expr.ty == "bool" -> "A condicao de 'se' tem de ser bool";
}
| "enquanto" expr bloco
ER {
    expr.env = stmt.env;
    bloco.env = stmt.env;
    bloco.depth = stmt.depth;
    stmt.out = stmt.env;
}
CC {
    expr.ty == "bool" -> "A condicao de 'enquanto' tem de ser bool";
}
| "repetir" NAME "de" expr "ate" expr bloco
ER {
    expr[1].env = stmt.env;
    expr[2].env = stmt.env;
    bloco.env = dict(list(stmt.env.items()) + [(str(NAME), dict(ty="int", const=True, depth=stmt.depth + 1))]);
    bloco.depth = stmt.depth;
    stmt.out = stmt.env;
}
CC {
    expr[1].ty == "int" -> "Os limites de 'repetir' tem de ser int";
    expr[2].ty == "int" -> "Os limites de 'repetir' tem de ser int";
}

bloco : "{" stmts "}"
ER {
    stmts.env = bloco.env;
    stmts.depth = bloco.depth + 1;
}

ramo : "senao" bloco
ER {
    bloco.env = ramo.env;
    bloco.depth = ramo.depth;
}
|

tipo : "int"
ER {
    tipo.ty = "int";
}
| "dinheiro"
ER {
    tipo.ty = "dinheiro";
}
| "bool"
ER {
    tipo.ty = "bool";
}

expr : expr "ou" conj
ER {
    expr[2].env = expr[1].env;
    conj.env = expr[1].env;
    expr[1].ty = "bool";
}
CC {
    expr[2].ty == "bool" and conj.ty == "bool" -> "Os operandos de 'ou' tem de ser bool";
}
| conj
ER {
    conj.env = expr.env;
    expr.ty = conj.ty;
}

conj : conj "e" rel
ER {
    conj[2].env = conj[1].env;
    rel.env = conj[1].env;
    conj[1].ty = "bool";
}
CC {
    conj[2].ty == "bool" and rel.ty == "bool" -> "Os operandos de 'e' tem de ser bool";
}
| rel
ER {
    rel.env = conj.env;
    conj.ty = rel.ty;
}

rel : soma CMP soma
ER {
    soma[1].env = rel.env;
    soma[2].env = rel.env;
    rel.ty = "bool";
}
CC {
    soma[1].ty == soma[2].ty -> "Os operandos de uma comparacao tem de ter o mesmo tipo";
    soma[1].ty in ("int", "dinheiro") or str(CMP) in ("==", "!=") -> "Valores bool so se comparam com == e !=";
}
| soma
ER {
    soma.env = rel.env;
    rel.ty = soma.ty;
}

soma : soma "+" prod
ER {
    soma[2].env = soma[1].env;
    prod.env = soma[1].env;
    soma[1].ty = soma[2].ty;
}
CC {
    soma[2].ty == prod.ty and soma[2].ty in ("int", "dinheiro") -> "Os operandos de '+' tem de ser int ou dinheiro, do mesmo tipo";
}
| soma "-" prod
ER {
    soma[2].env = soma[1].env;
    prod.env = soma[1].env;
    soma[1].ty = soma[2].ty;
}
CC {
    soma[2].ty == prod.ty and soma[2].ty in ("int", "dinheiro") -> "Os operandos de '-' tem de ser int ou dinheiro, do mesmo tipo";
}
| prod
ER {
    prod.env = soma.env;
    soma.ty = prod.ty;
}

prod : prod "*" atomo
ER {
    prod[2].env = prod[1].env;
    atomo.env = prod[1].env;
    prod[1].ty = "dinheiro" if "dinheiro" in (prod[2].ty, atomo.ty) else "int";
}
CC {
    (prod[2].ty, atomo.ty) in (("int", "int"), ("dinheiro", "int"), ("int", "dinheiro")) -> "Multiplicacao invalida: nao se multiplica dinheiro por dinheiro";
}
| prod "/" atomo
ER {
    prod[2].env = prod[1].env;
    atomo.env = prod[1].env;
    prod[1].ty = "dinheiro" if prod[2].ty == "dinheiro" else "int";
}
CC {
    (prod[2].ty, atomo.ty) in (("int", "int"), ("dinheiro", "int")) -> "Divisao invalida: so se divide int/int ou dinheiro/int";
}
| atomo
ER {
    atomo.env = prod.env;
    prod.ty = atomo.ty;
}

atomo : INT
ER {
    atomo.ty = "int";
}
| MONEY
ER {
    atomo.ty = "dinheiro";
}
| "verdade"
ER {
    atomo.ty = "bool";
}
| "falso"
ER {
    atomo.ty = "bool";
}
| NAME
ER {
    atomo.ty = atomo.env[str(NAME)]["ty"] if str(NAME) in atomo.env else "erro";
}
CC {
    str(NAME) in atomo.env -> "Variavel nao declarada";
}
| "nao" atomo
ER {
    atomo[2].env = atomo[1].env;
    atomo[1].ty = "bool";
}
CC {
    atomo[2].ty == "bool" -> "O operador 'nao' exige um valor bool";
}
| "(" expr ")"
ER {
    expr.env = atomo.env;
    atomo.ty = expr.ty;
}

CMP : ">=" | "<=" | "==" | "!=" | ">" | "<"
NAME : /[A-Za-z_][A-Za-z0-9_]*/
MONEY.2 : /\d+(\.\d+)?eur/
INT : /\d+/
STRING : /"[^"\n]*"/
```
