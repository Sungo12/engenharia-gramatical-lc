"""
Testes da analise de custos (lc_custos.py).

  1. casos concretos (exemplo, excesso certo, excesso possivel, ciclos, aninhamento);
  2. prova por experiencia de que a analise e SEGURA: gera programas aleatorios,
     CORRE-OS de verdade com um interpretador simples e confirma que o custo real
     de cada categoria cai sempre dentro do intervalo calculado pela analise.

Uso:
    python testes_custos.py
"""
import random
import unittest
from decimal import Decimal

from lark import Lark

from lc_gramatica import GRAMATICA
import lc_custos as C

parser = Lark(GRAMATICA, parser="lalr")


def analisa(texto):
    res, avisos = C.analisar(parser.parse(texto))
    return {r.nome: r for r in res}, avisos


class TestesConcretos(unittest.TestCase):
    def test_exemplo_cabe(self):
        with open("exemplo.lc", encoding="utf-8") as f:
            r, _ = analisa(f.read())
        self.assertEqual(r["Mercearia"].custo, C.I(Decimal("13.00")))
        self.assertEqual(r["Mercearia"].estado, "OK")
        self.assertEqual(r["Limpeza"].custo, C.I(Decimal("2.50")))

    def test_excesso_certo(self):
        r, _ = analisa('categoria "A" limite 5.00eur { item "x" qtd 3 preco 2.00eur; }')
        self.assertEqual(r["A"].estado, "ERRO")

    def test_igual_ao_limite_cabe(self):
        r, _ = analisa('categoria "A" limite 6.00eur { item "x" qtd 3 preco 2.00eur; }')
        self.assertEqual(r["A"].estado, "OK")

    def test_ramo_so_um_lado(self):
        # a condicao e constante: so conta o ramo que corre
        r, _ = analisa('categoria "A" limite 5.00eur { se 1 > 2 { item "x" qtd 9 preco 9.00eur; } }')
        self.assertEqual(r["A"].custo, C.I(0))
        self.assertEqual(r["A"].estado, "OK")

    def test_repetir_desdobrado(self):
        r, _ = analisa('categoria "A" limite 100.00eur { repetir i de 1 ate 3 { item "x" qtd i preco 1.00eur; } }')
        self.assertEqual(r["A"].custo, C.I(6))          # 1 + 2 + 3

    def test_repetir_invertido_nao_corre(self):
        r, _ = analisa('categoria "A" limite 1.00eur { repetir i de 3 ate 1 { item "x" qtd 9 preco 9.00eur; } }')
        self.assertEqual(r["A"].custo, C.I(0))

    def test_enquanto_pode_passar(self):
        r, _ = analisa('var n : int = 0; categoria "A" limite 10.00eur '
                       '{ enquanto n < 3 { item "x" qtd 1 preco 1.00eur; n = n + 1; } }')
        self.assertEqual(r["A"].estado, "AVISO")

    def test_enquanto_infinito_avisa(self):
        _, avisos = analisa('categoria "A" limite 5.00eur { enquanto verdade { item "x" qtd 1 preco 1.00eur; } }')
        self.assertTrue(avisos)

    def test_aninhada_conta_no_pai(self):
        r, _ = analisa('categoria "A" limite 5.00eur { categoria "B" limite 1.00eur '
                       '{ item "x" qtd 1 preco 2.00eur; } item "y" qtd 1 preco 4.00eur; }')
        self.assertEqual(r["B"].custo, C.I(2))
        self.assertEqual(r["A"].custo, C.I(6))
        self.assertEqual(r["B"].estado, "ERRO")
        self.assertEqual(r["A"].estado, "ERRO")

    def test_variavel_alterada_no_ciclo_perde_precisao(self):
        # preco muda a cada volta: a analise nao pode assumir o valor inicial
        r, _ = analisa('var p : dinheiro = 1.00eur; var n : int = 0; categoria "A" limite 3.00eur '
                       '{ enquanto n < 3 { item "x" qtd 1 preco p; p = p + 5.00eur; n = n + 1; } }')
        self.assertNotEqual(r["A"].estado, "OK")

    def test_divisao_por_zero_possivel(self):
        i = C.div(C.I(1), C.I(-1, 1))
        self.assertEqual(i, C.QUALQUER)


# ----------------------------------------------------- prova por experiencia
def gera_expr(rnd, vars_, fundo=2):
    r = rnd.random()
    if fundo == 0 or r < 0.35:
        return str(rnd.randint(0, 4)) if not vars_ or rnd.random() < 0.5 else rnd.choice(vars_)
    op = rnd.choice(["+", "-", "*"])
    return f"({gera_expr(rnd, vars_, fundo - 1)} {op} {gera_expr(rnd, vars_, fundo - 1)})"


def gera_cond(rnd, vars_):
    c = f"{gera_expr(rnd, vars_, 1)} {rnd.choice(['<', '<=', '>', '>=', '==', '!='])} {gera_expr(rnd, vars_, 1)}"
    if rnd.random() < 0.2:
        c = f"({c}) {rnd.choice(['e', 'ou'])} ({gera_expr(rnd, vars_, 1)} > 1)"
    return c


def gera_stmts(rnd, vars_, fundo, ctr):
    out = []
    for _ in range(rnd.randint(1, 4)):
        r = rnd.random()
        if r < 0.35:
            out.append(f'item "i" qtd {gera_expr(rnd, vars_, 1)} preco {rnd.randint(0, 3)}.50eur;')
        elif r < 0.55 and vars_:
            v = rnd.choice(vars_)
            out.append(f"{v} = {gera_expr(rnd, vars_, 2)};")
        elif r < 0.7 and fundo > 0:
            senao = f" senao {{ {' '.join(gera_stmts(rnd, vars_, fundo - 1, ctr))} }}" if rnd.random() < 0.5 else ""
            out.append(f"se {gera_cond(rnd, vars_)} {{ {' '.join(gera_stmts(rnd, vars_, fundo - 1, ctr))} }}{senao}")
        elif r < 0.82 and fundo > 0:
            ctr[0] += 1
            i = f"k{ctr[0]}"
            out.append(f"repetir {i} de {rnd.randint(0, 2)} ate {gera_expr(rnd, vars_, 1)} "
                       f"{{ {' '.join(gera_stmts(rnd, vars_ + [i], fundo - 1, ctr))} }}")
        elif r < 0.92 and fundo > 0:
            ctr[0] += 1
            c = f"c{ctr[0]}"                     # contador que garante que o ciclo acaba
            corpo = " ".join(gera_stmts(rnd, vars_, fundo - 1, ctr))
            out.append(f"var {c} : int = 0; enquanto {c} < {rnd.randint(0, 3)} {{ {corpo} {c} = {c} + 1; }}")
        elif fundo > 0:
            ctr[0] += 1
            out.append(f'categoria "N{ctr[0]}" limite {rnd.randint(0, 20)}.00eur '
                       f"{{ {' '.join(gera_stmts(rnd, vars_, fundo - 1, ctr))} }}")
    return out


def gera_programa(rnd):
    ctr = [0]
    vars_ = ["a", "b"]
    corpo = " ".join(gera_stmts(rnd, vars_, 3, ctr))
    return (f"var a : int = {rnd.randint(0, 3)}; var b : int = {rnd.randint(0, 3)};\n"
            f'categoria "RAIZ" limite {rnd.randint(0, 30)}.00eur {{ {corpo} }}')


class Corre:
    """Interpretador simples (so para os testes): devolve o custo real de cada categoria."""

    def __init__(self):
        self.custos = {}        # nome -> lista de custos reais (um por execucao)
        self.passos = 0

    def val(self, e, env):
        d, c = e.data, e.children
        if d == "int_lit":
            return Decimal(int(str(c[0])))
        if d == "money_lit":
            return Decimal(str(c[0])[:-3])
        if d == "true":
            return True
        if d == "false":
            return False
        if d == "var":
            for esc in reversed(env):
                if str(c[0]) in esc:
                    return esc[str(c[0])]
        if d == "not_":
            return not self.val(c[0], env)
        if d == "compare":
            return PY[str(c[1])](self.val(c[0], env), self.val(c[2], env))
        a, b = self.val(c[0], env), self.val(c[1], env)
        return {"add": lambda: a + b, "sub": lambda: a - b, "mul": lambda: a * b,
                "and_": lambda: a and b, "or_": lambda: a or b}[d]()

    def stmts(self, ss, env):
        total = Decimal(0)
        for s in ss:
            total += self.stmt(s, env)
        return total

    def stmt(self, s, env):
        self.passos += 1
        assert self.passos < 200000, "programa gerado demora demasiado"
        d, c = s.data, s.children
        if d in ("var_decl", "const_decl"):
            env[-1][str(c[0])] = self.val(c[2], env)
            return Decimal(0)
        if d == "assign":
            for esc in reversed(env):
                if str(c[0]) in esc:
                    esc[str(c[0])] = self.val(c[1], env)
                    break
            return Decimal(0)
        if d == "aviso":
            return Decimal(0)
        if d == "item":
            return self.val(c[1], env) * self.val(c[2], env)
        if d == "categoria":
            env.append({})
            custo = self.stmts(c[2].children, env)
            env.pop()
            self.custos.setdefault(str(c[0]).strip('"'), []).append(custo)
            return custo
        if d == "if_stmt":
            if self.val(c[0], env):
                ramo = c[1]
            elif len(c) > 2:
                ramo = c[2]
            else:
                return Decimal(0)
            env.append({})
            custo = self.stmts(ramo.children, env)
            env.pop()
            return custo
        if d == "repeat_stmt":
            custo, k, fim = Decimal(0), self.val(c[1], env), self.val(c[2], env)
            while k <= fim:
                env.append({str(c[0]): k})
                custo += self.stmts(c[3].children, env)
                env.pop()
                k += 1
            return custo
        if d == "while_stmt":
            custo = Decimal(0)
            while self.val(c[0], env):
                env.append({})
                custo += self.stmts(c[1].children, env)
                env.pop()
            return custo
        raise ValueError(d)


PY = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
      ">=": lambda a, b: a >= b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


class TestesSeguranca(unittest.TestCase):
    def test_custo_real_cai_dentro_do_intervalo(self):
        rnd = random.Random(2026)
        verificados = 0
        for n in range(300):
            texto = gera_programa(rnd)
            arvore = parser.parse(texto)
            pc = Corre()
            try:
                pc.stmts(arvore.children, [{}])
            except (AssertionError, RecursionError, ArithmeticError):
                continue                      # programa gerado longo demais: ignora
            res, _ = C.analisar(arvore)
            por_nome = {r.nome: r for r in res}
            for nome, custos in pc.custos.items():
                r = por_nome[nome]
                for real in custos:
                    verificados += 1
                    self.assertTrue(r.custo.lo <= real <= r.custo.hi,
                                    f"{nome}: custo real {real} fora de {r.custo}\n{texto}")
        self.assertGreater(verificados, 500)

    def test_estado_coerente_com_execucao(self):
        """ERRO => passou mesmo; OK => nunca passou."""
        rnd = random.Random(7)
        for n in range(300):
            texto = gera_programa(rnd)
            arvore = parser.parse(texto)
            pc = Corre()
            try:
                pc.stmts(arvore.children, [{}])
            except (AssertionError, RecursionError, ArithmeticError):
                continue
            res, _ = C.analisar(arvore)
            for r in res:
                limites = r.limite
                if not limites.exato():
                    continue
                for real in pc.custos.get(r.nome, []):
                    if r.estado == "OK":
                        self.assertLessEqual(real, limites.lo, f"{r.nome} disse OK mas passou\n{texto}")
                    if r.estado == "ERRO":
                        self.assertGreater(real, limites.hi, f"{r.nome} disse ERRO mas coube\n{texto}")


if __name__ == "__main__":
    unittest.main()
