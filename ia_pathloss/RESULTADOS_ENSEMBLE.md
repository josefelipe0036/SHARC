# Um fluxo ou um ensemble de 3?

Pergunta: agora que o modo IA calibra o nível médio (`bias_correction`), ainda vale treinar 3 fluxos
(`ensemble_size: 3`, que triplica o tempo de treino), ou 1 basta?

Roteiro: `ia_pathloss/experimento_ensemble.py`. Resultado bruto:
`ia_pathloss/saida/experimento_ensemble.json` (fora do git).

## Como foi medido

- **Dados:** os 10 mil snapshots já gerados de S1 (UMa), S2 (UMi) e S3 (P.452 + clutter).
- **Divisão:** treino nos primeiros 1 000 snapshots (900 de ajuste e 100 de validação, metade da
  validação para a calibração) e teste nos 9 000 restantes, a mesma divisão do modo integrado.
- **Modelos:** 9 fluxos treinados com sementes diferentes, sempre com a calibração ligada.
  - "Ensemble 1" é cada fluxo sozinho (9 medidas).
  - "Ensemble 3" são 3 trios disjuntos dos mesmos fluxos (3 medidas).

## Resultado (no teste)

| Cenário | | W₁ médio [dB] | Dispersão do W₁ | Pior W₁ | Viés médio [dB] | Pior erro P1 | Pior erro P99 |
|---|---|---|---|---|---|---|---|
| S1 · UMa | 1 fluxo | 0,107 | ±0,038 | 0,164 | +0,057 ± 0,049 | 0,37 | 0,20 |
| | **3 fluxos** | **0,091** | **±0,012** | **0,103** | +0,036 ± 0,040 | **0,04** | **0,13** |
| S2 · UMi | 1 fluxo | 0,125 | ±0,047 | 0,224 | +0,114 ± 0,058 | 0,21 | 0,37 |
| | **3 fluxos** | 0,126 | **±0,013** | **0,139** | +0,121 ± 0,017 | 0,21 | **0,23** |
| S3 · P.452 | 1 fluxo | 0,110 | ±0,053 | 0,228 | −0,067 ± 0,076 | 0,84 | 0,12 |
| | **3 fluxos** | **0,079** | **±0,011** | **0,088** | −0,064 ± 0,006 | **0,39** | **0,03** |

Tempo de treino por fluxo: 28 s (S1), 36 s (S2) e 16 s (S3), em CPU de 4 núcleos.

## Conclusão

- **O erro médio quase não muda.** Com 1 ou 3 fluxos, o W₁ médio fica entre 0,08 e 0,13 dB.
- **A variabilidade cai de 3 a 5 vezes.** Com um fluxo só, o resultado depende da semente: o pior
  treino chega a 0,23 dB de W₁ e 0,84 dB de erro no P1. Com 3, o pior caso fica em 0,14 dB e
  0,39 dB. O ensemble evita o treino "azarado".
- **A cauda inferior é a que mais ganha.** O erro do P1, a parte que domina a interferência, cai à
  metade ou menos no pior caso.
- **O custo é pequeno** onde a IA é usada: 1 a 2 minutos a mais de treino, contra os 10 a 15 minutos
  que ela economiza no P.452 em 10 mil snapshots.

**Decisão:** o padrão continua `ensemble_size: 3`. Use 1 só para testes rápidos.
