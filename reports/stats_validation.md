# Stage 5 validation: independent re-computation of the statistics

Each statistic is recomputed with a different implementation (scikit-learn, scipy built-ins, a plain pandas loop, a direct hat-matrix, or a second bootstrap seed) or compared with the saved Stage 3 SQL output. Quoted figures from `docs/08_statistical_analysis.md` are checked against the code.

**Result: 40 of 40 checks passed.**

| Check | This code | Reference | Tolerance | Result | Note |
|---|---|---|---|---|---|
| band 0%: point margin vs SQL Q11 | 29.5586 | 29.56 | 0.005 | pass | Stage 3 SQL output |
| band 0%: point margin vs pandas | 29.5586 | 29.5586 | 1e-09 | pass |  |
| band 1-20%: point margin vs SQL Q11 | 11.8628 | 11.86 | 0.005 | pass | Stage 3 SQL output |
| band 1-20%: point margin vs pandas | 11.8628 | 11.8628 | 1e-09 | pass |  |
| band 21-40%: point margin vs SQL Q11 | -15.285 | -15.29 | 0.005 | pass | Stage 3 SQL output |
| band 21-40%: point margin vs pandas | -15.285 | -15.285 | 1e-09 | pass |  |
| band >40%: point margin vs SQL Q11 | -77.3656 | -77.37 | 0.005 | pass | Stage 3 SQL output |
| band >40%: point margin vs pandas | -77.3656 | -77.3656 | 1e-09 | pass |  |
| band 0%: CI lower, seed change | 28.2194 | 28.1997 | 0.6 | pass | Monte-Carlo noise only |
| band 0%: CI upper, seed change | 30.887 | 30.9069 | 0.6 | pass |  |
| band 1-20%: CI lower, seed change | 10.6454 | 10.6016 | 0.6 | pass | Monte-Carlo noise only |
| band 1-20%: CI upper, seed change | 13.14 | 13.1505 | 0.6 | pass |  |
| band 21-40%: CI lower, seed change | -17.9615 | -18.0827 | 0.6 | pass | Monte-Carlo noise only |
| band 21-40%: CI upper, seed change | -12.3117 | -12.4163 | 0.6 | pass |  |
| Kruskal-Wallis H: manual ranks vs scipy | 4798.31 | 4798.31 | 1e-06 | pass |  |
| epsilon^2 | 0.470745 | 0.471 | 0.0005 | pass | quoted in docs |
| rank-biserial: Mann-Whitney vs brute force | 1 | 1 | 1e-09 | pass |  |
| Holm adjusted p, max error on worked example | 0 | 0 | 1e-12 | pass |  |
| OLS discount slope: numpy vs sklearn | -202.852 | -202.852 | 1e-06 | pass |  |
| OLS R2: numpy vs sklearn | 0.811651 | 0.811651 | 1e-09 | pass |  |
| slope per +10 pts (quoted -20.3) | -20.2852 | -20.29 | 0.01 | pass | quoted in docs |
| R2 with sub-category (quoted 0.812) | 0.811651 | 0.812 | 0.0005 | pass | quoted in docs |
| cluster SE of discount slope: vectorised vs loop | 2.52985 | 2.52985 | 1e-09 | pass |  |
| HC3 SE of discount slope vs hat-matrix version (sample) | 6.46606 | 6.46606 | 1e-08 | pass |  |
| gap no-discount minus over-20%: point (quoted 66.8) | 66.8491 | 66.8 | 0.05 | pass | quoted in docs |
| gap interval lower (quoted 60.4) | 60.3843 | 60.4 | 0.6 | pass | quoted in docs; Monte-Carlo tolerance |
| gap interval upper (quoted 73.8) | 73.797 | 73.8 | 0.6 | pass | quoted in docs; Monte-Carlo tolerance |
| Furniture minus others: point (quoted -14.7) | -14.7271 | -14.7 | 0.05 | pass | quoted in docs |
| Spearman discount vs quantity (quoted -0.001) | -0.00127054 | -0.001 | 0.0005 | pass | quoted in docs |
| clusters used (orders) | 5111 | 5111 | 0 | pass | 5,111 orders |
| SE of discount slope: cluster-robust vs order bootstrap | 2.52985 | 2.55612 | 0.25 | pass | analytic is slightly more conservative |
| units per line, +10 pts discount: point (quoted -0.005) | -0.00545062 | -0.005 | 0.0006 | pass | quoted in docs |
| units per line CI lower (quoted -0.029) | -0.0294198 | -0.029 | 0.0006 | pass | quoted in docs |
| units per line CI upper (quoted +0.019) | 0.0185186 | 0.019 | 0.0006 | pass | quoted in docs |
| identity: max abs(sales - list x (1 - discount)) | 3e-05 | 0 | 0.001 | pass | rounding only |
| arithmetic prediction line-level R2 (quoted 0.948) | 0.948471 | 0.948 | 0.001 | pass | quoted in docs |
| max abs(observed - arithmetic) band margin (points) | 1.23499 | 0 | 1.5 | pass | quoted: within about 1.5 points |
| break-even discount, Tables (quoted 18.6%) | 18.5966 | 18.6 | 0.05 | pass | quoted in docs |
| break-even discount, Binders (quoted 47.9%) | 47.8638 | 47.9 | 0.05 | pass | quoted in docs |
| lines where 'above break-even' matches 'makes a loss' % (quoted 94.3) | 94.3104 | 94.3 | 0.05 | pass | quoted in docs |

## Scope and limits

- Bootstrap intervals are Monte-Carlo estimates, so interval ends are checked to within 0.6 points rather than exactly; the seed is fixed (`stats_utils.SEED`), so reruns are identical.
- Statsmodels is not used; the regression code is verified against scikit-learn (coefficients, R2) and direct matrix formulas (HC3, clustered SEs).
- This confirms the arithmetic and the implementation. It does not validate the modelling assumptions, which are examined in the notebook.
