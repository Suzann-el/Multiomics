# MultiOmics Response Predictor — Challenge 2 (IHU Prism / ICAN)

Prédiction de réponse thérapeutique à partir de données multi-omiques :
- **Régression / classification** de la sensibilité à l'erlotinib (GDSC2, LN_IC50) ;
- **Classification** de la survie à 5 ans (TCGA-BRCA) ;
- **Transfer learning** GDSC2 → TCGA (MOLI), interprétabilité SHAP, application Streamlit.

![UMAP TCGA-BRCA](docs/umap_tcga_ihc.png)
*UMAP du RNA-seq TCGA-BRCA (n=1218), coloré par sous-type IHC (ER/PR/HER2) issu des données cliniques réelles.*

## Données (toutes réelles, non versionnées)
| Source | Contenu |
|---|---|
| GDSC2 release 8.5 | IC50 erlotinib, 955 lignées |
| Cell Model Passports (Sanger) | RNA-seq TPM, top 2000 gènes par variance |
| UCSC Xena | TCGA-BRCA HiSeqV2 (1218 échantillons) |
| LinkedOmics | Mutations TCGA-BRCA (MutSig2CV) |
| cBioPortal | Données cliniques TCGA-BRCA |

Les notebooks lisent/écrivent dans Google Drive : `MyDrive/multiomics_data/{gdsc,tcga,processed,models}`.

## Notebooks (`notebooks/`, à exécuter dans Google Colab, dans l'ordre)
NB01 collecte → NB02 EDA/préprocessing → NB03 modèles de base → NB04 MOLI → NB05 SHAP → NB06 app.

## Résultats (validation croisée 5 plis)
| Tâche | Données | Meilleur modèle | Performance |
|---|---|---|---|
| Régression LN_IC50 erlotinib | GDSC2, 930 lignées, expression (PCA 429 comp.) | RandomForest | R² ≈ 0,16 ± 0,06 (MAE ≈ 0,96) |
| Classification sensible/résistant | GDSC2, 930 lignées | XGBoost | AUC ≈ 0,66 |
| Survie à 5 ans | TCGA-BRCA, 974 patients, PCA + 10 mutations | Régression logistique | AUC ≈ 0,59 |

- Les modèles linéaires pénalisés surajustent en régression (R² négatif) : 429 variables pour 930 lignées.
- La survie à 5 ans est peu prédictible ici (≈ 9 % d'événements, aucune variable clinique comme le stade) : résultat proche du hasard, reporté tel quel.
- Le SMOTE est appliqué **dans** chaque pli de validation (appliqué avant, il donnait un AUC artificiel de 1,0 par fuite de données).
- Les lignées GDSC2 sont appariées à leur expression par identifiant `SANGER_MODEL_ID`, les patients TCGA par ID patient (12 caractères).

## Application Streamlit (`app/`)
```bash
cd app
pip install -r requirements.txt
streamlit run app.py
# ou
docker compose up --build   # http://localhost:8501
```
L'app attend dans `app/models/` : `gdsc2_cls_best.joblib`, `tcga_cls_best.joblib`,
`scaler_tcga.joblib`, `pca_tcga.joblib` (+ `imputer_tcga.joblib`, `gene_list.json`).
L'app prédit la **survie à 5 ans** uniquement : le modèle erlotinib vit dans l'espace GDSC2 et n'est pas applicable aux tumeurs TCGA sans harmonisation (voir MOLI, NB04).
Sans ces fichiers, les prédictions sont désactivées (aucune probabilité factice).

Déploiement Streamlit Community Cloud : repo `<user>/multiomics-challenge2`,
branche `main`, fichier principal `app/app.py`.

## Avertissement
Outil de recherche, non validé cliniquement.
