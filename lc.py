"""
lc - ferramenta de linha de comandos da linguagem LC (Engenharia Gramatical, Parte 2).

Junta num so comando tudo o que foi feito:

    python lc.py verificar    f.lc    verifica a sintaxe e as regras (tipos, ambitos)
    python lc.py custos       f.lc    custo de cada categoria contra o limite (analise estatica)
    python lc.py cfg          f.lc    grafo de fluxo de controlo + codigo inalcancavel
    python lc.py otimizar     f.lc    gera f_otimizado.lc (contas feitas, codigo morto removido)
    python lc.py diagnosticos f.lc    erros e avisos no formato  ficheiro:linha:coluna: tipo: mensagem
                                      (e o que o VS Code usa para sublinhar os problemas)
    python lc.py tudo         f.lc    corre tudo o que e seguro, por ordem
    python lc.py testes               corre todos os testes automaticos

Codigos de saida: 0 = tudo bem, 1 = erro no programa, 2 = o programa passa um limite de certeza.
"""
import argparse
import os
import sys
import unittest

from lark import Lark, UnexpectedCharacters, UnexpectedInput, UnexpectedToken

from lc_gramatica import GRAMATICA

PARSER = Lark(GRAMATICA, parser="lalr", propagate_positions=True)


# ------------------------------------------------------------------ diagnosticos
class Diag:
    """Um problema encontrado: linha, coluna, gravidade ('erro' ou 'aviso') e mensagem."""

    def __init__(self, linha, coluna, gravidade, mensagem):
        self.linha, self.coluna, self.gravidade, self.mensagem = linha, coluna, gravidade, mensagem

    def texto(self, ficheiro, maquina=False):
        """maquina=True usa 'error'/'warning' (o que o VS Code reconhece)."""
        grav = {"erro": "error", "aviso": "warning"}[self.gravidade] if maquina else self.gravidade
        return f"{ficheiro}:{self.linha}:{self.coluna}: {grav}: {self.mensagem}"


NOMES = {"SEMICOLON": "';'", "LBRACE": "'{'", "RBRACE": "'}'", "LPAR": "'('", "RPAR": "')'",
         "COLON": "':'", "EQUAL": "'='", "NAME": "um nome", "STRING": "um texto entre aspas",
         "INT": "um numero", "MONEY": "um valor em eur", "CMP": "um comparador"}


def erro_sintaxe(e):
    if isinstance(e, UnexpectedToken):
        achou = "o fim do ficheiro" if e.token.type == "$END" else f"'{e.token}'"
        esperado = sorted(NOMES.get(t, t.lower()) for t in e.expected)
        dica = f" (esperava {', '.join(esperado)})" if 0 < len(esperado) <= 5 else ""
        return Diag(e.line, e.column, "erro", f"Erro de sintaxe: nao esperava {achou}{dica}")
    if isinstance(e, UnexpectedCharacters):
        return Diag(e.line, e.column, "erro", f"Erro de sintaxe: caractere inesperado '{e.char}'")
    return Diag(getattr(e, "line", 1), getattr(e, "column", 1), "erro", "Erro de sintaxe")


def _blocos(stmt):
    return [c for c in stmt.children if hasattr(c, "data") and c.data == "block"]


def _achar_no_bloco(stmts, texto, sufixo, verificar):
    """Procura, por ordem, a primeira instrucao em 'stmts' cujo texto ate la ja falha."""
    for s in stmts:
        if verificar(texto[:s.meta.end_pos] + sufixo) is None:
            continue
        for b in _blocos(s):                      # o erro pode estar dentro de um bloco
            # primeiro: o cabecalho (condicao, limite...) com o bloco vazio
            if verificar(texto[:b.meta.start_pos + 1] + "}" + sufixo) is not None:
                return s.meta.line
            dentro = _achar_no_bloco(b.children, texto, sufixo + "}", verificar)
            if dentro:
                return dentro
        return s.meta.line
    return None


def localizar_erro(texto, arvore, verificar):
    """Linha onde comeca a instrucao que causa o primeiro erro semantico (aproximacao exata
    ao nivel da instrucao: corta o programa depois de cada instrucao e verifica)."""
    return _achar_no_bloco(arvore.children, texto, "", verificar) or 1


def diagnosticar(texto, verificar=None, com_custos=True):
    """Devolve (lista_de_Diag, arvore_ou_None). 'verificar' e a verificacao semantica (AG)."""
    try:
        arvore = PARSER.parse(texto)
    except UnexpectedInput as e:
        return [erro_sintaxe(e)], None
    if verificar is None:
        import lc_ag
        verificar = lc_ag.verificar
    msg = verificar(texto)
    if msg:
        return [Diag(localizar_erro(texto, arvore, verificar), 1, "erro", msg)], arvore
    diags = []
    if com_custos:
        import lc_custos
        resultados, avisos = lc_custos.analisar(arvore)
        for r in resultados:
            if r.estado == "ERRO":
                diags.append(Diag(r.linha, 1, "erro",
                                  f'A categoria "{r.nome}" passa sempre o limite '
                                  f"(custo {lc_custos.intervalo(r.custo)} eur, limite {lc_custos.intervalo(r.limite)} eur)"))
            elif r.estado == "AVISO":
                diags.append(Diag(r.linha, 1, "aviso",
                                  f'A categoria "{r.nome}" pode passar o limite '
                                  f"(custo {lc_custos.intervalo(r.custo)} eur, limite {lc_custos.intervalo(r.limite)} eur)"))
        diags.extend(Diag(1, 1, "aviso", m) for m in avisos)
    return diags, arvore


# --------------------------------------------------------------------- comandos
def ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        print(f"Nao consegui abrir '{caminho}': {e.strerror}")
        return None


def cmd_verificar(caminho):
    texto = ler(caminho)
    if texto is None:
        return 1
    diags, _ = diagnosticar(texto, com_custos=False)
    for d in diags:
        print(d.texto(caminho))
    if diags:
        return 1
    print("Programa valido.")
    return 0


def cmd_diagnosticos(caminho):
    texto = ler(caminho)
    if texto is None:
        return 1
    diags, _ = diagnosticar(texto)
    for d in diags:
        print(d.texto(caminho, maquina=True))
    return 1 if any(d.gravidade == "erro" for d in diags) else 0


def _carregar_valido(caminho):
    texto = ler(caminho)
    if texto is None:
        return None
    diags, arvore = diagnosticar(texto, com_custos=False)
    if diags:
        for d in diags:
            print(d.texto(caminho))
        print("O programa tem erros: corrige-os primeiro.")
        return None
    return arvore


def cmd_custos(caminho):
    arvore = _carregar_valido(caminho)
    if arvore is None:
        return 1
    import lc_custos
    resultados, avisos = lc_custos.analisar(arvore)
    print(lc_custos.relatorio(resultados, avisos))
    return 2 if any(r.estado == "ERRO" for r in resultados) else 0


def cmd_cfg(caminho):
    arvore = _carregar_valido(caminho)
    if arvore is None:
        return 1
    import lc_cfg
    g = lc_cfg.construir(arvore)
    nome = os.path.splitext(caminho)[0]
    with open(nome + "_cfg.md", "w", encoding="utf-8") as f:
        f.write(f"# CFG de {os.path.basename(caminho)}\n\n```mermaid\n{lc_cfg.para_mermaid(g)}\n```\n")
    with open(nome + "_cfg.dot", "w", encoding="utf-8") as f:
        f.write(lc_cfg.para_dot(g))
    print(f"Blocos basicos: {len(g.blocos)}   Arestas: {len(g.arestas)}")
    mortos = lc_cfg.inalcancaveis(g)
    if mortos:
        print("Codigo inalcancavel:")
        for i, linhas in mortos.items():
            print(f"  bloco B{i}: " + " | ".join(linhas))
    else:
        print("Nao ha codigo inalcancavel.")
    print(f"Ficheiros gerados: {nome}_cfg.md e {nome}_cfg.dot")
    return 0


def cmd_otimizar(caminho):
    arvore = _carregar_valido(caminho)
    if arvore is None:
        return 1
    import lc_ag
    import lc_otimiza
    nova, est = lc_otimiza.otimiza(arvore)
    saida = lc_otimiza.para_texto(nova)
    erro = lc_ag.verificar(saida)
    if erro:
        print("ERRO INTERNO: o programa otimizado deixou de ser valido:", erro)
        return 1
    nome = os.path.splitext(caminho)[0]
    with open(nome + "_otimizado.lc", "w", encoding="utf-8") as f:
        f.write(saida)
    print(f"Expressoes calculadas: {est['expressoes']}   Instrucoes removidas: {est['removidas']}   "
          f"'se' simplificados: {est['se_simplificados']}")
    print(f"Tamanho da arvore: {lc_otimiza.conta_nos(arvore)} -> {lc_otimiza.conta_nos(nova)} nos")
    print(f"Ficheiro gerado: {nome}_otimizado.lc")
    return 0


def cmd_tudo(caminho):
    codigo = 0
    for titulo, f in (("VERIFICAR", cmd_verificar), ("CUSTOS", cmd_custos),
                      ("CFG", cmd_cfg), ("OTIMIZAR", cmd_otimizar)):
        print(f"\n=== {titulo} ===")
        r = f(caminho)
        if titulo == "VERIFICAR" and r != 0:
            return r
        codigo = max(codigo, r)
    return codigo


def cmd_testes():
    pasta = os.path.dirname(os.path.abspath(__file__))
    suite = unittest.defaultTestLoader.discover(pasta, pattern="testes_*.py")
    r = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if r.wasSuccessful() else 1


COMANDOS = {"verificar": cmd_verificar, "custos": cmd_custos, "cfg": cmd_cfg,
            "otimizar": cmd_otimizar, "diagnosticos": cmd_diagnosticos, "tudo": cmd_tudo}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lc", description="Ferramenta da linguagem LC",
                                 epilog="Exemplo: python lc.py tudo exemplo.lc")
    ap.add_argument("comando", choices=sorted(COMANDOS) + ["testes"])
    ap.add_argument("ficheiro", nargs="?", help="programa .lc")
    args = ap.parse_args(argv)
    if args.comando == "testes":
        return cmd_testes()
    if not args.ficheiro:
        ap.error(f"o comando '{args.comando}' precisa de um ficheiro .lc")
    return COMANDOS[args.comando](args.ficheiro)


if __name__ == "__main__":
    sys.exit(main())
