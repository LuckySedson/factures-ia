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