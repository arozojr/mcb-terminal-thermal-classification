"""Reproduz as características e a classificação da dissertação.

Lê dados/leituras_1hz.csv e dados/ensaios.csv, calcula R_30:90 e A_90 de
cada ensaio e avalia a regressão logística ordinal por validação cruzada
deixando um ensaio de fora (LOO), com a rampa e com rampa + A_90.

Uso:  python codigo/analise.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.miscmodels.ordinal_model import OrderedModel

RAIZ = Path(__file__).resolve().parents[1]
LIMITE_INCONCLUSIVO = 0.6
ORDEM = ["T100", "T50", "T10"]  # ordem crescente da rampa


def caracteristicas(grupo: pd.DataFrame) -> pd.Series:
    """t_s = 0 é o comando de ligar o relé (início do pulso)."""
    g = grupo.set_index("t_s")
    base = g.loc[-60:-1, "temp_1_C"].mean()          # média dos 60 s de repouso
    dT = g["temp_1_C"] - base                         # °C
    i2 = (g.loc[10:84, "curr_A"].dropna() ** 2).mean()  # I² médio de 10 a 85 s
    janela = dT.loc[30:89]
    beta = np.polyfit(janela.index.values, janela.values, 1)[0]  # °C/s
    r3090 = 1000 * 60 * beta / i2                     # m°C/(min·A²)
    a90 = 1000 * dT.loc[87:89].mean() / i2            # m°C/A²
    return pd.Series({"R_30_90": r3090, "A_90": a90, "I_rms_A": np.sqrt(i2)})


def ajustar(treino, teste, cols):
    mu, sd = treino[cols].mean(), treino[cols].std(ddof=0)
    modelo = OrderedModel(treino["y"].values, ((treino[cols] - mu) / sd).values, distr="logit")
    res = modelo.fit(method="bfgs", disp=False, maxiter=5000)
    exp = teste["id"].iloc[0]
    if not res.mle_retvals["converged"]:
        raise RuntimeError(f"Exp {exp}: BFGS nao convergiu")
    if not np.isfinite(res.params).all():
        raise RuntimeError(f"Exp {exp}: parametros invalidos")
    x = ((teste[cols] - mu) / sd).values
    p = res.model.predict(res.params, exog=x)
    if (p.shape != (len(teste), 3) or not np.isfinite(p).all()
            or (p < 0).any() or (p > 1).any()
            or not np.allclose(p.sum(axis=1), 1, rtol=0, atol=1e-10)):
        raise RuntimeError(f"Exp {exp}: probabilidades invalidas")
    return p


def loo(df, cols):
    P = np.vstack([ajustar(df.drop(i), df.loc[[i]], cols)[0] for i in df.index])
    y = df["y"].values
    p_red = P[:, 1] + P[:, 2]          # probabilidade de torque reduzido = 1 − P(T100)
    ok3 = P.argmax(1) == y
    y2 = (y > 0).astype(int)
    ok2 = (p_red >= 0.5).astype(int) == y2
    dec3 = P.max(1) >= LIMITE_INCONCLUSIVO
    dec2 = np.maximum(p_red, 1 - p_red) >= LIMITE_INCONCLUSIVO
    rec = [ok3[y == k].mean() for k in range(3)]
    n = len(df)
    print(f"\nCaracterísticas: {' + '.join(cols)}")
    print(f"  3 classes: {ok3.sum()}/{n} (acurácia balanceada {np.mean(rec):.2f}); "
          f"decididos com {LIMITE_INCONCLUSIVO}: {dec3.sum()} ({(ok3 & dec3).sum()} certos)")
    print(f"  2 classes: {ok2.sum()}/{n} (sensibilidade {ok2[y2 == 1].sum()}/{(y2 == 1).sum()}, "
          f"especificidade {ok2[y2 == 0].sum()}/{(y2 == 0).sum()}); "
          f"decididos com {LIMITE_INCONCLUSIVO}: {dec2.sum()} ({(ok2 & dec2).sum()} certos)")


def main():
    leituras = pd.read_csv(RAIZ / "dados" / "leituras_1hz.csv")
    ensaios = pd.read_csv(RAIZ / "dados" / "ensaios.csv")
    feats = leituras.groupby("id").apply(caracteristicas).reset_index()
    df = ensaios.merge(feats, on="id")
    df["y"] = df["nivel"].map({k: i for i, k in enumerate(ORDEM)})

    saida = RAIZ / "resultados"
    saida.mkdir(exist_ok=True)
    df.drop(columns="y").round(4).to_csv(saida / "caracteristicas_por_ensaio.csv", index=False)
    print(df[["id", "nivel", "R_30_90", "A_90", "I_rms_A"]].round(3).to_string(index=False))
    print(f"\nCorrelação R_30:90 × A_90: {df['R_30_90'].corr(df['A_90']):.2f}")

    for cols in (["R_30_90"], ["R_30_90", "A_90"]):
        loo(df.reset_index(drop=True), cols)


if __name__ == "__main__":
    main()
