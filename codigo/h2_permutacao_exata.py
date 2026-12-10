"""H2: permutacao exata de T10 e T50, mantendo T100 fixo."""
from itertools import combinations
import numpy as np
import pandas as pd
from statsmodels.miscmodels.ordinal_model import OrderedModel
from analise import RAIZ, caracteristicas


def dados():
    d = pd.read_csv(RAIZ / "dados/ensaios.csv")
    g = pd.read_csv(RAIZ / "dados/leituras_1hz.csv")
    d = d[d.nivel.isin(["T100", "T50", "T10"])].copy()
    d = d.sort_values("id").reset_index(drop=True)
    if not d.id.is_unique or d.nivel.value_counts().to_dict() != {
        "T100": 5, "T50": 6, "T10": 5
    }:
        raise ValueError("Conferir as 16 montagens")
    d["R"] = [caracteristicas(g[g.id == i].sort_values("t_s"))
              ["R_30_90"] for i in d.id]
    return d


def avaliar(d, reduzidos, t10):
    y = np.zeros(len(d), dtype=int)
    y[reduzidos] = 1
    y[list(t10)] = 2
    ac = [0, 0, 0]
    for i in reduzidos:
        treino = d.index != i
        r = d.R[treino]
        z = ((d.R - r.mean()) / r.std(ddof=0)).to_numpy()
        m = OrderedModel(y[treino], z[treino, None], distr="logit")
        f = m.fit(method="bfgs", disp=False, maxiter=5000)
        p = m.predict(f.params, exog=z[i:i+1, None])[0]
        if (not f.mle_retvals["converged"]
                or not np.isfinite(f.params).all()
                or not np.isfinite(p).all()
                or not np.isclose(p.sum(), 1)):
            raise RuntimeError(f"Rever Exp {d.id[i]}, indices T10 {t10}")
        pred = 2 if p[2] > p[1] else 1
        ac[y[i]] += int(pred == y[i])
    return ac[2], ac[1], 6 * ac[2] + 5 * ac[1]


def main():
    d = dados()
    red = d.index[d.nivel != "T100"].tolist()
    obs = tuple(d.index[d.nivel == "T10"])
    res = {c: avaliar(d, red, c) for c in combinations(red, 5)}
    if len(res) != 462:
        raise RuntimeError("Enumeracao incompleta")
    a, b, s = res[obs]
    k = sum(v[2] >= s for v in res.values())
    print(f"T10 {a}/5, T50 {b}/6, AB={s/60:.6f}, p={k}/462={k/462:.9f}")
    pasta = RAIZ / "resultados"
    pasta.mkdir(exist_ok=True)
    linhas = [dict(Exp_T10=" ".join(str(d.id[i]) for i in c),
                   original=int(c == obs), acertos_T10=u, acertos_T50=v,
                   AB=h/60, AB_maior_ou_igual=int(h >= s))
              for c, (u, v, h) in res.items()]
    pd.DataFrame(linhas).to_csv(pasta / "h2_462.csv", index=False)


if __name__ == "__main__":
    main()
