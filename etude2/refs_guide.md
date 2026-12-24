# Verified metadata: the 6 references in the course guide

Sources used: the Crossref REST API (`api.crossref.org/works/<DOI>` and bibliographic search), the Semantic Scholar Graph API (abstracts), Europe PMC (ref 2), and OpenAlex (OA status of ref 5). Publisher pages (ResearchGate, IEEE Xplore, nature.com, IGI) were not read directly. The IGI full text returned HTTP 429. Every description below comes from the official abstract only, not from the full text.

## Main corrections to the guide

- **[1] is from 2019, not 2024.** It was published in *World Journal of Advanced Research and Reviews* 3(3), 2019. The ResearchGate entry dated 2024 is a later upload. WJARR is a fee-charging open-access journal from GSC Online Press. Its indexing and peer-review quality are UNVERIFIED, so give it low weight as evidence.
- **[3]'s real title has no "of":** "Deep Learning Approach for Prediction Employee Attrition for HR Analytics".
- **[5] has a predecessor paper** by the same group, which is worth citing as well: Leung, Chen, Hoi, Shang, Cuzzocrea, "Machine Learning and OLAP on Big COVID-19 Data", *IEEE BigData 2020*, pp. 5118-5127, DOI 10.1109/BigData50022.2020.9378407.

---

## [1] guide1
- **Title:** Integrating machine learning algorithms with OLAP systems for enhanced predictive analytics
- **Authors:** Guru Prasad Selvarajan (the only author)
- **Venue:** World Journal of Advanced Research and Reviews (GSC Online Press), ISSN 2581-9615
- **Year:** 2019 (published 30 Sep 2019). The guide's "2024" is wrong.
- **Vol/Issue/Pages:** 3(3), pp. 062-071
- **DOI:** 10.30574/wjarr.2019.3.3.0064 (open-access PDF: https://wjarr.com/sites/default/files/WJARR-2019-0064.pdf)
- **What it does:** It proposes adding ML features (decision trees, neural networks, regression) to an OLAP system to improve predictive and real-time analytics. The approach covers tuning the OLAP system, choosing the algorithms and designing the integration. It is evaluated on "a large-scale BI data set from a similar BI application". It reports better predictive performance and scalability, and lists data compatibility and system performance as open problems.
- **Limitations (from the abstract):** The abstract does not name the dataset, the OLAP engine, the integration architecture or any numbers, so the work cannot be reproduced from it. Treat it as a position or overview paper, not as rigorous evidence. Whether it has real experimental results is UNVERIFIED (full text not read).

## [2] guide2
- **Title:** Integrating machine learning and explainable AI for employee attrition prediction in HR analytics
- **Authors:** Maytha AL-Ali, Majed Alwateer, Shatha Abed Alsaedi, Hossam Magdy Balaha, Mahmoud Badawy, Mostafa A. Elhosseini
- **Venue:** Scientific Reports (Springer Nature), ISSN 2045-2322
- **Year:** 2026 (published online 12 Feb 2026)
- **Vol/Issue/Article no.:** 16(1), article 6344
- **DOI:** 10.1038/s41598-026-36424-2. Also PMID 41680228 and PMCID PMC12905426.
- **What it does:** It builds a pipeline covering preprocessing, class imbalance handling and feature selection, then many classifiers, then SHAP explanations at global and local level. It is evaluated on the IBM HR Analytics Employee Attrition & Performance dataset and on the Kaggle "HR Analytics: Job Change of Data Scientists" dataset. AdaBoost and HistGradientBoosting perform best. SHAP finds OverTime, JobLevel and JobSatisfaction as the key predictors.
- **OLAP/cube integration:** none. It is pure ML plus XAI.
- **Limitations:** It relies on public, partly synthetic benchmark data (IBM HR). The "near-optimal" metrics may not carry over to real HR data.

## [3] guide3
- **Title (exact, per Crossref/IEEE):** Deep Learning Approach for Prediction Employee Attrition for HR Analytics
- **Authors:** T. E. Ramya, B. Sanjay
- **Venue:** 2025 6th International Conference for Emerging Technology (INCET), Belgaum, India, 23-25 May 2025 (IEEE)
- **Year:** 2025
- **Pages:** 1-5
- **DOI:** 10.1109/INCET64471.2025.11140331
- **What it does:** It uses the IBM data ("HR-Employee-Attrition.csv"), with scaling and one-hot encoding. It compares Logistic Regression and Random Forest, a voting-classifier ensemble, and a hybrid CNN+LSTM deep model. It reports accuracy 0.87 and ROC-AUC 0.54.
- **OLAP/cube integration:** none.
- **Limitations:** An ROC-AUC of 0.54 is close to chance. With about 84% of the IBM data in the "No" class, an accuracy of 0.87 means very little. Applying an LSTM to cross-sectional tabular data is also questionable. This paper is useful as a counter-example on the choice of metrics.

## [4] guide4
- **Title:** Employee Attrition Prediction using Machine Learning: A Data-Driven Approach for Workforce Analytics
- **Authors:** Veeramani R, V. Arunkumar. Crossref lists the first author as given name "Veeramani", family name "R".
- **Venue:** 2025 3rd International Conference on Self Sustainable Artificial Intelligence Systems (ICSSAS), Erode, India, 11-13 June 2025 (IEEE)
- **Year:** 2025
- **Pages:** 1178-1184
- **DOI:** 10.1109/ICSSAS66150.2025.11080889
- **What it does:** It compares five classifiers (Logistic Regression, Gradient Boosting, Random Forest, SVM, Gaussian Naive Bayes) on a dataset that combines demographic, job satisfaction and performance features. The steps are data preparation, feature engineering, and evaluation with accuracy, precision, recall, F1 and ROC-AUC, plus a comparison bar chart.
- **OLAP/cube integration:** none.
- **Limitations:** The abstract does not name the dataset, give the best model, or report any numbers. All three are UNVERIFIED.

## [5] guide5
- **Title:** A Big Data Management and Analytics Framework for Supporting Machine Learning, OLAP, and Visualization on Big COVID-19 Data
- **Authors:** Alfredo Cuzzocrea, Carson K. Leung, Siyuan Shang, Yan Wen
- **Venue:** Journal of Database Management (IGI Global), ISSN 1063-8016 / e-ISSN 1533-8010
- **Year:** 2025 (published 25 Jul 2025)
- **Vol/Issue/Pages:** 36(1), pp. 1-44
- **DOI:** 10.4018/JDM.386132. It is open access (hybrid), per OpenAlex.
- **What it does:** It presents a tool for ML and big data analytics on COVID-19 epidemiological case data, with big data visualization and visual analytics. It handles data of mixed veracity, from imprecise and uncertain to precise. The predecessor paper (IEEE BigData 2020, cited above) describes the core mechanisms:
  - taxonomy and OLAP-style generalization (roll-up) of attributes;
  - an option to include or exclude unknown or unstated values;
  - frequent pattern mining with absolute and relative frequencies;
  - learning from the mined patterns to predict clinical outcomes.
- **OLAP/cube integration:** yes, and this is the only one of the 6 papers that is a real peer-reviewed ML+OLAP integration. Its OLAP is hierarchy and taxonomy generalization feeding pattern-based prediction, not a commercial MOLAP cube.
- **Limitations / UNVERIFIED:** The full text was not read (HTTP 429). The specific classifiers, the data sources and the evaluation numbers are UNVERIFIED for the 2025 JDM version.

## [6] guide6
- **Title:** Predicting Employee Attrition Using Machine Learning: A Systematic Literature Review
- **Authors:** Adel Ismail Al-Alawi, Yahya A. Ghanem
- **Venue:** 2024 ASU International Conference in Emerging Technologies for Sustainability and Intelligent Systems (ICETSIS), Manama, Bahrain, 28-29 Jan 2024 (IEEE)
- **Year:** 2024
- **Pages:** 526-530
- **DOI:** 10.1109/ICETSIS61505.2024.10459451
- **What it does:** It is a systematic literature review of ML-based attrition prediction. It covers the data sources used in the literature (and how hard reliable data is to get), the models used (SVM, decision trees, random forests, neural networks) and the metrics (accuracy, precision, recall, F1). It argues for using several models and several metrics together, and proposes future directions.
- **OLAP/cube integration:** none.
- **Limitations:** It is a short 5-page review. The number of studies covered and the PRISMA protocol are UNVERIFIED.

---

## BibTeX (verified fields only)

```bibtex
@article{guide1,
  author  = {Selvarajan, Guru Prasad},
  title   = {Integrating machine learning algorithms with {OLAP} systems for enhanced predictive analytics},
  journal = {World Journal of Advanced Research and Reviews},
  year    = {2019},
  volume  = {3},
  number  = {3},
  pages   = {062--071},
  doi     = {10.30574/wjarr.2019.3.3.0064},
  publisher = {GSC Online Press}
}

@article{guide2,
  author  = {AL-Ali, Maytha and Alwateer, Majed and Alsaedi, Shatha Abed and Balaha, Hossam Magdy and Badawy, Mahmoud and Elhosseini, Mostafa A.},
  title   = {Integrating machine learning and explainable {AI} for employee attrition prediction in {HR} analytics},
  journal = {Scientific Reports},
  year    = {2026},
  volume  = {16},
  number  = {1},
  pages   = {6344},
  doi     = {10.1038/s41598-026-36424-2},
  publisher = {Springer Nature}
}

@inproceedings{guide3,
  author    = {Ramya, T. E. and Sanjay, B.},
  title     = {Deep Learning Approach for Prediction Employee Attrition for {HR} Analytics},
  booktitle = {2025 6th International Conference for Emerging Technology (INCET)},
  year      = {2025},
  pages     = {1--5},
  address   = {Belgaum, India},
  publisher = {IEEE},
  doi       = {10.1109/INCET64471.2025.11140331}
}

@inproceedings{guide4,
  author    = {R, Veeramani and Arunkumar, V.},
  title     = {Employee Attrition Prediction using Machine Learning: A Data-Driven Approach for Workforce Analytics},
  booktitle = {2025 3rd International Conference on Self Sustainable Artificial Intelligence Systems (ICSSAS)},
  year      = {2025},
  pages     = {1178--1184},
  address   = {Erode, India},
  publisher = {IEEE},
  doi       = {10.1109/ICSSAS66150.2025.11080889}
}

@article{guide5,
  author  = {Cuzzocrea, Alfredo and Leung, Carson K. and Shang, Siyuan and Wen, Yan},
  title   = {A Big Data Management and Analytics Framework for Supporting Machine Learning, {OLAP}, and Visualization on Big {COVID-19} Data},
  journal = {Journal of Database Management},
  year    = {2025},
  volume  = {36},
  number  = {1},
  pages   = {1--44},
  doi     = {10.4018/JDM.386132},
  publisher = {IGI Global}
}

@inproceedings{guide6,
  author    = {Al-Alawi, Adel Ismail and Ghanem, Yahya A.},
  title     = {Predicting Employee Attrition Using Machine Learning: A Systematic Literature Review},
  booktitle = {2024 ASU International Conference in Emerging Technologies for Sustainability and Intelligent Systems (ICETSIS)},
  year      = {2024},
  pages     = {526--530},
  address   = {Manama, Bahrain},
  publisher = {IEEE},
  doi       = {10.1109/ICETSIS61505.2024.10459451}
}

% Bonus: predecessor of guide5 (verified via Crossref + Semantic Scholar)
@inproceedings{leung2020mlolap,
  author    = {Leung, Carson K. and Chen, Yubo and Hoi, Calvin S. H. and Shang, Siyuan and Cuzzocrea, Alfredo},
  title     = {Machine Learning and {OLAP} on Big {COVID-19} Data},
  booktitle = {2020 IEEE International Conference on Big Data (Big Data)},
  year      = {2020},
  pages     = {5118--5127},
  publisher = {IEEE},
  doi       = {10.1109/BigData50022.2020.9378407}
}
```
