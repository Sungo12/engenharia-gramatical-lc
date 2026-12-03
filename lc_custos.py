"""
LC - Parte 2, tarefa 2: analise estatica do custo por categoria.

Pergunta a que responde, sem correr o programa:
    "O custo dos itens de cada categoria pode passar o limite dessa categoria?"

Como funciona (interpretacao abstrata com intervalos):
  - cada valor numerico e guardado como um intervalo [minimo, maximo];
  - o custo de um item e qtd * preco (multiplicacao de intervalos);
  - num 'se' cuja condicao nao se sabe, analisam-se os dois ramos e junta-se o resultado;
  - 'repetir' com limites constantes e desdobrado (iteracao a iteracao);
    'enquanto' (ou repetir com limites desconhecidos) usa uma aproximacao segura:
    as variaveis alteradas no ciclo passam a "qualquer valor".
  - o custo de uma categoria inclui o das categorias aninhadas.

Resultado por categoria:
  OK        - o custo maximo cabe sempre no limite
  AVISO     - o custo pode passar o limite (depende de valores desconhecidos)
  ERRO      - o custo passa SEMPRE o limite

A analise e segura (nunca diz OK quando pode haver excesso) mas pode dar avisos a mais
(sobreaproximacao): e a troca normal entre seguranca e precisao.

Uso:
    python lc_custos.py exemplo.lc
"""
import sys
from decimal import Decimal

INF = Decimal("Infinity")
MAX_DESDOBRAR = 1000          # maximo de iteracoes de um 'repetir' desdobrado


# ------------------------------------------------------------------ intervalos
class I:
    """Intervalo [lo, hi] de numeros (Decimal). Booleanos: falso=0, verdade=1."""
    __slots__ = ("lo", "hi")

    def __init__(self, lo, hi=None):
        self.lo = Decimal(lo)
        self.hi = Decimal(lo if hi is None else hi)

    def __eq__(self, o):
        return self.lo == o.lo and self.hi == o.hi

    def __repr__(self):
        return f"[{self.lo}, {self.hi}]"

    def exato(self):
        return self.lo == self.hi

    def junta(self, o):
        return I(min(self.lo, o.lo), max(self.hi, o.hi))


VERDADE, FALSO, TALVEZ = I(1), I(0), I(0, 1)
QUALQUER = I(-INF, INF)
ZERO = I(0)


def soma(a, b):
    return I(a.lo + b.lo, a.hi + b.hi)


def sub(a, b):
    return I(a.lo - b.hi, a.hi - b.lo)


def _m(x, y):                       # 0 * infinito = 0
    return Decimal(0) if x == 0 or y == 0 else x * y


def mul(a, b):
    p = [_m(a.lo, b.lo), _m(a.lo, b.hi), _m(a.hi, b.lo), _m(a.hi, b.hi)]
    return I(min(p), max(p))


def div(a, b):
    if b.lo <= 0 <= b.hi:                         # pode dividir por zero
        return QUALQUER
    q = [x / y for x in (a.lo, a.hi) for y in (b.lo, b.hi)
         if not (x.is_infinite() and y.is_infinite())]
    if len(q) < 4:
        return QUALQUER
    lo, hi = min(q), max(q)
    if all(v == v.to_integral_value() for v in (a.lo, a.hi, b.lo, b.hi)
           if v.is_finite()):                     # divisao inteira: folga de 1
        lo, hi = lo - 1, hi + 1
    return I(lo, hi)


def menor(a, b):
    return VERDADE if a.hi < b.lo else FALSO if a.lo >= b.hi else TALVEZ


def menor_ou_igual(a, b):
    return VERDADE if a.hi <= b.lo else FALSO if a.lo > b.hi else TALVEZ


def igual(a, b):
    if a.hi < b.lo or a.lo > b.hi:
        return FALSO
    return VERDADE if a.exato() and b.exato() else TALVEZ


def nao(a):
    return I(1 - a.hi, 1 - a.lo)


CMPS = {
    "<": menor,
    "<=": menor_ou_igual,
    ">": lambda a, b: menor(b, a),
    ">=": lambda a, b: menor_ou_igual(b, a),
    "==": igual,
    "!=": lambda a, b: nao(igual(a, b)),
}


# -------------------------------------------------------------------- ambiente
def copia(env):
    return [dict(escopo) for escopo in env]


def junta_env(a, b):
    return [{n: (t, i.junta(b[k][n][1])) for n, (t, i) in escopo.items()}
            for k, escopo in enumerate(a)]


def procura(env, nome):
    for escopo in reversed(env):
        if nome in escopo:
            return escopo
    return None


def topo(tipo):
    return TALVEZ if tipo == "t_bool" else QUALQUER


def alterados(no):
    """Nomes atribuidos (com '=') em qualquer parte desta sub-arvore."""
    achados = set()
    pilha = [no]
    while pilha:
        n = pilha.pop()
        if getattr(n, "data", None) == "assign":
            achados.add(str(n.children[0]))
        pilha.extend(c for c in getattr(n, "children", []) if hasattr(c, "data"))
    return achados


def esquece(env, nomes):
    """Variaveis alteradas num ciclo passam a 'qualquer valor' do seu tipo."""
    for n in nomes:
        escopo = procura(env, n)
        if escopo is not None:
            escopo[n] = (escopo[n][0], topo(escopo[n][0]))


# ------------------------------------------------------------------ expressoes
def aval(e, env):
    d, c = e.data, e.children
    if d == "int_lit":
        return I(int(str(c[0])))
    if d == "money_lit":
        return I(Decimal(str(c[0])[:-3]))
    if d == "true":
        return VERDADE
    if d == "false":
        return FALSO
    if d == "var":
        escopo = procura(env, str(c[0]))
        return escopo[str(c[0])][1] if escopo else QUALQUER
    if d == "not_":
        return nao(aval(c[0], env))
    if d == "compare":
        return CMPS[str(c[1])](aval(c[0], env), aval(c[2], env))
    a, b = aval(c[0], env), aval(c[1], env)
    if d == "add":
        return soma(a, b)
    if d == "sub":
        return sub(a, b)
    if d == "mul":
        return mul(a, b)
    if d == "div":
        return div(a, b)
    if d == "and_":
        return I(a.lo * b.lo, a.hi * b.hi)
    if d == "or_":
        return I(max(a.lo, b.lo), max(a.hi, b.hi))
    return QUALQUER


# --------------------------------------------------------------- a analise
class Resultado:
    def __init__(self, nome, linha, nivel):
        self.nome, self.linha, self.nivel = nome, linha, nivel
        self.custo = None
        self.limite = None
        self.execucoes = 0

    @property
    def estado(self):
        if self.custo.lo > self.limite.hi:
            return "ERRO"
        if self.custo.hi <= self.limite.lo:
            return "OK"
        return "AVISO"


class Analise:
    def __init__(self):
        self.resultados = {}       # id(no) -> Resultado
        self.avisos = []           # mensagens gerais (ex.: ciclo sem fim)

    # -- lista de instrucoes: devolve o custo gasto
    def instrucoes(self, stmts, env, nivel):
        custo = ZERO
        for s in stmts:
            custo = soma(custo, self.instrucao(s, env, nivel))
        return custo

    def bloco(self, blk, env, nivel):
        env.append({})
        try:
            return self.instrucoes(blk.children, env, nivel)
        finally:
            env.pop()

    def instrucao(self, s, env, nivel):
        d, c = s.data, s.children

        if d in ("var_decl", "const_decl"):
            env[-1][str(c[0])] = (c[1].data, aval(c[2], env))
            return ZERO
        if d == "assign":
            escopo = procura(env, str(c[0]))
            if escopo is not None:
                escopo[str(c[0])] = (escopo[str(c[0])][0], aval(c[1], env))
            return ZERO
        if d == "aviso":
            return ZERO
        if d == "item":
            return mul(aval(c[1], env), aval(c[2], env))

        if d == "categoria":
            res = self.resultados.setdefault(
                id(s), Resultado(str(c[0]).strip('"'), getattr(c[0], "line", 0), nivel))
            limite = aval(c[1], env)
            custo = self.bloco(c[2], env, nivel + 1)
            res.custo = custo if res.custo is None else res.custo.junta(custo)
            res.limite = limite if res.limite is None else res.limite.junta(limite)
            res.execucoes += 1
            return custo

        if d == "if_stmt":
            cond = aval(c[0], env)
            tem_senao = len(c) > 2
            if cond == VERDADE:
                return self.bloco(c[1], env, nivel)
            if cond == FALSO:
                return self.bloco(c[2], env, nivel) if tem_senao else ZERO
            env_se, env_senao = copia(env), copia(env)
            custo_se = self.bloco(c[1], env_se, nivel)
            custo_senao = self.bloco(c[2], env_senao, nivel) if tem_senao else ZERO
            env[:] = junta_env(env_se, env_senao)
            return custo_se.junta(custo_senao)

        if d == "repeat_stmt":
            nome = str(c[0])
            a, b = aval(c[1], env), aval(c[2], env)
            if a.exato() and b.exato() and b.lo - a.lo < MAX_DESDOBRAR:
                custo, k = ZERO, a.lo
                while k <= b.lo:                       # desdobra o ciclo
                    env.append({nome: ("t_int", I(k))})
                    try:
                        custo = soma(custo, self.instrucoes(c[3].children, env, nivel))
                    finally:
                        env.pop()
                    k += 1
                return custo
            # limites desconhecidos: aproximacao segura
            esquece(env, alterados(c[3]))
            env.append({nome: ("t_int", I(a.lo, b.hi))})
            try:
                por_volta = self.instrucoes(c[3].children, env, nivel)
            finally:
                env.pop()
            esquece(env, alterados(c[3]))          # o ciclo pode nao ter corrido nenhuma vez
            voltas = I(max(Decimal(0), b.lo - a.hi + 1), b.hi - a.lo + 1)
            return mul(voltas, por_volta)

        if d == "while_stmt":
            cond = aval(c[0], env)
            if cond == FALSO:
                return ZERO
            esquece(env, alterados(c[1]))
            cond_depois = aval(c[0], env)       # condicao com as variaveis "esquecidas"
            por_volta = self.bloco(c[1], env, nivel)
            esquece(env, alterados(c[1]))          # o ciclo pode nao ter corrido nenhuma vez
            if cond_depois == VERDADE:
                self.avisos.append("Ha um 'enquanto' que nunca termina: o custo e ilimitado.")
            voltas = I(1, INF) if cond == VERDADE else I(0, INF)
            return mul(voltas, por_volta)

        raise ValueError(f"instrucao desconhecida: {d}")


def analisar(arvore):
    """Analisa um programa LC (arvore 'start'). Devolve (resultados, avisos)."""
    a = Analise()
    a.instrucoes(arvore.children, [{}], 0)
    res = sorted(a.resultados.values(), key=lambda r: r.linha)
    return res, a.avisos


# ------------------------------------------------------------------ apresentacao
def dinheiro(x):
    if x.is_infinite():
        return "ilimitado"
    return f"{x:.2f}"


def intervalo(i):
    return dinheiro(i.lo) if i.exato() else f"{dinheiro(i.lo)} a {dinheiro(i.hi)}"


MENSAGEM = {
    "OK": "cabe sempre no limite",
    "AVISO": "pode passar o limite",
    "ERRO": "passa SEMPRE o limite",
}


def relatorio(resultados, avisos):
    linhas = []
    for r in resultados:
        recuo = "  " * r.nivel
        linhas.append(f'{recuo}[{r.estado}] categoria "{r.nome}" (linha {r.linha}): '
                      f"custo {intervalo(r.custo)} eur, limite {intervalo(r.limite)} eur "
                      f"-> {MENSAGEM[r.estado]}")
    linhas.extend(f"[AVISO] {m}" for m in avisos)
    return "\n".join(linhas) if linhas else "Nao ha categorias neste programa."


def main():
    if len(sys.argv) < 2:
        print("Uso: python lc_custos.py ficheiro.lc")
        return 1
    import lc_ag
    from lark import Lark
    from lc_gramatica import GRAMATICA
    with open(sys.argv[1], encoding="utf-8") as f:
        texto = f.read()
    erro = lc_ag.verificar(texto)
    if erro:
        print("O programa tem erros e nao pode ser analisado:\n  " + erro)
        return 1
    arvore = Lark(GRAMATICA, parser="lalr").parse(texto)
    resultados, avisos = analisar(arvore)
    print(relatorio(resultados, avisos))
    return 2 if any(r.estado == "ERRO" for r in resultados) else 0


if __name__ == "__main__":
    sys.exit(main())
