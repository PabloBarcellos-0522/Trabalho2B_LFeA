from itertools import combinations
from typing import Dict, Iterable, List, Set, Tuple

from gramatica import Gramatica, Producao, producoes_por_variavel

Producoes = List[Producao]


def _adicionar(producoes: Producoes, vistos: Set[Producao], producao: Producao) -> None:
    if producao not in vistos:
        vistos.add(producao)
        producoes.append(producao)


def _proximo_nome(gramatica: Gramatica) -> str:
    usados = set(gramatica.variaveis) | set(gramatica.terminais)
    for indice in range(len(usados) + 100):
        candidato = f"S{indice}"
        if candidato not in usados:
            return candidato
    candidato = "Z"
    while candidato in usados:
        candidato += "0"
    return candidato


def calcular_anulaveis(gramatica: Gramatica) -> Set[str]:
    anulaveis: Set[str] = set()
    alterou = True
    while alterou:
        alterou = False
        for origem, rhs in gramatica.producoes:
            if origem not in anulaveis and all(simbolo in anulaveis for simbolo in rhs):
                anulaveis.add(origem)
                alterou = True
    return anulaveis


def remover_vazias(gramatica: Gramatica) -> Gramatica:
    resultado = gramatica.copiar()
    anulaveis = calcular_anulaveis(resultado)
    inicial = resultado.inicial
    producoes_base = list(resultado.producoes)

    if inicial in anulaveis:
        novo_inicial = _proximo_nome(resultado)
        producoes_base.append((novo_inicial, (inicial,)))
        if novo_inicial not in resultado.variaveis:
            resultado.variaveis.insert(0, novo_inicial)
        inicial = novo_inicial

    producoes: Producoes = []
    vistos: Set[Producao] = set()
    for origem, rhs in producoes_base:
        if not rhs:
            continue
        posicoes = [i for i, simbolo in enumerate(rhs) if simbolo in anulaveis]
        for quantidade in range(len(posicoes) + 1):
            for combinacao in combinations(posicoes, quantidade):
                novo_rhs = tuple(
                    simbolo for i, simbolo in enumerate(rhs) if i not in combinacao
                )
                if not novo_rhs:
                    if origem == inicial:
                        _adicionar(producoes, vistos, (origem, ()))
                    continue
                _adicionar(producoes, vistos, (origem, novo_rhs))

    resultado.inicial = inicial
    resultado.producoes = producoes
    return resultado


def remover_unidades(gramatica: Gramatica) -> Gramatica:
    resultado = gramatica.copiar()
    mapa = producoes_por_variavel(resultado)

    variaveis = list(resultado.variaveis)
    for origem, _ in resultado.producoes:
        if origem not in variaveis:
            variaveis.append(origem)

    unidades: Dict[str, List[Tuple[str, ...]]] = {v: [] for v in variaveis}
    nao_unidades: Dict[str, List[Tuple[str, ...]]] = {v: [] for v in variaveis}
    for origem, rhss in mapa.items():
        unidades.setdefault(origem, [])
        nao_unidades.setdefault(origem, [])
        for rhs in rhss:
            if len(rhs) == 1 and rhs[0] in mapa:
                unidades[origem].append(rhs)
            else:
                nao_unidades[origem].append(rhs)

    def expandir(variavel: str) -> List[Tuple[str, ...]]:
        encontrados: List[Tuple[str, ...]] = []
        vistos: Set[str] = set()
        fila = [variavel]
        while fila:
            atual = fila.pop(0)
            if atual in vistos:
                continue
            vistos.add(atual)
            for rhs in nao_unidades.get(atual, []):
                if rhs not in encontrados:
                    encontrados.append(rhs)
            for rhs in unidades.get(atual, []):
                destino = rhs[0]
                if destino not in vistos:
                    fila.append(destino)
        return encontrados

    producoes: Producoes = []
    vistos_producoes: Set[Producao] = set()
    for variavel in variaveis:
        for rhs in expandir(variavel):
            _adicionar(producoes, vistos_producoes, (variavel, rhs))

    resultado.producoes = producoes
    return resultado


def remover_inuteis(gramatica: Gramatica) -> Gramatica:
    resultado = gramatica.copiar()

    while True:
        mapa = producoes_por_variavel(resultado)
        geradoras: Set[str] = set()
        alterou = True
        while alterou:
            alterou = False
            for variavel, rhss in mapa.items():
                if variavel in geradoras:
                    continue
                for rhs in rhss:
                    if all(s in resultado.terminais or s in geradoras for s in rhs):
                        geradoras.add(variavel)
                        alterou = True
                        break

        filtradas: Producoes = []
        for origem, rhs in resultado.producoes:
            if origem not in geradoras:
                continue
            if all(s in resultado.terminais or s in geradoras for s in rhs):
                filtradas.append((origem, rhs))

        mapa_filtrado = producoes_por_variavel(
            Gramatica(resultado.variaveis, resultado.terminais, resultado.inicial, filtradas)
        )
        alcancaveis: Set[str] = {resultado.inicial}
        fila = [resultado.inicial]
        while fila:
            atual = fila.pop(0)
            for rhs in mapa_filtrado.get(atual, []):
                for simbolo in rhs:
                    if simbolo in mapa_filtrado and simbolo not in alcancaveis:
                        alcancaveis.add(simbolo)
                        fila.append(simbolo)

        finais = [producao for producao in filtradas if producao[0] in alcancaveis]
        variaveis = [
            v
            for v in resultado.variaveis
            if v in geradoras and v in alcancaveis
        ]
        if resultado.inicial not in variaveis:
            variaveis.insert(0, resultado.inicial)

        terminais_usados = {s for _, rhs in finais for s in rhs if s in resultado.terminais}
        terminais = [t for t in resultado.terminais if t in terminais_usados]

        if (
            finais == resultado.producoes
            and variaveis == resultado.variaveis
            and terminais == resultado.terminais
        ):
            break

        resultado.producoes = finais
        resultado.variaveis = variaveis
        resultado.terminais = terminais

    return resultado


def limpar(gramatica: Gramatica) -> Gramatica:
    return remover_inuteis(remover_unidades(remover_vazias(gramatica)))
