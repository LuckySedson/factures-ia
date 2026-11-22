| mode       | fichier   | modele   | type   | degradation   | champ          | attendu                 | obtenu          |   confiance | methode   |
|:-----------|:----------|:---------|:-------|:--------------|:---------------|:------------------------|:----------------|------------:|:----------|
| regles     | F01.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-101            | —               |         0   | regex     |
| regles     | F02.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0034               | —               |         0   | regex     |
| regles     | F05.pdf   | T2       | natif  | aucune        | fournisseur    | Librairie Universitaire | —               |         0   | regex     |
| regles     | F05.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0055               | —               |         0   | regex     |
| regles     | F06.pdf   | T4       | natif  | aucune        | fournisseur    | Baobab Fournitures      | —               |         0   | regex     |
| regles     | F06.pdf   | T4       | natif  | aucune        | montant_ht     | 7233000.00              | —               |         0   | regex     |
| regles     | F06.pdf   | T4       | natif  | aucune        | tva            | 1446600.00              | —               |         0   | regex     |
| regles     | F06.pdf   | T4       | natif  | aucune        | montant_ttc    | 8679600.00              | —               |         0   | regex     |
| regles     | F09.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-109            | —               |         0   | regex     |
| regles     | F13.jpg   | T4       | scan   | moyenne       | montant_ht     | 640000.00               | —               |         0   | regex     |
| regles     | F13.jpg   | T4       | scan   | moyenne       | tva            | 128000.00               | —               |         0   | regex     |
| regles     | F13.jpg   | T4       | scan   | moyenne       | montant_ttc    | 768000.00               | —               |         0   | regex     |
| regles     | F17.pdf   | T4       | natif  | aucune        | fournisseur    | Librairie Universitaire | —               |         0   | regex     |
| regles     | F17.pdf   | T4       | natif  | aucune        | montant_ht     | 2994000.00              | —               |         0   | regex     |
| regles     | F17.pdf   | T4       | natif  | aucune        | tva            | 598800.00               | —               |         0   | regex     |
| regles     | F17.pdf   | T4       | natif  | aucune        | montant_ttc    | 3592800.00              | —               |         0   | regex     |
| regles     | F18.jpg   | T2       | scan   | forte         | fournisseur    | Baobab Fournitures      | —               |         0   | regex     |
| regles     | F18.jpg   | T2       | scan   | forte         | numero_facture | 2026/0146               | —               |         0   | regex     |
| regles     | F18.jpg   | T2       | scan   | forte         | montant_ttc    | 6000000.00              | 6000.00         |         0.9 | regex     |
| regles     | F21.pdf   | T5       | natif  | aucune        | fournisseur    | Vanille Import Export   | Cabinet Rado SA |         0.5 | regex     |
| regles     | F23.pdf   | T4       | natif  | aucune        | montant_ht     | 720000.00               | —               |         0   | regex     |
| regles     | F23.pdf   | T4       | natif  | aucune        | tva            | 144000.00               | —               |         0   | regex     |
| regles     | F23.pdf   | T4       | natif  | aucune        | montant_ttc    | 864000.00               | —               |         0   | regex     |
| regles     | F29.pdf   | T2       | natif  | aucune        | numero_facture | FAC-2026-112            | —               |         0   | regex     |
| regles_llm | F01.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-101            | —               |         0   | regex     |
| regles_llm | F02.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0034               | —               |         0   | regex     |
| regles_llm | F05.pdf   | T2       | natif  | aucune        | numero_facture | 2026/0055               | —               |         0   | regex     |
| regles_llm | F06.pdf   | T4       | natif  | aucune        | tva            | 1446600.00              | 1466600.00      |         0.3 | llm       |
| regles_llm | F06.pdf   | T4       | natif  | aucune        | montant_ttc    | 8679600.00              | 8669600.00      |         0.3 | llm       |
| regles_llm | F09.pdf   | T1       | natif  | aucune        | numero_facture | FAC-2026-109            | —               |         0   | regex     |
| regles_llm | F18.jpg   | T2       | scan   | forte         | numero_facture | 2026/0146               | —               |         0   | regex     |
| regles_llm | F18.jpg   | T2       | scan   | forte         | montant_ttc    | 6000000.00              | 6000.00         |         0.9 | regex     |
| regles_llm | F29.pdf   | T2       | natif  | aucune        | numero_facture | FAC-2026-112            | —               |         0   | regex     |