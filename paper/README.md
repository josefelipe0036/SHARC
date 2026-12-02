# Artigo: normalizing flows como substitutos do path loss no SHARC

Duas versões do mesmo artigo, no formato IEEE Transactions/Journals:

- `main.pdf`: em inglês (9 páginas), para revistas internacionais;
- `main_pt.pdf`: em português (11 páginas), mais didática: tem uma seção de conceitos básicos,
  cada equação e parâmetro explicados, um quadro "Como ler" em cada resultado e um glossário.

| Arquivo | Conteúdo |
|---|---|
| `main.tex`, `main_pt.tex` | Texto do artigo em inglês e em português |
| `references.bib` | Referências (20, todas citadas) |
| `figs/*.pdf` | Figuras vetoriais, geradas por `make_figures.py` (`*_pt.pdf`: rótulos em português) |
| `make_figures.py` | Gera as figuras a partir dos dados dos experimentos (`ia_pathloss/saida`) |
| `IEEEtran.cls`, `IEEEtran.bst` | Classe e estilo de bibliografia da IEEE (CTAN, licença LPPL) |

## Compilar

```bash
cd paper
pdflatex main && bibtex main && pdflatex main && pdflatex main
pdflatex main_pt && bibtex main_pt && pdflatex main_pt && pdflatex main_pt
```

Para refazer as figuras (da raiz do repositório, depois de rodar os scripts de `ia_pathloss`):

```bash
.venv-ia/bin/python paper/make_figures.py                 # inglês
FIG_LANG=pt .venv-ia/bin/python paper/make_figures.py     # português
```

## Antes de submeter

- Preencher os campos entre colchetes: afiliação, e-mail, revista no cabeçalho (`\markboth`),
  agradecimentos e URL do repositório na seção "Data and Code Availability".
- Revisar a seção "Use of Generative AI" conforme a política da revista escolhida.
- Trocar a classe pela da revista, se não for IEEE (o conteúdo não depende da classe).
- Conferir o limite de páginas e o formato de referências da revista.
