# Résultats de l'évaluation

## Précision d'extraction par champ

| mode       | champ          |   N |   TP |   FP |   FN |   TN | précision   | rappel   | F1     | exactitude   |
|:-----------|:---------------|----:|-----:|-----:|-----:|-----:|:------------|:---------|:-------|:-------------|
| regles     | fournisseur    |  27 |   24 |    0 |    3 |    0 | 100.0%      | 88.9%    | 94.1%  | 88.9%        |
| regles     | numero_facture |  27 |   21 |    0 |    6 |    0 | 100.0%      | 77.8%    | 87.5%  | 77.8%        |
| regles     | date_facture   |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | montant_ht     |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | tva            |  27 |   26 |    0 |    0 |    1 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | montant_ttc    |  27 |   26 |    1 |    1 |    0 | 96.3%       | 96.3%    | 96.3%  | 96.3%        |
| regles     | Global         | 162 |  151 |    1 |   10 |    1 | 99.3%       | 93.8%    | 96.5%  | 93.8%        |
| regles_llm | fournisseur    |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | numero_facture |  27 |   21 |    0 |    6 |    0 | 100.0%      | 77.8%    | 87.5%  | 77.8%        |
| regles_llm | date_facture   |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | montant_ht     |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | tva            |  27 |   26 |    0 |    0 |    1 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | montant_ttc    |  27 |   26 |    1 |    1 |    0 | 96.3%       | 96.3%    | 96.3%  | 96.3%        |
| regles_llm | Global         | 162 |  154 |    1 |    7 |    1 | 99.4%       | 95.7%    | 97.5%  | 95.7%        |

## Exactitude selon le type de document, le modèle et la dégradation

| mode       | critère     | groupe   |   champs_corrects |   champs_total | exactitude   |
|:-----------|:------------|:---------|------------------:|---------------:|:-------------|
| regles     | type        | natif    |               113 |            120 | 94.2%        |
| regles     | type        | scan     |                39 |             42 | 92.9%        |
| regles     | modele      | T1       |                40 |             42 | 95.2%        |
| regles     | modele      | T2       |                29 |             36 | 80.6%        |
| regles     | modele      | T3       |                30 |             30 | 100.0%       |
| regles     | modele      | T4       |                24 |             24 | 100.0%       |
| regles     | modele      | T5       |                29 |             30 | 96.7%        |
| regles     | degradation | aucune   |               113 |            120 | 94.2%        |
| regles     | degradation | forte    |                 3 |              6 | 50.0%        |
| regles     | degradation | legere   |                18 |             18 | 100.0%       |
| regles     | degradation | moyenne  |                18 |             18 | 100.0%       |
| regles_llm | type        | natif    |               115 |            120 | 95.8%        |
| regles_llm | type        | scan     |                40 |             42 | 95.2%        |
| regles_llm | modele      | T1       |                40 |             42 | 95.2%        |
| regles_llm | modele      | T2       |                31 |             36 | 86.1%        |
| regles_llm | modele      | T3       |                30 |             30 | 100.0%       |
| regles_llm | modele      | T4       |                24 |             24 | 100.0%       |
| regles_llm | modele      | T5       |                30 |             30 | 100.0%       |
| regles_llm | degradation | aucune   |               115 |            120 | 95.8%        |
| regles_llm | degradation | forte    |                 4 |              6 | 66.7%        |
| regles_llm | degradation | legere   |                18 |             18 | 100.0%       |
| regles_llm | degradation | moyenne  |                18 |             18 | 100.0%       |

## Détection des doublons

| mode       |   exacts_attendus |   exacts_detectes | taux_exact   |   metier_attendus |   metier_detectes | taux_metier   |   faux_positifs | précision   | rappel   |
|:-----------|------------------:|------------------:|:-------------|------------------:|------------------:|:--------------|----------------:|:------------|:---------|
| regles     |                 3 |                 3 | 100.0%       |                 3 |                 2 | 66.7%         |               0 | 100.0%      | 83.3%    |
| regles_llm |                 3 |                 3 | 100.0%       |                 3 |                 3 | 100.0%        |               0 | 100.0%      | 100.0%   |

## Répartition des statuts

| mode       |   a_verifier |   validee_auto |   doublon_exact |   doublon_suspect |
|:-----------|-------------:|---------------:|----------------:|------------------:|
| regles     |           12 |             13 |               3 |                 2 |
| regles_llm |            7 |             17 |               3 |                 3 |

## Statut attendu et statut obtenu

| mode       | attendu         | obtenu          |   n |
|:-----------|:----------------|:----------------|----:|
| regles     | a_verifier      | a_verifier      |   3 |
| regles     | doublon_exact   | doublon_exact   |   3 |
| regles     | doublon_suspect | doublon_suspect |   2 |
| regles     | doublon_suspect | validee_auto    |   1 |
| regles     | validee_auto    | a_verifier      |   9 |
| regles     | validee_auto    | validee_auto    |  12 |
| regles_llm | a_verifier      | a_verifier      |   3 |
| regles_llm | doublon_exact   | doublon_exact   |   3 |
| regles_llm | doublon_suspect | doublon_suspect |   3 |
| regles_llm | validee_auto    | a_verifier      |   4 |
| regles_llm | validee_auto    | validee_auto    |  17 |

## Qualité des décisions automatiques

| mode       |   total |   auto_validees |   faux_auto | taux_automatisation   | taux_faux_auto   |   revues_inutiles |   anomalies_attendues |   anomalies_detectees | taux_detection_anomalies   |
|:-----------|--------:|----------------:|------------:|:----------------------|:-----------------|------------------:|----------------------:|----------------------:|:---------------------------|
| regles     |      30 |              13 |           1 | 43.3%                 | 7.7%             |                 9 |                     9 |                     8 | 88.9%                      |
| regles_llm |      30 |              17 |           0 | 56.7%                 | 0.0%             |                 4 |                     9 |                     9 | 100.0%                     |

## Calibrage du seuil de validation automatique

| mode       |   seuil |   auto_validees |   faux_auto | taux_automatisation   | taux_faux_auto   |
|:-----------|--------:|----------------:|------------:|:----------------------|:-----------------|
| regles     |    0.5  |              18 |           1 | 60.0%                 | 5.6%             |
| regles     |    0.6  |              13 |           1 | 43.3%                 | 7.7%             |
| regles     |    0.7  |              13 |           1 | 43.3%                 | 7.7%             |
| regles     |    0.75 |              13 |           1 | 43.3%                 | 7.7%             |
| regles     |    0.8  |              13 |           1 | 43.3%                 | 7.7%             |
| regles     |    0.85 |              13 |           1 | 43.3%                 | 7.7%             |
| regles     |    0.9  |              13 |           1 | 43.3%                 | 7.7%             |
| regles_llm |    0.5  |              17 |           0 | 56.7%                 | 0.0%             |
| regles_llm |    0.6  |              17 |           0 | 56.7%                 | 0.0%             |
| regles_llm |    0.7  |              17 |           0 | 56.7%                 | 0.0%             |
| regles_llm |    0.75 |              17 |           0 | 56.7%                 | 0.0%             |
| regles_llm |    0.8  |              17 |           0 | 56.7%                 | 0.0%             |
| regles_llm |    0.85 |              17 |           0 | 56.7%                 | 0.0%             |
| regles_llm |    0.9  |              17 |           0 | 56.7%                 | 0.0%             |

## Temps de traitement automatisé

| mode       |   n |   moyenne_ms |   mediane_ms |   p90_ms |   reception_ms |   ocr_ms |   extraction_ms |   controles_ms |
|:-----------|----:|-------------:|-------------:|---------:|---------------:|---------:|----------------:|---------------:|
| regles     |  27 |         3496 |          914 |     8009 |              4 |     3489 |               0 |              3 |
| regles_llm |  27 |         4275 |         2533 |     8609 |              8 |     3489 |             774 |              4 |

## Erreurs d'extraction détaillées

| mode       | fichier   | modele   | type   | degradation   | champ          | attendu                 | obtenu   |   confiance | methode   | attendu_dans_texte   | cause               |
|:-----------|:----------|:---------|:-------|:--------------|:---------------|:------------------------|:---------|------------:|:----------|:---------------------|:--------------------|
| regles     | F01.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-101            | —        |         0   | regex     | False                | absent_du_texte     |
| regles     | F02.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0034               | —        |         0   | regex     | False                | absent_du_texte     |
| regles     | F05.pdf   | T2       | natif  | aucune        | fournisseur    | Librairie Universitaire | —        |         0   | regex     | True                 | present_non_extrait |
| regles     | F05.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0055               | —        |         0   | regex     | False                | absent_du_texte     |
| regles     | F09.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-109            | —        |         0   | regex     | False                | absent_du_texte     |
| regles     | F18.jpg   | T2       | scan   | forte         | fournisseur    | Baobab Fournitures      | —        |         0   | regex     | True                 | present_non_extrait |
| regles     | F18.jpg   | T2       | scan   | forte         | numero_facture | 2026/0146               | —        |         0   | regex     | False                | absent_du_texte     |
| regles     | F18.jpg   | T2       | scan   | forte         | montant_ttc    | 6000000.00              | 6000.00  |         0.9 | regex     | False                | valeur_incorrecte   |
| regles     | F21.pdf   | T5       | natif  | aucune        | fournisseur    | Vanille Import Export   | —        |         0   | regex     | True                 | present_non_extrait |
| regles     | F29.pdf   | T2       | natif  | aucune        | numero_facture | FAC-2026-112            | —        |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F01.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-101            | —        |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F02.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0034               | —        |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F05.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0055               | —        |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F09.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-109            | —        |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F18.jpg   | T2       | scan   | forte         | numero_facture | 2026/0146               | —        |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F18.jpg   | T2       | scan   | forte         | montant_ttc    | 6000000.00              | 6000.00  |         0.9 | regex     | False                | valeur_incorrecte   |
| regles_llm | F29.pdf   | T2       | natif  | aucune        | numero_facture | FAC-2026-112            | —        |         0   | regex     | False                | absent_du_texte     |

## Causes des erreurs d'extraction

| mode       | champ          | cause               |   n |
|:-----------|:---------------|:--------------------|----:|
| regles     | fournisseur    | present_non_extrait |   3 |
| regles     | montant_ttc    | valeur_incorrecte   |   1 |
| regles     | numero_facture | absent_du_texte     |   6 |
| regles_llm | montant_ttc    | valeur_incorrecte   |   1 |
| regles_llm | numero_facture | absent_du_texte     |   6 |

## Temps de saisie manuelle

| opérateur   |   n |   moyenne_s |   mediane_s |   p90_s |
|:------------|----:|------------:|------------:|--------:|
| Lucky       |  10 |        56.4 |          50 |    74.1 |
| Tous        |  10 |        56.4 |          50 |    74.1 |

## Précision de la saisie manuelle

| champ          |   corrects |   total | exactitude   |
|:---------------|-----------:|--------:|:-------------|
| fournisseur    |          7 |      10 | 70.0%        |
| numero_facture |          6 |      10 | 60.0%        |
| date_facture   |          9 |      10 | 90.0%        |
| montant_ht     |          9 |      10 | 90.0%        |
| tva            |          7 |      10 | 70.0%        |
| montant_ttc    |          9 |      10 | 90.0%        |
| Global         |         47 |      60 | 78.3%        |

## Temps manuel contre automatisé

| mode       |   saisie_manuelle_moyenne_s |   traitement_automatise_moyen_s |   facteur_gain |   factures_auto_validees |   temps_humain_evite_s |
|:-----------|----------------------------:|--------------------------------:|---------------:|-------------------------:|-----------------------:|
| regles     |                        56.4 |                             3.5 |           16.1 |                       13 |                  733.2 |
| regles_llm |                        56.4 |                             4.3 |           13.2 |                       17 |                  958.8 |
