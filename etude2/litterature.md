# XP-cube: checked references and novelty check

Date: 2026-12-24. I checked every reference below against at least one primary or bibliographic source: Crossref API, PMLR, NeurIPS proceedings, arXiv, DBLP, publisher pages, PubMed/PMC or RePEc. The source URL for each is in the table. I made up no DOIs. Where a field could not be confirmed, I say so and leave it out of the BibTeX.

## 1. Summary table

| key | verified? | source URL | one-sentence content |
|---|---|---|---|
| hebertjohnson2018 | YES | https://proceedings.mlr.press/v80/hebert-johnson18a.html | Introduces multicalibration: predictions must be calibrated at once on every subpopulation in a rich, computationally identifiable class C. It gives a boosting-style post-processing algorithm whose complexity depends on how hard it is to learn C. |
| kim2019multiaccuracy | YES (DOI from DBLP/researchr) | https://researchr.org/publication/KimGZ19/bibtex ; https://arxiv.org/abs/1805.12317 | Multiaccuracy Boost post-processes a black-box classifier so that it is unbiased (accurate in expectation) on every identifiable subgroup, using a small audit set. Overall accuracy does not degrade. |
| gopalan2022omnipredictors | YES | https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITCS.2022.79 | Shows that a multicalibrated predictor is an "omnipredictor": it can be post-processed to minimise any convex Lipschitz loss competitively against a class C. |
| gopalan2022lowdegree | YES | https://proceedings.mlr.press/v178/gopalan22a.html | Defines low-degree multicalibration, a hierarchy of relaxations between multiaccuracy and full multicalibration. Shows it gives fairness and accuracy guarantees with sample complexity exponentially smaller in the number of classes. |
| hansen2024multicalibration | YES (NeurIPS 2024 + Crossref) | https://proceedings.neurips.cc/paper_files/paper/2024/hash/43c6d9b0d11696f89c75157919a0334a-Abstract.html | Large empirical study on tabular, image and language data. Models that are already calibrated are usually close to multicalibrated, so multicalibration post-processing mainly helps poorly calibrated models. Standard calibration methods (Platt, isotonic) often give multicalibration implicitly. |
| tax2026mcgrad | YES (arXiv; "Accepted at KDD 2026") | https://arxiv.org/abs/2509.19884 | MCGrad repeatedly fits gradient-boosted trees (LightGBM) on protected features to multicalibrate without listing groups in advance. On Meta's Looper platform it beat Platt scaling on 24 of 27 A/B-tested models. |
| vancalster2016hierarchy | YES | https://repub.eur.nl/pub/87511 | Defines a four-level hierarchy of calibration: mean (calibration-in-the-large), weak, moderate and strong. It argues moderate calibration is the realistic target, and that flexible calibration curves are unreliable on small validation samples. |
| vancalster2019achilles | YES | https://pubmed.ncbi.nlm.nih.gov/31842878/ | STRATOS opinion paper. Poorly calibrated risk models can mislead clinical decisions; calibration is reported far less often than discrimination. Gives guidance on assessing calibration and updating models. |
| spiegelhalter2005funnel | YES | https://zendy.io/title/10.1002/sim.1970 | Proposes funnel plots: an institutional indicator plotted against its precision, with control limits around the target. They detect divergent units without spurious league-table ranking, including under overdispersion. |
| spiegelhalter1986probabilistic | YES (via PMC reference lists + abstract) | https://zendy.io/title/10.1002/sim.4780050506 | Argues for probabilistic forecasting in medicine and evaluates predictions by decomposing scoring rules. It is the usual source for the Spiegelhalter z-test of calibration based on the Brier score. |
| sarawagi1998discovery | YES | https://dblp1.uni-trier.de/rec/conf/edbt/SarawagiAM98.html | Discovery-driven OLAP: precomputes, for each cube cell, an expected value from a log-linear-style model of its aggregates and flags exceptions by standardized residuals at every level. The aim is to guide drill-down. |
| gray1997datacube | YES (Crossref) | https://api.crossref.org/works/10.1023/A:1009726021843 | Introduces the CUBE operator, which generalises GROUP BY, cross-tabs, roll-up and drill-down to N dimensions. Its output is a relation that includes all sub-totals (the "ALL" value). |
| chen2005prediction | YES (VLDB 2005 pp. 982-993; no DOI) | https://bibtex.github.io/VLDB-2005-ChenCLR.html | Prediction cubes: each OLAP cell stores a predictive model (or a score of one) trained on that cell's data instead of a numeric aggregate. This lets analysts explore models in cube space. |
| francia2026predicting | YES (Crossref) | https://api.crossref.org/works/10.1016/j.is.2025.102628 ; https://cris.unibo.it/handle/11585/1025212 | Defines the syntax and semantics of a "predict" operator in the Intentional Analytics Model. It builds enhanced cubes whose measure values (e.g. missing or future cells) are predicted by ML models and annotated with highlights. |
| forman2008quantifying | YES | https://link.springer.com/doi/10.1007/s10618-008-0097-y | Defines quantification: estimating class counts, and per-class cost totals, in a new unlabelled set via classifiers. Shows that classify-and-count is biased and proposes adjusted methods. |
| bella2010quantification | YES | https://dblp1.uni-trier.de/rec/conf/icdm/BellaFHR10.html | Proposes probability-average quantification: summing calibrated posterior probabilities, with a scaled variant, to estimate class prevalence. It is the closest quantification analogue of E = sum of p. |
| gonzalez2017review | YES | https://digibuo.uniovi.es/dspace/bitstream/10651/45313/1/quant-review-grAcc.pdf | Survey that unifies quantification learning: problem definitions, aggregative and non-aggregative methods, and evaluation measures and protocols. |
| esuli2023learning | YES | https://link.springer.com/book/978-3-031-20467-8 | Open-access monograph on learning to quantify: estimating class prevalence under dataset shift, with methods, evaluation measures and experimental protocols. |
| fay1979estimates | YES | https://jpsm.umd.edu/publication/fay%2C-re-and-herriot%2C-ra-%281979%29%2C-estimates-income-small-places-application-james-stein | The Fay-Herriot area-level model. It shrinks direct estimates for small areas (places under 1,000 inhabitants, 1970 Census) toward a regression synthetic estimate with James-Stein weights, and gets lower error. |
| niculescumizil2005predicting | YES | https://mlanthology.org/icml/2005/niculescumizil2005icml-predicting | Empirical study of the calibration of 10 learning algorithms. Boosted trees, SVMs and naive Bayes are distorted, and Platt scaling and isotonic regression correct this, with isotonic better on larger samples. |
| platt1999probabilistic | PARTIAL (book chapter confirmed; page range not confirmed) | https://www.csie.ntu.edu.tw/~cjlin/papers/plattprob.pdf (Lin et al. note citing it) | Fits a sigmoid to SVM outputs to produce probabilities ("Platt scaling"), with quality comparable to a regularised-likelihood kernel method. |
| zadrozny2002transforming | YES | https://sciweavers.org/node/42357 | Proposes isotonic-regression (PAV) calibration of scores for any ranking classifier, and ways to combine binary calibrated estimates into multiclass probabilities. |
| guo2017calibration | YES | https://proceedings.mlr.press/v70/guo17a.html | Modern deep networks are miscalibrated (overconfident). Temperature scaling, a one-parameter Platt variant, is a simple and effective fix; popularised ECE and reliability diagrams. |
| naeini2015obtaining | YES (pages from PMC author manuscript) | https://pmc.ncbi.nlm.nih.gov/articles/PMC4410090 | Proposes BBQ (Bayesian Binning into Quantiles) calibration and introduces the ECE and MCE calibration metrics. |
| kumar2019verified | YES | https://papers.nips.cc/paper/8635-verified-uncertainty-calibration | Shows that binned ECE estimates underestimate the miscalibration of scaling methods. Proposes the scaling-binning calibrator and a debiased calibration-error estimator with better sample complexity. |
| benjamini1995controlling | YES | https://www.dcscience.net/Benjamini-Hochberg-1995-FDR.pdf | Introduces the false discovery rate and the step-up BH procedure that controls it for independent tests. |
| yekutieli2008hierarchical | YES (Crossref) | https://api.crossref.org/works/10.1198/016214507000001373 | Top-down hierarchical testing: a family is tested only if its parent hypothesis is rejected. Gives bounds on the overall FDR for tree-structured hypotheses, a natural fit for cube levels (All, then Department, then Department x JobRole). |
| vandengoorbergh2022harm | YES | https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395 | Simulation and case study. Random under- or oversampling and SMOTE badly miscalibrate logistic-regression risk models, strongly overestimating minority-class risk, without improving AUC. |
| jia2026explainable | YES (Crossref) | https://api.crossref.org/works/10.1038/s41598-026-60901-3 | Four-layer SHAP protocol for turnover prediction on IBM HR Analytics, using XGBoost with SMOTE inside cross-validation (test AUC 0.773, not significantly better than logistic regression). It adds threshold calibration, a subgroup fairness audit (large recall gap across age bands) and external validation on a Saudi attrition dataset. |
| pavithran2026explainable | YES (Frontiers page) | https://www.frontiersin.org/journals/big-data/articles/10.3389/fdata.2025.1699561/full | Random-forest attrition risk scoring on the Kaggle IBM attrition data (1,470 records), using label encoding, scaling and SMOTE. It applies global sigmoid calibration (CalibratedClassifierCV; Brier 0.0387 to 0.0348) and explains with LIME, SHAP and permutation importance. |
| alyousef2026hybrid | YES (MDPI page) | https://www.mdpi.com/2078-2489/17/2/208 | Soft-voting ensemble (RF, XGBoost, LR) with SMOTE/ADASYN and SHAP on IBM HR Analytics (1,470 records; tuned XGBoost accuracy 84%, AUC 0.80). It calls the averaged probabilities "calibrated" but reports no calibration metric. |
| lundberg2017unified | YES | https://papers.nips.cc/paper/7062-a | SHAP: unifies six additive feature-attribution methods under Shapley values and shows that this is the unique solution with local accuracy, missingness and consistency. |
| hosmer1980goodness | YES (Crossref; Crossref misspells "Lemesbow") | https://api.crossref.org/works/10.1080/03610928008827941 | Proposes goodness-of-fit tests for logistic regression that group observations by estimated probabilities (deciles of risk) and compare observed with expected counts (the Hosmer-Lemeshow C-hat statistic). |
| hyndman2011optimal | YES | https://robjhyndman.com/publications/hierarchical/ | Optimal-combination (regression-based) reconciliation: base forecasts at every level of a hierarchy are revised so that aggregates equal the sum of their children. |
| wickramasuriya2019optimal | YES | https://econpapers.repec.org/RePEc:taf:jnlasa:v:114:y:2019:i:526:p:804-819 | MinT reconciliation: the coherent forecasts that minimise the trace of the reconciled forecast-error covariance, for hierarchical and grouped series. |
| taieb2017coherent | YES | https://proceedings.mlr.press/v70/taieb17a.html | Coherent probabilistic (distributional) forecasts for hierarchies, built by combining sparse forecast combination with probabilistic bottom-up aggregation; applied to smart-meter data. |
| chung2019slicefinder | YES (Crossref) | https://api.crossref.org/works?query.bibliographic=Slice+Finder+Automated+Data+Slicing+for+Model+Validation+ICDE+2019 | Slice Finder automatically finds large, interpretable data slices (conjunctions of feature values) where model loss is significantly higher than on the rest, using hypothesis tests and effect size. |
| sagadeeva2021sliceline | YES | https://mboehm7.github.io/resources/sigmod2021b_sliceline.pdf | SliceLine finds the top-K slices by a score combining size and error, exactly and quickly, using pruning based on monotonicity and linear-algebra enumeration. |
| pastor2021looking | YES | https://www.reproducibility.sigmodconf.hosting.acm.org/rep_rep/2021/Wu-SIGMODReproReport17.pdf | DivExplorer uses frequent-pattern mining to list every itemset subgroup and its "divergence" (e.g. FPR or FNR difference from the overall rate), with Shapley-based attribution per item. |
| deng2024hierarchical | YES | https://proceedings.mlr.press/v235/deng24a.html | Multi-group learning when the groups form a tree (nested, as in a hierarchy). MGL-Tree yields a decision-tree predictor with near-optimal group-wise excess error. |
| globusharris2023boosting | YES | https://proceedings.mlr.press/v202/globus-harris23a.html | Characterises multicalibration as a swap-regret condition on squared error. Gives a boosting algorithm (squared-error regression oracle) that multicalibrates and, under weak learning, converges to Bayes optimality. |
| kim2022universal | YES | https://pmc.ncbi.nlm.nih.gov/articles/PMC8794832 | Shows that a multicalibrated outcome predictor learned on source data gives estimates of population averages for any target population that compete with propensity reweighting. This is multicalibration used for aggregate estimation. |
| martinezuso2015multidimensional | YES | https://mlanthology.org/ecmlpkdd/2015/uso2015ecmlpkdd-multidimensional | Studies predictions on multidimensional (OLAP-style) data at a different aggregation level from training: same resolution, bottom-up aggregation of predictions, top-down disaggregation, or correction using relations between levels. Keywords: OLAP cubes, quantification. |
| xenopoulos2022calibrate | YES (arXiv, IEEE VIS 2022) | https://arxiv.org/abs/2207.13770 | Calibrate: interactive reliability diagram for subgroup and instance-level analysis of probabilistic classifiers; notes that finding miscalibrated subgroups is usually manual. |
| kobalczyk2026hidden | YES (arXiv preprint, no venue) | https://arxiv.org/abs/2605.13484 | Defines a "miscalibration field" over input space and estimates it by kernel smoothing in a calibration-aware learned representation. Finds over- and underconfident regions without predefined slices. |
| normand1997profiling | YES | https://hcp.hms.harvard.edu/publication/statistical-methods-profiling-providers-medical-care-issues-and-applications | Hierarchical (random-effects) logistic models fitted by MCMC to profile 96 hospitals on risk-adjusted outcomes, with probability-based performance indices. This is the observed-vs-expected (SMR) tradition with shrinkage. |

UNVERIFIED or incomplete (left out of the BibTeX or flagged):
- Platt 1999: the chapter exists in *Advances in Large Margin Classifiers* (MIT Press; dated 1999 or 2000 depending on source). The page range commonly cited (61-74) was **not** confirmed by any source I reached, so the BibTeX entry has no pages. Check the book's table of contents before adding them.
- Tax et al. 2026 (MCGrad): the KDD 2026 acceptance comes only from the arXiv comment field. No ACM DOI was found, so the entry is `@misc` with the arXiv id. Replace it with the KDD proceedings entry once the DOI is out.
- Chen et al. 2005 (Prediction cubes) has no DOI (VLDB 2005 proceedings, pp. 982-993).
- Kobalczyk & van der Schaar 2026 is an arXiv preprint with no venue.
- Frontiers (Pavithran & Vadivel): the online publication date is 12 Jan 2026 but the paper sits in volume 8 (the 2025 volume). The BibTeX uses year 2025 and volume 8, as the journal does; some styles will show 2026.

## 2. BibTeX (verified entries only)

```bibtex
@inproceedings{hebertjohnson2018,
  author    = {H{\'e}bert-Johnson, {\'U}rsula and Kim, Michael P. and Reingold, Omer and Rothblum, Guy N.},
  title     = {Multicalibration: Calibration for the (Computationally-Identifiable) Masses},
  booktitle = {Proceedings of the 35th International Conference on Machine Learning (ICML)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {80},
  pages     = {1939--1948},
  year      = {2018},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v80/hebert-johnson18a.html},
  eprint    = {1711.08513},
  archivePrefix = {arXiv}
}

@inproceedings{kim2019multiaccuracy,
  author    = {Kim, Michael P. and Ghorbani, Amirata and Zou, James},
  title     = {Multiaccuracy: Black-Box Post-Processing for Fairness in Classification},
  booktitle = {Proceedings of the 2019 AAAI/ACM Conference on AI, Ethics, and Society (AIES)},
  pages     = {247--254},
  year      = {2019},
  publisher = {ACM},
  doi       = {10.1145/3306618.3314287}
}

@inproceedings{gopalan2022omnipredictors,
  author    = {Gopalan, Parikshit and Kalai, Adam Tauman and Reingold, Omer and Sharan, Vatsal and Wieder, Udi},
  title     = {Omnipredictors},
  booktitle = {13th Innovations in Theoretical Computer Science Conference (ITCS 2022)},
  series    = {LIPIcs},
  volume    = {215},
  pages     = {79:1--79:21},
  year      = {2022},
  publisher = {Schloss Dagstuhl -- Leibniz-Zentrum f{\"u}r Informatik},
  doi       = {10.4230/LIPIcs.ITCS.2022.79}
}

@inproceedings{gopalan2022lowdegree,
  author    = {Gopalan, Parikshit and Kim, Michael P. and Singhal, Mihir A. and Zhao, Shengjia},
  title     = {Low-Degree Multicalibration},
  booktitle = {Proceedings of the Thirty Fifth Conference on Learning Theory (COLT)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {178},
  pages     = {3193--3234},
  year      = {2022},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v178/gopalan22a.html}
}

@inproceedings{hansen2024multicalibration,
  author    = {Hansen, Dutch and Devic, Siddartha and Nakkiran, Preetum and Sharan, Vatsal},
  title     = {When is Multicalibration Post-Processing Necessary?},
  booktitle = {Advances in Neural Information Processing Systems 37 (NeurIPS 2024)},
  pages     = {38383--38455},
  year      = {2024},
  doi       = {10.52202/079017-1213},
  eprint    = {2406.06487},
  archivePrefix = {arXiv}
}

@misc{tax2026mcgrad,
  author    = {Tax, Niek and Perini, Lorenzo and Linder, Fridolin and Haimovich, Daniel and Karamshuk, Dima and Okati, Nastaran and Vojnovic, Milan and Apostolopoulos, Pavlos Athanasios},
  title     = {{MCGrad}: Multicalibration at Web Scale},
  year      = {2025},
  eprint    = {2509.19884},
  archivePrefix = {arXiv},
  note      = {Accepted at KDD 2026},
  url       = {https://arxiv.org/abs/2509.19884}
}

@article{vancalster2016hierarchy,
  author    = {Van Calster, Ben and Nieboer, Daan and Vergouwe, Yvonne and De Cock, Bavo and Pencina, Michael J. and Steyerberg, Ewout W.},
  title     = {A calibration hierarchy for risk models was defined: from utopia to empirical data},
  journal   = {Journal of Clinical Epidemiology},
  volume    = {74},
  pages     = {167--176},
  year      = {2016},
  doi       = {10.1016/j.jclinepi.2015.12.005}
}

@article{vancalster2019achilles,
  author    = {Van Calster, Ben and McLernon, David J. and van Smeden, Maarten and Wynants, Laure and Steyerberg, Ewout W.},
  title     = {Calibration: the {A}chilles heel of predictive analytics},
  journal   = {BMC Medicine},
  volume    = {17},
  pages     = {230},
  year      = {2019},
  doi       = {10.1186/s12916-019-1466-7}
}

@article{spiegelhalter2005funnel,
  author    = {Spiegelhalter, David J.},
  title     = {Funnel plots for comparing institutional performance},
  journal   = {Statistics in Medicine},
  volume    = {24},
  number    = {8},
  pages     = {1185--1202},
  year      = {2005},
  doi       = {10.1002/sim.1970}
}

@article{spiegelhalter1986probabilistic,
  author    = {Spiegelhalter, David J.},
  title     = {Probabilistic prediction in patient management and clinical trials},
  journal   = {Statistics in Medicine},
  volume    = {5},
  number    = {5},
  pages     = {421--433},
  year      = {1986},
  doi       = {10.1002/sim.4780050506}
}

@inproceedings{sarawagi1998discovery,
  author    = {Sarawagi, Sunita and Agrawal, Rakesh and Megiddo, Nimrod},
  title     = {Discovery-driven exploration of {OLAP} data cubes},
  booktitle = {Advances in Database Technology -- EDBT'98},
  series    = {Lecture Notes in Computer Science},
  volume    = {1377},
  pages     = {168--182},
  year      = {1998},
  publisher = {Springer},
  doi       = {10.1007/BFb0100984}
}

@article{gray1997datacube,
  author    = {Gray, Jim and Chaudhuri, Surajit and Bosworth, Adam and Layman, Andrew and Reichart, Don and Venkatrao, Murali and Pellow, Frank and Pirahesh, Hamid},
  title     = {Data Cube: A Relational Aggregation Operator Generalizing Group-By, Cross-Tab, and Sub-Totals},
  journal   = {Data Mining and Knowledge Discovery},
  volume    = {1},
  number    = {1},
  pages     = {29--53},
  year      = {1997},
  doi       = {10.1023/A:1009726021843}
}

@inproceedings{chen2005prediction,
  author    = {Chen, Bee-Chung and Chen, Lei and Lin, Yi and Ramakrishnan, Raghu},
  title     = {Prediction Cubes},
  booktitle = {Proceedings of the 31st International Conference on Very Large Data Bases (VLDB)},
  pages     = {982--993},
  year      = {2005},
  publisher = {ACM}
}

@article{francia2026predicting,
  author    = {Francia, Matteo and Rizzi, Stefano and Golfarelli, Matteo and Marcel, Patrick},
  title     = {Predicting multidimensional cubes through intentional analytics},
  journal   = {Information Systems},
  volume    = {136},
  pages     = {102628},
  year      = {2026},
  doi       = {10.1016/j.is.2025.102628}
}

@article{forman2008quantifying,
  author    = {Forman, George},
  title     = {Quantifying counts and costs via classification},
  journal   = {Data Mining and Knowledge Discovery},
  volume    = {17},
  number    = {2},
  pages     = {164--206},
  year      = {2008},
  doi       = {10.1007/s10618-008-0097-y}
}

@inproceedings{bella2010quantification,
  author    = {Bella, Antonio and Ferri, C{\`e}sar and Hern{\'a}ndez-Orallo, Jos{\'e} and Ram{\'i}rez-Quintana, Mar{\'i}a Jos{\'e}},
  title     = {Quantification via Probability Estimators},
  booktitle = {2010 IEEE International Conference on Data Mining (ICDM)},
  pages     = {737--742},
  year      = {2010},
  publisher = {IEEE},
  doi       = {10.1109/ICDM.2010.75}
}

@article{gonzalez2017review,
  author    = {Gonz{\'a}lez, Pablo and Casta{\~n}o, Alberto and Chawla, Nitesh V. and del Coz, Juan Jos{\'e}},
  title     = {A Review on Quantification Learning},
  journal   = {ACM Computing Surveys},
  volume    = {50},
  number    = {5},
  pages     = {74:1--74:40},
  year      = {2017},
  doi       = {10.1145/3117807}
}

@book{esuli2023learning,
  author    = {Esuli, Andrea and Fabris, Alessandro and Moreo, Alejandro and Sebastiani, Fabrizio},
  title     = {Learning to Quantify},
  series    = {The Information Retrieval Series},
  volume    = {47},
  publisher = {Springer},
  address   = {Cham},
  year      = {2023},
  doi       = {10.1007/978-3-031-20467-8}
}

@article{fay1979estimates,
  author    = {Fay, Robert E. and Herriot, Roger A.},
  title     = {Estimates of Income for Small Places: An Application of {James-Stein} Procedures to Census Data},
  journal   = {Journal of the American Statistical Association},
  volume    = {74},
  number    = {366},
  pages     = {269--277},
  year      = {1979},
  doi       = {10.1080/01621459.1979.10482505}
}

@inproceedings{niculescumizil2005predicting,
  author    = {Niculescu-Mizil, Alexandru and Caruana, Rich},
  title     = {Predicting Good Probabilities with Supervised Learning},
  booktitle = {Proceedings of the 22nd International Conference on Machine Learning (ICML)},
  pages     = {625--632},
  year      = {2005},
  publisher = {ACM},
  doi       = {10.1145/1102351.1102430}
}

@incollection{platt1999probabilistic,
  author    = {Platt, John C.},
  title     = {Probabilistic Outputs for Support Vector Machines and Comparisons to Regularized Likelihood Methods},
  booktitle = {Advances in Large Margin Classifiers},
  editor    = {Smola, Alexander J. and Bartlett, Peter and Sch{\"o}lkopf, Bernhard and Schuurmans, Dale},
  publisher = {MIT Press},
  address   = {Cambridge, MA},
  year      = {1999},
  note      = {Page range not verified}
}

@inproceedings{zadrozny2002transforming,
  author    = {Zadrozny, Bianca and Elkan, Charles},
  title     = {Transforming Classifier Scores into Accurate Multiclass Probability Estimates},
  booktitle = {Proceedings of the 8th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD)},
  pages     = {694--699},
  year      = {2002},
  publisher = {ACM},
  doi       = {10.1145/775047.775151}
}

@inproceedings{guo2017calibration,
  author    = {Guo, Chuan and Pleiss, Geoff and Sun, Yu and Weinberger, Kilian Q.},
  title     = {On Calibration of Modern Neural Networks},
  booktitle = {Proceedings of the 34th International Conference on Machine Learning (ICML)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {70},
  pages     = {1321--1330},
  year      = {2017},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v70/guo17a.html}
}

@inproceedings{naeini2015obtaining,
  author    = {Naeini, Mahdi Pakdaman and Cooper, Gregory F. and Hauskrecht, Milos},
  title     = {Obtaining Well Calibrated Probabilities Using {Bayesian} Binning},
  booktitle = {Proceedings of the Twenty-Ninth AAAI Conference on Artificial Intelligence},
  pages     = {2901--2907},
  year      = {2015},
  doi       = {10.1609/aaai.v29i1.9602}
}

@inproceedings{kumar2019verified,
  author    = {Kumar, Ananya and Liang, Percy and Ma, Tengyu},
  title     = {Verified Uncertainty Calibration},
  booktitle = {Advances in Neural Information Processing Systems 32 (NeurIPS 2019)},
  year      = {2019},
  eprint    = {1909.10155},
  archivePrefix = {arXiv},
  url       = {https://papers.nips.cc/paper/8635-verified-uncertainty-calibration}
}

@article{benjamini1995controlling,
  author    = {Benjamini, Yoav and Hochberg, Yosef},
  title     = {Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing},
  journal   = {Journal of the Royal Statistical Society: Series B (Methodological)},
  volume    = {57},
  number    = {1},
  pages     = {289--300},
  year      = {1995},
  doi       = {10.1111/j.2517-6161.1995.tb02031.x}
}

@article{yekutieli2008hierarchical,
  author    = {Yekutieli, Daniel},
  title     = {Hierarchical False Discovery Rate-Controlling Methodology},
  journal   = {Journal of the American Statistical Association},
  volume    = {103},
  number    = {481},
  pages     = {309--316},
  year      = {2008},
  doi       = {10.1198/016214507000001373}
}

@article{vandengoorbergh2022harm,
  author    = {van den Goorbergh, Ruben and van Smeden, Maarten and Timmerman, Dirk and Van Calster, Ben},
  title     = {The harm of class imbalance corrections for risk prediction models: illustration and simulation using logistic regression},
  journal   = {Journal of the American Medical Informatics Association},
  volume    = {29},
  number    = {9},
  pages     = {1525--1534},
  year      = {2022},
  doi       = {10.1093/jamia/ocac093}
}

@article{jia2026explainable,
  author    = {Jia, Haojie},
  title     = {Explainable {AI} for employee turnover prediction: a {SHAP}-based intelligent analytics approach},
  journal   = {Scientific Reports},
  volume    = {16},
  pages     = {31038},
  year      = {2026},
  doi       = {10.1038/s41598-026-60901-3}
}

@article{pavithran2026explainable,
  author    = {Pavithran, M. S. and Vadivel, S. M.},
  title     = {Explainable attrition risk scoring for managerial retention decisions in human resource analytics},
  journal   = {Frontiers in Big Data},
  volume    = {8},
  pages     = {1699561},
  year      = {2025},
  note      = {Published online 12 January 2026},
  doi       = {10.3389/fdata.2025.1699561}
}

@article{alyousef2026hybrid,
  author    = {Alyousef, Muna I. and Khan, Hamza Wazir and Sattar, Mian Usman},
  title     = {A Hybrid Predictive Model for Employee Turnover: Integrating Ensemble Learning and Feature-Driven Insights from {IBM HR} Analytics},
  journal   = {Information},
  volume    = {17},
  number    = {2},
  pages     = {208},
  year      = {2026},
  doi       = {10.3390/info17020208}
}

@inproceedings{lundberg2017unified,
  author    = {Lundberg, Scott M. and Lee, Su-In},
  title     = {A Unified Approach to Interpreting Model Predictions},
  booktitle = {Advances in Neural Information Processing Systems 30 (NIPS 2017)},
  pages     = {4765--4774},
  year      = {2017},
  eprint    = {1705.07874},
  archivePrefix = {arXiv}
}

@article{hosmer1980goodness,
  author    = {Hosmer, David W. and Lemeshow, Stanley},
  title     = {Goodness of fit tests for the multiple logistic regression model},
  journal   = {Communications in Statistics -- Theory and Methods},
  volume    = {9},
  number    = {10},
  pages     = {1043--1069},
  year      = {1980},
  doi       = {10.1080/03610928008827941}
}

@article{hyndman2011optimal,
  author    = {Hyndman, Rob J. and Ahmed, Roman A. and Athanasopoulos, George and Shang, Han Lin},
  title     = {Optimal combination forecasts for hierarchical time series},
  journal   = {Computational Statistics \& Data Analysis},
  volume    = {55},
  number    = {9},
  pages     = {2579--2589},
  year      = {2011},
  doi       = {10.1016/j.csda.2011.03.006}
}

@article{wickramasuriya2019optimal,
  author    = {Wickramasuriya, Shanika L. and Athanasopoulos, George and Hyndman, Rob J.},
  title     = {Optimal Forecast Reconciliation for Hierarchical and Grouped Time Series Through Trace Minimization},
  journal   = {Journal of the American Statistical Association},
  volume    = {114},
  number    = {526},
  pages     = {804--819},
  year      = {2019},
  doi       = {10.1080/01621459.2018.1448825}
}

@inproceedings{taieb2017coherent,
  author    = {Ben Taieb, Souhaib and Taylor, James W. and Hyndman, Rob J.},
  title     = {Coherent Probabilistic Forecasts for Hierarchical Time Series},
  booktitle = {Proceedings of the 34th International Conference on Machine Learning (ICML)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {70},
  pages     = {3348--3357},
  year      = {2017},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v70/taieb17a.html}
}

@inproceedings{chung2019slicefinder,
  author    = {Chung, Yeounoh and Kraska, Tim and Polyzotis, Neoklis and Tae, Ki Hyun and Whang, Steven Euijong},
  title     = {Slice Finder: Automated Data Slicing for Model Validation},
  booktitle = {2019 IEEE 35th International Conference on Data Engineering (ICDE)},
  pages     = {1550--1553},
  year      = {2019},
  publisher = {IEEE},
  doi       = {10.1109/ICDE.2019.00139}
}

@inproceedings{sagadeeva2021sliceline,
  author    = {Sagadeeva, Svetlana and Boehm, Matthias},
  title     = {{SliceLine}: Fast, Linear-Algebra-based Slice Finding for {ML} Model Debugging},
  booktitle = {Proceedings of the 2021 International Conference on Management of Data (SIGMOD)},
  year      = {2021},
  publisher = {ACM},
  doi       = {10.1145/3448016.3457323}
}

@inproceedings{pastor2021looking,
  author    = {Pastor, Eliana and de Alfaro, Luca and Baralis, Elena},
  title     = {Looking for Trouble: Analyzing Classifier Behavior via Pattern Divergence},
  booktitle = {Proceedings of the 2021 International Conference on Management of Data (SIGMOD)},
  pages     = {1400--1412},
  year      = {2021},
  publisher = {ACM},
  doi       = {10.1145/3448016.3457284}
}

@inproceedings{deng2024hierarchical,
  author    = {Deng, Samuel and Hsu, Daniel},
  title     = {Multi-group Learning for Hierarchical Groups},
  booktitle = {Proceedings of the 41st International Conference on Machine Learning (ICML)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {235},
  pages     = {10440--10487},
  year      = {2024},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v235/deng24a.html}
}

@inproceedings{globusharris2023boosting,
  author    = {Globus-Harris, Ira and Harrison, Declan and Kearns, Michael and Roth, Aaron and Sorrell, Jessica},
  title     = {Multicalibration as Boosting for Regression},
  booktitle = {Proceedings of the 40th International Conference on Machine Learning (ICML)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {202},
  pages     = {11459--11492},
  year      = {2023},
  publisher = {PMLR},
  url       = {https://proceedings.mlr.press/v202/globus-harris23a.html}
}

@article{kim2022universal,
  author    = {Kim, Michael P. and Kern, Christoph and Goldwasser, Shafi and Kreuter, Frauke and Reingold, Omer},
  title     = {Universal adaptability: Target-independent inference that competes with propensity scoring},
  journal   = {Proceedings of the National Academy of Sciences},
  volume    = {119},
  number    = {4},
  pages     = {e2108097119},
  year      = {2022},
  doi       = {10.1073/pnas.2108097119}
}

@inproceedings{martinezuso2015multidimensional,
  author    = {Mart{\'i}nez-Us{\'o}, Adolfo and Hern{\'a}ndez-Orallo, Jos{\'e}},
  title     = {Multidimensional Prediction Models When the Resolution Context Changes},
  booktitle = {Machine Learning and Knowledge Discovery in Databases (ECML PKDD 2015), Part II},
  series    = {Lecture Notes in Computer Science},
  volume    = {9285},
  pages     = {509--524},
  year      = {2015},
  publisher = {Springer},
  doi       = {10.1007/978-3-319-23525-7_31}
}

@inproceedings{xenopoulos2022calibrate,
  author    = {Xenopoulos, Peter and Rulff, Joao and Nonato, Luis Gustavo and Barr, Brian and Silva, Claudio},
  title     = {Calibrate: Interactive Analysis of Probabilistic Model Output},
  booktitle = {IEEE Visualization and Visual Analytics (VIS 2022)},
  year      = {2022},
  eprint    = {2207.13770},
  archivePrefix = {arXiv}
}

@misc{kobalczyk2026hidden,
  author    = {Kobalczyk, Katarzyna and van der Schaar, Mihaela},
  title     = {Discovery of Hidden Miscalibration Regimes},
  year      = {2026},
  eprint    = {2605.13484},
  archivePrefix = {arXiv}
}

@article{normand1997profiling,
  author    = {Normand, Sharon-Lise T. and Glickman, Mark E. and Gatsonis, Constantine A.},
  title     = {Statistical Methods for Profiling Providers of Medical Care: Issues and Applications},
  journal   = {Journal of the American Statistical Association},
  volume    = {92},
  pages     = {803--814},
  year      = {1997},
  doi       = {10.1080/01621459.1997.10474036}
}
```

Note: the `normand1997profiling` entry has no issue number because no source I read gave one.

## 3. Novelty check (Task B)

### Queries run
I searched the web (Scholar-style queries, arXiv, DBLP/ACM/Crossref metadata) for:
- calibration audits on OLAP, data cubes or BI hierarchies;
- multicalibration over hierarchical or tree-structured groups;
- aggregated predictions and expected counts across hierarchy levels;
- automatic discovery of miscalibrated subgroups;
- slice finding;
- hierarchical forecast reconciliation;
- provider profiling with O/E ratios and funnel plots;
- calibration in attrition / IBM HR papers.

### Verdict
**I found no paper that does essentially the same thing**: summing individual predicted probabilities into OLAP-cube cells, auditing each cell's O vs E with a Poisson-binomial z-score at every hierarchy level (funnel-plot style, with multiplicity control), then comparing global recalibrators (Platt, isotonic) with cube-attribute recalibration (ridge-shrunk log-odds offsets per attribute) and multicalibration boosting over cube cells. Each ingredient exists separately; I did not find the combination. Absence in searches is not proof, so word the claim cautiously, e.g. "to our knowledge, no prior work…".

### Closest works and how they differ
1. **Sarawagi, Agrawal & Megiddo 1998 (`sarawagi1998discovery`)** is the closest in mechanics. It computes an *expected* value for every cube cell from a model of its aggregates and flags cells with large *standardized residuals* at every level, to guide drill-down. It differs from XP-cube in three ways:
   - the expected value comes from the cube's own aggregates (log-linear-type fit), not from an external individual-level classifier's probabilities;
   - there is no notion of probability calibration and no recalibration step;
   - there is no Poisson-binomial variance or multiplicity control.

   XP-cube can be framed as "discovery-driven exploration where the expectation is supplied by a predictive model and the exception is a calibration failure."
2. **Martínez-Usó & Hernández-Orallo 2015 (`martinezuso2015multidimensional`)** is the closest ML paper. It studies prediction on OLAP-style multidimensional data when the required aggregation level differs from the training level: bottom-up aggregation of predictions, top-down disaggregation, and corrections using relations between levels, with quantification as a keyword. It is about accuracy of aggregate *point predictions* across resolutions. It does not audit cell-wise calibration with significance tests and does not compare recalibration methods.
3. **Chen et al. 2005, prediction cubes (`chen2005prediction`), and Francia et al. 2026 (`francia2026predicting`)** put models *inside* the cube: one model or score per cell, or a `predict` operator that fills cube measures. Neither checks whether model probabilities aggregated along hierarchies agree with observed counts, and neither treats calibration.
4. **Multicalibration line: Hébert-Johnson et al. 2018, Kim et al. 2019, Globus-Harris et al. 2023, Hansen et al. 2024, Tax et al. 2026 MCGrad, Deng & Hsu 2024.** These give the theory and algorithms for calibration on many (possibly intersecting) groups. MCGrad is the closest algorithmically to "boosting over cube cells", and Deng & Hsu treat *hierarchical* (nested) groups, but for multi-group learning loss rather than calibration.
   - None defines groups as the cells of a BI/OLAP hierarchy or reports per-level O/E audits.
   - None evaluates the downstream BI aggregate, i.e. the summed expected counts shown in a dashboard.
   - Hansen et al.'s finding that calibrated models are often already multicalibrated is a hypothesis XP-cube can test directly at cube-cell level.
5. **Quantification: Forman 2008, Bella et al. 2010.** Bella's probability-average estimator *is* E = Σp for one set, and it requires calibrated probabilities. Quantification targets prevalence under dataset shift for a single test set. It does not run a systematic per-cell audit over a cube lattice and does not do attribute-wise recalibration. Cite it as the justification that summed probabilities estimate counts only if calibrated.
6. **Kim et al. 2022, universal adaptability (`kim2022universal`).** It uses multicalibration so that averages over *arbitrary target subpopulations* are accurate. This is the closest *theoretical* motivation for "a multicalibrated model gives correct roll-ups for every slice". It concerns survey-style population means, not OLAP hierarchies, and has no cell-level audit or funnel display.
7. **Hierarchical forecast reconciliation: Hyndman et al. 2011, Wickramasuriya et al. 2019 (MinT), Ben Taieb et al. 2017.** These enforce *coherence*: parent equals sum of children. With summed probabilities, coherence holds automatically, so the open question becomes *calibration* at each level, which the reconciliation papers do not address for classifier probabilities. It is a useful analogy (cube = grouped hierarchy; ridge-shrunk offsets are similar to combining information across levels) but a different problem: time-series point and distribution forecasts.
8. **Slice discovery: Chung et al. 2019 Slice Finder, Sagadeeva & Boehm 2021 SliceLine, Pastor et al. 2021 DivExplorer.** They find subgroups (feature conjunctions, close to cube cells) where *loss/error* or FPR/FNR diverge. They do not test O vs E calibration, do not respect dimension hierarchies (they work over a flat itemset lattice), and do not recalibrate. Xenopoulos et al. 2022 (Calibrate, VIS) and Kobalczyk & van der Schaar 2026 (arXiv) target miscalibrated *regions* interactively or by kernel smoothing in representation space, not along predefined BI hierarchies.
9. **Provider profiling and funnel plots: Spiegelhalter 2005, Normand et al. 1997; Hosmer-Lemeshow 1980.** These are the methodological source of XP-cube's audit statistic: risk-adjusted observed/expected counts per unit, a funnel plot of z or O/E against expected count, and hierarchical shrinkage. They compare *institutions* given a trusted risk model. XP-cube flips this: it audits the *model* across all cells of a multi-level cube, and uses the deviations to recalibrate rather than to rank units. Hosmer-Lemeshow groups by predicted risk deciles, whereas XP-cube groups by business attributes and their roll-ups.
10. **Attrition on IBM HR: Jia 2026, Pavithran & Vadivel 2026, Alyousef et al. 2026.** These are the closest *domain* work.
    - Jia runs a subgroup *fairness* audit (recall gap across age bands) and threshold calibration.
    - Pavithran & Vadivel apply global sigmoid calibration (Brier score and calibration curve only).
    - Alyousef et al. report no calibration metric.

    None audits calibration of summed probabilities per department, role or level, or links the model to an OLAP cube. Jia and Pavithran use SMOTE, and van den Goorbergh et al. 2022 show that SMOTE miscalibrates, which supports XP-cube's motivation.

### Suggested positioning sentence
"Prior work either puts predictive models inside OLAP cubes (prediction cubes, intentional analytics), finds exceptional cube cells against expectations derived from the cube itself (discovery-driven OLAP), or calibrates over many subgroups without reference to BI hierarchies (multicalibration, MCGrad, slice finding). To our knowledge, XP-cube is the first to treat each cell of an analytical cube as a calibration test of summed individual probabilities (O vs E with Poisson-binomial z-scores across hierarchy levels and hierarchical FDR control), and to compare global recalibration with cube-attribute and cell-level multicalibration on the aggregates actually shown to decision makers."
