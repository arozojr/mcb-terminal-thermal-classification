"""Testes estatisticos das hipoteses H1, H2 e H5 da dissertacao.

- H1: teste de permutacao da acuracia balanceada (duas classes e, como
  complemento, tres classes), com 1.000 permutacoes dos rotulos e a validacao
  deixando um ensaio de fora refeita em cada permutacao.
- H2 e H5: teste exato de McNemar, unilateral, sobre os ensaios discordantes.

Uso:  python codigo/testes.py      (cerca de 3 minutos)
"""
import numpy as np
import pandas as pd
from scipy.stats import binomtest

from analise import RAIZ, ORDEM, caracteristicas, ajustar

B = 1000         # numero de permutacoes
SEMENTE = 2026   # semente do gerador, para reprodutibilidade


def probabilidades(df, cols):
    """Probabilidades P(T100), P(T50), P(T10) de cada ensaio na validacao LOO."""
    return np.vstack([ajustar(df.drop(i), df.loc[[i]], cols)[0] for i in df.index])


def acuracias_balanceadas(df):
    P = probabilidades(df, ["R_30_90"])
    y = df["y"].values
    y2 = (y > 0).astype(int)                       # 1 = torque reduzido
    p2 = (P[:, 1] + P[:, 2] >= 0.5).astype(int)
    ab2 = np.mean([(p2[y2 == k] == k).mean() for k in (0, 1)])
    p3 = P.argmax(1)
    ab3 = np.mean([(p3[y == k] == k).mean() for k in range(3)])
    return ab2, ab3


def mcnemar_unilateral(n10, n01):
    """P(X >= n10), X ~ Binomial(n10 + n01, 0,5)."""
    n = n10 + n01
    return binomtest(n10, n, 0.5, alternative="greater").pvalue if n else 1.0


def main():
    leituras = pd.read_csv(RAIZ / "dados" / "leituras_1hz.csv")
    ensaios = pd.read_csv(RAIZ / "dados" / "ensaios.csv")
    feats = leituras.groupby("id").apply(caracteristicas).reset_index()
    df = ensaios.merge(feats, on="id")
    df["y"] = df["nivel"].map({k: i for i, k in enumerate(ORDEM)})
    df = df.reset_index(drop=True)
    y = df["y"].values

    # H2: deteccao x graduacao nas 11 montagens com torque reduzido (M1)
    P1 = probabilidades(df, ["R_30_90"])
    red = y > 0
    det = (P1[:, 1] + P1[:, 2] >= 0.5)[red]
    grad = (P1.argmax(1) == y)[red]
    n10, n01 = int((det & ~grad).sum()), int((~det & grad).sum())
    print(f"H2: deteccao {det.sum()}/11, graduacao {grad.sum()}/11; "
          f"discordantes {n10} x {n01}; p = {mcnemar_unilateral(n10, n01):.4f}")

    # H5: M2 (rampa + A90) x M1 (rampa), tres classes
    P2 = probabilidades(df, ["R_30_90", "A_90"])
    ok1, ok2 = P1.argmax(1) == y, P2.argmax(1) == y
    n10, n01 = int((ok2 & ~ok1).sum()), int((ok1 & ~ok2).sum())
    print(f"H5: M1 {ok1.sum()}/16, M2 {ok2.sum()}/16; "
          f"discordantes {n10} x {n01}; p = {mcnemar_unilateral(n10, n01):.4f}")

    # H1: teste de permutacao
    obs = acuracias_balanceadas(df)
    rng = np.random.default_rng(SEMENTE)
    b2 = b3 = 0
    for _ in range(B):
        perm = df.copy()
        perm["y"] = rng.permutation(y)
        try:
            ab2, ab3 = acuracias_balanceadas(perm)
        except Exception:            # ajuste que nao converge conta como abaixo
            ab2 = ab3 = 0.0
        b2 += ab2 >= obs[0] - 1e-12
        b3 += ab3 >= obs[1] - 1e-12
    print(f"H1: acuracia balanceada 2 classes = {obs[0]:.2f}, p = {(1 + b2) / (1 + B):.4f}")
    print(f"    acuracia balanceada 3 classes = {obs[1]:.2f}, p = {(1 + b3) / (1 + B):.4f}")


if __name__ == "__main__":
    main()
