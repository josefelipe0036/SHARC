# Modo IA de path loss: segunda rodada de testes

Repete a matriz de 16 cenários de `RESULTADOS_MATRIZ.md` (rodada 1), agora com a configuração
**padrão** da IA e outra semente, e roda de novo toda a suíte de testes. Resultados por cenário:
`ia_pathloss/saida/matriz_r2/*.json` (fora do git).

Data: 4 de dezembro de 2026 · branch `sharc_ia` (commit `3ab746f1`) · CPU de 4 núcleos, sem GPU.

## Resumo

- **Veredito igual ao da rodada 1:** 25 dos 26 modelos aprovados. Só o INDOOR (IMT ↔ IMT) fica
  com o modelo real. Com `only_if_faster` (padrão), a IA seria usada em 6 enlaces: os 5 do P.452
  e o do P.619. Nos demais, o modelo real já é mais rápido que a IA.
- **Precisão:** com o ensemble de 3 fluxos e até 450 mil amostras, os modelos IMT ↔ IMT
  melhoraram. No UMa, o W₁ caiu pela metade, de 0,15–0,18 dB para 0,07–0,08 dB. Nos enlaces
  P.452, a precisão ficou parecida com a da rodada 1 (W₁ de 0,003 a 0,40 dB).
- **Ponto de atenção, P.619:** a verificação aprovou a IA (W₁ de validação 0,21 dB). Mas a
  auditoria mediu **W₁ de 0,60 dB, acima da tolerância de 0,5 dB**, com viés de −0,60 dB. O erro
  vai para o lado conservador: a IA prevê perda menor, ou seja, interferência maior. Veja a
  seção própria abaixo.
- **Tempo:** a rodada levou **74 min 49 s** de relógio, com 4 cenários em paralelo. Somando os
  cenários, foram 12 902 s, contra 2 666 s na rodada 1 (4,8 vezes mais).
  - O treino da IA é 84 % desse tempo, contra 50 % na rodada 1.
  - **89 % do treino foi para modelos que acabariam sem uso**, porque neles o modelo real é mais
    rápido que a IA.
- **Testes:** lint sem problemas e todas as suítes passaram. A única exceção são 3 erros de
  importação no ambiente `.venv-ia`, que não tem `plotly` nem `pytest`; não são falhas de código.

## Como foi medido

| | Rodada 1 | Rodada 2 |
|---|---|---|
| Semente | 101 | 202 |
| Fluxos (`ensemble_size`) | 1 | 3 (padrão) |
| Máximo de amostras de treino (`max_train_samples`) | 150 000 | 500 000 (padrão) |
| Mínimo de 50 passos de gradiente por época | não (correção feita depois) | sim |
| Snapshots IMT ↔ IMT (treino) | 300 (200) | 300 (200) |
| Snapshots IMT ↔ sistema (treino) | 1 000 (700) | 1 000 (700) |
| Snapshots P.619 (treino) | 1 000 (700) | 3 300 (3 000) |

Como na rodada 1, a auditoria roda o modelo real a cada 2 snapshots de IA, nas mesmas posições,
e compara as duas distribuições. `only_if_faster` fica desligado para medir a precisão de todos
os modelos; a coluna "IA usada?" diz o que aconteceria com ele ligado.

Atenção ao comparar: a rodada 2 muda três coisas ao mesmo tempo (semente, número de fluxos e
número de amostras). As diferenças misturam o efeito da configuração com a variação natural de
uma semente para outra.

## Tempo por cenário

| Cenário | Rodada 1 [s] | Rodada 2 [s] | Treino da IA na rodada 2 [s] | Parte do treino |
|---|---:|---:|---:|---:|
| UMa_DL_3.5GHz | 60 | 681 | 652 | 96 % |
| UMa_UL_3.5GHz | 195 | 748 | 714 | 95 % |
| UMa_DL_700MHz | 61 | 622 | 592 | 95 % |
| UMa_DL_26GHz | 61 | 546 | 516 | 95 % |
| UMi_DL_3.5GHz | 67 | 826 | 793 | 96 % |
| UMi_UL_3.5GHz | 201 | 916 | 865 | 94 % |
| ABG_DL_3.5GHz | 83 | 861 | 814 | 95 % |
| INDOOR_DL_3.5GHz | 221 | 1 610 | 1 595 | 99 % |
| P452_clutter_DL | 135 | 251 | 108 | 43 % |
| P452_clutter_IMT_vitima | 576 | 1 481 | 819 | 55 % |
| P452_p_fixo_sem_clutter | 246 | 613 | 460 | 75 % |
| P452_clutter_26GHz | 134 | 371 | 127 | 34 % |
| P452_terreno_por_enlace | 143 | 280 | 79 | 28 % |
| TerrestrialSimple | 120 | 513 | 481 | 94 % |
| TVRO-URBAN | 119 | 477 | 429 | 90 % |
| P619_espacial | 245 (700 de treino) | 2 105 (3 000 de treino) | 1 741 | 83 % |
| **Soma** | **2 666** | **12 902** | **10 784** | **84 %** |

Tempo de relógio da rodada 2: 74 min 49 s, com 215 min de CPU. A rodada 1 foi rodada em partes,
então não há um tempo de relógio único para comparar.

**Por que o treino ficou tão mais longo:**

1. **3 redes em vez de 1.**
2. **Mais amostras:** os enlaces IMT ↔ IMT treinaram com 450 mil amostras, contra 135 mil na
   rodada 1.
3. **Mínimo de 50 passos por época:** essa correção veio do caso P.619 e entrou depois da
   rodada 1. Ela pesa mais nos conjuntos pequenos.
   - Exemplo: o FreeSpace IMT ↔ sistema tem 10 mil amostras. O treino dele passou de 12–14 s
     para 240–280 s.
   - O caso extremo é o FreeSpace IMT ↔ IMT do P.619: 439 mil amostras, 1 615 s de treino, para
     um modelo que custa 0,5 ms por chamada.

**Treino desperdiçado com a configuração padrão:** 20 dos 26 modelos não seriam usados. Em
todos eles o modelo real é mais rápido que a IA; no INDOOR, a verificação também recusa. Mesmo
assim, eles treinaram primeiro: foram 9 624 s, ou 89 % do treino da rodada. O SHARC só compara a velocidade **depois** do
treino (`sharc/ia/path_loss_surrogate.py`, na verificação).

## Resultados por modelo

### Enlaces em que a IA seria usada (`only_if_faster` ligado)

| Cenário | Modelo | W₁ auditoria [dB] R1 → R2 | Viés [dB] R1 → R2 | P1 / P99 R2 [dB] | KS R2 | Real / IA R2 [ms] | Ganho R2 (R1) | Treino R2 [s] |
|---|---|---|---|---|---:|---|---|---:|
| P452_clutter_DL | P.452 | 0.176 → 0.159 | +0.01 → −0.15 | −0.45 / −0.27 | 0.015 | 132.1 / 9.8 | 13× (19×) | 108 |
| P452_clutter_IMT_vitima | P.452 | 0.079 → 0.140 | −0.07 → +0.11 | +0.40 / +0.05 | 0.010 | 534.5 / 12.4 | 43× (82×) | 260 |
| P452_p_fixo_sem_clutter | P.452 | 0.002 → 0.003 | +0.00 → +0.00 | −0.01 / +0.00 | 0.001 | 149.6 / 6.6 | 23× (49×) | 460 |
| P452_clutter_26GHz | P.452 | 0.157 → 0.136 | +0.03 → −0.11 | −0.39 / −0.17 | 0.012 | 247.9 / 7.9 | 31× (22×) | 127 |
| P452_terreno_por_enlace | P.452 | 0.240 → 0.396 | −0.12 → −0.27 | **+0.69** / −0.22 | 0.017 | 203.9 / 6.7 | 30× (24×) | 79 |
| P619_espacial | P.619 | 0.274 → **0.597** | −0.27 → **−0.60** | −0.59 / −0.58 | 0.056 | 27.8 / 5.4 | 5,1× (4,7×) | 126 |

A rodada 1 do terreno é a de 3 fluxos. A do P.619 é a de 3 000 snapshots de treino e 1 fluxo.

- **P.452:** os cinco continuam aprovados, com o mesmo nível de precisão da rodada 1.
  - **Terreno:** a cauda inferior, que era o ponto fraco, melhorou. O P1 foi de −1,65 dB para
    +0,69 dB. O W₁ subiu de 0,24 dB para 0,40 dB, ainda dentro de 0,5 dB. Uma rodada não basta
    para separar o efeito da configuração da variação entre sementes.
  - **Ganho:** a IA ficou de 13 a 43 vezes mais rápida por chamada.
- **Tempos por chamada:** foram medidos com 4 cenários treinando em paralelo, então variam com a
  carga. O próprio modelo real do P.452 chegou a ficar 2,9 vezes mais lento que na rodada 1 (1,7
  vez em média). Por isso, os ganhos das duas rodadas não são diretamente comparáveis.

### Enlaces em que o modelo real é mais rápido

| Cenário | Enlace | Modelo | W₁ auditoria [dB] R1 → R2 | Viés [dB] R1 → R2 | P1 / P99 R2 [dB] | Real / IA R2 [ms] | Treino R2 [s] |
|---|---|---|---|---|---|---|---:|
| UMa_DL_3.5GHz e UMa_UL_3.5GHz | IMT ↔ IMT | UMa | 0.148 → **0.065** | −0.11 → +0.06 | −0.10 / +0.10 | 6.3 / 42.4 | 413–421 |
| UMa_DL_700MHz | IMT ↔ IMT | UMa | 0.180 → **0.084** | −0.09 → +0.07 | −0.60 / +0.08 | 6.0 / 23.7 | 341 |
| UMa_DL_26GHz | IMT ↔ IMT | UMa | 0.167 → **0.068** | −0.12 → +0.06 | +0.17 / +0.22 | 5.9 / 19.3 | 256 |
| UMi_DL_3.5GHz e UMi_UL_3.5GHz | IMT ↔ IMT | UMi | 0.117 → 0.104 | −0.11 → +0.09 | −0.54 / +0.05 | 5.9 / 25.6 | 513–523 |
| ABG_DL_3.5GHz | IMT ↔ IMT | ABG | 0.045 → 0.053 | +0.04 → +0.05 | +0.12 / +0.00 | 1.0 / 31.1 | 541 |
| P452_clutter_IMT_vitima | IMT ↔ IMT | UMa | 0.098 → 0.083 | +0.04 → −0.06 | +0.11 / +0.18 | 10.6 / 49.5 | 558 |
| TerrestrialSimple | IMT ↔ sistema | TerrestrialSimple | 0.147 → 0.147 | −0.04 → −0.04 | −0.01 / +0.46 | 0.4 / 5.9 | 481 |
| TVRO-URBAN | IMT ↔ sistema | TVRO | 0.117 → 0.070 | +0.00 → −0.06 | −0.08 / −0.51 | 0.4 / 13.3 | 429 |
| 9 enlaces FreeSpace (P.619 IMT ↔ IMT e o IMT ↔ sistema dos 8 cenários IMT) | | FreeSpace | ≤ 0.004 → ≤ 0.001 | 0.00 | ≤ 0.01 | 0.1–0.5 / 5–15 | 228–1 615 |

- O ensemble de 3 com mais amostras deixou os modelos IMT ↔ IMT mais precisos. O UMa caiu de
  0,15–0,18 dB para 0,07–0,08 dB de W₁, e o viés ficou menor em módulo.
- Uplink e downlink dão o mesmo resultado, como na rodada 1, porque o enlace UE ↔ BS é o mesmo.
- Em todos esses casos a IA é de 3 a mais de 100 vezes mais lenta que o modelo real, e o
  `only_if_faster` mantém o modelo real. É o comportamento certo, mas só depois de pagar o treino
  (veja "Recomendações").

### INDOOR: continua com o modelo real

A verificação recusou a IA de novo, desta vez pelo critério de poder estatístico: com 9 720
percursos de validação, o erro-padrão da média é 1,18 dB, acima do limite de 0,25 dB. Na rodada
1, a recusa veio do W₁ de validação, 0,504 dB.

O motivo de um erro-padrão tão grande está no modelo do SHARC:
- o `PropagationIndoor` atribui **400 dB fixos** (`HIGH_PATH_LOSS`) aos enlaces entre prédios
  diferentes;
- a distribuição tem um pico em 400 dB, separado das perdas reais dentro do prédio, e o
  desvio-padrão fica em cerca de 116 dB;
- nenhuma das entradas da IA diz se as duas pontas estão no mesmo prédio.

O resultado é seguro: o SHARC usa o modelo real automaticamente.

## Ponto de atenção: P.619

A IA do P.619 passou na verificação: W₁ de validação 0,21 dB, com erro-padrão suficiente. Na
auditoria, porém, o resultado foi outro:

| | Validação | Auditoria |
|---|---|---|
| W₁ | 0,213 dB | **0,597 dB** (tolerância: 0,5 dB) |
| Viés da média | — | −0,60 dB |
| P1 / P99 | — | −0,59 / −0,58 dB |
| Percursos | — | 1 706 |

O erro é praticamente um deslocamento constante de −0,6 dB. A IA prevê perda menor que a real,
então superestima a interferência em cerca de 0,6 dB: é um erro conservador, mas fora da
tolerância.

Não é a primeira vez:
- na rodada 1, com 700 snapshots de treino, a validação mediu 0,17 dB e a auditoria 0,72 dB;
- com 3 000 snapshots e 1 fluxo, a auditoria deu 0,27 dB.

O P.619 continua sendo o caso em que a validação é menos confiável.

**Hipótese (não verificada):**
- há só cerca de 10 percursos por snapshot, e os percursos de um mesmo snapshot têm o mesmo
  satélite e o mesmo sorteio de BSs ativas, então são correlacionados;
- o critério de erro-padrão conta percursos como se fossem independentes;
- assim, o número efetivo de amostras independentes, tanto na calibração do viés quanto na
  verificação, é menor do que o critério supõe.

Para confirmar, basta calcular o erro-padrão agrupando por snapshot. Até lá, a recomendação é
não usar a IA com o P.619 em estudos finais, ou conferir com a auditoria ligada.

## Testes desta rodada

| Teste | Ambiente | Resultado | Tempo |
|---|---|---|---:|
| Lint (flake8 com a seleção da CI) | — | 0 problemas | — |
| Suíte completa | `.venv-qa` (equivalente à CI, sem PyTorch) | 395 testes OK, 15 pulados | 24,6 s |
| Suíte completa | `.venv-ia` (com PyTorch) | 394 testes: os 12 testes da IA (`tests/test_ia_path_loss.py`) passam. Há 3 erros de importação (`plotly` e `pytest` não instalados nesse ambiente); não são falhas de código | 42,1 s |
| Ponta a ponta (end-to-end) | `.venv-ia` | 14 testes OK, 1 pulado | 1,4 s |
| Matriz de 16 cenários | `.venv-ia`, 4 processos | 16 de 16 rodaram sem erro | 74 min 49 s |

## Recomendações

1. **Medir a velocidade antes de treinar.** Uma rede sem treino custa o mesmo que uma treinada.
   Então dá para estimar o custo da IA logo no fim da coleta e pular o treino quando
   `only_if_faster` já vai descartá-la. Nesta rodada, isso teria economizado 9 624 s de 10 784
   s de treino. Também deixaria o modo IA praticamente de graça nos cenários em que ele não
   acelera nada.
2. **P.619:** calcular o erro-padrão da verificação por snapshot, e não por percurso, e repetir
   a auditoria. Até lá, tratar a aprovação do P.619 com cautela.
3. **INDOOR (opcional):** acrescentar uma entrada "mesmo prédio", ou passar direto os 400 dB
   fixos dos enlaces entre prédios. Assim a IA só aprenderia a parte que varia.

## Como reproduzir

```bash
# da raiz do repositório, com o ambiente que tem PyTorch
.venv-ia/bin/python ia_pathloss/matriz_cenarios.py --procs 4 --saida matriz_r2 --semente 202 \
    --ensemble 0 --max-amostras 0 --treino-p619 3000
.venv-ia/bin/python ia_pathloss/matriz_cenarios.py --saida matriz_r2 --tabela   # só a tabela
```

`--ensemble 0` e `--max-amostras 0` usam os padrões da IA (3 fluxos, 500 mil amostras). Sem
essas opções, o roteiro repete a configuração da rodada 1.
