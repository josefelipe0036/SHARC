"""Item 11: um fluxo so ou um ensemble de 3, agora que existe a calibracao do nivel medio?

Usa os dados ja gerados (saida/dados/S1, S2, S3) e as pecas do modo IA do SHARC (ConditionalFlow,
EnsembleFlow, BiasCorrection), com a mesma divisao do modo integrado:
    treino: snapshots [0, 0,9 N) · validacao: [0,9 N, N), metade calibra, metade nao e usada aqui
    teste: snapshots [N, total)
Treina 9 fluxos com sementes diferentes; "ensemble 1" = cada um deles, "ensemble 3" = 3 trios
disjuntos. Mede no teste o W1, o vies e o erro P1/P99, sempre com a calibracao ligada.

Uso (da raiz):  .venv-ia/bin/python ia_pathloss/experimento_ensemble.py [--n-treino 1000]
"""
import argparse
import json
import os
import time

import numpy as np
import torch

from sharc.ia.flow import ConditionalFlow, EnsembleFlow, Standardizer, train_flow
from sharc.ia.path_loss_surrogate import BiasCorrection, compare

AQUI = os.path.dirname(os.path.abspath(__file__))
CENARIOS = ["S1_UMa_macro", "S2_UMi_hotspot", "S3_P452_BS_ES"]


def dados(nome):
    """Features (log10 d primeiro, como no modo integrado), path loss e snapshot."""
    d = np.load(os.path.join(AQUI, "saida", "dados", f"{nome}.npz"))
    X = np.stack([np.log10(np.hypot(d["dx"], d["dy"])), d["dx"], d["dy"]], 1)
    return X, d["pl"].astype(np.float64), d["snap"]


def avaliar(nome, n_treino, n_modelos=9):
    """Treina n_modelos fluxos e compara um so com ensembles de 3, com calibracao."""
    torch.set_num_threads(2)
    X, y, snap = dados(nome)
    tr = snap < n_treino
    val = tr & (snap >= int(0.9 * n_treino))
    fit = tr & ~val
    cal = val & (snap < int(0.95 * n_treino))
    te = snap >= n_treino
    std = Standardizer(X[fit], y[fit])
    cf, yf, cv, yv = std.cond(X[fit]), std.y(y[fit]), std.cond(X[val]), std.y(y[val])
    flows, tempos = [], []
    for k in range(n_modelos):
        torch.manual_seed(500 + k)
        f = ConditionalFlow(std.n_features)
        t0 = time.perf_counter()
        train_flow(f, cf, yf, cv, yv, max_epochs=200, patience=12, batch_size=2048,
                   learning_rate=3e-3, seed=500 + k)
        tempos.append(time.perf_counter() - t0)
        flows.append(f)
        print(f"{nome}: fluxo {k + 1}/{n_modelos} ({tempos[-1]:.0f} s)", flush=True)

    def medir(modelo, semente):
        bc = BiasCorrection.fit(modelo, std, X[cal], y[cal], seed=semente)
        g = torch.Generator().manual_seed(semente)
        gen = bc(X[te], std.target(modelo.sample(std.cond(X[te]), g)))
        r = compare(gen, y[te])
        return {k: r[k] for k in ("w1_db", "mean_error_db", "p1_error_db", "p99_error_db")}

    um = [medir(EnsembleFlow([f]), 10 + i) for i, f in enumerate(flows)]
    tres = [medir(EnsembleFlow(flows[i:i + 3]), 20 + i) for i in range(0, n_modelos, 3)]

    def resumo(lista):
        return {k: {"media": float(np.mean([r[k] for r in lista])),
                    "desvio": float(np.std([r[k] for r in lista])),
                    "pior": float(max(abs(r[k]) for r in lista))} for k in lista[0]}

    return {"cenario": nome, "n_treino": n_treino, "amostras_treino": int(fit.sum()),
            "tempo_treino_por_fluxo_s": float(np.mean(tempos)),
            "ensemble_1": resumo(um), "ensemble_3": resumo(tres),
            "ensemble_1_todos": um, "ensemble_3_todos": tres}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-treino", type=int, default=1000)
    args = ap.parse_args()
    res = [avaliar(n, args.n_treino) for n in CENARIOS]
    os.makedirs(os.path.join(AQUI, "saida"), exist_ok=True)
    with open(os.path.join(AQUI, "saida", "experimento_ensemble.json"), "w") as f:
        json.dump(res, f, indent=1)
    for r in res:
        for e in ("ensemble_1", "ensemble_3"):
            s = r[e]
            print(f"{r['cenario']:16s} {e}: W1 {s['w1_db']['media']:.3f} ± {s['w1_db']['desvio']:.3f} "
                  f"(pior {s['w1_db']['pior']:.3f}) | vies {s['mean_error_db']['media']:+.3f} ± "
                  f"{s['mean_error_db']['desvio']:.3f} | P1 pior {s['p1_error_db']['pior']:.2f} | "
                  f"P99 pior {s['p99_error_db']['pior']:.2f}")
