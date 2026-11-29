import os
import sys

import chomsky
import derivacao
import gramatica
import limpeza

PADROES = {
    "entrada_gramatica": "entrada_gramatica.txt",
    "entrada_palavras": "entrada_palavras.txt",
    "saida_limpa": "saida_limpa.txt",
    "saida_cnf": "saida_cnf.txt",
    "saida_derivacoes": "saida_derivacoes.txt",
}


def _resolver(caminho: str) -> str:
    if os.path.exists(caminho):
        return caminho
    if not caminho.lower().endswith(".txt"):
        alternativo = caminho + ".txt"
        return alternativo if os.path.exists(alternativo) else caminho
    return caminho


def executar(caminhos):
    original = gramatica.parse_gramatica(_resolver(caminhos["entrada_gramatica"]))
    limpa = limpeza.limpar(original)
    gramatica.escrever_gramatica(caminhos["saida_limpa"], limpa)

    fnc = chomsky.para_fnc(limpa)
    erros = chomsky.validar_fnc(fnc)
    if erros:
        raise ValueError("FNC inválida: " + "; ".join(erros))
    gramatica.escrever_gramatica(caminhos["saida_cnf"], fnc)

    palavras = derivacao.parse_palavras(_resolver(caminhos["entrada_palavras"]))
    blocos = []
    for bruta in palavras:
        simbolos = derivacao.simbolos_palavra(bruta)
        if not derivacao.pertence(original, simbolos):
            blocos.append([f"Palavra: {bruta}", "rejeita"])
        else:
            blocos.append(derivacao.gerar_derivacao(fnc, bruta))

    derivacao.escrever_derivacoes(caminhos["saida_derivacoes"], blocos)
    print(f"[Parte 1] gramática limpa -> {caminhos['saida_limpa']}")
    print(f"[Parte 2] forma normal de Chomsky -> {caminhos['saida_cnf']}")
    print(
        f"[Parte 3] {len(blocos)} palavras processadas -> "
        f"{caminhos['saida_derivacoes']}"
    )


def main() -> None:
    if len(sys.argv) == 1:
        caminhos = dict(PADROES)
    elif len(sys.argv) == 6:
        chaves = (
            "entrada_gramatica",
            "entrada_palavras",
            "saida_limpa",
            "saida_cnf",
            "saida_derivacoes",
        )
        caminhos = dict(zip(chaves, sys.argv[1:]))
    else:
        print(
            f"Uso: python {sys.argv[0]}\n"
            f"     python {sys.argv[0]} <entrada_gramatica> <entrada_palavras> "
            f"<saida_limpa> <saida_cnf> <saida_derivacoes>",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        executar(caminhos)
    except Exception as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
