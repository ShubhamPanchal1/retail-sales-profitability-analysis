"""Statistical helpers for Stage 5 (numpy/scipy only; statsmodels is not required).

Everything here is small enough to read in one sitting, so each number in the report
can be traced to a few lines of code.
"""
import numpy as np
import pandas as pd
from scipy import stats

SEED = 20240601          # one fixed seed: every bootstrap interval is reproducible


# ----------------------------------------------------------------------------- bootstrap
class ClusterBootstrap:
    """Bootstrap that resamples whole *orders*, not individual lines.

    Lines inside one order share a customer, date and often a discount policy, so
    they are not independent. Resampling lines would understate uncertainty.
    The statistic is the aggregate margin (sum of profit / sum of sales) per group,
    which is how margin is defined everywhere else in the project.
    """

    def __init__(self, df, group_col, groups=None, n_boot=5000, seed=SEED, chunk=500):
        # `groups` fixes the order of the groups; by default they are sorted alphabetically.
        self.groups = list(groups) if groups is not None else sorted(df[group_col].dropna().unique(), key=str)
        orders = pd.Index(df["order_id"].unique())
        oi = orders.get_indexer(df["order_id"])
        gi = pd.Index(self.groups).get_indexer(df[group_col])
        ok = gi >= 0
        n_o, n_g = len(orders), len(self.groups)
        self.S = np.zeros((n_o, n_g)); self.P = np.zeros((n_o, n_g)); self.N = np.zeros((n_o, n_g))
        np.add.at(self.S, (oi[ok], gi[ok]), df["sales"].to_numpy()[ok])
        np.add.at(self.P, (oi[ok], gi[ok]), df["profit"].to_numpy()[ok])
        np.add.at(self.N, (oi[ok], gi[ok]), 1.0)
        self.n_orders = n_o
        self.point = self.P.sum(0) / self.S.sum(0) * 100
        rng = np.random.default_rng(seed)
        out = []
        for _ in range(n_boot // chunk):
            w = rng.multinomial(n_o, np.full(n_o, 1.0 / n_o), size=chunk).astype(float)
            out.append((w @ self.P) / (w @ self.S) * 100)
        self.draws = np.vstack(out)                       # (n_boot, n_groups) margin %

    def ci(self, level=0.95):
        a = (1 - level) / 2 * 100
        lo, hi = np.percentile(self.draws, [a, 100 - a], axis=0)
        return pd.DataFrame({"margin_%": self.point, "lo": lo, "hi": hi}, index=self.groups)

    def diff(self, a, b, level=0.95):
        """Margin of group a minus group b (percentage points): point estimate and interval."""
        ia, ib = self.groups.index(a), self.groups.index(b)
        d = self.draws[:, ia] - self.draws[:, ib]
        al = (1 - level) / 2 * 100
        lo, hi = np.percentile(d, [al, 100 - al])
        return self.point[ia] - self.point[ib], lo, hi


def line_bootstrap_diff(df, mask_a, mask_b, n_boot=5000, seed=SEED):
    """Same difference but resampling individual lines (ignores clustering); for comparison only."""
    rng = np.random.default_rng(seed)
    s, p = df["sales"].to_numpy(), df["profit"].to_numpy()
    ia, ib = np.flatnonzero(mask_a), np.flatnonzero(mask_b)
    d = np.empty(n_boot)
    for k in range(n_boot):
        a, b = rng.choice(ia, len(ia)), rng.choice(ib, len(ib))
        d[k] = 100 * (p[a].sum() / s[a].sum() - p[b].sum() / s[b].sum())
    pt = 100 * (p[ia].sum() / s[ia].sum() - p[ib].sum() / s[ib].sum())
    return pt, *np.percentile(d, [2.5, 97.5])


# ----------------------------------------------------------------------------- regression
class OLS:
    """Ordinary least squares with classical, HC3 and order-clustered standard errors."""

    def __init__(self, y, X, names, clusters=None):
        self.names = list(names)
        X = np.asarray(X, float); y = np.asarray(y, float)
        self.n, self.k = X.shape
        XtX_inv = np.linalg.inv(X.T @ X)
        self.beta = XtX_inv @ X.T @ y
        self.fitted = X @ self.beta
        self.resid = y - self.fitted
        self.rss = float(self.resid @ self.resid)
        self.tss = float(((y - y.mean()) ** 2).sum())
        self.r2 = 1 - self.rss / self.tss
        self.adj_r2 = 1 - (1 - self.r2) * (self.n - 1) / (self.n - self.k)
        self.X, self.y = X, y
        s2 = self.rss / (self.n - self.k)
        self.se_classic = np.sqrt(np.diag(s2 * XtX_inv))
        h = np.einsum("ij,jk,ik->i", X, XtX_inv, X)       # leverages
        self.leverage = h
        meat = (X * (self.resid / (1 - h))[:, None]).T @ (X * (self.resid / (1 - h))[:, None])
        self.se_hc3 = np.sqrt(np.diag(XtX_inv @ meat @ XtX_inv))
        self.se_cluster = None
        if clusters is not None:
            codes, uniq = pd.factorize(np.asarray(clusters))
            G = len(uniq)
            score = X * self.resid[:, None]
            sums = np.zeros((G, self.k)); np.add.at(sums, codes, score)
            meat = sums.T @ sums
            c = G / (G - 1) * (self.n - 1) / (self.n - self.k)       # CR1 small-sample factor
            self.se_cluster = np.sqrt(c * np.diag(XtX_inv @ meat @ XtX_inv))
            self.n_clusters = G

    def table(self, which="cluster"):
        se = {"classic": self.se_classic, "hc3": self.se_hc3, "cluster": self.se_cluster}[which]
        z = stats.norm.ppf(0.975)
        return pd.DataFrame({"coef": self.beta, "se": se, "lo": self.beta - z * se,
                             "hi": self.beta + z * se}, index=self.names)


def breusch_pagan(model):
    """Koenker's studentised Breusch-Pagan test: regress squared residuals on the regressors."""
    u2 = model.resid ** 2
    aux = OLS(u2, model.X, model.names)
    lm = model.n * aux.r2
    df = model.k - 1
    return lm, df, float(stats.chi2.sf(lm, df))


def design_matrix(df, numeric, categorical=(), drop_first=True):
    parts, names = [np.ones((len(df), 1))], ["Intercept"]
    for c in numeric:
        parts.append(df[[c]].to_numpy(float)); names.append(c)
    for c in categorical:
        dm = pd.get_dummies(df[c], prefix=c, drop_first=drop_first, dtype=float)
        parts.append(dm.to_numpy()); names += list(dm.columns)
    return np.hstack(parts), names


# ----------------------------------------------------------------------------- effect sizes and multiplicity
def epsilon_squared(h, n):
    """Kruskal-Wallis effect size, epsilon^2 = H / (n - 1); 0 = no group effect, 1 = complete."""
    return h / (n - 1)


def rank_biserial(x, y):
    """Rank-biserial correlation from a Mann-Whitney U: P(x>y) - P(x<y), range -1..1."""
    u = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u / (len(x) * len(y)) - 1


def holm(pvals):
    """Holm step-down adjusted p-values (controls family-wise error; never weaker than Bonferroni)."""
    p = np.asarray(pvals, float); m = len(p)
    order = np.argsort(p)
    adj = np.empty(m); run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, (m - rank) * p[idx])
        adj[idx] = min(1.0, run)
    return adj
