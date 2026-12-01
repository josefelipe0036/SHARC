# Slides: path loss gerado por IA no SHARC

Código-fonte da apresentação (23 slides) publicada como Artifact no claude.ai:
https://claude.ai/artifact/TZVRGUnznGrYCD3828ADeg (privado: só o dono abre, até compartilhar pelo
menu Share).

| Arquivo | Conteúdo |
|---|---|
| `deck.json` | Índice: título, ordem dos slides, seções e fontes |
| `deck.css` | Estilo comum (cores, tipografia, cards, tabelas) |
| `slides/<id>.html` | Um `<section>` por slide, com as notas do apresentador em `<aside>` |
| `img/` | As figuras usadas nos slides |

Seções:

1. **O que foi feito e em quais cenários:** capa, pipeline e os cenários S1 a S3.
2. **A matemática:** mudança de variáveis, spline monótona, treino e medidas (W₁, KS, percentis,
   calibração).
3. **Resultados contra o SHARC tradicional:** tabela, CDFs de S1 a S3, curva de aprendizado,
   tempo e terreno real.
4. **O modo IA dentro do SHARC:** a matriz de 16 cenários, o que ela ensinou, como usar
   (`manual_ia.md`) e o relatório visual.
5. **Nível de confiança, limites e próximos passos.**

No Artifact, as imagens são servidas como assets (`/_blob/<id>`). A correspondência com os
arquivos de `img/` é esta:

| Slide | Asset | Arquivo |
|---|---|---|
| fig_s1 | `0c2327468fff0c2b3a9ec14a0341c96b` | `img/slide_S1_UMa_macro.png` |
| fig_s2 | `730c3a7f76ad52b008f1249fa17be375` | `img/slide_S2_UMi_hotspot.png` |
| fig_s3 | `4d4da698a5ad21cb7c561fe0643b285d` | `img/slide_S3_P452_BS_ES.png` |
| aprendizado | `c62b6e9ff3f9ca3a78c3107b9e3a5def` | `img/slide_varredura.png` |
| terreno | `d296bfbd58d4702fe7ab993497fba7e1` | `img/terreno_real.png` |
| relatorio | `3fb88284d79622ef20b79926f5724fc8` | `img/relatorio_ia_path_loss_imt.png` |

As figuras de S1 a S3 e a da curva de aprendizado são geradas por `ia_pathloss/figuras_slides.py`;
a do terreno, por `ia_pathloss/terreno_real.py`; e a do relatório, pela própria simulação, com
`report_figures: true`.
