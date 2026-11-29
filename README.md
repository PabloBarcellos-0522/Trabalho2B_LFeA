# Trabalho 2B — Linguagens Formais e Autômatos

Python 3, sem bibliotecas extras.

## Alunos:

- Pablo Barcellos Soares
- Teo Giambarba
- Daniel Frigini Rosa

## Como rodar

Os arquivos `entrada_gramatica.txt` e `entrada_palavras.txt` já vêm inclusos. Execute:

```bash
python main.py
```

Também é possível passar os nomes dos arquivos:

```bash
python main.py entrada_gramatica.txt entrada_palavras.txt saida_limpa.txt saida_cnf.txt saida_derivacoes.txt
```

## Como testar

```bash
python -m unittest discover -s tests -v
```

## Onde ver cada parte

- `saida_limpa.txt` — Parte 1: gramática limpa.
- `saida_cnf.txt` — Parte 2: gramática na Forma Normal de Chomsky.
- `saida_derivacoes.txt` — Parte 3: palavras geradas passo a passo, com a regra usada em cada linha.

As saídas já vêm geradas e `python main.py` as recria.

`eps` representa a palavra vazia.
