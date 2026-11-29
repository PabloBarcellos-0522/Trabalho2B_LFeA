import os
import sys
import tempfile
import unittest
from itertools import product

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import chomsky
import derivacao
import gramatica
import limpeza
import main


def escreve_temp(conteudo):
    fd, caminho = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        arquivo.write(conteudo)
    return caminho


def gramatica_de(conteudo):
    caminho = escreve_temp(conteudo)
    try:
        return gramatica.parse_gramatica(caminho)
    finally:
        os.unlink(caminho)


def producoes_texto(gram):
    return {
        (origem, gramatica.formatar_rhs(rhs) or "eps")
        for origem, rhs in gram.producoes
    }


def texto_forma(seq):
    texto = "".join(seq)
    return texto if texto else "eps"


def replay(bloco, gram):
    linhas = [
        linha for linha in bloco if "=>" in linha
    ]
    self_assert = unittest.TestCase()
    self_assert.assertTrue(linhas)
    self_assert.assertEqual(linhas[0].split(" => ")[0], gram.inicial)
    ultimo = ""

    for linha in linhas:
        parte, regra_txt = linha.split(" [", 1)
        antes, depois = parte.split(" => ")
        origem, rhs_txt = regra_txt[:-1].split(" -> ")
        rhs = () if rhs_txt == "eps" else gramatica.tokenizar_rhs(
            rhs_txt, gram.variaveis, gram.terminais
        )
        self_assert.assertIn((origem, rhs), gram.producoes)

        forma = list(gramatica.tokenizar_rhs(antes, gram.variaveis, gram.terminais))
        indice = next(
            i for i, simbolo in enumerate(forma) if simbolo in gram.variaveis
        )
        nova = forma[:indice] + list(rhs) + forma[indice + 1 :]
        self_assert.assertEqual(texto_forma(nova), depois)
        ultimo = depois

    return ultimo


class TestParser(unittest.TestCase):
    def test_exemplo_do_enunciado(self):
        gram = gramatica_de(
            "Variáveis: S A B C D E\n"
            "Terminais: a b c d e eps\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aA\n"
            "S eps\n"
            "A bBaA\n"
            "A eps\n"
        )
        self.assertEqual(gram.variaveis, ["S", "A", "B", "C", "D", "E"])
        self.assertEqual(gram.terminais, ["a", "b", "c", "d", "e", "eps"])
        self.assertEqual(
            producoes_texto(gram),
            {("S", "aA"), ("S", "eps"), ("A", "bBaA"), ("A", "eps")},
        )

    def test_sem_acento_e_simbolo_automatico(self):
        gram = gramatica_de(
            "Variaveis: S\n"
            "Terminais: a b\n"
            "Simbolo inicial: S\n"
            "Transicoes:\n"
            "S aX\n"
            "X b\n"
        )
        self.assertEqual(gram.variaveis, ["S", "X"])
        self.assertEqual(gram.terminais, ["a", "b"])
        self.assertEqual(producoes_texto(gram), {("S", "aX"), ("X", "b")})

    def test_tokenizador(self):
        self.assertEqual(
            gramatica.tokenizar_rhs("bBaA", ["A", "B"], ["a", "b", "eps"]),
            ("b", "B", "a", "A"),
        )
        self.assertEqual(
            gramatica.tokenizar_rhs("epsA", ["A"], ["eps", "a"]),
            ("eps", "A"),
        )

    def test_roundtrip(self):
        gram = gramatica_de(
            "Variáveis: S A\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aA\n"
            "A b\n"
        )
        caminho = escreve_temp("")
        try:
            gramatica.escrever_gramatica(caminho, gram)
            lido = gramatica.parse_gramatica(caminho)
        finally:
            os.unlink(caminho)
        self.assertEqual(lido.variaveis, gram.variaveis)
        self.assertEqual(lido.terminais, gram.terminais)
        self.assertEqual(lido.inicial, gram.inicial)
        self.assertEqual(producoes_texto(lido), producoes_texto(gram))


class TestLimpeza(unittest.TestCase):
    def test_vazias_e_novo_inicial(self):
        gram = gramatica_de(
            "Variáveis: S A\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aA\n"
            "S eps\n"
            "A b\n"
            "A eps\n"
        )
        limpa = limpeza.limpar(gram)
        self.assertEqual(limpa.inicial, "S0")
        self.assertEqual(
            producoes_texto(limpa),
            {("S0", "eps"), ("S0", "a"), ("S0", "aA"), ("A", "b")},
        )
        for origem, rhs in limpa.producoes:
            if len(rhs) == 1:
                self.assertNotIn(rhs[0], limpa.variaveis)

        for palavra, esperado in [((), True), (("a",), True), (("a", "b"), True), (("b",), False)]:
            self.assertEqual(derivacao.pertence(gram, palavra), esperado)
            self.assertEqual(derivacao.pertence(limpa, palavra), esperado)

    def test_unidades_com_ciclo(self):
        gram = gramatica_de(
            "Variáveis: S A B\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S A\n"
            "A B\n"
            "A a\n"
            "B A\n"
            "B b\n"
        )
        limpa = limpeza.limpar(gram)
        self.assertEqual(producoes_texto(limpa), {("S", "a"), ("S", "b")})

    def test_inuteis(self):
        gram = gramatica_de(
            "Variáveis: S A B C\n"
            "Terminais: a b c d\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aA\n"
            "S b\n"
            "A c\n"
            "B d\n"
            "C CC\n"
        )
        limpa = limpeza.limpar(gram)
        self.assertEqual(
            producoes_texto(limpa), {("S", "aA"), ("S", "b"), ("A", "c")}
        )
        self.assertNotIn("B", limpa.variaveis)
        self.assertNotIn("C", limpa.variaveis)


class TestFNC(unittest.TestCase):
    def test_invariantes_e_equivalencia(self):
        gram = gramatica_de(
            "Variáveis: S A B\n"
            "Terminais: a b c\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aAb\n"
            "A bBc\n"
            "B b\n"
            "B c\n"
        )
        limpa = limpeza.limpar(gram)
        fnc = chomsky.para_fnc(limpa)
        self.assertEqual(chomsky.validar_fnc(fnc), [])

        for tamanho in range(6):
            for letras in product("abc", repeat=tamanho):
                palavra = tuple(letras)
                self.assertEqual(
                    derivacao.pertence(gram, palavra),
                    derivacao.pertence(fnc, palavra),
                    f"Divergência em '{''.join(palavra)}'",
                )

    def test_eps_inicial_na_fnc(self):
        gram = gramatica_de(
            "Variáveis: S A\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aA\n"
            "S eps\n"
            "A b\n"
            "A eps\n"
        )
        fnc = chomsky.para_fnc(limpeza.limpar(gram))
        self.assertEqual(chomsky.validar_fnc(fnc), [])
        self.assertIn((fnc.inicial, ()), fnc.producoes)
        self.assertTrue(derivacao.pertence(fnc, ()))


class TestDerivacao(unittest.TestCase):
    def test_derivacao_passo_a_passo(self):
        gram = gramatica_de(
            "Variáveis: S A\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S aA\n"
            "A a\n"
            "A b\n"
        )
        fnc = chomsky.para_fnc(limpeza.limpar(gram))
        for bruta in ("aa", "ab"):
            bloco = derivacao.gerar_derivacao(fnc, bruta)
            self.assertEqual(bloco[0], f"Palavra: {bruta}")
            self.assertEqual(replay(bloco, fnc), bruta)

    def test_palavra_vazia(self):
        gram = gramatica_de(
            "Variáveis: S\n"
            "Terminais: a\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S eps\n"
            "S a\n"
        )
        fnc = chomsky.para_fnc(limpeza.limpar(gram))
        bloco = derivacao.gerar_derivacao(fnc, "eps")
        self.assertEqual(
            bloco,
            ["Palavra: eps", f"{fnc.inicial} => eps [{fnc.inicial} -> eps]"],
        )

    def test_palavra_rejeitada(self):
        gram = gramatica_de(
            "Variáveis: S\n"
            "Terminais: a\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S a\n"
        )
        fnc = chomsky.para_fnc(limpeza.limpar(gram))
        self.assertEqual(
            derivacao.gerar_derivacao(fnc, "b"), ["Palavra: b", "rejeita"]
        )

    def test_recursao_com_ciclo(self):
        gram = gramatica_de(
            "Variáveis: S A\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S A\n"
            "A eps\n"
            "A A\n"
            "A S b\n"
        )
        for palavra in ("", "b", "bb", "bbb"):
            self.assertTrue(
                derivacao.pertence(gram, tuple(palavra)),
                f"'{palavra}' deveria ser aceita",
            )
        self.assertFalse(derivacao.pertence(gram, ("a",)))

    def test_terminais_em_producao_longa(self):
        gram = gramatica_de(
            "Variáveis: S\n"
            "Terminais: a b\n"
            "Símbolo inicial: S\n"
            "Transições:\n"
            "S baa\n"
        )
        self.assertTrue(derivacao.pertence(gram, ("b", "a", "a")))
        self.assertFalse(derivacao.pertence(gram, ("b", "a")))


class TestCasoDoEnunciado(unittest.TestCase):
    CONTEUDO = (
        "Variáveis: S A B C D E\n"
        "Terminais: a b c d e eps\n"
        "Símbolo inicial: S\n"
        "Transições:\n"
        "S aA\n"
        "S eps\n"
        "A bBaA\n"
        "A eps\n"
    )

    def test_fluxo_completo(self):
        gram = gramatica_de(self.CONTEUDO)
        self.assertTrue(derivacao.pertence(gram, ()))
        self.assertTrue(derivacao.pertence(gram, ("a",)))
        self.assertFalse(derivacao.pertence(gram, ("b",)))

        limpa = limpeza.limpar(gram)
        fnc = chomsky.para_fnc(limpa)
        self.assertEqual(chomsky.validar_fnc(fnc), [])

        for bruta, simbolos in [("eps", ()), ("a", ("a",))]:
            self.assertTrue(derivacao.pertence(fnc, simbolos))
            bloco = derivacao.gerar_derivacao(fnc, bruta)
            self.assertEqual(replay(bloco, fnc), bruta if bruta != "eps" else "eps")


class TestMain(unittest.TestCase):
    def test_executar_com_arquivos_temporarios(self):
        with tempfile.TemporaryDirectory() as diretorio:
            entradas = {
                "entrada_gramatica": os.path.join(diretorio, "entrada_gramatica.txt"),
                "entrada_palavras": os.path.join(diretorio, "entrada_palavras.txt"),
                "saida_limpa": os.path.join(diretorio, "saida_limpa.txt"),
                "saida_cnf": os.path.join(diretorio, "saida_cnf.txt"),
                "saida_derivacoes": os.path.join(diretorio, "saida_derivacoes.txt"),
            }
            with open(entradas["entrada_gramatica"], "w", encoding="utf-8") as arquivo:
                arquivo.write(TestCasoDoEnunciado.CONTEUDO)
            with open(entradas["entrada_palavras"], "w", encoding="utf-8") as arquivo:
                arquivo.write("eps\na\nb\n")

            main.executar(entradas)

            for chave in ("saida_limpa", "saida_cnf"):
                with open(entradas[chave], "r", encoding="utf-8") as arquivo:
                    self.assertIn("Variáveis:", arquivo.read())
            with open(entradas["saida_derivacoes"], "r", encoding="utf-8") as arquivo:
                conteudo = arquivo.read()
            self.assertIn("Palavra: eps", conteudo)
            self.assertIn("Palavra: a", conteudo)
            self.assertIn("Palavra: b", conteudo)
            self.assertIn("rejeita", conteudo)


if __name__ == "__main__":
    unittest.main()
