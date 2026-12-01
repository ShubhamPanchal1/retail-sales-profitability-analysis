"""Stage 5 validation: independent re-computation of the headline statistics.

Each check uses a *different implementation* from the one in src/stats_utils.py
(scikit-learn, scipy built-ins, plain pandas loops, or a second bootstrap seed),
and compares against the figures quoted in docs/08_statistical_analysis.md.

Run from the repository root:  python src/validate_stats.py
Writes reports/stats_validation.md and exits non-zero if any check fails.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eda_common import load
from stats_utils import ClusterBootstrap, OLS, design_matrix, epsilon_squared, rank_biserial, holm

d = load()
d["m"] = 100 * d.profit / d.sales
BANDS = ["0%", "1-20%", "21-40%", ">40%"]
d["band"] = pd.cut(d.discount, [-0.001, 0, .2, .4, 1], labels=BANDS).astype(str)
rows = []


def check(name, mine, ref, tol, note=""):
    ok = abs(mine - ref) <= tol
    rows.append((name, mine, ref, tol, ok, note))


# 1. Band margins: aggregate margin from plain groupby vs the bootstrap class and vs the saved SQL result (Q11)
agg = d.groupby("band").apply(lambda g: 100 * g.profit.sum() / g.sales.sum(), include_groups=False)
cb = ClusterBootstrap(d, "band", BANDS, n_boot=5000)
sql_q11 = {"0%": 29.56, "1-20%": 11.86, "21-40%": -15.29, ">40%": -77.37}
for b in BANDS:
    check(f"band {b}: point margin vs SQL Q11", cb.point[BANDS.index(b)], sql_q11[b], 0.005, "Stage 3 SQL output")
    check(f"band {b}: point margin vs pandas", cb.point[BANDS.index(b)], agg[b], 1e-9)

# 2. Bootstrap stability: a different seed must give nearly the same interval
cb2 = ClusterBootstrap(d, "band", BANDS, n_boot=5000, seed=7)
for b in BANDS[:3]:
    i = BANDS.index(b)
    check(f"band {b}: CI lower, seed change", cb.ci().lo.iloc[i], cb2.ci().lo.iloc[i], 0.6, "Monte-Carlo noise only")
    check(f"band {b}: CI upper, seed change", cb.ci().hi.iloc[i], cb2.ci().hi.iloc[i], 0.6)

# 3. Kruskal-Wallis H from the textbook rank formula
n = len(d); ranks = stats.rankdata(d.m)
H_manual = 12 / (n * (n + 1)) * sum(ranks[d.band == b].sum() ** 2 / (d.band == b).sum() for b in BANDS) - 3 * (n + 1)
tie = 1 - sum(t ** 3 - t for t in np.unique(d.m, return_counts=True)[1]) / (n ** 3 - n)
H_scipy = stats.kruskal(*[d.m[d.band == b] for b in BANDS]).statistic
check("Kruskal-Wallis H: manual ranks vs scipy", H_manual / tie, H_scipy, 1e-6)
check("epsilon^2", epsilon_squared(H_scipy, n), 0.471, 0.0005, "quoted in docs")

# 4. Rank-biserial vs a brute-force count on a subsample
x, y = d.m[d.band == "0%"].to_numpy()[:400], d.m[d.band == ">40%"].to_numpy()[:300]
brute = (np.sign(x[:, None] - y[None, :])).mean()
check("rank-biserial: Mann-Whitney vs brute force", rank_biserial(x, y), brute, 1e-9)

# 5. Holm against a worked example (p = .01,.04,.03,.005 -> .03,.06,.06,.02)
check("Holm adjusted p, max error on worked example", float(np.abs(holm([.01, .04, .03, .005]) - np.array([.03, .06, .06, .02])).max()), 0.0, 1e-12)

# 6. OLS: coefficients and R2 vs scikit-learn
Xb, names = design_matrix(d, ["discount"], ["sub_category"])
m = OLS(d.m.values, Xb, names, clusters=d.order_id.values)
sk = LinearRegression().fit(Xb[:, 1:], d.m.values)
check("OLS discount slope: numpy vs sklearn", m.beta[1], sk.coef_[0], 1e-6)
check("OLS R2: numpy vs sklearn", m.r2, sk.score(Xb[:, 1:], d.m.values), 1e-9)
check("slope per +10 pts (quoted -20.3)", m.beta[1] / 10, -20.29, 0.01, "quoted in docs")
check("R2 with sub-category (quoted 0.812)", m.r2, 0.812, 0.0005, "quoted in docs")

# 7. Cluster-robust SE with a plain pandas loop (CR1)
u = m.resid; sc = pd.DataFrame(Xb * u[:, None]); sc["o"] = d.order_id.values
S = sc.groupby("o").sum().to_numpy(); meat = S.T @ S
bread = np.linalg.inv(Xb.T @ Xb); G = S.shape[0]
se_loop = np.sqrt(G / (G - 1) * (n - 1) / (n - Xb.shape[1]) * np.diag(bread @ meat @ bread))
check("cluster SE of discount slope: vectorised vs loop", m.se_cluster[1], se_loop[1], 1e-9)
# HC3 with a direct hat-matrix diagonal on a 1,500-row sample
ix = np.random.default_rng(1).choice(n, 1500, replace=False); Xs = Xb[ix]; ys = d.m.values[ix]
ms = OLS(ys, Xs, names)
H = Xs @ np.linalg.pinv(Xs.T @ Xs) @ Xs.T
e = ys - H @ ys; w = (e / (1 - np.diag(H))) ** 2
Bs = np.linalg.pinv(Xs.T @ Xs); se_h3 = np.sqrt(np.diag(Bs @ (Xs.T * w) @ Xs @ Bs))
check("HC3 SE of discount slope vs hat-matrix version (sample)", ms.se_hc3[1], se_h3[1], 1e-8)

# 8. Aggregate gaps quoted in the docs
g = ClusterBootstrap(d.assign(g=np.where(d.discount == 0, "none", np.where(d.discount > .2, "over20", "other"))), "g", ["none", "over20", "other"])
pt, lo, hi = g.diff("none", "over20")
check("gap no-discount minus over-20%: point (quoted 66.8)", pt, 66.8, 0.05, "quoted in docs")
check("gap interval lower (quoted 60.4)", lo, 60.4, 0.6, "quoted in docs; Monte-Carlo tolerance")
check("gap interval upper (quoted 73.8)", hi, 73.8, 0.6, "quoted in docs; Monte-Carlo tolerance")
f = ClusterBootstrap(d.assign(f=np.where(d.category == "Furniture", "F", "O")), "f", ["F", "O"])
check("Furniture minus others: point (quoted -14.7)", f.diff("F", "O")[0], -14.7, 0.05, "quoted in docs")
check("Spearman discount vs quantity (quoted -0.001)", stats.spearmanr(d.discount, d.quantity).statistic, -0.001, 0.0005, "quoted in docs")


# 9. Does the regression account for clustering? analytic cluster-robust SE vs a bootstrap that resamples whole orders
codes, uniq = pd.factorize(d.order_id.values)
order_rows = [np.flatnonzero(codes == k) for k in range(len(uniq))]
rng = np.random.default_rng(3); sl = []
for _ in range(500):
    pick = rng.integers(0, len(uniq), len(uniq)); ix = np.concatenate([order_rows[k] for k in pick])
    sl.append(np.linalg.lstsq(Xb[ix], d.m.values[ix], rcond=None)[0][1])
check("clusters used (orders)", float(m.n_clusters), float(d.order_id.nunique()), 0, "5,111 orders")
check("SE of discount slope: cluster-robust vs order bootstrap", m.se_cluster[1], float(np.std(sl, ddof=1)), 0.25, "analytic is slightly more conservative")

# 10. Units per line (not demand): quoted interval
Xq, nq = design_matrix(d, ["discount"], ["sub_category"]); mq = OLS(d.quantity.values, Xq, nq, clusters=d.order_id.values)
tq = mq.table("cluster").loc["discount"]
check("units per line, +10 pts discount: point (quoted -0.005)", tq.coef / 10, -0.005, 0.0006, "quoted in docs")
check("units per line CI lower (quoted -0.029)", tq.lo / 10, -0.029, 0.0006, "quoted in docs")
check("units per line CI upper (quoted +0.019)", tq.hi / 10, 0.019, 0.0006, "quoted in docs")

# 11. Arithmetic structure of margin
d["lp"] = d.sales_before_discount; d["cost"] = d.sales - d.profit
check("identity: max abs(sales - list x (1 - discount))", float((d.sales - d.lp * (1 - d.discount)).abs().max()), 0.0, 1e-3, "rounding only")
c_sub = d[d.discount == 0].groupby("sub_category").apply(lambda x: x.cost.sum() / x.lp.sum(), include_groups=False)
pred = d.lp * (1 - d.discount - d.sub_category.map(c_sub))
pm = 100 * pred / d.sales
r2 = 1 - ((d.m - pm) ** 2).sum() / ((d.m - d.m.mean()) ** 2).sum()
check("arithmetic prediction line-level R2 (quoted 0.948)", float(r2), 0.948, 0.001, "quoted in docs")
band_obs = d.groupby("band").apply(lambda g: 100 * g.profit.sum() / g.sales.sum(), include_groups=False)
band_pred = pd.Series(pred.values, index=d.index).groupby(d.band).sum() / d.groupby("band").sales.sum() * 100
check("max abs(observed - arithmetic) band margin (points)", float((band_obs - band_pred).abs().max()), 0.0, 1.5, "quoted: within about 1.5 points")
be = (1 - c_sub) * 100
check("break-even discount, Tables (quoted 18.6%)", float(be["Tables"]), 18.6, 0.05, "quoted in docs")
check("break-even discount, Binders (quoted 47.9%)", float(be["Binders"]), 47.9, 0.05, "quoted in docs")
agree = ((d.discount > 1 - d.sub_category.map(c_sub) + 1e-9) == (d.profit < 0)).mean() * 100
check("lines where 'above break-even' matches 'makes a loss' % (quoted 94.3)", float(agree), 94.3, 0.05, "quoted in docs")

ok_all = all(r[4] for r in rows)
out = ["# Stage 5 validation: independent re-computation of the statistics", "",
       "Each statistic is recomputed with a different implementation (scikit-learn, scipy built-ins, a plain pandas loop, a direct hat-matrix, or a second bootstrap seed) or compared with the saved Stage 3 SQL output. Quoted figures from `docs/08_statistical_analysis.md` are checked against the code.", "",
       f"**Result: {sum(r[4] for r in rows)} of {len(rows)} checks passed.**", "",
       "| Check | This code | Reference | Tolerance | Result | Note |", "|---|---|---|---|---|---|"]
for name, mine, ref, tol, ok, note in rows:
    out.append(f"| {name} | {mine:.6g} | {ref:.6g} | {tol:g} | {'pass' if ok else 'FAIL'} | {note} |")
out += ["", "## Scope and limits", "",
        "- Bootstrap intervals are Monte-Carlo estimates, so interval ends are checked to within 0.6 points rather than exactly; the seed is fixed (`stats_utils.SEED`), so reruns are identical.",
        "- Statsmodels is not used; the regression code is verified against scikit-learn (coefficients, R2) and direct matrix formulas (HC3, clustered SEs).",
        "- This confirms the arithmetic and the implementation. It does not validate the modelling assumptions, which are examined in the notebook."]
(ROOT / "reports" / "stats_validation.md").write_text("\n".join(out) + "\n")
print(out[4])
for r in rows:
    if not r[4]: print("FAIL:", r)
sys.exit(0 if ok_all else 1)
