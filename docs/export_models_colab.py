# À exécuter dans Colab (après NB03/NB05) pour exporter les artefacts utilisés par l'app
import json, shutil, pandas as pd
from pathlib import Path
D = Path("/content/drive/MyDrive/multiomics_data")
OUT = D / "app_models"; OUT.mkdir(exist_ok=True)
for f in ["models/gdsc2_cls_best.joblib", "models/tcga_cls_best.joblib",
          "processed/scaler_tcga.joblib", "processed/pca_tcga.joblib"]:
    shutil.copy2(D / f, OUT / Path(f).name)
imp = D / "processed/imputer_tcga.joblib"
if imp.exists(): shutil.copy2(imp, OUT / imp.name)
genes = pd.read_parquet(D / "tcga/tcga_brca_rnaseq.parquet").columns.tolist()
json.dump(genes, open(OUT / "gene_list.json", "w"))
print("Exporté dans", OUT, "→ télécharger et copier dans app/models/")
