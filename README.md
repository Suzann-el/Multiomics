# MultiOmics Response Predictor

**Application en ligne : https://multiomicsprediction.streamlit.app/**

Un projet de recherche qui explore une question simple : **les données moléculaires d'une tumeur peuvent-elles aider à prévoir comment un patient va répondre à un traitement contre le cancer ?**

![Carte des tumeurs du sein TCGA-BRCA, colorées par sous-type](docs/umap_tcga_ihc.png)

*Chaque point est une patiente atteinte d'un cancer du sein. Plus deux points sont proches, plus leur activité génétique se ressemble. Les couleurs indiquent le sous-type de la tumeur.*

---

## Pourquoi ce projet ?

Deux patients atteints du même cancer ne réagissent pas toujours de la même façon au même médicament. Un traitement peut fonctionner très bien chez l'un et pas du tout chez l'autre. Aujourd'hui, il est encore difficile de savoir à l'avance qui va répondre.

Les « données multi-omiques » décrivent une tumeur à plusieurs niveaux : quels gènes sont actifs (expression), quels gènes sont mutés, etc. L'idée est d'apprendre à un algorithme à repérer, dans ces données, des signes associés à une meilleure ou à une moins bonne réponse.

Ce projet a été réalisé dans le cadre du **Challenge 2 « Prédiction de réponses – Data Science et Omics »** (IHU Prism / ICAN / Rosetta Omics).

## Ce que fait le projet

Il suit deux questions, avec deux jeux de données publics :

1. **Un médicament précis, l'erlotinib, agit-il sur des cellules cancéreuses données ?**
   On utilise des centaines de lignées de cellules cancéreuses cultivées en laboratoire, pour lesquelles on connaît à la fois l'activité des gènes et la sensibilité au médicament (base GDSC2).

2. **Une patiente atteinte d'un cancer du sein sera-t-elle en vie 5 ans après le diagnostic ?**
   On utilise près de 1 000 patientes du programme américain TCGA, avec l'activité de leurs gènes, leurs mutations et leur suivi médical.

Le projet cherche aussi à comprendre **pourquoi** les modèles prédisent ce qu'ils prédisent : quels gènes ou quels profils pèsent le plus dans la décision.

## Ce que montrent les résultats

Pour juger un modèle, on utilise une note appelée **AUC** : 0,5 signifie « pas mieux que le hasard », 1,0 signifie « parfait ».

| Question | Résultat | Ce que ça veut dire |
|---|---|---|
| Une lignée cellulaire est-elle sensible ou résistante à l'erlotinib ? | AUC ≈ **0,66** | Un signal existe, mais il reste modeste |
| Quelle part de la sensibilité au médicament le modèle explique-t-il ? | ≈ **16 %** | La majorité de la variation reste inexpliquée |
| Une patiente sera-t-elle en vie à 5 ans ? | AUC ≈ **0,59** | Proche du hasard |

**En clair : les données d'expression et de mutations seules ne suffisent pas à prédire fiablement la réponse à un traitement ou la survie.** Ces résultats sont présentés tels quels, sans les embellir.

Plusieurs raisons expliquent le résultat sur la survie :
- peu de patientes sont décédées dans les 5 ans (environ 9 %), ce qui laisse peu d'exemples à apprendre ;
- le modèle ne connaît pas des informations essentielles comme le stade de la maladie ou le traitement reçu ;
- les patientes encore suivies mais non décédées sont comptées comme survivantes, ce qui peut fausser le résultat.

## Ce que propose l'application

L'application en ligne permet de :
- **parcourir le projet** : les données, leur exploration et les performances des modèles ;
- **comprendre les modèles** : quels profils génétiques influencent le plus les prédictions, quels gènes diffèrent entre survivantes et non-survivantes ;
- **tester une prédiction** : charger l'expression des gènes et les mutations d'une patiente pour obtenir un score de survie à 5 ans, avec un rapport PDF ;
- **connaître les limites** : une section est consacrée à ce que l'outil ne sait pas faire.

> Le score affiché est un **score du modèle**, pas une probabilité médicale. Il n'est pas calibré et ne doit pas être lu comme un pourcentage de chances de survie.

La prédiction concerne uniquement la **survie à 5 ans**. Le modèle de sensibilité à l'erlotinib a été entraîné sur des cellules de laboratoire : il ne peut pas être appliqué directement à des tumeurs de patientes.

## D'où viennent les données ?

Toutes les données sont **réelles et publiques** :

| Source | Contenu |
|---|---|
| GDSC2 (Sanger Institute) | Sensibilité de lignées cancéreuses à l'erlotinib |
| Cell Model Passports | Activité des gènes de ces lignées |
| TCGA-BRCA (via UCSC Xena) | Activité des gènes de tumeurs du sein |
| LinkedOmics | Mutations des tumeurs du sein |
| cBioPortal | Informations cliniques et suivi des patientes |

## Pistes pour aller plus loin

- Ajouter des informations cliniques (stade, âge, traitement) pour améliorer la prédiction de survie.
- Relier les deux jeux de données (cellules de laboratoire et patientes) par une méthode d'apprentissage par transfert, pour que ce qui est appris sur les cellules puisse servir aux tumeurs. Cette piste est en cours d'exploration et ne donne pas encore de résultat validé.
- Valider les modèles sur des cohortes indépendantes plus grandes.

## Avertissement

Il s'agit d'un **outil de recherche**. Il n'a pas été validé cliniquement et ne doit en aucun cas servir à prendre une décision médicale.
