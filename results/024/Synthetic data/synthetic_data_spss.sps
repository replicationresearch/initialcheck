* Encoding: UTF-8.
* =====================================================================.
* SPSS syntax to rerun the analyses of submission 024 (Shinskey) on the
* SYNTHETIC dataset synthetic_data.csv. NO REAL PARTICIPANT DATA.
* The commands mirror the author's own syntax in AUSGABE.htm (SPSS v30).
* Edit the FILE path below before running.
* =====================================================================.

GET DATA
  /TYPE=TXT
  /FILE='synthetic_data.csv'
  /ENCODING='UTF8'
  /DELIMITERS=","
  /QUALIFIER='"'
  /ARRANGEMENT=DELIMITED
  /FIRSTCASE=2
  /VARIABLES=
    ID F2.0 Order F1.0 ObjHidDelFail F2.0 PersHidDelFail F2.0
    ObjFailType F1.0 PersFailType F1.0
    Q1_Diff F1.0 Q2_Soc F1.0 Q3r_Prox F1.0 Q4_Soc F1.0 Q5_Aff F1.0 Q6_Soc F1.0
    Q7_Aff F1.0 Q8_Aff F1.0 Q9r_Diff F1.0 Q10r_Prox F1.0 Q11r_Prox F1.0
    Q12_Diff F1.0 Q13r_Diff F1.0 Q14r_Soc F1.0 Q15_Soc F1.0 Q16_Prox F1.0
    Q17_Aff F1.0 Q18r_Soc F1.0 Q19_Diff F1.0 Q20_End F1.0 Q21r_Prox F1.0
    Q22r_Soc F1.0 Q23r_Prox F1.0 Q24r_Prox F1.0 Q25_Prox F1.0 Q26_Aff F1.0
    Q27r_Soc F1.0 Q28r_Soc F1.0 Q29_Soc F1.0 Q30r_Prox F1.0 Q31r_End F1.0
    QProxM_csv F8.6 QDiffM_csv F8.6 QAffM_csv F8.6 QSocM_csv F8.6 QEndM_csv F8.6
    AQSOverall F5.1.
EXECUTE.
DATASET NAME Synthetic024 WINDOW=FRONT.

* Item values in the CSV are already reverse-scored for the "r" items
* (as in the author's .sav). Theme means = mean of the available items.
COMPUTE QProxM = MEAN(Q3r_Prox, Q10r_Prox, Q11r_Prox, Q16_Prox, Q21r_Prox, Q23r_Prox, Q24r_Prox, Q25_Prox, Q30r_Prox).
COMPUTE QDiffM = MEAN(Q1_Diff, Q9r_Diff, Q12_Diff, Q13r_Diff, Q19_Diff).
COMPUTE QAffM  = MEAN(Q5_Aff, Q7_Aff, Q8_Aff, Q17_Aff, Q26_Aff).
COMPUTE QSocM  = MEAN(Q2_Soc, Q4_Soc, Q6_Soc, Q14r_Soc, Q15_Soc, Q18r_Soc, Q22r_Soc, Q27r_Soc, Q28r_Soc, Q29_Soc).
COMPUTE QEndM  = MEAN(Q20_End, Q31r_End).
COMPUTE DelayDiff = ObjHidDelFail - PersHidDelFail.
COMPUTE ObjNoSrch = (ObjFailType = 0).
COMPUTE ObjIncorrectSrc = (ObjFailType = 1).
COMPUTE PersNoSrch = (PersFailType = 0).
COMPUTE PersIncorrectSrch = (PersFailType = 1).
FORMATS QProxM QDiffM QAffM QSocM QEndM (F8.4) ObjNoSrch ObjIncorrectSrc PersNoSrch PersIncorrectSrch (F1.0).
EXECUTE.

* --- Descriptives, percentiles, normality (Table 1 / S1).
EXAMINE VARIABLES=PersHidDelFail ObjHidDelFail
  /PLOT BOXPLOT STEMLEAF NPPLOT
  /COMPARE GROUPS
  /PERCENTILES(25,50,75) HAVERAGE
  /STATISTICS DESCRIPTIVES
  /CINTERVAL 95
  /MISSING LISTWISE
  /NOTOTAL.

* --- Decalage: Wilcoxon signed-rank.
NPAR TESTS
  /WILCOXON=PersHidDelFail WITH ObjHidDelFail (PAIRED)
  /MISSING ANALYSIS.

* --- Failure type: McNemar (exact).
CROSSTABS
  /TABLES=ObjNoSrch BY ObjIncorrectSrc
  /FORMAT=AVALUE TABLES
  /STATISTICS=MCNEMAR
  /CELLS=COUNT
  /COUNT ROUND CELL
  /METHOD=EXACT TIMER(5).
CROSSTABS
  /TABLES=PersNoSrch BY PersIncorrectSrch
  /FORMAT=AVALUE TABLES
  /STATISTICS=MCNEMAR
  /CELLS=COUNT
  /COUNT ROUND CELL
  /METHOD=EXACT TIMER(5).

* --- Condition order: Mann-Whitney U.
NPAR TESTS
  /M-W= PersHidDelFail ObjHidDelFail BY Order(1 2)
  /MISSING ANALYSIS.
NPAR TESTS
  /M-W= DelayDiff BY Order(1 2)
  /MISSING ANALYSIS.

* --- Reliability (listwise), overall and per theme.
RELIABILITY
  /VARIABLES=Q1_Diff Q2_Soc Q3r_Prox Q4_Soc Q5_Aff Q6_Soc Q7_Aff Q8_Aff Q9r_Diff Q10r_Prox Q11r_Prox
    Q12_Diff Q13r_Diff Q14r_Soc Q15_Soc Q16_Prox Q17_Aff Q18r_Soc Q19_Diff Q20_End Q21r_Prox Q22r_Soc
    Q23r_Prox Q24r_Prox Q25_Prox Q26_Aff Q27r_Soc Q28r_Soc Q29_Soc Q30r_Prox Q31r_End
  /SCALE('ALL VARIABLES') ALL
  /MODEL=ALPHA
  /STATISTICS=DESCRIPTIVE SCALE CORR
  /SUMMARY=TOTAL.
RELIABILITY
  /VARIABLES=Q3r_Prox Q10r_Prox Q11r_Prox Q16_Prox Q21r_Prox Q23r_Prox Q24r_Prox Q25_Prox Q30r_Prox
  /SCALE('ALL VARIABLES') ALL
  /MODEL=ALPHA
  /STATISTICS=DESCRIPTIVE SCALE CORR
  /SUMMARY=TOTAL.
RELIABILITY
  /VARIABLES=Q1_Diff Q9r_Diff Q12_Diff Q13r_Diff Q19_Diff
  /SCALE('ALL VARIABLES') ALL
  /MODEL=ALPHA
  /STATISTICS=DESCRIPTIVE SCALE CORR
  /SUMMARY=TOTAL.
RELIABILITY
  /VARIABLES=Q5_Aff Q7_Aff Q8_Aff Q17_Aff Q26_Aff
  /SCALE('ALL VARIABLES') ALL
  /MODEL=ALPHA
  /STATISTICS=DESCRIPTIVE SCALE CORR
  /SUMMARY=TOTAL.
RELIABILITY
  /VARIABLES=Q2_Soc Q4_Soc Q6_Soc Q14r_Soc Q15_Soc Q18r_Soc Q22r_Soc Q27r_Soc Q28r_Soc Q29_Soc
  /SCALE('ALL VARIABLES') ALL
  /MODEL=ALPHA
  /STATISTICS=DESCRIPTIVE SCALE CORR
  /SUMMARY=TOTAL.
RELIABILITY
  /VARIABLES=Q20_End Q31r_End
  /SCALE('ALL VARIABLES') ALL
  /MODEL=ALPHA
  /STATISTICS=DESCRIPTIVE SCALE CORR
  /SUMMARY=TOTAL.

* --- Spearman correlations (Table 2; pairwise deletion).
NONPAR CORR
  /VARIABLES=QProxM QDiffM QAffM QSocM QEndM ObjHidDelFail PersHidDelFail
  /PRINT=SPEARMAN TWOTAIL NOSIG FULL
  /MISSING=PAIRWISE.

DESCRIPTIVES VARIABLES=QProxM QDiffM QAffM QSocM QEndM
  /STATISTICS=MEAN STDDEV.

* --- Fisher's exact test, Study x Direction (separate 4-row dataset, as in the original).
* Present-study counts: 5 Person>Object (Direction 1), 13 Object>Person (Direction 2).
DATA LIST FREE / Study Direction Frequency.
BEGIN DATA
1 1 13
1 2 1
2 1 5
2 2 13
END DATA.
DATASET NAME Fisher024.
WEIGHT BY Frequency.
CROSSTABS
  /TABLES=Study BY Direction
  /FORMAT=AVALUE TABLES
  /STATISTICS=CHISQ RISK
  /CELLS=COUNT
  /COUNT ROUND CELL
  /METHOD=EXACT TIMER(5).
