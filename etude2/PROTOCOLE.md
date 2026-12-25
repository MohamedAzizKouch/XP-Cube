# XP-Cube, étude 2 : protocole figé avant exécution

Rédigé le 2026-12-24, **avant** tout calcul sur HR_comma_sep et avant toute simulation.
IBM HR a déjà été analysé dans le compte rendu du 7 décembre : il sert de **jeu de découverte**.
Les hypothèses ci-dessous sont **confirmatoires** sur HR_comma_sep et sur les simulations seulement.
Toute analyse non listée ici est marquée « exploratoire » dans l'article.

## Constat de départ (découverte, IBM)
Le compte rendu du 7/12 montre une mauvaise calibration par cellule sur *JobLevel* et
*Ancienneté* alors que l'ECE global est faible. Relecture du code (script 14) : `JobLevel`,
`StockOptionLevel`, etc. y sont codés **en entiers** (effet linéaire), comme dans Jia (2026),
alors que le taux de départ par niveau n'est pas monotone (26 %, 10 %, 15 %, 5 %, 7 %).
Explication candidate : une **erreur de forme fonctionnelle** invisible globalement.
Contrôle obligatoire : un modèle réentraîné avec ces attributs en indicatrices (LR-cat).

## Données
- **IBM HR** (1 470, 16,1 % de départs), SHA-256 `a5c31e38…7659` (contrôlé par le script).
- **HR_comma_sep** (Kaggle giripujar/hr-analytics v1, CC0), SHA-256 du CSV
  `75c3fa1a5a31d0d13ec70365cd5e1bf2ac6e5fcb4493a7f8a59ddc91d84200e9`. Les lignes
  **dupliquées sont retirées** avant toute analyse (sinon fuite entre plis).
- Jeu saoudien (Mendeley 10.17632/6z2hty8php.1, CC BY 4.0) : téléchargement automatique bloqué ;
  hors étude.

## Cube : attributs et niveaux
| | IBM | HR_comma_sep |
|---|---|---|
| Attributs de recalibration *A* | Department, JobRole, JobLevel, Tenure (0–2, 3–5, 6–10, 11+), OverTime, BusinessTravel, StockOptionLevel | Department, salary, number_project, tenure (2, 3, 4, 5, 6, 7+) |
| Croisements audités | Department×OverTime, JobLevel×OverTime, JobRole×OverTime, Department×Tenure | Department×salary, salary×number_project, number_project×tenure |
| Niveaux **réservés à l'audit** (jamais vus par la recalibration) | Gender, MaritalStatus, AgeBand (≤30, 31–40, 41–50, >50), EnvironmentSatisfaction | Work_accident, promotion_last_5years, quartiles de satisfaction_level, d'average_montly_hours, de last_evaluation |

Cellule auditée si N ≥ 30 et E ≥ 5.

## Modèles de base
- **LR-lin** : régression logistique, attributs ordinaux codés en entiers (comme Jia), nominaux
  en indicatrices, standardisation ; C ∈ {0,01 ; 0,1 ; 1 ; 10} choisi par CV interne (log-loss).
- **LR-cat** (contrôle « réentraîner ») : LR-lin + indicatrices de tous les attributs de *A*.
- **GBM** : HistGradientBoosting, réglage fixé d'avance (200 itérations, taux 0,05,
  15 feuilles, L2 = 1).

## Recalibrations a posteriori
Apprises sur les scores hors échantillon **internes** au pli d'entraînement ; le pli de test
n'intervient jamais.
- aucune ; **Platt** ; **isotonique** ;
- **CMC** : log-cotes = a + b·logit(p) + Σ γ_k·1[attribut k], pénalité L2 sur γ seulement,
  λ ∈ {0,1 ; 0,3 ; 1 ; 3 ; 10 ; 30 ; 100} choisi par CV interne (log-loss) ;
- **CMC-np** : même modèle sans rétrécissement (λ = 10⁻⁶), contrôle du rôle de la pénalité ;
- **MCB** : multicalibration par boosting sur les cellules de *A* et de leurs croisements deux à
  deux (N ≥ 30), pas de Newton en log-cotes, pas 0,5, seuil |z| ≥ 2, nombre de tours choisi
  sur 30 % de l'ensemble de calibration.

## Mesures
- Globales : Brier, log-loss, ROC AUC, ECE à 10 classes d'effectif égal.
- Par niveau L (K cellules) : écart relatif moyen MAE_L = moy |O − E|/N ; dispersion
  φ_L = Σ z²/K avec z = (O − E)/√Σp(1−p).
- En simulation, vérité connue : **erreur vraie de cellule** TCE_L = moy |E − T|/N, avec
  T = Σ p_vrai. Critère principal : TCE moyenné sur les niveaux de *A* (« TCE_A »), et
  séparément sur les croisements (« TCE_X ») et les niveaux réservés (« TCE_R »).
- Signalement d'audit : test bilatéral sur z, Benjamini–Hochberg à q = 0,05 sur toutes les
  cellules de tous les niveaux.

## Plans
- Données réelles : CV stratifiée 5 plis × R répétitions (IBM R = 10, HR_comma_sep R = 3).
  Comparaisons : bootstrap apparié par salarié (2 000 tirages) sur les probabilités moyennées
  entre répétitions.
- Simulations : caractéristiques réelles conservées, départs retirés selon p_vrai ;
  un découpage 5 plis par tirage ; IBM 100 tirages, HR_comma_sep 30.
  Mondes (intercept ajusté pour garder la prévalence réelle) :
  - **W-lin** : p_vrai = LR-lin ajustée sur les données réelles (monde nul pour LR-lin) ;
  - **W-cat** : p_vrai = LR-cat ajustée (effets additifs des catégories) ;
  - **W-int** : W-cat + décalages de ±0,8 log-cote sur un croisement (IBM : JobLevel×OverTime ;
    HR_comma_sep : salary×number_project), centrés ;
  - **W-gbm** : p_vrai = GBM ajusté (IBM seulement, coût de calcul).
  Comparaisons appariées sur les tirages, IC 95 % percentiles d'un bootstrap des tirages.

## Hypothèses confirmatoires (α = 5 %, Holm sur H1–H5)
- **H1** : dans W-cat et W-int, sur les deux jeux, CMC sur LR-lin réduit TCE_A par rapport à
  Platt sur LR-lin.
- **H2** (non-infériorité) : dans W-lin, TCE_A(CMC) ≤ 1,10 × TCE_A(Platt) sur LR-lin.
- **H3** : dans W-int, MCB réduit TCE_X par rapport à CMC (LR-lin).
- **H4** : sur HR_comma_sep réel, CMC sur LR-lin réduit MAE moyen des niveaux de *A* par rapport
  à Platt.
- **H5** : sur HR_comma_sep réel, CMC ne dégrade pas les niveaux réservés de plus de 10 %
  (MAE_R(CMC) ≤ 1,10 × MAE_R(Platt)).

Exploratoires déclarées : LR-cat contre CMC (réentraîner ou recalibrer ?), GBM, isotonique,
CMC-np, taux de faux signalements de l'audit dans W-lin, puissance dans W-cat, IBM entier.

---

## Statut du protocole et compléments du 25/12/2026

Cette section a été ajoutée **après** les calculs de confirmation. Le texte ci-dessus n'a pas été modifié.

**Statut.** Le protocole a été écrit avant les calculs de confirmation, mais il n'a pas été déposé dans un
registre externe (OSF, AsPredicted) et il est entré dans le dépôt Git public dans le même commit que les
résultats (`00bc3be`). Un tiers ne peut donc pas vérifier l'ordre des opérations. L'article parle pour cette
raison d'hypothèses « fixées à l'avance » (*pre-specified*) et non « préenregistrées ».

**Écarts déjà déclarés dans l'article.** (1) Audit pli par pli au lieu de l'audit groupé (proposition 3).
(2) Jeu saoudien ajouté après l'écriture du protocole : exploratoire.

**Compléments du 25/12, tous exploratoires ou de sensibilité, décidés après lecture des résultats et après
une relecture critique de l'étude :**

1. **Cellules communes (sensibilité de H1 à H3).** La règle « cellule auditée si N ≥ 30 et E ≥ 5 » était
   appliquée au score de chaque méthode : deux méthodes pouvaient être comparées sur des ensembles de
   cellules légèrement différents. Toutes les simulations sont refaites avec les mêmes graines
   (`jobs2.txt`, `vague2.py`, sorties dans `out/run2`). Le code calcule en plus les mêmes mesures sur des
   cellules fixées par le score de LR-lin + Platt (colonnes `_fx`), comme H4 et H5 le faisaient déjà.
   `analyse.py` vérifie que les colonnes de la première exécution sont reproduites à l'identique, puis
   donne les tests H1 à H3 dans les deux versions. La version d'origine reste la version principale.
2. **W-gbm-oof.** Dans W-gbm, la vérité est la prédiction du GBM sur ses propres données d'apprentissage,
   donc surajustée. Monde ajouté : même GBM, prédictions hors échantillon (5 plis), 50 tirages, IBM.
3. **Deux grands jeux réels**, pour savoir si l'effet vu sur HR_comma_sep (simulé) existe sur des données
   réelles de taille comparable : *Default of Credit Card Clients* (OpenML 42477, 30 000 lignes, 29 965 sans doublons) et *Adult*
   (OpenML 1590, 48 790 lignes sans doublons), 3 répétitions chacun. Cubes définis dans `etude.py`
   (`load`) avant tout calcul sur ces jeux ; aucune variante de cube n'a été essayée. Fichiers téléchargés
   par `fetch_openml.py`, empreintes SHA-256 contrôlées.
4. **Benjamini–Yekutieli** en plus de Benjamini–Hochberg (dépendance entre cellules emboîtées).
   Précision : BH est appliqué dans chaque pli, sur toutes les cellules auditables de tous les niveaux,
   cellule « Total » comprise ; les signalements sont additionnés sur les plis.
5. **p-valeurs de bootstrap** : (k + 1)/(B + 1) au lieu de k/B, pour ne jamais afficher 0.
6. **Convergence de L-BFGS** (CMC) enregistrée pour chaque tirage (`lbfgs_n`, `lbfgs_fail`).
7. **Cube SSAS** : groupe de mesures d'audit ajouté au cube déployé (script 22) et comparaison
   MDX contre Python cellule par cellule (scripts 23 et 24).
