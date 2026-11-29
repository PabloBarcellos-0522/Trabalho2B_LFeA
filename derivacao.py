from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from gramatica import (
    Gramatica,
    Producao,
    _read_lines,
    formatar_rhs,
    producoes_por_variavel,
)
from limpeza import calcular_anulaveis


@dataclass
class No:
    simbolo: str
    regra: Producao
    filhos: List[object] = field(default_factory=list)


def simbolos_palavra(raw: str) -> Tuple[str, ...]:
    palavra = "".join(raw.split())
    if palavra == "eps":
        return ()
    return tuple(palavra)


def parse_palavras(path: str) -> List[str]:
    linhas = _read_lines(path)
    if linhas and linhas[0].startswith("\ufeff"):
        linhas[0] = linhas[0].lstrip("\ufeff")
    resultado: List[str] = []
    for linha in linhas:
        palavra = "".join(linha.split())
        if not linha.strip().startswith("#") and palavra:
            resultado.append(palavra)
    return resultado


def pertence(gramatica: Gramatica, palavra: Sequence[str]) -> bool:
    simbolos = tuple(palavra)
    tamanho = len(simbolos)
    mapa = producoes_por_variavel(gramatica)
    anulaveis = calcular_anulaveis(gramatica)
    terminais = set(gramatica.terminais)

    tabela: Dict[Tuple[int, int], Set[str]] = {
        (ini, fim): set()
        for ini in range(tamanho + 1)
        for fim in range(ini, tamanho + 1)
    }
    for posicao in range(tamanho + 1):
        tabela[(posicao, posicao)].update(anulaveis)

    def simbolo_deriva(simbolo: str, ini: int, fim: int) -> bool:
        if simbolo in tabela.get((ini, fim), ()):
            return True
        return (
            simbolo in terminais
            and fim == ini + 1
            and simbolos[ini] == simbolo
        )

    def rhs_deriva(rhs: Tuple[str, ...], ini: int, fim: int) -> bool:
        if not rhs:
            return ini == fim

        def percorrer(indice: int, posicao: int) -> bool:
            if indice == len(rhs):
                return posicao == fim
            for proxima in range(posicao, fim + 1):
                if simbolo_deriva(rhs[indice], posicao, proxima) and percorrer(
                    indice + 1, proxima
                ):
                    return True
            return False

        return percorrer(0, ini)

    alterou = True
    while alterou:
        alterou = False
        for (ini, fim), variaveis in list(tabela.items()):
            for variavel, rhss in mapa.items():
                if variavel in variaveis:
                    continue
                if any(rhs_deriva(rhs, ini, fim) for rhs in rhss):
                    variaveis.add(variavel)
                    alterou = True

    return gramatica.inicial in tabela[(0, tamanho)]


def cyk(gramatica: Gramatica, simbolos: Sequence[str]) -> Optional[No]:
    tamanho_palavra = len(simbolos)
    producoes = list(gramatica.producoes)

    if tamanho_palavra == 0:
        for origem, rhs in producoes:
            if origem == gramatica.inicial and not rhs:
                return No(origem, (origem, rhs), [])
        return None

    tabela: Dict[Tuple[int, int], Dict[str, No]] = defaultdict(dict)
    for indice, terminal in enumerate(simbolos):
        for origem, rhs in producoes:
            if len(rhs) == 1 and rhs[0] == terminal:
                tabela[(indice, indice + 1)].setdefault(
                    origem, No(origem, (origem, rhs), [terminal])
                )

    for extensao in range(2, tamanho_palavra + 1):
        for ini in range(0, tamanho_palavra - extensao + 1):
            fim = ini + extensao
            for meio in range(ini + 1, fim):
                esquerda = tabela.get((ini, meio), {})
                direita = tabela.get((meio, fim), {})
                if not esquerda or not direita:
                    continue
                for origem, rhs in producoes:
                    if len(rhs) == 2 and rhs[0] in esquerda and rhs[1] in direita:
                        tabela[(ini, fim)].setdefault(
                            origem,
                            No(
                                origem,
                                (origem, rhs),
                                [esquerda[rhs[0]], direita[rhs[1]]],
                            ),
                        )

    return tabela.get((0, tamanho_palavra), {}).get(gramatica.inicial)


def _texto_item(item: object) -> str:
    if isinstance(item, No):
        return item.simbolo
    return str(item)


def _forma(itens: Sequence[object]) -> str:
    texto = "".join(_texto_item(item) for item in itens)
    return texto if texto else "eps"


def gerar_derivacao(gramatica: Gramatica, raw: str) -> List[str]:
    simbolos = simbolos_palavra(raw)
    linhas = [f"Palavra: {raw}"]
    arvore = cyk(gramatica, simbolos)

    if arvore is None:
        linhas.append("rejeita")
        return linhas

    if not simbolos:
        rhs_txt = formatar_rhs(arvore.regra[1]) or "eps"
        linhas.append(f"{arvore.simbolo} => eps [{arvore.simbolo} -> {rhs_txt}]")
        return linhas

    itens: List[object] = [arvore]
    while True:
        indice = next(
            (
                i
                for i, item in enumerate(itens)
                if isinstance(item, No) and bool(item.filhos)
            ),
            None,
        )
        if indice is None:
            break

        encontrado = itens[indice]
        if not isinstance(encontrado, No):
            break
        atual = encontrado
        antes = _forma(itens)
        itens = itens[:indice] + list(atual.filhos) + itens[indice + 1 :]
        depois = _forma(itens)
        rhs_txt = formatar_rhs(atual.regra[1]) or "eps"
        linhas.append(f"{antes} => {depois} [{atual.simbolo} -> {rhs_txt}]")

    if "".join(_texto_item(item) for item in itens) != "".join(simbolos):
        linhas.append("rejeita")

    return linhas


def escrever_derivacoes(path: str, blocos: Iterable[Sequence[str]]) -> None:
    linhas: List[str] = []
    for indice, bloco in enumerate(blocos):
        if indice:
            linhas.append("")
        linhas.extend(bloco)
    with open(path, "w", encoding="utf-8", newline="") as arquivo:
        arquivo.write("\r\n".join(linhas) + "\r\n")
