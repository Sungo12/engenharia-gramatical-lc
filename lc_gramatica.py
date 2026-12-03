"""
LC - linguagem de planeamento de compras com orcamentos por categoria
(Engenharia Gramatical, Parte 1)
Passo 1: gramatica em Lark + arvore sintatica.

Uso:
    python lc_gramatica.py exemplo.lc
"""
import sys
from lark import Lark, UnexpectedInput

GRAMATICA = r"""
start: stmt+

?stmt: var_decl
     | const_decl
     | assign
     | categoria
     | item
     | if_stmt
     | repeat_stmt
     | while_stmt
     | aviso

// declaracoes (tipos: int, dinheiro, bool)
var_decl:   "var" NAME ":" type "=" expr ";"
const_decl: "const" NAME ":" type "=" expr ";"
assign:     NAME "=" expr ";"

// constructos do dominio
categoria:  "categoria" STRING "limite" expr block
item:       "item" STRING "qtd" expr "preco" expr ";"
aviso:      "aviso" STRING ";"

// controlo de fluxo
if_stmt:     "se" expr block ("senao" block)?
repeat_stmt: "repetir" NAME "de" expr "ate" expr block
while_stmt:  "enquanto" expr block

// cada bloco abre um novo ambito
block: "{" stmt* "}"

type: "int"      -> t_int
    | "dinheiro" -> t_dinheiro
    | "bool"     -> t_bool

?expr: expr "ou" and_e   -> or_
     | and_e
?and_e: and_e "e" cmp    -> and_
      | cmp
?cmp: sum
    | sum CMP sum        -> compare
?sum: sum "+" prod       -> add
    | sum "-" prod       -> sub
    | prod
?prod: prod "*" atom     -> mul
     | prod "/" atom     -> div
     | atom
?atom: INT               -> int_lit
     | MONEY             -> money_lit
     | "verdade"         -> true
     | "falso"           -> false
     | NAME              -> var
     | "nao" atom        -> not_
     | "(" expr ")"

CMP: ">=" | "<=" | "==" | "!=" | ">" | "<"
NAME: /[A-Za-z_][A-Za-z0-9_]*/
MONEY.2: /\d+(\.\d+)?eur/
INT: /\d+/
STRING: /"[^"\n]*"/

COMMENT: /\/\/[^\n]*/
%import common.WS
%ignore WS
%ignore COMMENT
"""

parser = Lark(GRAMATICA, parser="lalr")


def main():
    if len(sys.argv) < 2:
        print("Uso: python lc_gramatica.py ficheiro.lc")
        return 1
    with open(sys.argv[1], encoding="utf-8") as f:
        texto = f.read()
    try:
        arvore = parser.parse(texto)
    except UnexpectedInput as e:
        print(f"Erro de sintaxe na linha {e.line}, coluna {e.column}:")
        print(e.get_context(texto))
        return 1
    print(arvore.pretty())
    return 0


if __name__ == "__main__":
    sys.exit(main())
