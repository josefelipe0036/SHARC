# Terreno real: o que reduz o erro da cauda inferior

Na matriz de cenários, o P.452 com terreno real por enlace (`P452_terreno_por_enlace`) foi aprovado,
mas a auditoria mostrou **−2,3 dB no P1**. A IA previa algumas perdas menores que o real na cauda
que mais pesa na interferência. Aquela rodada usava 1 fluxo.

## Experimento (fora do SHARC, mesmos dados para todos)

Roteiro: `ia_pathloss/experimento_terreno_cauda.py`.

- **Dados:** os 3 000 snapshots de terreno real em volta do ROEN (`terreno_real.py`), com 57 BSs por
  snapshot.
- **Divisão:** treino de 900 snapshots e teste nos 2 100 restantes; o caso E usa 2 000 de treino.
- **Entradas:** as do modo integrado (posição, distância e Fourier de 48 a 6 km), com a calibração
  do nível médio ligada.

| Configuração | W₁ global | W₁ por célula de 3 km | P0,1 | P1 | P99 | Treino |
|---|---|---|---|---|---|---|
| A: 1 fluxo, spline 2×8 (como na matriz) | 0,308 | 0,882 | −1,39 | −0,07 | **−1,55** | 19 s |
| **B: 3 fluxos, spline 2×8** | 0,141 | **0,719** | −1,33 | −0,32 | +0,03 | 51 s |
| C: 1 fluxo, spline 3×16 | 0,140 | 0,948 | −1,33 | −0,53 | +0,20 | 24 s |
| D: 3 fluxos, spline 3×16 | **0,115** | 0,765 | −1,29 | −0,34 | −0,01 | 92 s |
| E: D com 2 000 snapshots de treino | 0,154 | 0,749 | +0,76 | +0,27 | −0,42 | 221 s |

Os erros estão em dB. O W₁ por célula entre duas rodadas do próprio SHARC (o piso) é 0,70 dB.

- **O ensemble resolve.** Com 3 fluxos, o W₁ global cai pela metade, o W₁ por célula chega ao piso
  do SHARC (0,72 contra 0,70 dB) e o erro grande no P99 desaparece.
- **Uma spline maior não ajuda no que importa.** Com 1 fluxo, ela melhora o W₁ global, mas piora
  o erro por lugar.
- **Mais dados acrescentam pouco.** De 900 para 2 000 snapshots, o erro por célula fica igual.
- **O P0,1 oscila em ±1,3 dB em todas as configurações.** Com 0,1 % das amostras, isso é ruído de
  amostragem.

## Conferência dentro do SHARC

Rodei o mesmo cenário da matriz (`P452_terreno_por_enlace`, 700 snapshots de treino, auditoria a
cada 2 snapshots), mudando só o ensemble:

| | 1 fluxo | 3 fluxos |
|---|---|---|
| W₁ da auditoria | 0,333 dB | **0,240 dB** |
| Erro no P1 | −2,30 dB | **−1,65 dB** |
| Erro no P99 | −0,50 dB | **−0,12 dB** |

Com 8 550 percursos auditados, o ruído de amostragem da diferença de P1 entre duas amostras é de
±1,60 dB (2 desvios, por bootstrap). Os −2,30 dB de antes estavam acima desse ruído; os −1,65 dB
de agora estão no limite dele.

## Recomendação para terreno real

```yaml
  ia_path_loss:
    enabled: true
    absolute_position: true    # a IA precisa saber onde está o enlace
    hidden_units: 128
    ensemble_size: 3           # padrão: é o que leva o erro por lugar e a cauda ao ruído do SHARC
    validation_fraction: 0.2
    train_snapshots: 1000      # 700 a 1 000 bastam; mais dados acrescentam pouco
```
