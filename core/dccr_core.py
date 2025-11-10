import numpy as np
import pandas as pd
import statsmodels.api as sm
from itertools import product


# FACTORES Y DISEÑO

class Factor:
    def __init__(self, name, min_val, center_val, max_val):
        self.name = name
        self.min = min_val
        self.center = center_val
        self.max = max_val

    def encode(self, real):
        return (real - self.center) / ((self.max - self.min) / 2)

    def decode(self, coded):
        return self.center + coded * ((self.max - self.min) / 2)

def load_factors_csv(path):
    df = pd.read_csv(path)
    return [Factor(r["name"], r["min"], r["center"], r["max"]) for _, r in df.iterrows()]

def build_ccd(factors, n_center=6, alpha=None):
    k = len(factors)
    if alpha is None:
        alpha = (2 ** (k / 4))
    # factorial (±1)
    factorial_points = np.array(list(product([-1, 1], repeat=k)))
    # axiales (±α)
    axial_points = np.vstack([np.eye(k) * alpha, -np.eye(k) * alpha])
    # centro
    center_points = np.zeros((n_center, k))
    # todo el diseño
    coded = np.vstack([factorial_points, axial_points, center_points])
    df = pd.DataFrame(coded, columns=[f"{f.name}_coded" for f in factors])
    return df


# MODELO CUADRÁTICO

def design_matrix_quadratic(X):
    X = np.asarray(X)
    n, k = X.shape
    cols = [f"x{i+1}" for i in range(k)]
    X_design = np.ones((n, 1))
    names = ["Intercepto"]

    # lineales
    X_design = np.hstack([X_design, X])
    names += cols
    # cuadráticos
    X_design = np.hstack([X_design, X ** 2])
    names += [f"{c}²" for c in cols]
    # interacciones
    for i in range(k):
        for j in range(i + 1, k):
            X_design = np.hstack([X_design, (X[:, i] * X[:, j]).reshape(-1, 1)])
            names.append(f"{cols[i]}×{cols[j]}")

    return X_design, names

def fit_quadratic_ols(X, y):
    X_design, names = design_matrix_quadratic(X)
    model = sm.OLS(y, X_design).fit()
    return {
        "result": model,
        "terms": names,
        "beta": model.params,
        "pvals": model.pvalues,
        "r2": model.rsquared,
        "summary_text": str(model.summary())
    }

def grid_for_pair(factors, pair=(0, 1), fixed_coded=None, points=50):
    i, j = pair
    coded_vals = np.linspace(-1.5, 1.5, points)
    Xi, Xj = np.meshgrid(coded_vals, coded_vals)
    Xgrid = np.zeros((points * points, len(factors)))
    Xgrid[:, i] = Xi.flatten()
    Xgrid[:, j] = Xj.flatten()
    if fixed_coded:
        for k, val in fixed_coded.items():
            Xgrid[:, k] = val
    Xreal = np.zeros_like(Xgrid)
    for k, f in enumerate(factors):
        Xreal[:, k] = f.decode(Xgrid[:, k])
    return Xi, Xj, Xgrid, Xreal

def predict_on_grid(fit, Xgrid):
    Xd, _ = design_matrix_quadratic(Xgrid)
    return fit["result"].predict(Xd).reshape(int(np.sqrt(len(Xgrid))), -1)
