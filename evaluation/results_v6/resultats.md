# Résultats de l'évaluation

## Précision d'extraction par champ

| mode       | champ          |   N |   TP |   FP |   FN |   TN | précision   | rappel   | F1     | exactitude   |
|:-----------|:---------------|----:|-----:|-----:|-----:|-----:|:------------|:---------|:-------|:-------------|
| regles     | fournisseur    |  27 |   24 |    0 |    3 |    0 | 100.0%      | 88.9%    | 94.1%  | 88.9%        |
| regles     | numero_facture |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | date_facture   |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | montant_ht     |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | tva            |  27 |   26 |    0 |    0 |    1 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles     | montant_ttc    |  27 |   26 |    1 |    1 |    0 | 96.3%       | 96.3%    | 96.3%  | 96.3%        |
| regles     | Global         | 162 |  157 |    1 |    4 |    1 | 99.4%       | 97.5%    | 98.4%  | 97.5%        |
| regles_llm | fournisseur    |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | numero_facture |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | date_facture   |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | montant_ht     |  27 |   27 |    0 |    0 |    0 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | tva            |  27 |   26 |    0 |    0 |    1 | 100.0%      | 100.0%   | 100.0% | 100.0%       |
| regles_llm | montant_ttc    |  27 |   26 |    1 |    1 |    0 | 96.3%       | 96.3%    | 96.3%  | 96.3%        |
| regles_llm | Global         | 162 |  160 |    1 |    1 |    1 | 99.4%       | 99.4%    | 99.4%  | 99.4%        |

## Exactitude selon le type de document, le modèle et la dégradation

| mode       | critère     | groupe   |   champs_corrects |   champs_total | exactitude   |
|:-----------|:------------|:---------|------------------:|---------------:|:-------------|
| regles     | type        | natif    |               118 |            120 | 98.3%        |
| regles     | type        | scan     |                40 |             42 | 95.2%        |
| regles     | modele      | T1       |                42 |             42 | 100.0%       |
| regles     | modele      | T2       |                33 |             36 | 91.7%        |
| regles     | modele      | T3       |                30 |             30 | 100.0%       |
| regles     | modele      | T4       |                24 |             24 | 100.0%       |
| regles     | modele      | T5       |                29 |             30 | 96.7%        |
| regles     | degradation | aucune   |               118 |            120 | 98.3%        |
| regles     | degradation | forte    |                 4 |              6 | 66.7%        |
| regles     | degradation | legere   |                18 |             18 | 100.0%       |
| regles     | degradation | moyenne  |                18 |             18 | 100.0%       |
| regles_llm | type        | natif    |               120 |            120 | 100.0%       |
| regles_llm | type        | scan     |                41 |             42 | 97.6%        |
| regles_llm | modele      | T1       |                42 |             42 | 100.0%       |
| regles_llm | modele      | T2       |                35 |             36 | 97.2%        |
| regles_llm | modele      | T3       |                30 |             30 | 100.0%       |
| regles_llm | modele      | T4       |                24 |             24 | 100.0%       |
| regles_llm | modele      | T5       |                30 |             30 | 100.0%       |
| regles_llm | degradation | aucune   |               120 |            120 | 100.0%       |
| regles_llm | degradation | forte    |                 5 |              6 | 83.3%        |
| regles_llm | degradation | legere   |                18 |             18 | 100.0%       |
| regles_llm | degradation | moyenne  |                18 |             18 | 100.0%       |

## Détection des doublons

| mode       |   exacts_attendus |   exacts_detectes | taux_exact   |   metier_attendus |   metier_detectes | taux_metier   |   faux_positifs | précision   | rappel   |
|:-----------|------------------:|------------------:|:-------------|------------------:|------------------:|:--------------|----------------:|:------------|:---------|
| regles     |                 3 |                 3 | 100.0%       |                 3 |                 2 | 66.7%         |               0 | 100.0%      | 83.3%    |
| regles_llm |                 3 |                 3 | 100.0%       |                 3 |                 3 | 100.0%        |               0 | 100.0%      | 100.0%   |

## Répartition des statuts

| mode       |   validee_auto |   a_verifier |   doublon_exact |   doublon_suspect |
|:-----------|---------------:|-------------:|----------------:|------------------:|
| regles     |             14 |           11 |               3 |                 2 |
| regles_llm |             19 |            5 |               3 |                 3 |

## Statut attendu et statut obtenu

| mode       | attendu         | obtenu          |   n |
|:-----------|:----------------|:----------------|----:|
| regles     | a_verifier      | a_verifier      |   3 |
| regles     | doublon_exact   | doublon_exact   |   3 |
| regles     | doublon_suspect | doublon_suspect |   2 |
| regles     | doublon_suspect | validee_auto    |   1 |
| regles     | validee_auto    | a_verifier      |   8 |
| regles     | validee_auto    | validee_auto    |  13 |
| regles_llm | a_verifier      | a_verifier      |   3 |
| regles_llm | doublon_exact   | doublon_exact   |   3 |
| regles_llm | doublon_suspect | doublon_suspect |   3 |
| regles_llm | validee_auto    | a_verifier      |   2 |
| regles_llm | validee_auto    | validee_auto    |  19 |

## Qualité des décisions automatiques

| mode       |   total |   auto_validees |   faux_auto | taux_automatisation   | taux_faux_auto   |   revues_inutiles |   revues_sans_erreur |   revues_avec_erreur |   anomalies_attendues |   anomalies_detectees | taux_detection_anomalies   |
|:-----------|--------:|----------------:|------------:|:----------------------|:-----------------|------------------:|---------------------:|---------------------:|----------------------:|----------------------:|:---------------------------|
| regles     |      30 |              14 |           1 | 46.7%                 | 7.1%             |                 8 |                    6 |                    2 |                     9 |                     8 | 88.9%                      |
| regles_llm |      30 |              19 |           0 | 63.3%                 | 0.0%             |                 2 |                    1 |                    1 |                     9 |                     9 | 100.0%                     |

## Calibrage du seuil de validation automatique

| mode       |   seuil |   auto_validees |   faux_auto | taux_automatisation   | taux_faux_auto   |
|:-----------|--------:|----------------:|------------:|:----------------------|:-----------------|
| regles     |    0.5  |              20 |           1 | 66.7%                 | 5.0%             |
| regles     |    0.6  |              14 |           1 | 46.7%                 | 7.1%             |
| regles     |    0.7  |              14 |           1 | 46.7%                 | 7.1%             |
| regles     |    0.75 |              14 |           1 | 46.7%                 | 7.1%             |
| regles     |    0.8  |              14 |           1 | 46.7%                 | 7.1%             |
| regles     |    0.85 |              14 |           1 | 46.7%                 | 7.1%             |
| regles     |    0.9  |              14 |           1 | 46.7%                 | 7.1%             |
| regles_llm |    0.5  |              20 |           0 | 66.7%                 | 0.0%             |
| regles_llm |    0.6  |              20 |           0 | 66.7%                 | 0.0%             |
| regles_llm |    0.7  |              20 |           0 | 66.7%                 | 0.0%             |
| regles_llm |    0.75 |              20 |           0 | 66.7%                 | 0.0%             |
| regles_llm |    0.8  |              19 |           0 | 63.3%                 | 0.0%             |
| regles_llm |    0.85 |              19 |           0 | 63.3%                 | 0.0%             |
| regles_llm |    0.9  |              19 |           0 | 63.3%                 | 0.0%             |

## Temps de traitement automatisé

| mode       |   n |   moyenne_ms |   mediane_ms |   p90_ms |   reception_ms |   ocr_ms |   extraction_ms |   controles_ms |
|:-----------|----:|-------------:|-------------:|---------:|---------------:|---------:|----------------:|---------------:|
| regles     |  27 |         1724 |           10 |     7640 |              4 |     1718 |               0 |              3 |
| regles_llm |  27 |         2457 |         1637 |     8298 |              4 |     1718 |             731 |              4 |

## Erreurs d'extraction détaillées

| mode       | fichier   | modele   | type   | degradation   | champ       | attendu                 | obtenu   |   confiance | methode   | attendu_dans_texte   | cause               |
|:-----------|:----------|:---------|:-------|:--------------|:------------|:------------------------|:---------|------------:|:----------|:---------------------|:--------------------|
| regles     | F05.pdf   | T2       | natif  | aucune        | fournisseur | Librairie Universitaire | —        |         0   | regex     | True                 | present_non_extrait |
| regles     | F18.jpg   | T2       | scan   | forte         | fournisseur | Baobab Fournitures      | —        |         0   | regex     | True                 | present_non_extrait |
| regles     | F18.jpg   | T2       | scan   | forte         | montant_ttc | 6000000.00              | 6000.00  |         0.9 | regex     | False                | valeur_incorrecte   |
| regles     | F21.pdf   | T5       | natif  | aucune        | fournisseur | Vanille Import Export   | —        |         0   | regex     | True                 | present_non_extrait |
| regles_llm | F18.jpg   | T2       | scan   | forte         | montant_ttc | 6000000.00              | 6000.00  |         0.9 | regex     | False                | valeur_incorrecte   |

## Causes des erreurs d'extraction

| mode       | champ       | cause               |   n |
|:-----------|:------------|:--------------------|----:|
| regles     | fournisseur | present_non_extrait |   3 |
| regles     | montant_ttc | valeur_incorrecte   |   1 |
| regles_llm | montant_ttc | valeur_incorrecte   |   1 |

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
| regles     |                        56.4 |                             1.7 |           32.7 |                       14 |                  789.6 |
| regles_llm |                        56.4 |                             2.5 |           23   |                       19 |                 1071.6 |
