"""
Testes do otimizador (lc_otimiza.py).

  1. casos concretos (o que e calculado, o que e removido, o que NAO pode mudar);
  2. o texto gerado volta a ser lido pelo parser e da a mesma arvore;
  3. a otimizacao e idempotente (otimizar duas vezes = otimizar uma);
  4. PROVA POR EXPERIENCIA de que o significado nao muda: programas aleatorios sao CORRIDOS
     antes e depois, e os custos reais de todas as categorias tem de ser iguais.

Uso:
    python testes_otimiza.py
"""
import random
import unittest

from lark import Lark

from lc_gramatica import GRAMATICA
import lc_otimiza as O
from testes_custos import Corre, gera_programa

parser = Lark(GRAMATICA, parser="lalr")


def otimiza_texto(texto):
    nova, est = O.otimiza(parser.parse(texto))
    return O.para_texto(nova), nova, est


class TestesConcretos(unittest.TestCase):
    def test_calcula_expressoes(self):
        t, _, e = otimiza_texto('categoria "A" limite 10.00eur + 5.00eur { item "x" qtd 2 + 1 preco 3.00eur; }')
        self.assertIn("limite 15.00eur", t)
        self.assertIn("qtd 3 ", t)
        self.assertEqual(e["expressoes"], 2)

    def test_nao_calcula_negativos(self):
        t, _, _ = otimiza_texto('categoria "A" limite 5.00eur { item "x" qtd 1 - 3 preco 1.00eur; }')
        self.assertIn("qtd 1 - 3", t)

    def test_nao_calcula_com_variaveis(self):
        t, _, _ = otimiza_texto('var n : int = 2; categoria "A" limite 5.00eur { item "x" qtd n + 1 preco 1.00eur; }')
        self.assertIn("qtd n + 1", t)

    def test_se_falso_desaparece(self):
        t, _, e = otimiza_texto('categoria "A" limite 5.00eur { se 1 > 2 { aviso "nunca"; } item "x" qtd 1 preco 1.00eur; }')
        self.assertNotIn("nunca", t)
        self.assertEqual(e["removidas"], 1)

    def test_se_verdade_fica_so_o_ramo(self):
        t, _, _ = otimiza_texto('categoria "A" limite 5.00eur { se verdade { aviso "sim"; } senao { aviso "nao"; } }')
        self.assertIn('aviso "sim"', t)
        self.assertNotIn('"nao"', t)
        self.assertNotIn("se ", t)

    def test_se_falso_com_senao(self):
        t, _, _ = otimiza_texto('categoria "A" limite 5.00eur { se falso { aviso "a"; } senao { aviso "b"; } }')
        self.assertNotIn('"a"', t)
        self.assertIn('aviso "b"', t)

    def test_ramo_com_declaracao_nao_e_aberto(self):
        # abrir o bloco mudaria o ambito da variavel: tem de ficar dentro do 'se'
        t, _, _ = otimiza_texto('categoria "A" limite 5.00eur { se verdade { var x : int = 1; } }')
        self.assertIn("se verdade", t)
        self.assertIn("var x", t)

    def test_enquanto_falso_e_repetir_invertido(self):
        t, _, e = otimiza_texto('categoria "A" limite 5.00eur { enquanto falso { aviso "a"; } '
                                'repetir i de 3 ate 1 { aviso "b"; } item "x" qtd 1 preco 1.00eur; }')
        self.assertNotIn("enquanto", t)
        self.assertNotIn("repetir", t)
        self.assertEqual(e["removidas"], 2)

    def test_enquanto_verdade_fica(self):
        t, _, _ = otimiza_texto('categoria "A" limite 5.00eur { enquanto verdade { aviso "a"; } }')
        self.assertIn("enquanto verdade", t)

    def test_exemplo_nao_muda(self):
        with open("exemplo.lc", encoding="utf-8") as f:
            texto = f.read()
        _, nova, e = otimiza_texto(texto)
        self.assertEqual(nova, parser.parse(texto))
        self.assertEqual((e["expressoes"], e["removidas"], e["se_simplificados"]), (0, 0, 0))

    def test_parenteses_certos(self):
        t, nova, _ = otimiza_texto('var a : int = 1; var b : int = 2; var c : int = 3; var d : int = (a + b) * c - (a - b);')
        self.assertEqual(parser.parse(t), nova)
        self.assertIn("(a + b) * c", t)
        self.assertIn("(a - b)", t)


class TestesGerais(unittest.TestCase):
    def test_texto_volta_a_dar_a_mesma_arvore(self):
        rnd = random.Random(11)
        for _ in range(300):
            texto = gera_programa(rnd)
            t, nova, _ = otimiza_texto(texto)
            self.assertEqual(parser.parse(t), nova, texto)

    def test_idempotente(self):
        rnd = random.Random(12)
        for _ in range(300):
            texto = gera_programa(rnd)
            t1, nova, _ = otimiza_texto(texto)
            t2, _, e2 = otimiza_texto(t1)
            self.assertEqual(t1, t2, texto)

    def test_mesmo_comportamento(self):
        """O custo real de cada categoria e igual antes e depois de otimizar."""
        rnd = random.Random(2027)
        comparados = 0
        for _ in range(400):
            texto = gera_programa(rnd)
            antes = parser.parse(texto)
            depois, _ = O.otimiza(antes)
            a, b = Corre(), Corre()
            try:
                a.stmts(antes.children, [{}])
            except (AssertionError, RecursionError, ArithmeticError):
                continue
            b.stmts(parser.parse(O.para_texto(depois)).children, [{}])
            self.assertEqual(a.custos, b.custos, texto)
            comparados += 1
        self.assertGreater(comparados, 300)


if __name__ == "__main__":
    unittest.main()
