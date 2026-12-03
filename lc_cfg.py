"""
LC - Parte 2, tarefa 1: grafo de fluxo de controlo (CFG) + analise de codigo inalcancavel.

O CFG e construido a partir da arvore sintatica do Lark (lc_gramatica.py).
  - cada no e um bloco basico (sequencia de instrucoes sem saltos);
  - cada aresta e uma transferencia possivel de controlo ("verdadeiro"/"falso" nas decisoes);
  - quando a condicao e uma constante (ex.: 'se falso'), a aresta impossivel fica "inviavel"
    (a tracejado) e o codigo que so ela alcanca e assinalado como inalcancavel.

Convencao: 'repetir i de a ate b' inclui os dois extremos (i = a, a+1, ..., b).

Uso:
    python lc_cfg.py exemplo.lc
Gera exemplo_cfg.md (diagrama Mermaid, que o GitHub desenha) e exemplo_cfg.dot (Graphviz).
"""
import os
import sys
from decimal import Decimal

TIPOS = {"t_int": "int", "t_dinheiro": "dinheiro", "t_bool": "bool"}
OPS = {"add": "+", "sub": "-", "mul": "*", "div": "/", "and_": "e", "or_": "ou"}


# ---------------------------------------------------------------- expressoes
def txt(e, topo=True):
    """Texto de uma expressao (para os rotulos do grafo)."""
    d = e.data
    if d in ("int_lit", "money_lit", "var"):
        return str(e.children[0])
    if d == "true":
        return "verdade"
    if d == "false":
        return "falso"
    if d == "not_":
        return "nao " + txt(e.children[0], False)
    if d == "compare":
        s = f"{txt(e.children[0], False)} {e.children[1]} {txt(e.children[2], False)}"
    else:
        s = f"{txt(e.children[0], False)} {OPS[d]} {txt(e.children[1], False)}"
    return s if topo else f"({s})"


CMP = {
    ">": lambda a, b: a > b, "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}


def valor(e):
    """Valor constante de uma expressao, ou None se depender de variaveis."""
    d = e.data
    if d == "int_lit":
        return int(str(e.children[0]))
    if d == "money_lit":
        return Decimal(str(e.children[0])[:-3])      # tira o sufixo 'eur'
    if d == "true":
        return True
    if d == "false":
        return False
    if d == "var":
        return None
    if d == "not_":
        v = valor(e.children[0])
        return None if v is None else (not v)
    if d == "compare":
        a, b = valor(e.children[0]), valor(e.children[2])
        return None if a is None or b is None else CMP[str(e.children[1])](a, b)
    if d in ("and_", "or_"):
        a, b = valor(e.children[0]), valor(e.children[1])
        if d == "and_":
            if a is False or b is False:
                return False
            return None if a is None or b is None else (a and b)
        if a is True or b is True:
            return True
        return None if a is None or b is None else (a or b)
    a, b = valor(e.children[0]), valor(e.children[1])
    if a is None or b is None:
        return None
    if d == "add":
        return a + b
    if d == "sub":
        return a - b
    if d == "mul":
        return a * b
    if d == "div":
        if b == 0:
            return None
        return a // b if isinstance(a, int) and isinstance(b, int) else a / b
    return None


# ----------------------------------------------------------------------- CFG
class CFG:
    def __init__(self):
        self.blocos = {}       # id -> lista de linhas de texto
        self.arestas = []      # (origem, destino, rotulo, viavel)
        self.entrada = None
        self.saida = None

    def novo(self):
        i = len(self.blocos)
        self.blocos[i] = []
        return i

    def aresta(self, a, b, rotulo="", viavel=True):
        self.arestas.append((a, b, rotulo, viavel))


def construir(arvore):
    """Constroi o CFG de um programa LC (arvore 'start' do Lark)."""
    g = CFG()
    g.entrada = g.novo()
    g.blocos[g.entrada].append("ENTRADA")
    inicio = g.novo()
    g.aresta(g.entrada, inicio)
    fim = _instrucoes(g, arvore.children, inicio)
    g.saida = g.novo()
    g.blocos[g.saida].append("SAIDA")
    g.aresta(fim, g.saida)
    return g


def _instrucoes(g, instrucoes, atual):
    for s in instrucoes:
        atual = _instrucao(g, s, atual)
    return atual


def _instrucao(g, s, atual):
    d, c = s.data, s.children
    linhas = g.blocos[atual]

    if d in ("var_decl", "const_decl"):
        palavra = "var" if d == "var_decl" else "const"
        linhas.append(f"{palavra} {c[0]} : {TIPOS[c[1].data]} = {txt(c[2])}")
        return atual
    if d == "assign":
        linhas.append(f"{c[0]} = {txt(c[1])}")
        return atual
    if d == "item":
        linhas.append(f"item {c[0]} qtd {txt(c[1])} preco {txt(c[2])}")
        return atual
    if d == "aviso":
        linhas.append(f"aviso {c[0]}")
        return atual

    if d == "categoria":
        linhas.append(f"categoria {c[0]} limite {txt(c[1])}")
        fim = _instrucoes(g, c[2].children, atual)
        g.blocos[fim].append(f"fim categoria {c[0]}")
        return fim

    if d == "if_stmt":
        cond, bloco_se = c[0], c[1]
        bloco_senao = c[2] if len(c) > 2 else None
        v = valor(cond)
        linhas.append(f"se {txt(cond)}")
        ramo_se, junta = g.novo(), g.novo()
        g.aresta(atual, ramo_se, "verdadeiro", v is not False)
        g.aresta(_instrucoes(g, bloco_se.children, ramo_se), junta)
        if bloco_senao is not None:
            ramo_senao = g.novo()
            g.aresta(atual, ramo_senao, "falso", v is not True)
            g.aresta(_instrucoes(g, bloco_senao.children, ramo_senao), junta)
        else:
            g.aresta(atual, junta, "falso", v is not True)
        return junta

    if d == "while_stmt":
        cond, corpo = c[0], c[1]
        v = valor(cond)
        cab, ramo, apos = g.novo(), g.novo(), g.novo()
        g.aresta(atual, cab)
        g.blocos[cab].append(f"enquanto {txt(cond)}")
        g.aresta(cab, ramo, "verdadeiro", v is not False)
        g.aresta(_instrucoes(g, corpo.children, ramo), cab)
        g.aresta(cab, apos, "falso", v is not True)
        return apos

    if d == "repeat_stmt":
        nome, de, ate, corpo = c[0], c[1], c[2], c[3]
        va, vb = valor(de), valor(ate)
        linhas.append(f"{nome} = {txt(de)}")
        cab, ramo, apos = g.novo(), g.novo(), g.novo()
        g.aresta(atual, cab)
        g.blocos[cab].append(f"{nome} <= {txt(ate)}")
        corre = not (va is not None and vb is not None and va > vb)
        g.aresta(cab, ramo, "verdadeiro", corre)
        fim = _instrucoes(g, corpo.children, ramo)
        g.blocos[fim].append(f"{nome} = {nome} + 1")
        g.aresta(fim, cab)
        g.aresta(cab, apos, "falso")
        return apos

    raise ValueError(f"instrucao desconhecida: {d}")


# ------------------------------------------------------------------- analise
def alcancaveis(g):
    """Blocos alcancaveis a partir da entrada, seguindo so arestas viaveis."""
    vistos, pilha = set(), [g.entrada]
    while pilha:
        n = pilha.pop()
        if n in vistos:
            continue
        vistos.add(n)
        pilha.extend(d for (o, d, _, ok) in g.arestas if o == n and ok)
    return vistos


def inalcancaveis(g):
    """Blocos com codigo que nunca pode ser executado: {id: [linhas]}."""
    vivos = alcancaveis(g)
    return {i: l for i, l in g.blocos.items()
            if i not in vivos and l and i not in (g.entrada, g.saida)}


# ------------------------------------------------------------------ desenho
def _mm(s):
    return (s.replace('"', "#quot;").replace("<", "#60;").replace(">", "#62;"))


def para_mermaid(g):
    mortos = set(inalcancaveis(g))
    out = ["flowchart TD"]
    for i, linhas in g.blocos.items():
        rotulo = "<br/>".join(_mm(x) for x in linhas) or "&nbsp;"
        forma = f'B{i}(["{rotulo}"])' if i in (g.entrada, g.saida) else f'B{i}["{rotulo}"]'
        out.append("    " + forma)
    for o, d, rot, ok in g.arestas:
        seta = "-->" if ok else "-.->"
        out.append(f"    B{o} {seta}|{rot}| B{d}" if rot else f"    B{o} {seta} B{d}")
    for i in sorted(mortos):
        out.append(f"    style B{i} fill:#fdd,stroke:#c33")
    return "\n".join(out)


def _dot(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def para_dot(g):
    mortos = set(inalcancaveis(g))
    out = ["digraph CFG {", "    node [shape=box, fontname=Helvetica];"]
    for i, linhas in g.blocos.items():
        rotulo = "\\l".join(_dot(x) for x in linhas) + "\\l"
        extra = ', style=filled, fillcolor="#ffdddd"' if i in mortos else ""
        forma = "ellipse" if i in (g.entrada, g.saida) else "box"
        out.append(f'    B{i} [shape={forma}, label="{rotulo}"{extra}];')
    for o, d, rot, ok in g.arestas:
        attrs = []
        if rot:
            attrs.append(f'label="{rot}"')
        if not ok:
            attrs.append("style=dashed")
        out.append(f"    B{o} -> B{d}" + (f" [{', '.join(attrs)}]" if attrs else "") + ";")
    out.append("}")
    return "\n".join(out)


# ------------------------------------------------------------------- comando
def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    import lc_ag
    import lc_gramatica

    ficheiro = sys.argv[1]
    with open(ficheiro, encoding="utf-8") as f:
        texto = f.read()
    erro = lc_ag.verificar(texto)
    if erro:
        print("O programa tem erros semanticos, nao e possivel construir o CFG:", erro)
        return 1
    g = construir(lc_gramatica.parser.parse(lc_ag.limpar(texto)))

    nome = os.path.splitext(ficheiro)[0]
    with open(nome + "_cfg.md", "w", encoding="utf-8") as f:
        f.write(f"# CFG de {os.path.basename(ficheiro)}\n\n```mermaid\n{para_mermaid(g)}\n```\n")
    with open(nome + "_cfg.dot", "w", encoding="utf-8") as f:
        f.write(para_dot(g))

    print(f"Blocos basicos: {len(g.blocos)}   Arestas: {len(g.arestas)}")
    mortos = inalcancaveis(g)
    if mortos:
        print("Codigo inalcancavel:")
        for i, linhas in mortos.items():
            print(f"  bloco B{i}: " + " | ".join(linhas))
    else:
        print("Nao ha codigo inalcancavel.")
    print(f"Ficheiros gerados: {nome}_cfg.md e {nome}_cfg.dot")
    return 0


if __name__ == "__main__":
    sys.exit(main())
