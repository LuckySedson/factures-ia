# Résultats de l'évaluation

## Précision d'extraction par champ

| mode       | champ          |   N |   TP |   FP |   FN |   TN | précision   | rappel   | F1     | exactitude   |
|:-----------|:---------------|----:|-----:|-----:|-----:|-----:|:------------|:---------|:-------|:-------------|
| regles     | fournisseur    |  27 |   22 |    1 |    5 |    0 | 95.7%       | 81.5%    | 88.0%  | 81.5%        |
| regles     | numero_facture |  27 |   21 |    0 |    6 |    0 | 100.0%      | 77.8%    | 87.5%  | 77.8%        |
| regles     | date_facture   |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | montant_ht     |  27 |   23 |    0 |    4 |    0 | 100.0%      | 85.2%    | 92.0%  | 85.2%        |
| regles     | tva            |  27 |   22 |    0 |    4 |    1 | 100.0%      | 84.6%    | 91.7%  | 85.2%        |
| regles     | montant_ttc    |  27 |   22 |    1 |    5 |    0 | 95.7%       | 81.5%    | 88.0%  | 81.5%        |
| regles     | Global         | 162 |  137 |    2 |   24 |    1 | 98.6%       | 85.1%    | 91.3%  | 85.2%        |
| regles_llm | fournisseur    |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | numero_facture |  27 |   21 |    0 |    6 |    0 | 100.0%      | 77.8%    | 87.5%  | 77.8%        |
| regles_llm | date_facture   |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | montant_ht     |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | tva            |  27 |   25 |    1 |    1 |    1 | 96.2%       | 96.2%    | 96.2%  | 96.3%        |
| regles_llm | montant_ttc    |  27 |   25 |    2 |    2 |    0 | 92.6%       | 92.6%    | 92.6%  | 92.6%        |
| regles_llm | Global         | 162 |  152 |    3 |    9 |    1 | 98.1%       | 94.4%    | 96.2%  | 94.4%        |

## Exactitude selon le type de document, le modèle et la dégradation

| mode       | critère     | groupe   |   champs_corrects |   champs_total | exactitude   |
|:-----------|:------------|:---------|------------------:|---------------:|:-------------|
| regles     | type        | natif    |               102 |            120 | 85.0%        |
| regles     | type        | scan     |                36 |             42 | 85.7%        |
| regles     | modele      | T1       |                40 |             42 | 95.2%        |
| regles     | modele      | T2       |                29 |             36 | 80.6%        |
| regles     | modele      | T3       |                30 |             30 | 100.0%       |
| regles     | modele      | T4       |                10 |             24 | 41.7%        |
| regles     | modele      | T5       |                29 |             30 | 96.7%        |
| regles     | degradation | aucune   |               102 |            120 | 85.0%        |
| regles     | degradation | forte    |                 3 |              6 | 50.0%        |
| regles     | degradation | legere   |                18 |             18 | 100.0%       |
| regles     | degradation | moyenne  |                15 |             18 | 83.3%        |
| regles_llm | type        | natif    |               113 |            120 | 94.2%        |
| regles_llm | type        | scan     |                40 |             42 | 95.2%        |
| regles_llm | modele      | T1       |                40 |             42 | 95.2%        |
| regles_llm | modele      | T2       |                31 |             36 | 86.1%        |
| regles_llm | modele      | T3       |                30 |             30 | 100.0%       |
| regles_llm | modele      | T4       |                22 |             24 | 91.7%        |
| regles_llm | modele      | T5       |                30 |             30 | 100.0%       |
| regles_llm | degradation | aucune   |               113 |            120 | 94.2%        |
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
| regles     |           16 |              9 |               3 |                 2 |
| regles_llm |           16 |              8 |               3 |                 3 |

## Statut attendu et statut obtenu

| mode       | attendu         | obtenu          |   n |
|:-----------|:----------------|:----------------|----:|
| regles     | a_verifier      | a_verifier      |   3 |
| regles     | doublon_exact   | doublon_exact   |   3 |
| regles     | doublon_suspect | doublon_suspect |   2 |
| regles     | doublon_suspect | validee_auto    |   1 |
| regles     | validee_auto    | a_verifier      |  13 |
| regles     | validee_auto    | validee_auto    |   8 |
| regles_llm | a_verifier      | a_verifier      |   3 |
| regles_llm | doublon_exact   | doublon_exact   |   3 |
| regles_llm | doublon_suspect | doublon_suspect |   3 |
| regles_llm | validee_auto    | a_verifier      |  13 |
| regles_llm | validee_auto    | validee_auto    |   8 |

## Qualité des décisions automatiques

| mode       |   total |   auto_validees |   faux_auto | taux_automatisation   | taux_faux_auto   |   revues_inutiles |   anomalies_attendues |   anomalies_detectees | taux_detection_anomalies   |
|:-----------|--------:|----------------:|------------:|:----------------------|:-----------------|------------------:|----------------------:|----------------------:|:---------------------------|
| regles     |      30 |               9 |           1 | 30.0%                 | 11.1%            |                13 |                     9 |                     8 | 88.9%                      |
| regles_llm |      30 |               8 |           0 | 26.7%                 | 0.0%             |                13 |                     9 |                     9 | 100.0%                     |

## Calibrage du seuil de validation automatique

| mode       |   seuil |   auto_validees |   faux_auto | taux_automatisation   | taux_faux_auto   |
|:-----------|--------:|----------------:|------------:|:----------------------|:-----------------|
| regles     |    0.5  |              14 |           1 | 46.7%                 | 7.1%             |
| regles     |    0.6  |               9 |           1 | 30.0%                 | 11.1%            |
| regles     |    0.7  |               9 |           1 | 30.0%                 | 11.1%            |
| regles     |    0.75 |               9 |           1 | 30.0%                 | 11.1%            |
| regles     |    0.8  |               9 |           1 | 30.0%                 | 11.1%            |
| regles     |    0.85 |               9 |           1 | 30.0%                 | 11.1%            |
| regles     |    0.9  |               9 |           1 | 30.0%                 | 11.1%            |
| regles_llm |    0.5  |              16 |           0 | 53.3%                 | 0.0%             |
| regles_llm |    0.6  |              16 |           0 | 53.3%                 | 0.0%             |
| regles_llm |    0.7  |              16 |           0 | 53.3%                 | 0.0%             |
| regles_llm |    0.75 |              16 |           0 | 53.3%                 | 0.0%             |
| regles_llm |    0.8  |               8 |           0 | 26.7%                 | 0.0%             |
| regles_llm |    0.85 |               8 |           0 | 26.7%                 | 0.0%             |
| regles_llm |    0.9  |               8 |           0 | 26.7%                 | 0.0%             |

## Temps de traitement automatisé

| mode       |   n |   moyenne_ms |   mediane_ms |   p90_ms |   reception_ms |   ocr_ms |   extraction_ms |   controles_ms |
|:-----------|----:|-------------:|-------------:|---------:|---------------:|---------:|----------------:|---------------:|
| regles     |  27 |         3803 |         1043 |     8332 |              4 |     3796 |               0 |              3 |
| regles_llm |  27 |         4859 |         2765 |     8945 |              5 |     3796 |            1053 |              5 |

## Erreurs d'extraction détaillées

| mode       | fichier   | modele   | type   | degradation   | champ          | attendu                 | obtenu          |   confiance | methode   | attendu_dans_texte   | cause               |
|:-----------|:----------|:---------|:-------|:--------------|:---------------|:------------------------|:----------------|------------:|:----------|:---------------------|:--------------------|
| regles     | F01.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-101            | —               |         0   | regex     | False                | absent_du_texte     |
| regles     | F02.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0034               | —               |         0   | regex     | False                | absent_du_texte     |
| regles     | F05.pdf   | T2       | natif  | aucune        | fournisseur    | Librairie Universitaire | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F05.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0055               | —               |         0   | regex     | False                | absent_du_texte     |
| regles     | F06.pdf   | T4       | natif  | aucune        | fournisseur    | Baobab Fournitures      | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F06.pdf   | T4       | natif  | aucune        | montant_ht     | 7233000.00              | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F06.pdf   | T4       | natif  | aucune        | tva            | 1446600.00              | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F06.pdf   | T4       | natif  | aucune        | montant_ttc    | 8679600.00              | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F09.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-109            | —               |         0   | regex     | False                | absent_du_texte     |
| regles     | F13.jpg   | T4       | scan   | moyenne       | montant_ht     | 640000.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F13.jpg   | T4       | scan   | moyenne       | tva            | 128000.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F13.jpg   | T4       | scan   | moyenne       | montant_ttc    | 768000.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F17.pdf   | T4       | natif  | aucune        | fournisseur    | Librairie Universitaire | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F17.pdf   | T4       | natif  | aucune        | montant_ht     | 2994000.00              | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F17.pdf   | T4       | natif  | aucune        | tva            | 598800.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F17.pdf   | T4       | natif  | aucune        | montant_ttc    | 3592800.00              | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F18.jpg   | T2       | scan   | forte         | fournisseur    | Baobab Fournitures      | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F18.jpg   | T2       | scan   | forte         | numero_facture | 2026/0146               | —               |         0   | regex     | False                | absent_du_texte     |
| regles     | F18.jpg   | T2       | scan   | forte         | montant_ttc    | 6000000.00              | 6000.00         |         0.9 | regex     | False                | valeur_incorrecte   |
| regles     | F21.pdf   | T5       | natif  | aucune        | fournisseur    | Vanille Import Export   | Cabinet Rado SA |         0.5 | regex     | True                 | valeur_incorrecte   |
| regles     | F23.pdf   | T4       | natif  | aucune        | montant_ht     | 720000.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F23.pdf   | T4       | natif  | aucune        | tva            | 144000.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F23.pdf   | T4       | natif  | aucune        | montant_ttc    | 864000.00               | —               |         0   | regex     | True                 | present_non_extrait |
| regles     | F29.pdf   | T2       | natif  | aucune        | numero_facture | FAC-2026-112            | —               |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F01.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-101            | —               |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F02.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0034               | —               |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F05.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0055               | —               |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F06.pdf   | T4       | natif  | aucune        | tva            | 1446600.00              | 1466600.00      |         0.3 | llm       | True                 | valeur_incorrecte   |
| regles_llm | F06.pdf   | T4       | natif  | aucune        | montant_ttc    | 8679600.00              | 8669600.00      |         0.3 | llm       | True                 | valeur_incorrecte   |
| regles_llm | F09.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-109            | —               |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F18.jpg   | T2       | scan   | forte         | numero_facture | 2026/0146               | —               |         0   | regex     | False                | absent_du_texte     |
| regles_llm | F18.jpg   | T2       | scan   | forte         | montant_ttc    | 6000000.00              | 6000.00         |         0.9 | regex     | False                | valeur_incorrecte   |
| regles_llm | F29.pdf   | T2       | natif  | aucune        | numero_facture | FAC-2026-112            | —               |         0   | regex     | False                | absent_du_texte     |

## Causes des erreurs d'extraction

| mode       | champ          | cause               |   n |
|:-----------|:---------------|:--------------------|----:|
| regles     | fournisseur    | present_non_extrait |   4 |
| regles     | fournisseur    | valeur_incorrecte   |   1 |
| regles     | montant_ht     | present_non_extrait |   4 |
| regles     | montant_ttc    | present_non_extrait |   4 |
| regles     | montant_ttc    | valeur_incorrecte   |   1 |
| regles     | numero_facture | absent_du_texte     |   6 |
| regles     | tva            | present_non_extrait |   4 |
| regles_llm | montant_ttc    | valeur_incorrecte   |   2 |
| regles_llm | numero_facture | absent_du_texte     |   6 |
| regles_llm | tva            | valeur_incorrecte   |   1 |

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
| regles     |                        56.4 |                             3.8 |           14.8 |                        9 |                  507.6 |
| regles_llm |                        56.4 |                             4.9 |           11.6 |                        8 |                  451.2 |
