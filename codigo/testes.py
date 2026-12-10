"""H1 e comparacao complementar M1 versus M2, sem abstencao.
Para H2, execute codigo/h2_permutacao_exata.py.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from analise import RAIZ, ORDEM, caracteristicas, ajustar

B = 1000
SEMENTE = 2026
M1 = ["R_30_90"]
M2 = M1 + ["A_90"]


def loo(df, cols, etapa):
    linhas = []
    for i in df.index:
        try:
            linhas.append(ajustar(df.drop(i), df.loc[[i]], cols)[0])
        except Exception as erro:
            exp = df.at[i, "id"]
            raise RuntimeError(f"{etapa}, Exp {exp}: {erro}") from erro
    return np.vstack(linhas)


def acuracias(p, y):
    red = y > 0
    det = p[:, 1] + p[:, 2] >= 0.5
    ab2 = (det[red].mean() + (~det[~red]).mean()) / 2
    ok = p.argmax(1) == y
    ab3 = np.mean([ok[y == k].mean() for k in range(3)])
    return ab2, ab3


def permutar(tarefa):
    i, df = tarefa
    p = loo(df, M1, f"Permutacao {i}")
    return acuracias(p, df["y"].values)


def main():
    g = pd.read_csv(RAIZ / "dados/leituras_1hz.csv")
    d = pd.read_csv(RAIZ / "dados/ensaios.csv")
    f = g.groupby("id").apply(caracteristicas).reset_index()
    df = d.merge(f, on="id", validate="one_to_one")
    df["y"] = df["nivel"].map(dict(zip(ORDEM, range(3))))
    y = df["y"].values
    if len(d) != 16 or [(y == k).sum() for k in range(3)] != [5, 6, 5]:
        raise ValueError("Conferir os 16 ensaios e seus niveis")

    p1 = loo(df, M1, "M1 observado")
    p2 = loo(df, M2, "M2 observado")
    a, b = p1.argmax(1) == y, p2.argmax(1) == y
    ganho, perda = int((b & ~a).sum()), int((a & ~b).sum())
    n = ganho + perda
    pv = binomtest(ganho, n, alternative="greater").pvalue if n else 1.0
    print(f"McNemar complementar, 3 classes: M1 {a.sum()}/16, "
          f"M2 {b.sum()}/16, ganhos {ganho}, perdas {perda}, p={pv}")

    obs = acuracias(p1, y)
    rng = np.random.default_rng(SEMENTE)
    tarefas = ((i, df.assign(y=rng.permutation(y))) for i in range(1, B+1))
    with ProcessPoolExecutor(max_workers=4) as pool:
        ab = np.array(list(pool.map(permutar, tarefas)))
    tabela = pd.DataFrame(ab, columns=["ab2", "ab3"], index=range(1, B+1))
    pasta = RAIZ / "resultados"
    pasta.mkdir(exist_ok=True)
    tabela.to_csv(pasta / "h1_1000.csv", index_label="permutacao")
    for nome, valor, col in zip(["H1", "Complemento (3 classes)"], obs, ab.T):
        k = int((col >= valor - 1e-12).sum())
        print(f"{nome}: AB={valor:.6f}, >= observada: {k}/{B}, "
              f"p={(1+k)/(1+B):.9f}")
    print(f"{B * len(df)} ajustes das permutacoes verificados")


if __name__ == "__main__":
    main()
