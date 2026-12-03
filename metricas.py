"""
Metricas de qualidade da gramatica da LC (NB07).
Calcula metricas da CFG (tamanho, dependencias, parser, recursao, lexico)
e da gramatica de atributos (tamanho).

Uso:
    python metricas.py
    python metricas.py > metricas.txt
"""
import re
from collections import Counter

from lark import Lark

import lc_ag

ag = lc_ag.ag
cfg_text = ag.getCFG()
parser = Lark(cfg_text, parser="lalr")   # falharia se houvesse conflitos LALR
rules = parser.rules

nonterminals = Counter(str(r.origin.name) for r in rules)

print("=" * 60)
print("METRICAS DA GRAMATICA LIVRE DE CONTEXTO (CFG)")
print("=" * 60)
print("Conflitos LALR(1): nenhum (o parser foi construido sem erro)")

# ---------- Tamanho ----------
rhs = [len(r.expansion) for r in rules]
unitary = sum(len(r.expansion) == 1 and not r.expansion[0].is_term for r in rules)
direct = sorted({
    str(r.origin.name) for r in rules
    if any((not s.is_term) and str(s.name) == str(r.origin.name) for s in r.expansion)
})

print("\n--- Tamanho ---")
print("Terminais:", len(parser.terminals))
print("Nao-terminais:", len(nonterminals))
print("Producoes:", len(rules))
print("Producoes unitarias (A -> B):", unitary)
print("Nao-terminais com recursao direta:", len(direct), direct)
print("Comprimento medio do lado direito: %.2f" % (sum(rhs) / len(rhs)))
print("Comprimento maximo do lado direito:", max(rhs))
print("Media de producoes por nao-terminal: %.2f"
      % (sum(nonterminals.values()) / len(nonterminals)))
print("Maximo de producoes por nao-terminal:", max(nonterminals.values()))
print("Sub-gramaticas importadas:", len(re.findall(r"^%import", cfg_text, re.M)),
      "(common.WS)")

# ---------- Dependencias ----------
edges = {
    (str(r.origin.name), str(s.name))
    for r in rules for s in r.expansion if not s.is_term
}
in_deg = Counter(b for a, b in edges)
out_deg = Counter(a for a, b in edges)
nts = set(nonterminals)
print("\n--- Dependencias entre nao-terminais ---")
print("Arestas distintas:", len(edges))
print("Grau de entrada medio: %.2f" % (sum(in_deg[n] for n in nts) / len(nts)))
print("Grau de saida medio: %.2f" % (sum(out_deg[n] for n in nts) / len(nts)))

# ---------- Parser ----------
print("\n--- Tamanho do parser ---")
try:
    table = parser.parser.parser._parse_table
    print("Estados LALR:", len(table.states))
    print("Entradas nas tabelas:", sum(len(a) for a in table.states.values()))
except Exception as e:   # depende da versao do Lark
    print("Nao foi possivel ler as tabelas do parser:", type(e).__name__)

# ---------- Forma ----------
succ = {}
for a, b in edges:
    succ.setdefault(a, set()).add(b)


def alcanca_em_2_ou_mais(origem):
    """True se origem volta a si mesma por um caminho de pelo menos 2 arestas."""
    visto, pilha = set(), [x for x in succ.get(origem, ()) if x != origem]
    while pilha:
        n = pilha.pop()
        if n == origem:
            return True
        if n in visto:
            continue
        visto.add(n)
        pilha.extend(succ.get(n, ()))
    return False


indireta = sorted(n for n in nts if alcanca_em_2_ou_mais(n))
esquerda = sorted({str(r.origin.name) for r in rules if r.expansion
                   and not r.expansion[0].is_term
                   and str(r.expansion[0].name) == str(r.origin.name)})
direita = sorted({str(r.origin.name) for r in rules if r.expansion
                  and not r.expansion[-1].is_term
                  and str(r.expansion[-1].name) == str(r.origin.name)})

print("\n--- Forma ---")
print("Recursao direta:", "sim" if direct else "nao")
print("Recursao indireta:", "sim" if indireta else "nao", indireta)
print("Recursao direta a esquerda:", esquerda)
print("Recursao direta a direita:", direita)
linhas_regras = [l for l in cfg_text.splitlines() if re.match(r"^[a-z]", l)]
ebnf = any(re.search(r"[*+?()\[\]]", re.sub(r'"[^"]*"', "", l.split("->")[0]))
           for l in linhas_regras)
print("Notacao da gramatica compilada:", "usa EBNF" if ebnf else "BNF puro (sem *, +, ?, parenteses)")

# ---------- Lexico ----------
print("\n--- Lexico ---")
fixos = [t for t in parser.terminals if t.pattern.type == "str"]
flex = [t for t in parser.terminals if t.pattern.type == "re"]
palavras = sorted(t.pattern.value for t in fixos if t.pattern.value.isalpha())
simbolos = sorted(t.pattern.value for t in fixos if not t.pattern.value.isalpha())
print("Terminais flexiveis (expressoes regulares):", len(flex), [t.name for t in flex])
print("Terminais fixos:", len(fixos))
print("Palavras-chave (%d):" % len(palavras), palavras)
print("Simbolos (%d):" % len(simbolos), simbolos)
print("Identificadores (nao-terminais):", sorted(nts))
print("Comentarios: linha (//); nao ha comentarios de bloco; sem meta-informacao")
print("(Clareza de identificadores e palavras-chave: avaliacao manual, ver relatorio)")

# ---------- Gramatica de atributos ----------
print()
print("=" * 60)
print("METRICAS DA GRAMATICA DE ATRIBUTOS (AG)")
print("=" * 60)
try:
    atributos = [
        a for por_simbolo in ag.generator.__attributes__.values()
        for a in por_simbolo.values()
    ]
    regras_sem = [
        r for alternativas in ag.generator.__semantics__.values()
        for alt in alternativas for r in alt["semantics"]
    ]
    print("Atributos:", len(atributos))
    print("Atributos herdados (IA):", sum(a["inheritance"] == "IA" for a in atributos))
    print("Atributos sintetizados (SA):", sum(a["inheritance"] == "SA" for a in atributos))
    print("Regras de avaliacao (ER):", sum(r["type"] == "er" for r in regras_sem))
    print("Condicoes de contexto (CC):", sum(r["type"] == "cc" for r in regras_sem))
    tipos = Counter(str(a.get("type", "?")) for a in atributos)
    print("Tipos dos atributos:", dict(tipos))
except Exception as e:
    print("Nao foi possivel extrair as metricas da AG:", type(e).__name__, e)
    print("Estrutura de ag.generator:", [x for x in dir(ag.generator) if "__" in x][:20])
