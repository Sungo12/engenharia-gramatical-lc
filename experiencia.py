"""
Experiencia de validacao (Parte 2): gera programas LC aleatorios e CORRE-OS de verdade para
confirmar duas coisas:

  1. SEGURANCA da analise de custos: o custo real de cada categoria cai sempre dentro do
     intervalo previsto; "OK" nunca falha o limite e "ERRO" nunca cabe no limite.
  2. CORRECAO do otimizador: o programa otimizado gasta exatamente o mesmo em cada categoria.

Uso:
    python experiencia.py            (2000 programas)
    python experiencia.py 500        (outro numero de programas)
"""
import random
import sys

from lark import Lark

from lc_gramatica import GRAMATICA
import lc_custos as C
import lc_otimiza as O
from testes_custos import Corre, gera_programa

parser = Lark(GRAMATICA, parser="lalr")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    rnd = random.Random(2026)
    ignorados = execucoes = alterados = 0
    expr = rem = se = 0
    for _ in range(n):
        texto = gera_programa(rnd)
        arvore = parser.parse(texto)
        antes = Corre()
        try:
            antes.stmts(arvore.children, [{}])
        except (AssertionError, RecursionError, ArithmeticError):
            ignorados += 1
            continue

        # 1. analise de custos
        res, _ = C.analisar(arvore)
        por_nome = {r.nome: r for r in res}
        for nome, custos in antes.custos.items():
            r = por_nome[nome]
            for real in custos:
                execucoes += 1
                assert r.custo.lo <= real <= r.custo.hi, f"custo fora do intervalo\n{texto}"
                if r.limite.exato() and r.estado == "OK":
                    assert real <= r.limite.lo, f"OK mas passou o limite\n{texto}"
                if r.limite.exato() and r.estado == "ERRO":
                    assert real > r.limite.hi, f"ERRO mas coube\n{texto}"

        # 2. otimizador
        nova, est = O.otimiza(arvore)
        depois = Corre()
        depois.stmts(parser.parse(O.para_texto(nova)).children, [{}])
        assert antes.custos == depois.custos, f"otimizador mudou o resultado\n{texto}"
        alterados += nova != arvore
        expr += est["expressoes"]
        rem += est["removidas"]
        se += est["se_simplificados"]

    corridos = n - ignorados
    print(f"Programas gerados:            {n}  (corridos: {corridos}, demasiado longos: {ignorados})")
    print(f"Execucoes de categorias:      {execucoes}  -> todas dentro do intervalo previsto")
    print(f"Programas alterados pelo otimizador: {alterados}  -> todos com o mesmo resultado")
    print(f"  expressoes calculadas: {expr}   instrucoes removidas: {rem}   'se' simplificados: {se}")
    print("Nenhuma falha encontrada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
