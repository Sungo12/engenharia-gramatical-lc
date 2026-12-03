"""
LC - gramatica de atributos (LarkAG)  -  Engenharia Gramatical, Parte 1

Propriedades semanticas verificadas (nao dependem so da sintaxe):
  - toda a variavel e declarada antes de ser usada;
  - nao se redeclara uma variavel no mesmo ambito (ambitos aninhados, com sombreamento);
  - constantes (const) e a variavel de 'repetir' nao podem ser alteradas;
  - tipos: int, dinheiro, bool (qtd e int, preco e dinheiro, condicoes sao bool, ...).

Atributos:
  env   (herdado)      tabela de simbolos: nome -> (tipo, e_constante, profundidade do ambito)
  depth (herdado)      profundidade do ambito atual
  out   (sintetizado)  tabela de simbolos depois de uma instrucao / lista de instrucoes
  ty    (sintetizado)  tipo de uma expressao ou de um tipo declarado

Uso:
    python lc_ag.py exemplo.lc
    python lc_ag.py --cfg        (mostra a gramatica livre de contexto gerada)
    python lc_ag.py --interp     (mostra o codigo do interpretador gerado)
"""
import re
import sys

from lark import Lark, UnexpectedInput
from lark_ag import Lark_AG, ContextConditionError

AG = r"""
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
"""

ag = Lark_AG(AG)
# O LarkAG constroi o parser com Lark(gramatica), isto e, Earley com lexer dinamico.
# Nesse modo as palavras-chave nao sao palavras inteiras: 'senao' era lido como 'se' + 'nao'.
# Trocamos por LALR (lexer contextual), que trata cada palavra-chave como um token inteiro.
ag.processor.parser = Lark(ag.getCFG(), parser="lalr")


def limpar(texto):
    """Remove comentarios de linha (// ...)."""
    return re.sub(r"//[^\n]*", "", texto)


def verificar(texto):
    """Devolve None se o programa e valido, ou a mensagem do primeiro erro semantico."""
    try:
        ag.process(limpar(texto))
        return None
    except ContextConditionError as e:
        return str(e)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    if sys.argv[1] == "--cfg":
        print(ag.getCFG())
        return 0
    if sys.argv[1] == "--interp":
        print(ag.getInterpreterFile())
        return 0
    with open(sys.argv[1], encoding="utf-8") as f:
        texto = f.read()
    try:
        erro = verificar(texto)
    except UnexpectedInput as e:
        print(f"Erro de sintaxe na linha {e.line}, coluna {e.column}:")
        print(e.get_context(limpar(texto)))
        return 1
    if erro:
        print("Erro semantico:", erro)
        return 1
    print("Programa valido.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
