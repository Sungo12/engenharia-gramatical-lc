# LC — linguagem para planear compras com orçamento

Projeto de **Engenharia Gramatical** (Universidade do Minho, 2026/27), Partes 1 e 2.
Autor: Sungo Vicente.

A LC descreve uma lista de compras como um pequeno programa: variáveis, tipos (`int`, `dinheiro`, `bool`), categorias com limite de gastos, itens com quantidade e preço, condições e ciclos.

```
const teto : dinheiro = 100.00eur;

categoria "Mercearia" limite 40.00eur {
    item "Arroz" qtd 2 preco 1.20eur;
    repetir i de 1 ate 3 {
        item "Iogurte" qtd i preco 0.50eur;
    }
    se teto > 50.00eur {
        aviso "Orçamento folgado";
    }
}
```

## O que a ferramenta faz

| Comando | Função |
|:--|:--|
| `python lc.py verificar f.lc` | Verifica a sintaxe e as regras (tipos, âmbitos), com a linha do erro |
| `python lc.py custos f.lc` | Análise estática: o custo de cada categoria pode passar o limite? |
| `python lc.py cfg f.lc` | Grafo de fluxo de controlo (Mermaid + Graphviz) e código que nunca corre |
| `python lc.py otimizar f.lc` | Transformação: faz as contas com números e remove código morto |
| `python lc.py diagnosticos f.lc` | Erros e avisos no formato `ficheiro:linha:coluna: tipo: mensagem` |
| `python lc.py tudo f.lc` | Corre tudo o que é seguro |
| `python lc.py testes` | Corre todos os testes automáticos |

## Instalação

Precisa de Python 3.10 ou mais recente e de git.

```
pip install lark
pip install git+https://github.com/nmacedo/LarkAG.git@ag-soundness-fixes
```

## Utilização

```
python lc.py tudo exemplo.lc
python lc.py verificar erro_semantico.lc
python lc.py diagnosticos erro_limite.lc
python lc.py otimizar exemplo_otimizar.lc
```

Os ficheiros `*_cfg.md` têm o diagrama em Mermaid, que o GitHub desenha sozinho. Os `*_cfg.dot` abrem com o Graphviz (`dot -Tpng f_cfg.dot -o f_cfg.png`).

## Testes

```
python lc.py testes          # 78 testes
python experiencia.py        # 2000 programas aleatórios, corridos de verdade
```

A experiência confirma que a análise de custos é segura (o custo real cai sempre dentro do intervalo previsto) e que o otimizador não muda o comportamento dos programas.

## Estrutura

| Ficheiro | Conteúdo |
|:--|:--|
| `lc_gramatica.py` | Gramática Lark (LALR) da LC |
| `lc_ag.py` | Gramática de atributos (LarkAG): tipos, âmbitos, constantes |
| `lc_cfg.py` | Grafo de fluxo de controlo e código inalcançável |
| `lc_custos.py` | Análise estática do custo por categoria (intervalos) |
| `lc_otimiza.py` | Otimizador (Transformer do Lark) |
| `lc.py` | Ferramenta de linha de comandos |
| `metricas.py` | Métricas de qualidade da gramática (NB07) |
| `testes_*.py`, `experiencia.py` | Testes e validação |
| `vscode-lc/`, `tasks.json` | Cores e diagnósticos no VS Code |
| `relatorio_parte2.pdf` | Relatório das Partes 1 e 2 |
| `figuras/` | Imagens usadas no relatório |

## VS Code

Copie a pasta `vscode-lc` para `%USERPROFILE%\.vscode\extensions\sungo.lc-linguagem-0.1.0`, copie `tasks.json` para `.vscode\tasks.json` do projeto e reinicie o VS Code. Os ficheiros `.lc` ficam com cores, e **Ctrl+Shift+B** sublinha os erros e avisos.

## Nota sobre o LarkAG

O LarkAG constrói por omissão um parser Earley, que lê `senao` como `se` + `nao`. O `lc_ag.py` troca-o por LALR logo a seguir à criação da gramática.
