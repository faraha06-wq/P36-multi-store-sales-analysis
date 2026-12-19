# Système d'analyse des commandes et des ventes multi-magasins

## 1. Présentation du projet

Ce projet consiste à concevoir et à réaliser un système d'analyse des commandes et des ventes de plusieurs magasins.

L'application permet de centraliser les commandes, de stocker les données dans une base NoSQL Apache Cassandra, de les exploiter à travers une API REST développée avec FastAPI et de présenter les résultats dans un tableau de bord interactif avec Streamlit.

Le système utilise un jeu de données synthétiques comprenant **10 magasins et 5 000 commandes**.

## 2. Objectifs du projet

- Gérer les commandes de plusieurs magasins.
- Stocker les données dans Apache Cassandra.
- Consulter les commandes à travers une API REST.
- Analyser les ventes avec Python et Pandas.
- Visualiser les indicateurs et les résultats dans un tableau de bord.
- Exploiter les fonctionnalités spécifiques de Cassandra, notamment les clés de partition, les colonnes de clustering et la modélisation orientée requêtes.

## 3. Technologies utilisées

| Technologie | Rôle |
|---|---|
| Apache Cassandra | Stockage des données NoSQL |
| CQL | Création et interrogation des tables Cassandra |
| Python | Développement de l'application |
| FastAPI | API REST |
| Pandas | Traitement et analyse des données |
| Streamlit | Tableau de bord interactif |
| Pytest | Tests automatisés |
| Git et GitHub | Gestion et suivi du code source |
| Ubuntu / VirtualBox | Environnement de développement |

## 4. Architecture du projet

```text
P36/
│
├── backend/
│   ├── __init__.py
│   ├── db.py
│   ├── seed_data.py
│   ├── analytics.py
│   └── main.py
│
├── cql/
│   └── schema.cql
│
├── frontend/
│   └── app.py
│
├── scripts/
│   ├── __init__.py
│   ├── generate_orders.py
│   ├── populate_counters.py
│   └── test_one_order.py
│
├── tests/
│   └── __init__.py
│
├── .env.example
├── .gitignore
├── pytest.ini
└── requirements.txt
```

### Rôle des principaux fichiers

- `backend/db.py` : connexion à Cassandra et configuration de la session.
- `backend/seed_data.py` : données initiales du projet.
- `backend/analytics.py` : récupération et analyse des données avec Pandas.
- `backend/main.py` : développement des routes et des opérations de l'API FastAPI.
- `cql/schema.cql` : création du Keyspace, du type personnalisé et des tables Cassandra.
- `frontend/app.py` : interface du tableau de bord Streamlit.
- `scripts/generate_orders.py` : génération des commandes synthétiques.
- `scripts/populate_counters.py` : alimentation des compteurs journaliers.
- `scripts/test_one_order.py` : script d'insertion d'une commande de test.
- `tests/` : fichiers de tests automatisés.
- `requirements.txt` : liste des dépendances Python.
- `.env.example` : exemple de configuration des variables d'environnement.

## 5. Modélisation de la base de données

Le projet utilise le Keyspace `retail` dans Apache Cassandra.

Il contient quatre tables principales :

1. `stores` : informations sur les magasins.
2. `orders_by_store_day` : commandes organisées par magasin et par date.
3. `orders_by_id` : consultation des commandes par identifiant.
4. `sales_counters_by_store` : compteurs et indicateurs journaliers des ventes par magasin.

Un type personnalisé (`order_item`) est également utilisé pour représenter les articles d'une commande.

La modélisation repose sur une approche orientée requêtes, avec des clés de partition et des colonnes de clustering adaptées aux besoins de consultation et d'analyse.

## 6. Installation et configuration

### 6.1. Prérequis

Avant de lancer le projet, il faut disposer de :

- Python 3.10 ou une version compatible avec les dépendances du projet.
- Apache Cassandra installé et démarré.
- Git.
- Un environnement Linux ou Ubuntu.

### 6.2. Récupération du projet

```bash
git clone https://github.com/faraha06-wq/P36-multi-store-sales-analysis.git
cd P36-multi-store-sales-analysis
```

### 6.3. Création de l'environnement virtuel

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 6.4. Installation des dépendances

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 6.5. Configuration de Cassandra

Vérifier que le service Cassandra est démarré :

```bash
nodetool status
```

Le statut `UN` indique que le nœud est opérationnel.

Créer le fichier de configuration local à partir de l'exemple :

```bash
cp .env.example .env
```

Compléter les variables de configuration dans `.env` selon les paramètres de l'environnement Cassandra utilisé.

**Important :** le fichier `.env` contient la configuration locale et ne doit pas être publié sur GitHub.

## 7. Initialisation de la base de données

Exécuter le script CQL pour créer le Keyspace et les structures nécessaires :

```bash
cqlsh -f cql/schema.cql
```

Vérifier ensuite l'existence du Keyspace et des tables :

```sql
DESCRIBE KEYSPACES;
USE retail;
DESCRIBE TABLES;
```

## 8. Génération et préparation des données

Le projet utilise des données synthétiques pour simuler l'activité commerciale des différents magasins.

Le script de génération des commandes est disponible dans :

```text
scripts/generate_orders.py
```

Le script de préparation des compteurs journaliers est :

```text
scripts/populate_counters.py
```

Après la génération des commandes, les compteurs peuvent être alimentés avec :

```bash
python -m scripts.populate_counters
```

Le jeu de données utilisé dans la démonstration comprend 10 magasins et 5 000 commandes.

## 9. Lancement de l'application

### 9.1. Démarrer l'API FastAPI

Dans un premier terminal :

```bash
cd P36-multi-store-sales-analysis
source .venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

L'API est accessible à l'adresse :

http://localhost:8000

La documentation interactive Swagger est disponible ici :

http://localhost:8000/docs

### 9.2. Démarrer le tableau de bord Streamlit

Dans un deuxième terminal :

```bash
cd P36-multi-store-sales-analysis
source .venv/bin/activate
streamlit run frontend/app.py
```

Le tableau de bord est accessible à l'adresse :

http://localhost:8501

## 10. Fonctionnalités principales

L'application permet notamment de :

- Consulter les statistiques globales des ventes.
- Visualiser les ventes par magasin.
- Suivre l'évolution journalière des ventes.
- Analyser les commandes selon leur statut.
- Analyser les modes de paiement.
- Consulter et rechercher les commandes selon les filtres disponibles.
- Exploiter les données à travers l'API REST.
- Exporter les données lorsque cette fonctionnalité est disponible dans le tableau de bord.

## 11. Tests et validation

Le projet utilise Pytest pour exécuter les tests automatisés.

Pour lancer les tests :

```bash
python -m pytest -v
```

Lors de la dernière exécution enregistrée, le résultat était :

```text
14 passed, 3 warnings
```

Les tests permettent de vérifier les fonctionnalités couvertes par la suite de tests du projet.

## 12. Gestion du code source

Le code source est versionné avec Git et hébergé sur GitHub.

Dépôt du projet :

https://github.com/faraha06-wq/P36-multi-store-sales-analysis

Pour consulter l'état du dépôt :

```bash
git status
```

Pour consulter le dernier commit :

```bash
git log -1 --oneline
```

## 13. Conclusion

Ce projet met en pratique l'utilisation d'Apache Cassandra dans un système d'analyse des ventes multi-magasins. Il associe le stockage NoSQL, le développement d'une API REST, le traitement des données et leur visualisation dans une application interactive.
