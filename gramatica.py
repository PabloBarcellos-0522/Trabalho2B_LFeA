import unicodedata
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Sequence, Tuple

Producao = Tuple[str, Tuple[str, ...]]


@dataclass
class Gramatica:
    variaveis: List[str]
    terminais: List[str]
    inicial: str
    producoes: List[Producao] = field(default_factory=list)

    def copiar(self) -> "Gramatica":
        return Gramatica(
            list(self.variaveis),
            list(self.terminais),
            self.inicial,
            list(self.producoes),
        )


def _read_lines(path: str) -> List[str]:
    try:
        with open(path, "r", encoding="utf-8") as arquivo:
            return arquivo.read().splitlines()
    except UnicodeDecodeError:
        with open(path, "r", encoding="latin-1") as arquivo:
            return arquivo.read().splitlines()


def _normalizar(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def _e_variavel(simbolo: str) -> bool:
    return bool(simbolo) and "A" <= simbolo[0] <= "Z"


def tokenizar_rhs(
    texto: str, variaveis: Iterable[str] = (), terminais: Iterable[str] = ()
) -> Tuple[str, ...]:
    limpo = "".join(texto.split())
    vars_set = set(variaveis)
    terms_set = set(terminais)
    variaveis_ordenadas = sorted(vars_set, key=lambda v: (-len(v), v))
    terminais_ordenados = sorted(terminais, key=lambda t: (-len(t), t))
    tokens: List[str] = []
    i = 0

    while i < len(limpo):
        if limpo.startswith("eps", i) and ("eps" in terms_set or "eps" not in vars_set):
            tokens.append("eps")
            i += 3
            continue

        variavel_encontrada = next(
            (v for v in variaveis_ordenadas if limpo.startswith(v, i)), None
        )
        if variavel_encontrada is not None:
            tokens.append(variavel_encontrada)
            i += len(variavel_encontrada)
            continue

        terminal_encontrado = next(
            (t for t in terminais_ordenados if t != "eps" and limpo.startswith(t, i)),
            None,
        )
        if terminal_encontrado is not None:
            tokens.append(terminal_encontrado)
            i += len(terminal_encontrado)
            continue

        atual = limpo[i]
        if "A" <= atual <= "Z":
            fim = i + 1
            while fim < len(limpo) and (limpo[fim].isdigit() or limpo[fim] == "_"):
                fim += 1
            tokens.append(limpo[i:fim])
            i = fim
            continue

        if "a" <= atual <= "z":
            tokens.append(atual)
            i += 1
            continue

        raise ValueError(f"Símbolo inválido no RHS '{texto}' na posição {i}: '{atual}'")

    return tuple(tokens)


def formatar_rhs(rhs: Sequence[str]) -> str:
    return "".join(rhs)


def _registrar_simbolo(
    simbolo: str, variaveis: List[str], terminais: List[str], numero_linha: int
) -> None:
    if simbolo in variaveis or simbolo in terminais:
        return
    if simbolo == "eps" or not _e_variavel(simbolo):
        terminais.append(simbolo)
    elif _e_variavel(simbolo):
        variaveis.append(simbolo)
    else:
        raise ValueError(f"Símbolo inválido na linha {numero_linha}: '{simbolo}'")


def _parse_producao(
    linha: str,
    variaveis: List[str],
    terminais: List[str],
    producoes: List[Producao],
    numero_linha: int,
) -> None:
    partes = linha.split(None, 1)
    if len(partes) != 2 or not partes[1].strip():
        raise ValueError(
            f"Linha de transição inválida na linha {numero_linha}: '{linha}'"
        )
    origem, texto_rhs = partes[0], partes[1].strip()
    if not _e_variavel(origem):
        raise ValueError(
            f"Origem deve ser uma variável na linha {numero_linha}: '{origem}'"
        )
    _registrar_simbolo(origem, variaveis, terminais, numero_linha)
    rhs = tokenizar_rhs(texto_rhs, variaveis, terminais)
    if rhs == ("eps",):
        rhs = ()
    for simbolo in rhs:
        _registrar_simbolo(simbolo, variaveis, terminais, numero_linha)
    producoes.append((origem, rhs))


def _dedup(producoes: Iterable[Producao]) -> List[Producao]:
    resultado: List[Producao] = []
    vistos = set()
    for producao in producoes:
        if producao not in vistos:
            vistos.add(producao)
            resultado.append(producao)
    return resultado


def parse_gramatica(path: str) -> Gramatica:
    linhas = _read_lines(path)
    if linhas and linhas[0].startswith("\ufeff"):
        linhas[0] = linhas[0].lstrip("\ufeff")

    variaveis: List[str] = []
    terminais: List[str] = []
    inicial = ""
    producoes: List[Producao] = []
    estado = ""

    for numero, raw in enumerate(linhas, 1):
        linha = raw.strip()
        if not linha or linha.startswith("#"):
            continue

        chave = _normalizar(linha)
        cabecalho = ""
        resto = ""
        if ":" in linha:
            possivel, resto = linha.split(":", 1)
            possivel_chave = _normalizar(possivel.strip())
            if possivel_chave in (
                "variaveis",
                "terminais",
                "simbolo inicial",
                "transicoes",
            ):
                cabecalho = possivel_chave
                resto = resto.strip()

        if not cabecalho:
            if chave.startswith("variaveis"):
                cabecalho = "variaveis"
            elif chave.startswith("terminais"):
                cabecalho = "terminais"
            elif chave.startswith("simbolo inicial"):
                cabecalho = "simbolo inicial"
            elif chave.startswith("transicoes"):
                cabecalho = "transicoes"

        if cabecalho == "variaveis":
            estado = "variaveis"
            for simbolo in resto.split():
                _registrar_simbolo(simbolo, variaveis, terminais, numero)
            continue
        if cabecalho == "terminais":
            estado = "terminais"
            for simbolo in resto.split():
                _registrar_simbolo(simbolo, variaveis, terminais, numero)
            continue
        if cabecalho == "simbolo inicial":
            estado = "inicial"
            if resto:
                inicial = resto.split()[0]
                _registrar_simbolo(inicial, variaveis, terminais, numero)
            continue
        if cabecalho == "transicoes":
            estado = "transicoes"
            if resto:
                _parse_producao(resto, variaveis, terminais, producoes, numero)
            continue

        if estado == "variaveis":
            for simbolo in linha.split():
                _registrar_simbolo(simbolo, variaveis, terminais, numero)
        elif estado == "terminais":
            for simbolo in linha.split():
                _registrar_simbolo(simbolo, variaveis, terminais, numero)
        elif estado == "inicial":
            if not inicial:
                inicial = linha.split()[0]
                _registrar_simbolo(inicial, variaveis, terminais, numero)
        elif estado == "transicoes":
            _parse_producao(linha, variaveis, terminais, producoes, numero)
        else:
            raise ValueError(f"Linha fora de um cabeçalho conhecido (linha {numero})")

    if not inicial:
        raise ValueError("Arquivo inválido: símbolo inicial ausente.")
    if inicial not in variaveis:
        if inicial in terminais:
            raise ValueError("Símbolo inicial não pode ser um terminal.")
        variaveis.append(inicial)

    return Gramatica(variaveis, terminais, inicial, _dedup(producoes))


def producoes_por_variavel(gramatica: Gramatica) -> Dict[str, List[Tuple[str, ...]]]:
    resultado: Dict[str, List[Tuple[str, ...]]] = {
        variavel: [] for variavel in gramatica.variaveis
    }
    for origem, rhs in gramatica.producoes:
        resultado.setdefault(origem, []).append(rhs)
    return resultado


def simbolos_usados(gramatica: Gramatica) -> Tuple[List[str], List[str]]:
    usadas_variaveis = {gramatica.inicial}
    usados_terminais = set()
    if any(not rhs for _, rhs in gramatica.producoes):
        usados_terminais.add("eps")

    for origem, rhs in gramatica.producoes:
        usadas_variaveis.add(origem)
        for simbolo in rhs:
            if simbolo in gramatica.variaveis or _e_variavel(simbolo):
                usadas_variaveis.add(simbolo)
            else:
                usados_terminais.add(simbolo)

    ordem_variaveis = [v for v in gramatica.variaveis if v in usadas_variaveis]
    ordem_variaveis.extend(sorted(usadas_variaveis - set(ordem_variaveis)))
    ordem_terminais = [t for t in gramatica.terminais if t in usados_terminais]
    ordem_terminais.extend(sorted(usados_terminais - set(ordem_terminais)))
    return ordem_variaveis, ordem_terminais


def escrever_gramatica(path: str, gramatica: Gramatica) -> None:
    variaveis, terminais = simbolos_usados(gramatica)
    linhas = [
        f"Variáveis: {' '.join(variaveis)}",
        f"Terminais: {' '.join(terminais)}",
        f"Símbolo inicial: {gramatica.inicial}",
        "Transições:",
    ]
    for origem, rhs in gramatica.producoes:
        linhas.append(f"{origem} {formatar_rhs(rhs) or 'eps'}")

    with open(path, "w", encoding="utf-8", newline="") as arquivo:
        arquivo.write("\r\n".join(linhas) + "\r\n")
