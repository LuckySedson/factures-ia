# Factures IA

Traitement intelligent des factures fournisseurs : OCR, extraction par règles et par LLM local,
contrôles métier, workflow n8n et interface de validation. Mini-projet de Master 1 Informatique
(projet n°2). Tout fonctionne en local, sans service payant.

## Sommaire

1. [Fonctionnement](#1-fonctionnement)
2. [Résultats](#2-résultats)
3. [Prérequis](#3-prérequis)
4. [Installation pas à pas](#4-installation-pas-à-pas)
5. [Configuration de n8n](#5-configuration-de-n8n)
6. [Lancer l'application](#6-lancer-lapplication)
7. [Premier essai : la démonstration](#7-premier-essai--la-démonstration)
8. [Utilisation](#8-utilisation)
9. [Évaluation reproductible](#9-évaluation-reproductible)
10. [Commandes utiles](#10-commandes-utiles)
11. [Dépannage](#11-dépannage)
12. [Structure, choix techniques, limites](#12-structure-choix-techniques-limites)

## 1. Fonctionnement

Le dépôt d'une facture (PDF ou image) dans le dossier `inbox/` déclenche son traitement :

1. **Réception** : contrôle du vrai type de fichier, empreinte SHA-256, détection du doublon exact.
2. **OCR** : lecture directe de la couche texte des PDF natifs ; Docling pour les scans et les images.
3. **Extraction** des six champs (fournisseur, numéro, date, montants HT, TVA et TTC) par règles,
   avec repli sur un LLM local (Ollama) dont les valeurs sont vérifiées dans le texte.
4. **Contrôles métier** : champs manquants, HT + TVA = TTC, niveau de confiance, doublons métier.
5. **Statut** : `validee_auto`, `a_verifier` ou `doublon_suspect`.
6. **Validation humaine** des cas incertains dans l'interface Streamlit (correction, validation, rejet).
   La décision passe par un webhook n8n.
7. **Archivage** du fichier dans `processed/`, `doublons/` ou `errors/`.


| Statut | Signification |
| `en_attente` | Reçue, pas encore traitée |
| `validee_auto` | Tous les champs présents, cohérents et fiables : aucune intervention humaine |
| `a_verifier` | Au moins une anomalie : champ manquant, totaux incohérents ou confiance insuffisante |
| `doublon_suspect` | Même fournisseur et même numéro (ou même montant et même date) qu'une facture antérieure |
| `validee_manuelle` | Validée par un opérateur dans l'interface |
| `rejetee` | Rejetée par un opérateur |

## 2. Résultats

Évaluation sur 30 factures fictives (5 modèles de présentation, 7 scans, 6 doublons). Tableaux complets :
`evaluation/results_final/resultats.md`.


| Indicateur | Règles seules | Règles + LLM |
| Exactitude globale des champs | XX % | XX % |
| Factures auto-validées (sur 30) | XX, dont X erronée | XX, dont X erronée |
| Temps moyen automatisé par facture | ... s | ... s |
| Temps moyen de saisie manuelle | ... s | |

## 3. Prérequis

| Outil | Où le trouver | Vérification |
| Windows 11 (64 bits), virtualisation activée dans le BIOS |
| Visual Studio Code |
| Github | `git --version` |
| Python 3.12 |
| WSL2 | PowerShell administrateur : `wsl --install`, puis | `wsl --status` |
| Docker Desktop.exe (moteur WSL2) | https://www.docker.com | `docker --version` et `docker compose version` |
| Ollama.exe | https://ollama.com | `ollama --version` |

Quelques configuration necessaire :
- Une carte graphique NVIDIA (pilote à jour) accélère Ollama. Sans GPU, le LLM tourne sur le processeur :
  c'est plus lent mais fonctionnel.
- Ressources conseillées : 8 Go de mémoire vive, 15 Go d'espace disque.
- Une connexion Internet est nécessaire au premier lancement (images Docker, dépendances Python dont
  PyTorch, modèles Docling, modèle Ollama : plusieurs Go au total).
- Facultatif : pgAdmin pour explorer la base.

## 4. Installation pas à pas

Toutes les commandes se lancent dans PowerShell, à la racine du projet.

### 4.1 Récupérer le projet

```powershell
git clone <url-du-depot>
cd <dossier-du-depot>
```

### 4.2 Environnement Python

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
python --version
```

### 4.3 Dépendances Python

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5 à 15 minutes (PyTorch et Docling sont volumineux).

### 4.4 Configuration

```powershell
Copy-Item .env.example .env
```

Ouvrir `.env` et remplacer `FACTURES_POSTGRES_PASSWORD=changeme` par un mot de passe simple

| Variable | Rôle |
| `FACTURES_POSTGRES_*` | Accès à la base PostgreSQL (port local 5434) |
| `FACTURES_STORAGE_DIR`, `FACTURES_INBOX_DIR` | Dossier des documents reçus, dossier surveillé |
| `FACTURES_MAX_UPLOAD_MB` | Taille maximale d'un fichier |
| `FACTURES_OCR_MODE` | `hybride` (texte natif des PDF, Docling pour les scans) ou `docling` |
| `FACTURES_OLLAMA_MODEL`, `FACTURES_LLM_ENABLED` | Modèle du repli LLM, activation |
| `FACTURES_VALIDATION_THRESHOLD` | Seuil de confiance de la validation automatique |
| `FACTURES_AMOUNT_TOLERANCE` | Écart toléré entre HT + TVA et TTC (en Ar) |
| `FACTURES_N8N_WEBHOOK_URL`, `FACTURES_VALIDATION_VIA_N8N` | Webhook de validation ; `false` pour valider sans n8n |

Le fichier `.env` est personnel et n'est jamais versionné.

### 4.5 Démarrer PostgreSQL et n8n

Lancer Docker Desktop et attendre qu'il soit prêt, puis :

```powershell
docker compose up -d
docker compose ps
```

Le premier démarrage télécharge les images. 
Attendre que `factures-postgres` soit `healthy` et
`factures-n8n` `running`. Le schéma de la base (`sql/schema.sql`) est créé automatiquement.

### 4.6 Télécharger le modèle de langage

Ollama.exe doit tourner (icône dans la barre des tâches) :

```powershell
ollama pull llama3.2:3b
ollama list
```

## 5. Configuration de n8n

À faire une seule fois.

1. Ouvrir http://localhost:5678 et créer le compte propriétaire (compte local).
2. Importer les deux workflows : menu « ... » d'un workflow (ou « Create workflow », puis « ... »),
   **Import from File**, puis choisir successivement :
   - `n8n/workflow_factures.json` (réception, OCR, extraction, contrôles, archivage)
   - `n8n/workflow_validation.json` (validation manuelle)
3. **Activer** (« Publish » ou interrupteur « Active ») les deux workflows.
4. Vérifier : http://localhost:5678/healthz répond `{"status":"ok"}`.


## 6. Lancer l'application

Quatre éléments doivent tourner : Docker Desktop (PostgreSQL et n8n), Ollama, l'API et l'interface.
Dans 3 terminaux (venv activé à chaque fois) :

```powershell (lancer le serveur docker si eteint)
docker compose start
```

```powershell (lancer l'api)
uvicorn app.main:app --reload --reload-dir app --port 8000
```

```powershell (lancer l'interface)
streamlit run ui/streamlit_app.py
```

| Service | Adresse |
| Interface de validation | http://localhost:8501 |
| API (documentation interactive) | http://127.0.0.1:8000/docs |
| n8n | http://localhost:5678 |
| PostgreSQL | localhost, port 5434 (pgAdmin : base `factures_db`, utilisateur `factures_user`) |
| Ollama | http://localhost:11434 |

Le premier traitement d'un scan est plus long : Docling charge ses modèles (téléchargés une seule fois).

## 7. Premier essai : la démonstration

Base propre, puis dépôt de six factures choisies (clean, scan, totaux incohérents, doublon exact,
doublon métier), avec une pause entre chaque :

```powershell
powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1
python -m evaluation.demo --delay 20
```

## 8. Utilisation

- Déposer des PDF ou des images dans `inbox/`, ou via la page **Déposer** de l'interface.
- Les factures `a_verifier` et `doublon_suspect` apparaissent dans **À traiter** : l'écran de revue montre
  le document à gauche, le texte OCR, les champs avec leur niveau de confiance et les contrôles en direct.
- **Historique** : toutes les factures, filtres, recherche, export CSV.

## 9. Évaluation reproductible

Prérequis : base vide (script de remise à zéro), Ollama démarré.

```powershell
python -m evaluation.generate_dataset --out data/factures_fictives
python -m evaluation.run_benchmark --out evaluation/results_final
python -m evaluation.measure_manual --operateur <prénom> --nombre 10
python -m evaluation.compare --etape v1-initial=evaluation/results_v1 --etape v6-hybride=evaluation/results_v6 --etape final=evaluation/results_final
```

## 10. Commandes utiles

| Action | Commande |
| Voir l'état des conteneurs | `docker compose ps` |
| Arrêter sans supprimer | `docker compose stop` |
| Redémarrer | `docker compose start` |
| Supprimer les conteneurs (données conservées) | `docker compose down` |
| Voir les journaux de n8n | `docker compose logs n8n --tail 50` |
| Console SQL | `docker compose exec postgres psql -U factures_user -d factures_db` |
| Modèles Ollama installés / chargés | `ollama list` / `ollama ps` |
| Tests, y compris Docling et Ollama réels | `pytest -v` / `pytest -m slow -v` |
| Remise à zéro de la démonstration | `powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1` |
| Vider la base | `docker compose exec postgres psql -U factures_user -d factures_db -c "DELETE FROM logs_traitement; DELETE FROM documents; DELETE FROM fournisseurs;"` |
| Remettre tout a 0 | `powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1` |
sinon
| `Get-ChildItem -Path .\inbox -File | Remove-Item -Force` |

Attention : `docker compose down -v` supprime aussi les volumes, donc la base **et** le compte n8n.

## 11. Dépannage

| Symptôme | Cause probable | Solution |
| `Activate.ps1 ... n'est pas signé` | Politique d'exécution PowerShell | `Set-ExecutionPolicy RemoteSigned -Scope Process` puis réactiver |
| `docker compose` : « cannot connect to the Docker daemon » | Docker Desktop ou WSL2 non démarré | Lancer Docker Desktop, attendre qu'il soit prêt |
| Port déjà utilisé (5434, 5678, 8000, 8501) | Un autre programme l'occupe | L'arrêter, ou changer le port (`FACTURES_POSTGRES_PORT` pour PostgreSQL ; `--port` pour Uvicorn) |
| `password authentication failed` | Mot de passe modifié après la première création de la base | Remettre l'ancien mot de passe, ou supprimer seulement le volume : `docker compose stop postgres`, `docker compose rm -f postgres`, `docker volume rm factures-ia_pgdata`, `docker compose up -d` |
| `PoolTimeout` au démarrage de l'API | PostgreSQL arrêté ou pas prêt | `docker compose ps`, attendre `healthy` |
| `localhost` très lent ou refusé | Résolution IPv6 sous Windows | Mettre `FACTURES_POSTGRES_HOST=127.0.0.1` |
| `ModuleNotFoundError: No module named 'app'` | Commande lancée hors de la racine du projet | `cd` à la racine |
| Le diagnostic signale Ollama ou le modèle | Ollama arrêté, modèle absent | Lancer Ollama, `ollama pull llama3.2:3b` |
| Premier scan très lent | Téléchargement des modèles Docling | Normal, une seule fois |
| Le nœud de surveillance de dossier est introuvable dans n8n | Conteneur créé avant l'ajout de `NODES_EXCLUDE` | `docker compose up -d` puis recharger la page |
| Un fichier déposé n'est pas détecté | Polling désactivé | Nœud de surveillance, Options : activer « Use Polling » ; vérifier que le workflow est actif |
| n8n : `ECONNREFUSED` vers l'API | API arrêtée | Lancer Uvicorn ; si besoin, `--host 0.0.0.0` et autoriser Python dans le pare-feu (réseaux privés uniquement) |
| Validation : « webhook not registered » | Workflow de validation non activé | L'activer dans n8n (ou `FACTURES_VALIDATION_VIA_N8N=false`) |
| Le benchmark refuse de démarrer (« base non vide ») | Données de démonstration présentes | Lancer `scripts\reset_demo.ps1` |
| Streamlit : « Base de données injoignable » | PostgreSQL arrêté | `docker compose start` |

## 12. Structure, choix techniques, limites

```
app/          API FastAPI : config, db (repositories), services, api (routes), diagnostic
ui/           interface Streamlit (pages dans ui/app_pages)
n8n/          workflows exportés en JSON
sql/          schéma PostgreSQL
tests/        tests pytest
data/         factures de test et jeu d'évaluation (data/factures_fictives)
evaluation/   génération du jeu, benchmark, métriques, comparaison, résultats
scripts/      remise à zéro de la démonstration
inbox/ processed/ doublons/ errors/ storage/   dossiers de travail (non versionnés)
```

Choix techniques :

- Architecture en couches (routes, services, dépôts) ; SQL écrit à la main (psycopg 3).
- Variables d'environnement préfixées `FACTURES_` pour éviter les conflits avec d'autres projets.
- OCR hybride : le texte natif des PDF est lu directement (exact et instantané) ; Docling traite les scans.
  Ce choix vient de l'analyse d'erreurs (Docling omettait parfois le haut de page de PDF simples).
- Le LLM ne valide jamais seul : ses valeurs sont contrôlées dans le texte et plafonnées en confiance,
  sauf accord avec les règles.