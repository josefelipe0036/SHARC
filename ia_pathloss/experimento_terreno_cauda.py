"""Item 9: o que reduz o erro da cauda inferior do path loss com terreno real?

Na matriz de cenarios (P452_terreno_por_enlace: 1 fluxo, 128 neuronios, 700 snapshots de treino)
a auditoria mostrou erro de -2,3 dB no P1. Aqui, com os 3 000 snapshots de terreno real em volta
do ROEN (saida/terreno, gerados por terreno_real.py), comparamos no mesmo teste:

    A  1 fluxo, 128 neuronios, spline 2 x 8 bins        (configuracao da matriz)
    B  ensemble de 3, idem
    C  1 fluxo, spline mais flexivel: 3 camadas x 16 bins
    D  ensemble de 3 com a spline de C
    E  a de D com 2 000 snapshots de treino (teste nos 1 000 restantes)

Entradas como no modo integrado: x, y, log10 d e senos/cossenos da posicao (48, 24, 12, 6 km).
Sempre com a calibracao do nivel medio. Mede W1, vies, erros P0,1/P1/P5 e o W1 por celula de 3 km.

Uso (da raiz):  .venv-ia/bin/python ia_pathloss/experimento_terreno_cauda.py
"""
import json
import os
import sys
import time

import numpy as np
import torch
from scipy import stats

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from terreno_real import _carregar  # noqa: E402
from sharc.ia.flow import ConditionalFlow, EnsembleFlow, Standardizer, train_flow  # noqa: E402
from sharc.ia.path_loss_surrogate import BiasCorrection, compare, fourier_features  # noqa: E402

CONFIGS = {  # nome: (membros, camadas, bins, snapshots de treino)
    "A_1fluxo_2x8": (1, 2, 8, 900),
    "B_3fluxos_2x8": (3, 2, 8, 900),
    "C_1fluxo_3x16": (1, 3, 16, 900),
    "D_3fluxos_3x16": (3, 3, 16, 900),
    "E_3fluxos_3x16_2000": (3, 3, 16, 2000),
}


def entradas(x, y, d):
    """log10 d primeiro (bandas da calibracao), posicao e codificacao de Fourier."""
    _, f = fourier_features(x, y, [48, 24, 12, 6], "b")
    return np.stack([np.log10(d), x, y] + f, 1)


def rodar(nome, membros, camadas, bins, n_treino, D):
    """Treina uma configuracao e mede no teste (snapshots >= n_treino)."""
    snap, x, y, d, pl = D["snap"], D["x"], D["y"], D["d"], D["pl"].astype(np.float64)
    X = entradas(x, y, d)
    tr, te = snap < n_treino, snap >= n_treino
    val = tr & (snap >= int(0.8 * n_treino))
    fit, cal = tr & ~val, val & (snap < int(0.9 * n_treino))
    std = Standardizer(X[fit], pl[fit])
    flows, t0 = [], time.perf_counter()
    for k in range(membros):
        torch.manual_seed(700 + k)
        f = ConditionalFlow(std.n_features, hidden=128, n_splines=camadas, n_bins=bins)
        train_flow(f, std.cond(X[fit]), std.y(pl[fit]), std.cond(X[val]), std.y(pl[val]),
                   max_epochs=300, patience=15, batch_size=2048, learning_rate=3e-3, seed=700 + k)
        flows.append(f)
    t_treino = time.perf_counter() - t0
    modelo = EnsembleFlow(flows)
    bc = BiasCorrection.fit(modelo, std, X[cal], pl[cal], seed=1)
    gen = bc(X[te], std.target(modelo.sample(std.cond(X[te]), torch.Generator().manual_seed(2))))
    ref = pl[te]
    r = compare(gen, ref)
    cel = np.floor(x[te] / 3).astype(int) * 1000 + np.floor(y[te] / 3).astype(int)
    w1c = [stats.wasserstein_distance(gen[cel == c], ref[cel == c]) for c in np.unique(cel)
           if np.sum(cel == c) >= 200]
    out = {"config": nome, "membros": membros, "spline": f"{camadas}x{bins}", "n_treino": n_treino,
           "enlaces_teste": int(te.sum()), "tempo_treino_s": t_treino,
           "W1_dB": r["w1_db"], "vies_dB": r["mean_error_db"], "P0.1_dB": r["p0.1_error_db"],
           "P1_dB": r["p1_error_db"], "P5_dB": r["p5_error_db"], "P99_dB": r["p99_error_db"],
           "W1_por_celula_dB": float(np.mean(w1c))}
    print(json.dumps(out), flush=True)
    return out


if __name__ == "__main__":
    torch.set_num_threads(max(1, (os.cpu_count() or 2) // 2))
    D = _carregar()
    nomes = sys.argv[1:] or list(CONFIGS)
    res = [rodar(n, *CONFIGS[n], D) for n in nomes]
    with open(os.path.join(AQUI, "saida", "experimento_terreno_cauda.json"), "w") as f:
        json.dump(res, f, indent=1)
