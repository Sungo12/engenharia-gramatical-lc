"""
LC - Parte 2, tarefa 3: transformacao de programas (otimizador).

Recebe um programa LC e devolve outro programa LC mais simples que faz EXATAMENTE o mesmo:

  1. calcula as contas que so tem numeros   (2 + 1  ->  3;   1 > 2  ->  falso)
  2. remove o codigo que nunca corre         (se falso {...};  enquanto falso {...};
                                              repetir i de 3 ate 1 {...})
  3. quando a condicao e sempre verdadeira, so fica o ramo que corre (se verdade {...} senao {...})

Cuidados para nao mudar o significado:
  - nao ha menos unario na linguagem, por isso nao se calculam resultados negativos;
  - a divisao nao e calculada;
  - um bloco so e "aberto" no ambito de fora se nao declarar variaveis (senao mudava o ambito).

A transformacao e feita com um Transformer do Lark (de baixo para cima na arvore).

Uso:
    python lc_otimiza.py exemplo.lc
Gera exemplo_otimizado.lc e diz quantas simplificacoes fez.
"""
import sys
from decimal import Decimal

from lark import Token, Transformer, Tree

CMP = {
    ">": lambda a, b: a > b, "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}


# ------------------------------------------------------------------ literais
def literal(e):
    """Valor Python de uma expressao literal (int, Decimal, bool), ou None."""
    if not isinstance(e, Tree):
        return None
    if e.data == "int_lit":
        return int(str(e.children[0]))
    if e.data == "money_lit":
        return Decimal(str(e.children[0])[:-3])
    if e.data == "true":
        return True
    if e.data == "false":
        return False
    return None


def faz_literal(v):
    if v is True:
        return Tree("true", [])
    if v is False:
        return Tree("false", [])
    if isinstance(v, int):
        return Tree("int_lit", [Token("INT", str(v))])
    s = format(v, "f")
    if "." not in s:
        s += ".00"
    return Tree("money_lit", [Token("MONEY", s + "eur")])


def numero(v):
    return v is not None and not isinstance(v, bool)


def sem_declaracoes(bloco):
    return all(s.data not in ("var_decl", "const_decl") for s in bloco.children)


def aplana(filhos):
    """Espalha os marcadores 'splice' (instrucoes que subiram do bloco removido)."""
    out = []
    for x in filhos:
        if isinstance(x, Tree) and x.data == "splice":
            out.extend(x.children)
        else:
            out.append(x)
    return out


# ------------------------------------------------------------- a transformacao
class Otimiza(Transformer):
    def __init__(self):
        super().__init__()
        self.dobradas = 0       # expressoes calculadas
        self.removidas = 0      # instrucoes removidas
        self.simplificadas = 0  # 'se' que ficaram so com um ramo

    # --- expressoes
    def _aritmetica(self, tipo, op, c):
        a, b = literal(c[0]), literal(c[1])
        if numero(a) and numero(b):
            try:
                v = op(a, b)
            except ArithmeticError:                   # numero grande demais: nao calcula
                return Tree(tipo, c)
            if v >= 0:                                # sem menos unario na linguagem
                self.dobradas += 1
                return faz_literal(v)
        return Tree(tipo, c)

    def add(self, c):
        return self._aritmetica("add", lambda a, b: a + b, c)

    def sub(self, c):
        return self._aritmetica("sub", lambda a, b: a - b, c)

    def mul(self, c):
        return self._aritmetica("mul", lambda a, b: a * b, c)

    def compare(self, c):
        a, b = literal(c[0]), literal(c[2])
        if numero(a) and numero(b):
            self.dobradas += 1
            return faz_literal(CMP[str(c[1])](a, b))
        return Tree("compare", c)

    def not_(self, c):
        v = literal(c[0])
        if isinstance(v, bool):
            self.dobradas += 1
            return faz_literal(not v)
        return Tree("not_", c)

    def and_(self, c):
        a, b = literal(c[0]), literal(c[1])
        if isinstance(a, bool) and isinstance(b, bool):
            self.dobradas += 1
            return faz_literal(a and b)
        return Tree("and_", c)

    def or_(self, c):
        a, b = literal(c[0]), literal(c[1])
        if isinstance(a, bool) and isinstance(b, bool):
            self.dobradas += 1
            return faz_literal(a or b)
        return Tree("or_", c)

    # --- instrucoes
    def start(self, c):
        return Tree("start", aplana(c))

    def block(self, c):
        return Tree("block", aplana(c))

    def if_stmt(self, c):
        v = literal(c[0])
        if v is True:
            self.simplificadas += 1
            if sem_declaracoes(c[1]):
                return Tree("splice", c[1].children)
            return Tree("if_stmt", [c[0], c[1]])            # deixa so o ramo 'se'
        if v is False:
            self.simplificadas += 1
            if len(c) == 2:
                self.removidas += 1
                return Tree("splice", [])
            if sem_declaracoes(c[2]):
                return Tree("splice", c[2].children)
            return Tree("if_stmt", [faz_literal(True), c[2]])
        return Tree("if_stmt", c)

    def while_stmt(self, c):
        if literal(c[0]) is False:
            self.removidas += 1
            return Tree("splice", [])
        return Tree("while_stmt", c)

    def repeat_stmt(self, c):
        a, b = literal(c[1]), literal(c[2])
        if numero(a) and numero(b) and a > b:
            self.removidas += 1
            return Tree("splice", [])
        return Tree("repeat_stmt", c)


def otimiza(arvore):
    """Devolve (nova_arvore, estatisticas)."""
    t = Otimiza()
    nova = t.transform(arvore)
    return nova, {"expressoes": t.dobradas, "removidas": t.removidas,
                  "se_simplificados": t.simplificadas}


def conta_nos(arvore):
    return 1 + sum(conta_nos(c) for c in arvore.children if isinstance(c, Tree))


# -------------------------------------------------- arvore -> texto LC (printer)
NIVEL = {"or_": 1, "and_": 2, "compare": 3, "add": 4, "sub": 4, "mul": 5, "div": 5}
OPS = {"or_": "ou", "and_": "e", "add": "+", "sub": "-", "mul": "*", "div": "/"}
TIPOS = {"t_int": "int", "t_dinheiro": "dinheiro", "t_bool": "bool"}


def expr(e, minimo=0):
    d, c = e.data, e.children
    if d in ("int_lit", "money_lit", "var"):
        return str(c[0])
    if d in ("true", "false"):
        return "verdade" if d == "true" else "falso"
    if d == "not_":
        s, nivel = "nao " + expr(c[0], 6), 6
    elif d == "compare":
        s, nivel = f"{expr(c[0], 4)} {c[1]} {expr(c[2], 4)}", 3
    else:
        nivel = NIVEL[d]
        s = f"{expr(c[0], nivel)} {OPS[d]} {expr(c[1], nivel + 1)}"
    return f"({s})" if nivel < minimo else s


def bloco(b, nivel):
    if not b.children:
        return "{ }"
    corpo = "\n".join(instrucao(s, nivel + 1) for s in b.children)
    return "{\n" + corpo + "\n" + "    " * nivel + "}"


def instrucao(s, nivel):
    r, d, c = "    " * nivel, s.data, s.children
    if d in ("var_decl", "const_decl"):
        palavra = "var" if d == "var_decl" else "const"
        return f"{r}{palavra} {c[0]} : {TIPOS[c[1].data]} = {expr(c[2])};"
    if d == "assign":
        return f"{r}{c[0]} = {expr(c[1])};"
    if d == "item":
        return f"{r}item {c[0]} qtd {expr(c[1])} preco {expr(c[2])};"
    if d == "aviso":
        return f"{r}aviso {c[0]};"
    if d == "categoria":
        return f"{r}categoria {c[0]} limite {expr(c[1])} {bloco(c[2], nivel)}"
    if d == "if_stmt":
        s_ = f"{r}se {expr(c[0])} {bloco(c[1], nivel)}"
        return s_ + (f" senao {bloco(c[2], nivel)}" if len(c) > 2 else "")
    if d == "while_stmt":
        return f"{r}enquanto {expr(c[0])} {bloco(c[1], nivel)}"
    if d == "repeat_stmt":
        return f"{r}repetir {c[0]} de {expr(c[1])} ate {expr(c[2])} {bloco(c[3], nivel)}"
    raise ValueError(f"instrucao desconhecida: {d}")


def para_texto(arvore):
    if not arvore.children:
        return "// (programa vazio depois de otimizar)\n"
    return "\n".join(instrucao(s, 0) for s in arvore.children) + "\n"


# ------------------------------------------------------------------------ CLI
def main():
    if len(sys.argv) < 2:
        print("Uso: python lc_otimiza.py ficheiro.lc")
        return 1
    import lc_ag
    from lark import Lark
    from lc_gramatica import GRAMATICA
    caminho = sys.argv[1]
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    erro = lc_ag.verificar(texto)
    if erro:
        print("O programa tem erros e nao pode ser otimizado:\n  " + erro)
        return 1
    arvore = Lark(GRAMATICA, parser="lalr").parse(texto)
    nova, est = otimiza(arvore)
    saida = para_texto(nova)
    erro = lc_ag.verificar(saida)
    if erro:                                # nao deve acontecer: seguranca extra
        print("ERRO INTERNO: o programa otimizado deixou de ser valido:\n  " + erro)
        return 2
    destino = (caminho[:-3] if caminho.endswith(".lc") else caminho) + "_otimizado.lc"
    with open(destino, "w", encoding="utf-8") as f:
        f.write(saida)
    print(f"Expressoes calculadas:  {est['expressoes']}")
    print(f"Instrucoes removidas:   {est['removidas']}")
    print(f"'se' simplificados:     {est['se_simplificados']}")
    print(f"Tamanho da arvore:      {conta_nos(arvore)} -> {conta_nos(nova)} nos")
    print(f"Ficheiro gerado: {destino}  (o programa otimizado continua valido)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
