# Artigo: normalizing flows como substitutos do path loss no SHARC

`main.pdf` é o artigo pronto (9 páginas, formato IEEE Transactions/Journals, em inglês).

| Arquivo | Conteúdo |
|---|---|
| `main.tex` | Texto do artigo |
| `references.bib` | Referências (20, todas citadas) |
| `figs/*.pdf` | Figuras vetoriais, geradas por `make_figures.py` |
| `make_figures.py` | Gera as figuras a partir dos dados dos experimentos (`ia_pathloss/saida`) |
| `IEEEtran.cls`, `IEEEtran.bst` | Classe e estilo de bibliografia da IEEE (CTAN, licença LPPL) |

## Compilar

```bash
cd paper
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

Para refazer as figuras (da raiz do repositório, depois de rodar os scripts de `ia_pathloss`):

```bash
.venv-ia/bin/python paper/make_figures.py
```

## Antes de submeter

- Preencher os campos entre colchetes: afiliação, e-mail, revista no cabeçalho (`\markboth`),
  agradecimentos e URL do repositório na seção "Data and Code Availability".
- Revisar a seção "Use of Generative AI" conforme a política da revista escolhida.
- Trocar a classe pela da revista, se não for IEEE (o conteúdo não depende da classe).
- Conferir o limite de páginas e o formato de referências da revista.
