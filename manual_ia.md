# Manual do modo IA de path loss do SHARC

Este manual ensina a usar a IA que aprende o path loss durante a simulação e o gera no lugar do
modelo de propagação. O código está em `sharc/ia/`; os estudos e cenários de exemplo, em
`ia_pathloss/`.

---

## 1. O que a IA faz

Num estudo de Monte Carlo, o SHARC calcula o path loss de cada enlace em cada snapshot. Em modelos
caros (P.452, terreno), esse cálculo domina o tempo da simulação.

Com o modo IA ligado, a simulação passa por quatro etapas:

1. **Coleta:** os primeiros snapshots rodam normalmente, e o SHARC guarda a geometria de cada
   enlace e o path loss que o modelo calculou.
2. **Treino:** um modelo pequeno (normalizing flow condicional, de 7 a 30 mil pesos) aprende a
   distribuição `p(path loss | geometria)`, em 1 a 3 minutos de CPU.
3. **Verificação:** a IA é comparada com o modelo real em snapshots que ela não viu. Se errar
   demais, ou se não for mais rápida, a simulação continua com o modelo real, sem erro.
4. **Geração:** nos snapshots restantes, o path loss é sorteado pela IA. Ganhos de antena,
   interferência, SINR/INR e os arquivos de resultado continuam sendo calculados normalmente.

A IA aprende a **distribuição** do path loss, e não um valor só. Isso inclui a mistura LOS/NLOS, o
sombreamento, o p aleatório do P.452 e o clutter. Por isso, as CDFs de path loss, INR e SINR saem
iguais às do SHARC tradicional (veja a seção 9).

---

## 2. Instalação

O modo IA precisa do PyTorch, mas só quando está ligado. Sem ele, o SHARC funciona normalmente,
e os testes da IA são pulados. O PyTorch fica fora do `requirements.txt` principal para quem não
usa a IA não baixar cerca de 200 MB. Use uma destas formas, todas com a versão de CPU:

```bash
# na instalação do SHARC: instala requirements.txt e, com --ia, também requirements_ia.txt
python install.py --ia
```

```bash
# num ambiente que já tem o SHARC
pip install -r requirements_ia.txt
```

```bash
# como extra do pacote (sem forçar a versão de CPU)
pip install -e .[ia]
```

O instalador do Windows (`installer/`) não inclui o PyTorch.

Para criar um ambiente separado, como foi feito nos testes (com o `uv`):

```bash
uv venv .venv-ia --python 3.12
uv pip install --python .venv-ia/bin/python numpy==1.26.4 scipy==1.16.1 matplotlib==3.8.3 pandas==2.3.1 pyyaml==6.0.1 dotmap==1.3.30 multipledispatch==1.0.0 shapely==2.1.1 pyproj==3.6.1 geopandas==1.0.1 pyogrio==0.9.0 cartopy==0.24.1 rasterio==1.4.4 overloading==0.5.0 area==1.1.1 psutil==5.9.8 cycler==0.12.1 requests==2.31.0
uv pip install --python .venv-ia/bin/python torch --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv-ia/bin/python -e . --no-deps
```

Não precisa de GPU.

---

## 3. Uso rápido

**Na interface gráfica:** aba **General Settings**, grupo **AI path loss (optional)**. Marque
"Enable AI path loss" e ajuste os campos (cada um tem uma dica ao passar o mouse). O YAML gerado
ganha o bloco `ia_path_loss`, e os campos são salvos nos projetos `.sharc` e nos presets. Se o
PyTorch não estiver instalado, o grupo mostra um aviso.

**No YAML:** acrescente o bloco `ia_path_loss` dentro de `general:`:

```yaml
general:
  num_snapshots: 10000
  imt_link: DOWNLINK
  system: SINGLE_EARTH_STATION
  # ... o resto do general como sempre ...
  ia_path_loss:
    enabled: true
    train_snapshots: 3000     # snapshots com o modelo real, usados para treinar
```

Rode o SHARC como sempre:

```bash
cd sharc
python main_cli.py -p caminho/do/cenario.yaml
```

No log aparecem mensagens como esta:

```
AI path loss [system]: trained 3 flow(s) on 153900 paths in 26 s (96 epochs);
  validation W1 = 0.121 dB, worst percentile error = 0.30 dB;
  time per call: AI ~1.8 ms, real 68.6 ms -> using the AI from now on
```

- `[system]` é o modelo de propagação do enlace IMT ↔ sistema; `[imt]`, o do enlace IMT ↔ IMT.
- `using the AI from now on`: a IA passou e vai gerar o resto da simulação.
- `keeping the real model`: a IA reprovou ou não era mais rápida. A simulação segue normal, só
  sem ganho de tempo.

---

## 4. Todos os parâmetros

Todos ficam em `general.ia_path_loss`:

| Parâmetro | Padrão | Para que serve |
|---|---|---|
| `enabled` | `false` | Liga o modo IA |
| `train_snapshots` | 1000 | Snapshots com o modelo real (treino + validação). Os seguintes usam a IA |
| `validation_fraction` | 0.1 | Fração final dos snapshots de treino usada para conferir a IA |
| `apply_to` | `both` | Qual modelo substituir: `both`, `imt` (IMT ↔ IMT) ou `system` (IMT ↔ sistema) |
| `only_if_faster` | `true` | Só usa a IA se ela for mais rápida que o modelo real |
| `pretrained_dir` | `""` | Pasta com um modelo já treinado (seção 6) |
| `absolute_position` | `false` | Dá à IA a posição x, y das estações, e não só a distância. Necessário com terreno |
| `position_fourier_periods_km` | `"48,24,12,6"` | Com `absolute_position`: escalas [km] em que a IA enxerga variações do lugar |
| `max_train_samples` | 500000 | Máximo de amostras guardadas por modelo (controla a memória) |
| `ensemble_size` | 3 | Quantas redes treinar (com sementes diferentes); cada sorteio vem de uma delas. Com 3, o resultado depende muito menos da semente (dispersão 3 a 5 vezes menor, pior erro de cauda pela metade; veja `ia_pathloss/RESULTADOS_ENSEMBLE.md`). Use 1 só em testes rápidos |
| `bias_correction` | `true` | Corrige o nível médio da IA com metade da validação |
| `max_w1_db` | 0.5 | Limite de W₁ (área entre as CDFs) na verificação [dB] |
| `max_percentile_error_db` | 1.0 | Limite do erro dos percentis 1/5/50/95/99 [dB], somado ao ruído de amostragem |
| `audit_every` | 0 | A cada N snapshots de IA, roda também o modelo real para medir o erro (0 desliga) |
| `hidden_units` | 64 | Neurônios por camada da rede. Use 128 com terreno |
| `spline_layers`, `spline_bins` | 2, 8 | Tamanho do fluxo |
| `max_epochs`, `patience`, `batch_size`, `learning_rate` | 200, 12, 2048, 0.003 | Treino |
| `seed` | 0 | Semente do treino |
| `save_models` | `true` | Salva os modelos treinados (`.pt`) junto dos resultados |
| `report_figures` | `true` | Gera `ia_path_loss_imt.png` e `ia_path_loss_system.png` com as CDFs da IA e do modelo real |

---

## 5. O que sai na pasta de resultados

Além dos CSVs de sempre:

- **`ia_path_loss_report.json`**: para cada modelo de propagação, mostra:
  - `mode`: `ai` (usou a IA) ou `real` (manteve o modelo), e `reason`, o motivo;
  - `validation`: W₁, KS, viés e erro dos percentis na verificação, e se passou (`passed`);
  - `audit`: os mesmos números medidos durante a simulação, se `audit_every > 0`;
  - `real_time_per_call_s` e `ai_time_per_call_s`: o tempo por chamada;
  - `estimated_time_saved_s`: o tempo economizado, já descontando o treino;
  - `used_features`: as entradas que a IA usou.
- **`ia_path_loss_imt.png`** e **`ia_path_loss_system.png`**: o relatório visual. Cada figura mostra a
  CDF do path loss da IA e a do modelo real (à esquerda) e a cauda inferior em escala log (à
  direita), nos snapshots de verificação e, com `audit_every > 0`, na auditoria. O título resume o
  modo final e os erros. Basta abrir a imagem para ver se as curvas se sobrepõem.
- **`ia_path_loss_imt.pt`** e **`ia_path_loss_system.pt`**: os modelos treinados, que podem ser
  reaproveitados (seção 6).

Para conferir a precisão durante a execução, ligue a auditoria:

```yaml
  ia_path_loss:
    enabled: true
    train_snapshots: 3000
    audit_every: 50     # a cada 50 snapshots de IA, compara com o modelo real
```

---

## 6. Reaproveitar um modelo treinado (`pretrained_dir`)

Se você vai rodar o mesmo cenário várias vezes, treine uma vez e reaproveite. O segundo uso não
treina: os primeiros snapshots só conferem o modelo carregado.

1. Rode o cenário com o modo IA. Os arquivos `ia_path_loss_*.pt` ficam na pasta de resultados.
2. Copie-os para uma pasta, por exemplo `ia_pathloss/modelos/meu_cenario/`.
3. No YAML:

```yaml
  ia_path_loss:
    enabled: true
    pretrained_dir: '../modelos/meu_cenario'   # relativo ao YAML
    train_snapshots: 50                        # só conferência
    apply_to: system
```

Exemplo pronto: `ia_pathloss/cenarios/S3_P452_com_modelo_treinado.yaml`. Em 10 mil snapshots do
P.452 com clutter, ele levou 2 min 33 s, contra 12 min 21 s do tradicional.

**Atenção:** o modelo vale só para o cenário em que foi treinado (frequência, alturas, parâmetros
do P.452, região). Se o cenário mudar, ele reprova na conferência e o SHARC usa o modelo real.

---

## 7. Terreno real

O P.452 pode usar o relevo real de cada enlace, a cada snapshot:

```yaml
single_earth_station:
  channel_model: P452
  param_p452:
    # ... parâmetros do P.452 ...
    per_link_terrain: true
    profile_raster: '../saida/terreno/meu_relevo.tif'   # GeoTIFF em graus
    profile_step_m: 100.0
```

O relevo pode ser baixado com a ferramenta do próprio SHARC (base SRTM pública):

```python
from sharc.propagation.real_terrain.download_terrain import download_terrain
download_terrain(bbox=(-38.85, -4.15, -38.20, -3.65),   # (lon_min, lat_min, lon_max, lat_max)
                 resolution_m=50, out_path="/caminho/absoluto/meu_relevo.tif")
```

As posições das estações são convertidas para latitude e longitude a partir de
`imt.topology.central_latitude/longitude`, que precisam estar no YAML.

Com terreno, o path loss depende do **lugar**, e não só da distância. Configure a IA assim:

```yaml
  ia_path_loss:
    enabled: true
    train_snapshots: 1000
    validation_fraction: 0.2
    absolute_position: true          # a IA vê onde a estação está
    hidden_units: 128
    ensemble_size: 3
    apply_to: system
```

Exemplo pronto: `ia_pathloss/cenarios/S4_P452_terreno_real.yaml`, com a estação terrena no ROEN
(Eusébio, CE). Nele, a simulação com IA foi 3 vezes mais rápida.

---

## 8. Quando usar

| Situação | Recomendação |
|---|---|
| P.452 com p aleatório ou clutter | **Use.** A IA é de 18 a 80 vezes mais rápida por chamada |
| P.452 com terreno real por enlace | **Use**, com `absolute_position: true` e 1 000 snapshots ou mais de treino |
| UMa, UMi, ABG, FSPL, TerrestrialSimple, TVRO | Pode ligar, mas o `only_if_faster` vai manter o modelo real: eles já são rápidos |
| INDOOR | A IA reprova na verificação; o SHARC usa o modelo real |
| HDFSS | Não suportado (o modelo devolve várias matrizes); o SHARC usa o modelo real |
| Path loss fixo por BS (`override_from_db`) | Não precisa: ele já é calculado uma vez antes da simulação |
| Poucos snapshots no total (menos de cerca de 2 000) | Não compensa: o treino custa mais do que economiza |

### Quantos snapshots de treino

A IA precisa de algumas dezenas de milhares de enlaces para aprender um modelo aleatório.

- **Enlaces IMT ↔ IMT** (milhares de pares por snapshot): 200 a 300 snapshots bastam.
- **Enlaces IMT ↔ sistema** (uma estação contra cerca de 57 BSs): 600 a 1 000 snapshots.
- **Com terreno:** 1 000 ou mais.

Com poucos dados, a verificação reprova e a simulação segue com o modelo real, sem errar o
resultado.

---

## 9. Quão confiável é

Testes feitos na branch `sharc_ia` (detalhes em `ia_pathloss/RESULTADOS_MATRIZ.md` e nos slides):

- **Path loss:** em 16 cenários, a auditoria mediu W₁ de 0,002 a 0,33 dB entre a IA e o modelo
  real, com viés da média de no máximo 0,12 dB.
- **Resultado final** (mesma semente, IA contra tradicional):

  | Cenário | Resultado comparado | Diferença | Teste estatístico |
  |---|---|---|---|
  | P.452 + clutter | INR da estação terrena | W₁ = 0,10 dB | KS p = 0,94 |
  | UMa | SINR do IMT | W₁ = 0,06 dB | KS p = 0,81 |
  | P.452 + terreno real | INR | W₁ = 0,36 dB | KS p = 0,09 |

  Nos três casos a diferença não é estatisticamente significativa.
- **Limite conhecido:** com terreno, a cauda inferior do path loss (P1) pode sair cerca de 2 dB
  abaixo. A IA então superestima um pouco a interferência mais forte, o que é um erro
  conservador.

A IA reproduz o **SHARC**, não a realidade: se o modelo de propagação tiver um erro, a IA o
aprende também.

---

## 10. Problemas comuns

| Mensagem | O que fazer |
|---|---|
| `general.ia_path_loss.enabled needs PyTorch` | Instale o PyTorch (seção 2) |
| `failed the quality check, keeping the real model` | Aumente `train_snapshots`; com terreno, use `absolute_position: true` e `hidden_units: 128` |
| `passed, but the AI is not faster: keeping the real model` | Normal em modelos rápidos. Para forçar: `only_if_faster: false` |
| `no path loss was collected` | Esse enlace não é calculado no cenário (por exemplo, SINR intra-IMT desligado). Pode ignorar |
| `its output ... is not an array shaped like the paths` | Modelo não suportado (HDFSS) |
| `the pretrained model uses other features` | O modelo salvo foi treinado com outras opções (`absolute_position` etc.). Treine de novo |
| `train_snapshots (...) >= num_snapshots` | Todos os snapshots são de treino: a IA nunca é usada |

---

## 11. Onde está cada coisa

| Caminho | Conteúdo |
|---|---|
| `sharc/ia/flow.py` | O modelo (fluxo, ensemble, padronização, treino) |
| `sharc/ia/path_loss_surrogate.py` | Integração com o SHARC: coleta, treino, verificação, geração, relatório |
| `sharc/parameters/parameters_ia_path_loss.py` | Os parâmetros do bloco `ia_path_loss` |
| `sharc/propagation/propagation_clear_air_452.py` | `per_link_terrain` (terreno real por enlace) |
| `sharc/ia/README.md` | Referência técnica curta |
| `ia_pathloss/cenarios/` | Cenários de exemplo (S1 a S4 e o com modelo pré-treinado) |
| `ia_pathloss/modelos/` | Modelo pré-treinado do P.452 |
| `ia_pathloss/RESULTADOS_MATRIZ.md` | Resultados nos 16 cenários |
| `ia_pathloss/matriz_cenarios.py` | Roteiro que roda os 16 cenários |
| `ia_pathloss/terreno_real.py` | Estudo do terreno real em volta do ROEN |
| `tests/test_ia_path_loss.py` | Testes automatizados |
