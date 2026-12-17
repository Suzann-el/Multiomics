"""Inference utilities for the MultiOmics Response Predictor.

No placeholder probabilities: if a model file is missing, the corresponding
output is None and the UI says so.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

MODELS_DIR = Path(__file__).parent / "models"
KEY_GENES = ["TP53", "PIK3CA", "CDH1", "GATA3", "MAP3K1",
             "PTEN", "RUNX1", "CBFB", "AKT1", "ERBB2"]

FILES = {
    "gdsc2_cls": "gdsc2_cls_best.joblib",
    "tcga_cls": "tcga_cls_best.joblib",
    "scaler": "scaler_tcga.joblib",
    "imputer": "imputer_tcga.joblib",
    "pca": "pca_tcga.joblib",
}


def load_models():
    models = {}
    for name, fname in FILES.items():
        p = MODELS_DIR / fname
        if p.exists():
            try:
                models[name] = joblib.load(p)
            except Exception as e:  # keep the app alive, report in UI
                models.setdefault("_errors", []).append(f"{fname}: {e}")
    gl = MODELS_DIR / "gene_list.json"
    if gl.exists():
        models["gene_list"] = json.loads(gl.read_text())
    return models


def _prepare(expr_df, models):
    """expr_df: 1 row (patient) x genes. Returns (X_pca, warnings)."""
    warns = []
    if "gene_list" in models:
        missing = [g for g in models["gene_list"] if g not in expr_df.columns]
        if missing:
            warns.append(f"{len(missing)} gènes du modèle absents du fichier (remplacés par 0).")
        expr_df = expr_df.reindex(columns=models["gene_list"], fill_value=0.0)
    else:
        warns.append("gene_list.json absent : l'ordre/le nombre de gènes n'est pas vérifié.")
    X = expr_df.values.astype(float)
    if "imputer" in models:
        X = models["imputer"].transform(X)
    else:
        X = np.nan_to_num(X)
    if "scaler" in models:
        X = models["scaler"].transform(X)
    if "pca" not in models:
        raise RuntimeError("pca_tcga.joblib manquant dans models/.")
    return models["pca"].transform(X), warns


def predict_patient(expr_df, mut_dict, models):
    if expr_df.shape[0] != 1:
        expr_df = expr_df.iloc[[0]]
    X_pca, warns = _prepare(expr_df, models)
    X_mut = np.array([[mut_dict.get(g, 0) for g in KEY_GENES]], dtype=float)
    X_f = np.hstack([X_pca, X_mut])

    out = {"prob_erlotinib": None, "prob_survival_5y": None,
           "shap_top10": {}, "mutations": mut_dict, "warnings": warns}

    warns.append("Sensibilité erlotinib non disponible : le modèle est entraîné sur l'expression "
                 "de lignées cellulaires GDSC2 (espace PCA différent des tumeurs TCGA).")
    for key, field in [("tcga_cls", "prob_survival_5y")]:
        if key in models:
            try:
                out[field] = float(models[key].predict_proba(X_f)[0, 1])
            except Exception as e:
                warns.append(f"{key}: prédiction impossible ({type(e).__name__}: {e})")

    if "tcga_cls" in models:
        try:
            m = models["tcga_cls"]
            if hasattr(m, "coef_"):                      # modèle linéaire : contribution = coef * x
                contrib = m.coef_[0] * X_f[0]
            else:                                        # arbres : SHAP
                import shap
                sv = shap.TreeExplainer(m).shap_values(X_f)
                contrib = (sv[1] if isinstance(sv, list) else sv)[0]
            top = np.argsort(np.abs(contrib))[::-1][:10]
            names = [f"PC{i+1}" if i < X_pca.shape[1] else KEY_GENES[i - X_pca.shape[1]] for i in top]
            out["shap_top10"] = {n: float(contrib[i]) for n, i in zip(names, top)}
        except Exception as e:
            warns.append(f"Contributions indisponibles ({type(e).__name__}).")

    lines = []
    if out["prob_erlotinib"] is not None:
        p = out["prob_erlotinib"]
        lines.append(f"{'Sensible' if p > 0.5 else 'Résistant'} à l'erlotinib (p={p:.1%})")
    if out["prob_survival_5y"] is not None:
        p = out["prob_survival_5y"]
        lines.append(f"Survie à 5 ans : p={p:.1%}")
    muts = [g for g, v in mut_dict.items() if v == 1]
    lines.append("Mutations : " + (", ".join(muts) or "aucune"))
    out["clinical_interpretation"] = "\n".join(lines)
    return out
