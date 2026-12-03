"""Testes da gramatica de atributos da LC. Executar: python testes_lc.py"""
import unittest

import lc_ag


def prog(corpo):
    return corpo


class TestValidos(unittest.TestCase):
    def ok(self, texto):
        self.assertIsNone(lc_ag.verificar(texto))

    def test_exemplo(self):
        with open("exemplo.lc", encoding="utf-8") as f:
            self.ok(f.read())

    def test_programa_vazio(self):
        self.ok("")

    def test_sombreamento_em_ambito_interno(self):
        self.ok('var x : int = 1; categoria "A" limite 5.00eur { var x : int = 2; }')

    def test_variavel_do_ambito_exterior_visivel(self):
        self.ok('var x : int = 1; categoria "A" limite 5.00eur { x = x + 1; }')

    def test_dinheiro_vezes_int(self):
        self.ok("var t : dinheiro = 2.50eur * 3;")

    def test_comparacao_e_logica(self):
        self.ok("var b : bool = (1 < 2) e nao falso ou verdade;")

    def test_loop_usa_variavel(self):
        self.ok('repetir i de 1 ate 3 { item "X" qtd i preco 1.00eur; }')


class TestErros(unittest.TestCase):
    def erro(self, texto, parte):
        msg = lc_ag.verificar(texto)
        self.assertIsNotNone(msg, "devia dar erro semantico")
        self.assertIn(parte, msg)

    def test_variavel_nao_declarada(self):
        self.erro("x = 1;", "nao declarada")

    def test_uso_de_variavel_nao_declarada_em_expressao(self):
        self.erro("var x : int = y + 1;", "nao declarada")

    def test_redeclaracao_no_mesmo_ambito(self):
        self.erro("var x : int = 1; var x : int = 2;", "ja declarada")

    def test_tipo_declarado_diferente(self):
        self.erro("var x : int = 2.00eur;", "tipo da expressao")

    def test_atribuicao_a_constante(self):
        self.erro("const c : int = 1; c = 2;", "constante")

    def test_atribuicao_tipo_errado(self):
        self.erro("var x : int = 1; x = verdade;", "incompativel")

    def test_quantidade_nao_int(self):
        self.erro('item "A" qtd 1.00eur preco 1.00eur;', "quantidade")

    def test_preco_nao_dinheiro(self):
        self.erro('item "A" qtd 1 preco 2;', "preco")

    def test_limite_nao_dinheiro(self):
        self.erro('categoria "A" limite 10 { }', "limite")

    def test_condicao_nao_bool(self):
        self.erro("se 1 { }", "bool")

    def test_soma_tipos_diferentes(self):
        self.erro("var x : int = 1 + 2.00eur;", "'+'")

    def test_dinheiro_vezes_dinheiro(self):
        self.erro("var x : dinheiro = 1.00eur * 2.00eur;", "Multiplicacao")

    def test_variavel_fora_do_ambito(self):
        self.erro('categoria "A" limite 5.00eur { var y : int = 1; } y = 2;', "nao declarada")

    def test_variavel_do_loop_fora_do_ciclo(self):
        self.erro("repetir i de 1 ate 3 { } var z : int = i;", "nao declarada")

    def test_variavel_do_loop_e_constante(self):
        self.erro("repetir i de 1 ate 3 { i = 5; }", "constante")


if __name__ == "__main__":
    unittest.main()
