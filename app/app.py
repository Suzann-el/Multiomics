import json
from pathlib import Path

import pandas as pd
import streamlit as st

from predict import KEY_GENES, load_models, predict_patient
from report import generate_report

st.set_page_config(page_title="MultiOmics Predictor", page_icon="🧬", layout="wide")

HERE = Path(__file__).parent
ASSET_DIRS = [HERE / "assets", HERE.parent / "docs"]


def show_figure(filename, caption):
    """Affiche une figure issue des notebooks si elle est présente dans assets/."""
    for d in ASSET_DIRS:
        p = d / filename
        if p.exists():
            st.image(str(p), caption=caption, width="stretch")
            return
    st.info(f"Figure à ajouter dans `app/assets/` : `{filename}` ({caption}).")


@st.cache_resource
def get_models():
    return load_models()


models = get_models()

st.title("🧬 MultiOmics Response Predictor")
st.caption("Challenge 2 – IHU Prism / ICAN · GDSC2 (erlotinib) + TCGA-BRCA · usage recherche uniquement")

tab_home, tab_eda, tab_perf, tab_interp, tab_pred, tab_limits = st.tabs(
    ["🏠 Projet", "📊 Exploration", "🎯 Performances", "🔬 Interprétabilité", "🧪 Prédiction patient", "⚠️ Limites"]
)

# ------------------------------------------------------------------ Projet
with tab_home:
    st.header("Objectif")
    st.write(
        "Prédire la réponse thérapeutique à partir de données multi-omiques : la sensibilité "
        "de lignées cellulaires à l'**erlotinib** (GDSC2) et la **survie à 5 ans** de patientes "
        "atteintes d'un cancer du sein (TCGA-BRCA)."
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Lignées GDSC2", "955", help="930 avec données d'expression")
    c2.metric("Patientes TCGA-BRCA", "974", help="RNA-seq + mutations + clinique")
    c3.metric("Gènes retenus", "2 000", help="Top 2000 par variance")
    c4.metric("Gènes mutés suivis", "10")

    st.subheader("Pipeline")
    st.markdown(
        """
1. **Collecte** – GDSC2 (IC50), Cell Model Passports (RNA-seq), UCSC Xena (TCGA RNA-seq), LinkedOmics (mutations), cBioPortal (clinique)
2. **Préprocessing** – log1p, top 2000 gènes, standardisation, PCA (90 % de variance), appariement par identifiant
3. **Modèles de base** – Ridge, Lasso, Random Forest, XGBoost, régression logistique (validation croisée 5 plis)
4. **Transfert GDSC2 → TCGA** – réseau MOLI
5. **Interprétabilité** – SHAP, analyse différentielle, enrichissement GO
6. **Application** – ce tableau de bord
        """
    )
    st.subheader("Sources de données")
    st.table(pd.DataFrame({
        "Source": ["GDSC2 release 8.5", "Cell Model Passports", "UCSC Xena", "LinkedOmics", "cBioPortal"],
        "Contenu": ["IC50 erlotinib", "RNA-seq TPM des lignées", "RNA-seq TCGA-BRCA (HiSeqV2)",
                    "Mutations somatiques TCGA-BRCA", "Données cliniques TCGA-BRCA"],
    }))

# ------------------------------------------------------------- Exploration
with tab_eda:
    st.header("Exploration des données")
    st.subheader("GDSC2 – réponse à l'erlotinib")
    show_figure("eda_gdsc2.png", "Distribution du LN_IC50 et répartition sensibles / résistantes")
    st.subheader("TCGA-BRCA – clinique et mutations")
    show_figure("eda_tcga_clin.png", "Survie à 5 ans, distribution de la survie globale, gènes les plus mutés")
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("UMAP du transcriptome")
        show_figure("umap_tcga.png", "RNA-seq TCGA-BRCA coloré par sous-type IHC (ER/PR/HER2)")
    with col_b:
        st.subheader("Variance expliquée (PCA)")
        show_figure("pca_gdsc.png", "Variance cumulée – GDSC2")
    st.caption("Les trois groupes IHC se séparent dans l'UMAP : les tumeurs triple-négatives forment "
               "un amas distinct, signe que l'expression porte une vraie information biologique.")

# ------------------------------------------------------------ Performances
with tab_perf:
    st.header("Performances des modèles de base")
    st.caption("Validation croisée à 5 plis. SMOTE appliqué à l'intérieur de chaque pli (pas de fuite de données).")

    st.subheader("GDSC2 – régression du LN_IC50 (erlotinib)")
    reg = pd.DataFrame({
        "Modèle": ["Ridge", "Lasso", "Random Forest", "XGBoost"],
        "R²": [-0.984, -0.159, 0.156, 0.130],
        "± R²": [0.290, 0.174, 0.060, 0.055],
        "MAE": [1.482, 1.148, 0.955, 0.973],
    })
    st.dataframe(reg, hide_index=True, width="stretch")
    st.bar_chart(reg.set_index("Modèle")["R²"])

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("GDSC2 – sensible / résistante")
        gc = pd.DataFrame({"Modèle": ["XGBoost", "Random Forest", "Régression logistique"], "AUC": [0.659, 0.642, 0.623]})
        st.dataframe(gc, hide_index=True, width="stretch")
    with c2:
        st.subheader("TCGA – survie à 5 ans")
        tc = pd.DataFrame({"Modèle": ["Régression logistique", "XGBoost", "Random Forest"], "AUC": [0.592, 0.551, 0.526]})
        st.dataframe(tc, hide_index=True, width="stretch")
    show_figure("baseline_auc.png", "Comparaison des AUC-ROC")

    st.info(
        "**Lecture** : le signal d'expression pour l'erlotinib est modeste mais réel (R² ≈ 0,16, AUC ≈ 0,66). "
        "La survie à 5 ans est quasi imprévisible avec ces seules variables (AUC ≈ 0,59)."
    )

# --------------------------------------------------------- Interprétabilité
with tab_interp:
    st.header("Interprétabilité")
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("SHAP – GDSC2 (erlotinib)")
        show_figure("shap_gdsc2.png", "Contributions des composantes principales")
    with col_b:
        st.subheader("SHAP – TCGA (survie)")
        show_figure("shap_tcga.png", "Contributions des composantes et mutations")
    col_c, col_d = st.columns(2)
    with col_c:
        st.subheader("Analyse différentielle")
        show_figure("volcano_tcga.png", "Volcano plot – TCGA-BRCA")
    with col_d:
        st.subheader("Enrichissement fonctionnel")
        show_figure("enrichment_go.png", "Termes GO enrichis")
    sig = HERE / "assets" / "signatures.json"
    if sig.exists():
        st.subheader("Signatures de gènes")
        st.json(json.loads(sig.read_text()), expanded=False)

# -------------------------------------------------------- Prédiction patient
with tab_pred:
    st.header("Prédiction pour une patiente")
    missing = sorted({"tcga_cls", "pca", "scaler"} - set(models))
    if missing:
        st.error("Modèles manquants dans `app/models/` : " + ", ".join(missing)
                 + ". La prédiction est désactivée (aucune valeur par défaut n'est affichée).")
    for e in models.get("_errors", []):
        st.warning(e)

    left, right = st.columns([1, 2])
    with left:
        rna_file = st.file_uploader("RNA-seq (CSV : gènes en lignes, 1 colonne patient)", type="csv")
        mut_file = st.file_uploader("Mutations (JSON)", type="json")
        go = st.button("Prédire", type="primary", width="stretch", disabled=bool(missing))
        with st.expander("Format attendu"):
            st.code("gene_name,PATIENT_001\nEGFR,2.34\nTP53,5.10", language="text")
            st.code(json.dumps({g: 0 for g in KEY_GENES}, indent=1), language="json")
            st.caption("Mêmes valeurs d'expression que celles utilisées à l'entraînement.")
    with right:
        if go and rna_file:
            expr_df = pd.read_csv(rna_file, index_col=0).T
            mut_dict = json.load(mut_file) if mut_file else {}
            with st.spinner("Analyse en cours…"):
                res = predict_patient(expr_df, mut_dict, models)
            for w in res["warnings"]:
                if not w.startswith("Sensibilité erlotinib"):
                    st.warning(w)
            v = res["prob_survival_5y"]
            st.metric("Score du modèle (survie à 5 ans)", "n/a" if v is None else f"{v:.1%}",
                      help="Score non calibré : le modèle est entraîné sur des classes rééquilibrées (SMOTE). "
                           "À lire comme un classement relatif, pas comme une probabilité réelle.")
            st.caption("Score non calibré, AUC ≈ 0,59 : ne pas utiliser pour une décision individuelle.")
            st.info(res["clinical_interpretation"])
            if res["shap_top10"]:
                st.subheader("Variables les plus contributives")
                st.bar_chart(pd.DataFrame.from_dict(res["shap_top10"], orient="index", columns=["Contribution"]))
            st.subheader("Mutations")
            st.json({g: ("Muté" if x == 1 else "Sauvage") for g, x in res["mutations"].items()}, expanded=False)
            st.download_button("Rapport PDF", generate_report(res), "rapport.pdf", "application/pdf")
        elif go:
            st.warning("Uploadez un fichier RNA-seq CSV.")
        else:
            st.info("Charge un fichier RNA-seq et un fichier de mutations, puis clique sur « Prédire ».")

# ------------------------------------------------------------------ Limites
with tab_limits:
    st.header("Limites et précautions")
    st.markdown(
        """
- **Outil de recherche**, non validé cliniquement.
- **Survie à 5 ans** : seulement ~9 % d'événements, aucune variable clinique (stade, âge) dans le modèle ; AUC proche du hasard.
- **Score non calibré** : l'entraînement utilise SMOTE, le score n'est pas une probabilité.
- **Erlotinib** : le modèle est entraîné sur des lignées cellulaires ; il n'est pas applicable directement aux tumeurs (espaces d'expression différents). Le transfert GDSC2 → TCGA est l'objet du notebook MOLI.
- **Cohorte unique** (TCGA-BRCA) : pas de validation externe.
        """
    )
