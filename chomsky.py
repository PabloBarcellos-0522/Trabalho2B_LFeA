from typing import Dict, List, Set, Tuple

from gramatica import Gramatica, _e_variavel, simbolos_usados
from limpeza import remover_unidades


def _novo_gerador(usados: Set[str]) -> str:
    indice = 1
    while True:
        candidato = f"X{indice}"
        if candidato not in usados:
            usados.add(candidato)
            return candidato
        indice += 1


def _e_terminal(simbolo: str, gramatica: Gramatica) -> bool:
    return simbolo in gramatica.terminais or (
        simbolo not in gramatica.variaveis and not _e_variavel(simbolo)
    )


def para_fnc(gramatica: Gramatica) -> Gramatica:
    resultado = gramatica.copiar()
    usados = set(resultado.variaveis) | set(resultado.terminais)
    variaveis_terminais: Dict[str, str] = {}

    substituidas: List[Tuple[str, Tuple[str, ...]]] = []
    for origem, rhs in resultado.producoes:
        if len(rhs) <= 1:
            substituidas.append((origem, rhs))
            continue
        novo_rhs: List[str] = []
        for simbolo in rhs:
            if _e_terminal(simbolo, resultado):
                if simbolo not in variaveis_terminais:
                    auxiliar = _novo_gerador(usados)
                    variaveis_terminais[simbolo] = auxiliar
                    resultado.variaveis.append(auxiliar)
                    substituidas.append((auxiliar, (simbolo,)))
                novo_rhs.append(variaveis_terminais[simbolo])
            else:
                novo_rhs.append(simbolo)
        substituidas.append((origem, tuple(novo_rhs)))

    quebradas: List[Tuple[str, Tuple[str, ...]]] = []
    fila = list(substituidas)
    while fila:
        origem, rhs = fila.pop(0)
        if len(rhs) <= 2:
            quebradas.append((origem, rhs))
            continue

        atual = origem
        restante = rhs
        while len(restante) > 2:
            auxiliar = _novo_gerador(usados)
            resultado.variaveis.append(auxiliar)
            quebradas.append((atual, (restante[0], auxiliar)))
            atual = auxiliar
            restante = restante[1:]
        quebradas.append((atual, restante))

    resultado.producoes = quebradas
    resultado = remover_unidades(resultado)
    resultado.producoes = [
        (origem, rhs)
        for origem, rhs in resultado.producoes
        if rhs or origem == resultado.inicial
    ]
    resultado.variaveis, resultado.terminais = simbolos_usados(resultado)
    return resultado


def validar_fnc(gramatica: Gramatica) -> List[str]:
    erros: List[str] = []
    variaveis = set(gramatica.variaveis)
    terminais = set(gramatica.terminais)

    for origem, rhs in gramatica.producoes:
        if origem not in variaveis:
            erros.append(f"Origem '{origem}' não está na lista de variáveis")
        if not rhs:
            if origem != gramatica.inicial:
                erros.append(f"Produção vazia não permitida em '{origem}'")
        elif len(rhs) == 1:
            if rhs[0] not in terminais or rhs[0] == "eps":
                erros.append(f"Produção terminal inválida: {origem} -> {rhs[0]}")
        elif len(rhs) == 2:
            for simbolo in rhs:
                if simbolo not in variaveis:
                    erros.append(f"Símbolo '{simbolo}' não é variável em {origem}")
        else:
            erros.append(f"RHS com {len(rhs)} símbolos em '{origem}'")

    return erros
