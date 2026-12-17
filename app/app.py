import json

import pandas as pd
import streamlit as st

from predict import KEY_GENES, load_models, predict_patient
from report import generate_report

st.set_page_config(page_title="MultiOmics Predictor", layout="wide")
st.title("MultiOmics Response Predictor")
st.caption("Challenge 2 – IHU Prism / ICAN – GDSC2 (erlotinib) + TCGA-BRCA · usage recherche uniquement")


@st.cache_resource
def get_models():
    return load_models()


models = get_models()
loaded = [k for k in models if not k.startswith("_") and k != "gene_list"]
required = {"tcga_cls", "pca", "scaler"}
missing = sorted(required - set(models))

if missing:
    st.error("Modèles manquants dans `app/models/` : " + ", ".join(missing)
             + ". Les prédictions sont désactivées (aucune valeur par défaut n'est affichée).")
for e in models.get("_errors", []):
    st.warning(e)
st.sidebar.write(f"Artefacts chargés : {', '.join(loaded) or 'aucun'}")

st.sidebar.header("Données patient")
rna_file = st.sidebar.file_uploader("RNA-seq (CSV : gènes en lignes, 1 colonne patient)", type="csv")
mut_file = st.sidebar.file_uploader("Mutations (JSON)", type="json")
go = st.sidebar.button("Prédire", type="primary", use_container_width=True, disabled=bool(missing))

if go and rna_file:
    expr_df = pd.read_csv(rna_file, index_col=0).T  # -> patient x gènes
    mut_dict = json.load(mut_file) if mut_file else {}
    with st.spinner("Analyse en cours…"):
        res = predict_patient(expr_df, mut_dict, models)
    for w in res["warnings"]:
        st.warning(w)
    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("Résultats")
        fmt = lambda v: "n/a" if v is None else f"{v:.1%}"
        st.metric("Probabilité de survie à 5 ans", fmt(res["prob_survival_5y"]))
        st.caption("Performance du modèle en validation croisée : AUC ≈ 0,59 (proche du hasard) — "
                   "à ne pas utiliser pour une décision individuelle.")
        st.info(res["clinical_interpretation"])
        if res["shap_top10"]:
            st.subheader("Variables les plus contributives (survie 5 ans)")
            st.bar_chart(pd.DataFrame.from_dict(res["shap_top10"], orient="index", columns=["SHAP"]))
    with c2:
        st.subheader("Mutations")
        st.json({g: ("Muté" if v == 1 else "Sauvage") for g, v in res["mutations"].items()})
    st.download_button("Rapport PDF", generate_report(res), "rapport.pdf", "application/pdf")
elif go:
    st.warning("Uploadez un fichier RNA-seq CSV.")
else:
    st.info("Uploadez les données patient dans le panneau latéral.")
    with st.expander("Format attendu"):
        st.code("gene_name,PATIENT_001\nEGFR,2.34\nTP53,5.10", language="text")
        st.code(json.dumps({g: 0 for g in KEY_GENES}, indent=1), language="json")
        st.caption("Valeurs RNA-seq en log1p(TPM/counts) comme à l'entraînement.")
