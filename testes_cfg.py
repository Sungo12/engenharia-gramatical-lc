"""Testes do CFG e da analise de codigo inalcancavel. Executar: python testes_cfg.py"""
import unittest

import lc_cfg
import lc_gramatica


def cfg(texto):
    return lc_cfg.construir(lc_gramatica.parser.parse(texto))


def linhas_inalcancaveis(g):
    return [l for ls in lc_cfg.inalcancaveis(g).values() for l in ls]


class TestConstrucao(unittest.TestCase):
    def test_programa_linear_tem_3_blocos(self):
        g = cfg("var a : int = 1; a = a + 1;")
        self.assertEqual(len(g.blocos), 3)            # entrada, codigo, saida
        self.assertEqual(len(g.arestas), 2)
        self.assertEqual(g.blocos[1], ["var a : int = 1", "a = a + 1"])

    def test_se_senao_tem_duas_saidas(self):
        g = cfg('var a : int = 1; se a > 0 { aviso "x"; } senao { aviso "y"; }')
        saidas = [r for (o, d, r, ok) in g.arestas if r]
        self.assertEqual(sorted(saidas), ["falso", "verdadeiro"])
        self.assertEqual(len(g.blocos), 6)  # entrada, inicio, se, senao, junta, saida

    def test_se_sem_senao_o_falso_salta_para_a_junta(self):
        g = cfg('var a : int = 1; se a > 0 { aviso "x"; }')
        self.assertEqual(sorted(r for (_, _, r, _) in g.arestas if r), ["falso", "verdadeiro"])

    def test_enquanto_tem_aresta_de_volta(self):
        g = cfg("var n : int = 3; enquanto n > 0 { n = n - 1; }")
        destinos = [d for (o, d, _, _) in g.arestas]
        # o cabecalho (bloco com 'enquanto') recebe duas arestas: da entrada e do corpo
        cab = next(i for i, l in g.blocos.items() if l and l[0].startswith("enquanto"))
        self.assertEqual(destinos.count(cab), 2)

    def test_repetir_incrementa_a_variavel(self):
        g = cfg('repetir i de 1 ate 3 { item "A" qtd i preco 1.00eur; }')
        todas = [l for ls in g.blocos.values() for l in ls]
        self.assertIn("i = 1", todas)
        self.assertIn("i <= 3", todas)
        self.assertIn("i = i + 1", todas)

    def test_categoria_aninhada(self):
        g = cfg('categoria "A" limite 10.00eur { categoria "B" limite 5.00eur { '
                'item "X" qtd 1 preco 1.00eur; } }')
        todas = [l for ls in g.blocos.values() for l in ls]
        self.assertIn('categoria "B" limite 5.00eur', todas)
        self.assertIn('fim categoria "B"', todas)

    def test_exemplo(self):
        with open("exemplo.lc", encoding="utf-8") as f:
            g = cfg(f.read())
        self.assertEqual(lc_cfg.inalcancaveis(g), {})
        self.assertIn(g.saida, lc_cfg.alcancaveis(g))


class TestInalcancavel(unittest.TestCase):
    def test_se_falso(self):
        g = cfg('se falso { aviso "morto"; }')
        self.assertIn('aviso "morto"', linhas_inalcancaveis(g))

    def test_se_verdade_com_senao(self):
        g = cfg('se verdade { aviso "vivo"; } senao { aviso "morto"; }')
        mortos = linhas_inalcancaveis(g)
        self.assertIn('aviso "morto"', mortos)
        self.assertNotIn('aviso "vivo"', mortos)

    def test_condicao_com_constantes(self):
        g = cfg('se 1 > 2 { aviso "morto"; }')
        self.assertIn('aviso "morto"', linhas_inalcancaveis(g))

    def test_condicao_desconhecida_nao_marca_nada(self):
        g = cfg('var a : int = 1; se a > 2 { aviso "talvez"; }')
        self.assertEqual(linhas_inalcancaveis(g), [])

    def test_enquanto_verdade_torna_o_resto_inalcancavel(self):
        g = cfg('enquanto verdade { aviso "a"; } aviso "b";')
        mortos = linhas_inalcancaveis(g)
        self.assertIn('aviso "b"', mortos)
        self.assertNotIn('aviso "a"', mortos)

    def test_enquanto_falso_corpo_inalcancavel(self):
        g = cfg('enquanto falso { aviso "a"; } aviso "b";')
        mortos = linhas_inalcancaveis(g)
        self.assertIn('aviso "a"', mortos)
        self.assertNotIn('aviso "b"', mortos)

    def test_repetir_com_limites_invertidos(self):
        g = cfg('repetir i de 3 ate 1 { aviso "x"; }')
        self.assertIn('aviso "x"', linhas_inalcancaveis(g))

    def test_repetir_normal_e_alcancavel(self):
        g = cfg('repetir i de 1 ate 3 { aviso "x"; }')
        self.assertEqual(linhas_inalcancaveis(g), [])


class TestDesenho(unittest.TestCase):
    def test_mermaid(self):
        g = cfg('var a : int = 1; se a > 0 { aviso "x"; }')
        m = lc_cfg.para_mermaid(g)
        self.assertTrue(m.startswith("flowchart TD"))
        self.assertIn("-->|verdadeiro|", m)
        self.assertIn("#62;", m)               # o '>' foi escapado

    def test_mermaid_marca_inviaveis_e_mortos(self):
        g = cfg('se falso { aviso "x"; }')
        m = lc_cfg.para_mermaid(g)
        self.assertIn("-.->|verdadeiro|", m)
        self.assertIn("fill:#fdd", m)

    def test_dot(self):
        g = cfg('se falso { aviso "x"; }')
        d = lc_cfg.para_dot(g)
        self.assertTrue(d.startswith("digraph CFG"))
        self.assertIn("style=dashed", d)


if __name__ == "__main__":
    unittest.main()
