"""
Testes da ferramenta de linha de comandos (lc.py): mensagens de erro e localizacao de erros.

A verificacao semantica real (LarkAG) e trocada aqui por uma verificacao falsa e simples:
um programa e "invalido" se tiver aviso "ERRO";  o que se testa e a LOCALIZACAO da linha.
Cada programa cortado e lido pelo parser verdadeiro, o que prova que os cortes sao validos.

Uso:
    python testes_ferramenta.py
"""
import unittest

import lc


def falsa(texto):
    lc.PARSER.parse(texto)                 # o texto cortado tem de ser sintaticamente valido
    return "erro de teste" if '"ERRO"' in texto else None


def linha_do_erro(texto):
    arvore = lc.PARSER.parse(texto)
    return lc.localizar_erro(texto, arvore, falsa)


class TestesLocalizacao(unittest.TestCase):
    def test_instrucao_simples(self):
        self.assertEqual(linha_do_erro('var a : int = 1;\naviso "ok";\naviso "ERRO";\naviso "fim";\n'), 3)

    def test_dentro_de_categoria(self):
        p = ('categoria "A" limite 5.00eur {\n'
             '    item "x" qtd 1 preco 1.00eur;\n'
             '    aviso "ERRO";\n'
             '    item "y" qtd 1 preco 1.00eur;\n'
             '}\n')
        self.assertEqual(linha_do_erro(p), 3)

    def test_dentro_de_senao(self):
        p = ('var a : int = 1;\n'
             'se a > 0 {\n'
             '    aviso "bem";\n'
             '} senao {\n'
             '    aviso "bem";\n'
             '    aviso "ERRO";\n'
             '}\n')
        self.assertEqual(linha_do_erro(p), 6)

    def test_aninhado_fundo(self):
        p = ('categoria "A" limite 5.00eur {\n'
             '    repetir i de 1 ate 3 {\n'
             '        se verdade {\n'
             '            aviso "ERRO";\n'
             '        }\n'
             '    }\n'
             '}\n')
        self.assertEqual(linha_do_erro(p), 4)

    def test_erro_no_cabecalho(self):
        # aqui o 'erro' esta no proprio texto do cabecalho (condicao): linha do 'se'
        def so_cabecalho(texto):
            lc.PARSER.parse(texto)
            return "x" if "COND" in texto else None
        p = ('var COND : bool = verdade;\n'
             'categoria "A" limite 5.00eur {\n'
             '    aviso "um";\n'
             '}\n')
        arvore = lc.PARSER.parse(p)
        self.assertEqual(lc.localizar_erro(p, arvore, so_cabecalho), 1)

    def test_bloco_vazio(self):
        p = 'categoria "A" limite 5.00eur { }\naviso "ERRO";\n'
        self.assertEqual(linha_do_erro(p), 2)


class TestesDiagnosticos(unittest.TestCase):
    def test_erro_de_sintaxe_tem_linha_e_coluna(self):
        diags, arvore = lc.diagnosticar("var x : int = ;\n", verificar=falsa)
        self.assertIsNone(arvore)
        self.assertEqual((diags[0].linha, diags[0].gravidade), (1, "erro"))
        self.assertIn("Erro de sintaxe", diags[0].mensagem)

    def test_formato_para_o_vscode(self):
        d = lc.Diag(7, 1, "erro", "mensagem")
        self.assertEqual(d.texto("a.lc"), "a.lc:7:1: erro: mensagem")
        self.assertEqual(d.texto("a.lc", maquina=True), "a.lc:7:1: error: mensagem")

    def test_limite_ultrapassado_vira_erro(self):
        p = 'categoria "A" limite 5.00eur {\n    item "x" qtd 3 preco 2.00eur;\n}\n'
        diags, _ = lc.diagnosticar(p, verificar=lambda t: None)
        self.assertEqual([(d.linha, d.gravidade) for d in diags], [(1, "erro")])

    def test_limite_possivel_vira_aviso(self):
        p = ('var n : int = 0;\ncategoria "A" limite 5.00eur {\n'
             '    enquanto n < 3 { item "x" qtd 1 preco 2.00eur; n = n + 1; }\n}\n')
        diags, _ = lc.diagnosticar(p, verificar=lambda t: None)
        self.assertTrue(any(d.gravidade == "aviso" and d.linha == 2 for d in diags))

    def test_programa_bom_sem_diagnosticos(self):
        with open("exemplo.lc", encoding="utf-8") as f:
            diags, _ = lc.diagnosticar(f.read(), verificar=lambda t: None)
        self.assertEqual(diags, [])


if __name__ == "__main__":
    unittest.main()
