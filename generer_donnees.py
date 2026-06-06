import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd


DEPARTEMENTS = [
    "Finance",
    "Ressources humaines",
    "TI",
    "Ventes",
    "Direction",
    "Production",
    "Support client",
]

CATEGORIES = [
    "Réseau",
    "Application inaccessible",
    "Base de données",
    "Accès utilisateur",
    "Performance",
    "Sécurité",
    "Matériel",
    "Courriel",
]

SERVICE_BLOQUE = ["oui", "non"]
RISQUE_SECURITE = ["oui", "non"]
IMPACT_FINANCIER = ["faible", "moyen", "élevé"]
SOLUTION_CONTOURNEMENT = ["oui", "non"]
PRIORITES_REFERENCE = ["Faible", "Moyenne", "Élevée", "Critique"]

COLUMNS = [
    "incident_id",
    "date_creation",
    "departement",
    "categorie",
    "nombre_utilisateurs_touches",
    "service_bloque",
    "risque_securite",
    "impact_financier",
    "solution_contournement",
    "anciennete_incident_h",
    "description",
    "priorite_reference",
]

DESCRIPTION_TEMPLATES = {
    "Réseau": "Perte de connectivité observée dans le département {departement}.",
    "Application inaccessible": "Application métier inaccessible pour le département {departement}.",
    "Base de données": "Lenteur ou indisponibilité de la base de données utilisée par {departement}.",
    "Accès utilisateur": "Problème d'authentification signalé par le département {departement}.",
    "Performance": "Dégradation notable des performances signalée par {departement}.",
    "Sécurité": "Alerte de sécurité détectée pour les actifs utilisés par {departement}.",
    "Matériel": "Équipement informatique défaillant dans le département {departement}.",
    "Courriel": "Service de messagerie perturbé pour le département {departement}.",
}


def choisir_risque_securite(categorie: str) -> str:
    if categorie == "Sécurité":
        return random.choices(RISQUE_SECURITE, weights=[0.8, 0.2], k=1)[0]
    return random.choices(RISQUE_SECURITE, weights=[0.2, 0.8], k=1)[0]


def choisir_service_bloque(categorie: str) -> str:
    if categorie in {"Application inaccessible", "Base de données", "Réseau", "Courriel"}:
        return random.choices(SERVICE_BLOQUE, weights=[0.55, 0.45], k=1)[0]
    return random.choices(SERVICE_BLOQUE, weights=[0.35, 0.65], k=1)[0]


def choisir_impact_financier(
    departement: str,
    nombre_utilisateurs_touches: int,
    service_bloque: str,
    risque_securite: str,
) -> str:
    score = 0
    if departement in {"Finance", "Direction", "Production"}:
        score += 1
    if nombre_utilisateurs_touches >= 20:
        score += 1
    if service_bloque == "oui":
        score += 1
    if risque_securite == "oui":
        score += 1

    if score >= 3:
        return random.choices(IMPACT_FINANCIER, weights=[0.1, 0.25, 0.65], k=1)[0]
    if score == 2:
        return random.choices(IMPACT_FINANCIER, weights=[0.2, 0.5, 0.3], k=1)[0]
    return random.choices(IMPACT_FINANCIER, weights=[0.55, 0.35, 0.1], k=1)[0]


def choisir_solution_contournement(service_bloque: str, categorie: str) -> str:
    if service_bloque == "oui" or categorie == "Sécurité":
        return random.choices(SOLUTION_CONTOURNEMENT, weights=[0.35, 0.65], k=1)[0]
    return random.choices(SOLUTION_CONTOURNEMENT, weights=[0.65, 0.35], k=1)[0]


def generer_description(
    categorie: str,
    departement: str,
    nombre_utilisateurs_touches: int,
    service_bloque: str,
    risque_securite: str,
) -> str:
    base = DESCRIPTION_TEMPLATES[categorie].format(departement=departement)

    if nombre_utilisateurs_touches == 1:
        impact = "Un seul utilisateur est touché."
    elif nombre_utilisateurs_touches < 10:
        impact = f"{nombre_utilisateurs_touches} utilisateurs rapportent le problème."
    else:
        impact = f"{nombre_utilisateurs_touches} utilisateurs sont touchés par l'incident."

    blocage = (
        "Le service concerné est actuellement bloqué."
        if service_bloque == "oui"
        else "Le service reste disponible de façon partielle."
    )
    securite = (
        "Un risque de sécurité a été signalé."
        if risque_securite == "oui"
        else "Aucun risque de sécurité immédiat n'a été identifié."
    )
    return f"{base} {impact} {blocage} {securite}"


def generer_incidents() -> pd.DataFrame:
    random.seed(42)
    now = datetime.now()
    incidents = []

    for index in range(1, 201):
        departement = random.choice(DEPARTEMENTS)
        categorie = random.choice(CATEGORIES)
        nombre_utilisateurs_touches = random.randint(1, 50)
        service_bloque = choisir_service_bloque(categorie)
        risque_securite = choisir_risque_securite(categorie)
        impact_financier = choisir_impact_financier(
            departement,
            nombre_utilisateurs_touches,
            service_bloque,
            risque_securite,
        )
        solution_contournement = choisir_solution_contournement(service_bloque, categorie)
        anciennete_incident_h = random.randint(1, 72)
        minutes_offset = random.randint(0, 59)
        date_creation = now - timedelta(hours=anciennete_incident_h, minutes=minutes_offset)
        description = generer_description(
            categorie,
            departement,
            nombre_utilisateurs_touches,
            service_bloque,
            risque_securite,
        )

        incidents.append(
            {
                "incident_id": f"INC-{index:04d}",
                "date_creation": date_creation.strftime("%Y-%m-%d %H:%M:%S"),
                "departement": departement,
                "categorie": categorie,
                "nombre_utilisateurs_touches": nombre_utilisateurs_touches,
                "service_bloque": service_bloque,
                "risque_securite": risque_securite,
                "impact_financier": impact_financier,
                "solution_contournement": solution_contournement,
                "anciennete_incident_h": anciennete_incident_h,
                "description": description,
                "priorite_reference": random.choice(PRIORITES_REFERENCE),
            }
        )

    return pd.DataFrame(incidents, columns=COLUMNS)


def main() -> None:
    df = generer_incidents()
    output_path = Path(__file__).resolve().parent / "incidents_ti_synthetiques.csv"
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Fichier généré : {output_path}")
    print(f"Nombre d'incidents : {len(df)}")


if __name__ == "__main__":
    main()
