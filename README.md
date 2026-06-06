# Système expert de priorisation des incidents informatiques

## 1. Présentation du projet

Ce projet implémente un système expert simple en Python pour prioriser des incidents informatiques fictifs. L'application génère 200 incidents synthétiques, applique un moteur de règles IF-THEN, calcule un score de priorité, affiche les résultats dans une interface Streamlit et propose une prévision statistique des incidents susceptibles de survenir prochainement.

## 2. Objectif de l’application

L'objectif est d'analyser des incidents TI à partir de faits décrits dans un fichier CSV, puis de produire :

- une priorité calculée ;
- un score numérique ;
- les règles déclenchées ;
- une explication textuelle en français.
- une prévision de futurs incidents probables basée sur les tendances historiques.

## 3. Structure du projet

```text
systeme-expert-incidents-ti/
├── app.py
├── generer_donnees.py
├── moteur_regles.py
├── incidents_ti_synthetiques.csv
├── requirements.txt
├── README.md
└── captures/
    ├── 01_tableau_principal.png
    ├── 02_graphiques.png
    └── 03_analyse_incident.png
```

## 4. Description des données

Le fichier `incidents_ti_synthetiques.csv` contient exactement 200 incidents avec les colonnes suivantes :

| Colonne | Description |
| --- | --- |
| `incident_id` | Identifiant unique au format `INC-0001` |
| `date_creation` | Date et heure de création de l'incident |
| `departement` | Département concerné |
| `categorie` | Catégorie de l'incident |
| `nombre_utilisateurs_touches` | Nombre d'utilisateurs impactés |
| `service_bloque` | `oui` ou `non` |
| `risque_securite` | `oui` ou `non` |
| `impact_financier` | `faible`, `moyen` ou `élevé` |
| `solution_contournement` | `oui` ou `non` |
| `anciennete_incident_h` | Ancienneté de l'incident en heures |
| `description` | Description textuelle de l'incident |
| `priorite_reference` | Priorité synthétique informative |

Valeurs autorisées :

- `departement` : Finance, Ressources humaines, TI, Ventes, Direction, Production, Support client
- `categorie` : Réseau, Application inaccessible, Base de données, Accès utilisateur, Performance, Sécurité, Matériel, Courriel
- `service_bloque` : oui, non
- `risque_securite` : oui, non
- `impact_financier` : faible, moyen, élevé
- `solution_contournement` : oui, non
- `priorite_reference` : Faible, Moyenne, Élevée, Critique

## 5. Règles utilisées

Le moteur applique exactement les 12 règles suivantes :

| Règle | Condition | Action |
| --- | --- | --- |
| R1 | `risque_securite = oui` | ajouter 50 points |
| R2 | `service_bloque = oui` | ajouter 30 points |
| R3 | `nombre_utilisateurs_touches >= 20` | ajouter 30 points |
| R4 | `nombre_utilisateurs_touches` entre 5 et 19 | ajouter 15 points |
| R5 | `impact_financier = élevé` | ajouter 25 points |
| R6 | `impact_financier = moyen` | ajouter 10 points |
| R7 | `solution_contournement = non` | ajouter 20 points |
| R8 | `anciennete_incident_h > 24` | ajouter 15 points |
| R9 | `solution_contournement = oui` | retirer 10 points |
| R10 | `nombre_utilisateurs_touches = 1` | retirer 10 points |
| R11 | `departement = Direction` et `service_bloque = oui` | ajouter 20 points |
| R12 | `categorie = Sécurité` | ajouter 30 points |

## 6. Méthode de calcul du score

Le moteur additionne ou retire des points selon les règles déclenchées. Si le score devient négatif, il est ramené à 0.

```python
if score < 0:
    score = 0
```

Conversion du score en priorité finale :

| Score final | Priorité finale |
| --- | --- |
| 0 à 20 | Faible |
| 21 à 45 | Moyenne |
| 46 à 75 | Élevée |
| 76 et plus | Critique |

## 7. Instructions d’installation

Créer un environnement virtuel :

```bash
python -m venv .venv
```

Activer l’environnement virtuel sous Windows :

```bash
.venv\Scripts\activate
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

## 8. Instructions d’exécution

Générer les données synthétiques :

```bash
python generer_donnees.py
```

Lancer l’application Streamlit :

```bash
streamlit run app.py
```

Dans l’interface :

- cliquer sur `Analyser les incidents` ;
- filtrer au besoin par département, catégorie ou priorité ;
- consulter la section `Prévision des incidents futurs` pour estimer les incidents probables sur 1 à 14 jours.

## 9. Exemple d’incident analysé

Incident de test utilisé dans `moteur_regles.py` :

- `departement = Finance`
- `categorie = Application inaccessible`
- `nombre_utilisateurs_touches = 38`
- `service_bloque = oui`
- `risque_securite = non`
- `impact_financier = élevé`
- `solution_contournement = non`
- `anciennete_incident_h = 2`

Règles attendues :

- `R2 : +30`
- `R3 : +30`
- `R5 : +25`
- `R7 : +20`

Résultat attendu :

- `Score : 105`
- `Priorité finale : Critique`

Explication attendue : l’incident est critique parce qu’il bloque un service, touche beaucoup d’utilisateurs, a un impact financier élevé et ne possède pas de solution de contournement.

## 10. Limites du système

- Le système repose sur des règles fixes.
- Il ne découvre pas automatiquement de nouveaux comportements.
- Il ne s’adapte pas seul aux nouvelles situations.
- Il peut devenir difficile à maintenir si le nombre de règles augmente fortement.
- La prévision des incidents futurs est une projection statistique basée sur les fréquences et tendances observées dans le jeu de données synthétique.
- Cette prévision n'est pas un modèle prédictif entraîné sur des incidents réels et doit être interprétée comme une aide à l'anticipation.
- Une approche Machine Learning pourrait être plus adaptée si beaucoup de données réelles étaient disponibles.
