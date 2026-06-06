from typing import Any


def joindre_en_francais(elements: list[str]) -> str:
    if not elements:
        return ""
    if len(elements) == 1:
        return elements[0]
    if len(elements) == 2:
        return f"{elements[0]} et {elements[1]}"
    return f"{', '.join(elements[:-1])} et {elements[-1]}"


def determiner_priorite(score: int) -> str:
    if score <= 20:
        return "Faible"
    if score <= 45:
        return "Moyenne"
    if score <= 75:
        return "Élevée"
    return "Critique"


def analyser_incident(incident: Any):
    score = 0
    regles_declenchees: list[str] = []
    facteurs_principaux: list[str] = []
    facteurs_attenuants: list[str] = []

    departement = str(incident.get("departement", "")).strip()
    categorie = str(incident.get("categorie", "")).strip()
    service_bloque = str(incident.get("service_bloque", "")).strip().lower()
    risque_securite = str(incident.get("risque_securite", "")).strip().lower()
    impact_financier = str(incident.get("impact_financier", "")).strip().lower()
    solution_contournement = str(incident.get("solution_contournement", "")).strip().lower()
    nombre_utilisateurs_touches = int(incident.get("nombre_utilisateurs_touches", 0))
    anciennete_incident_h = int(incident.get("anciennete_incident_h", 0))

    if risque_securite == "oui":
        score += 50
        regles_declenchees.append("R1: risque de sécurité -> +50")
        facteurs_principaux.append("présente un risque de sécurité")

    if service_bloque == "oui":
        score += 30
        regles_declenchees.append("R2: service bloqué -> +30")
        facteurs_principaux.append("bloque un service")

    if nombre_utilisateurs_touches >= 20:
        score += 30
        regles_declenchees.append("R3: 20 utilisateurs ou plus touchés -> +30")
        facteurs_principaux.append("touche un grand nombre d'utilisateurs")
    elif 5 <= nombre_utilisateurs_touches <= 19:
        score += 15
        regles_declenchees.append("R4: entre 5 et 19 utilisateurs touchés -> +15")
        facteurs_principaux.append("affecte plusieurs utilisateurs")

    if impact_financier == "élevé":
        score += 25
        regles_declenchees.append("R5: impact financier élevé -> +25")
        facteurs_principaux.append("a un impact financier élevé")
    elif impact_financier == "moyen":
        score += 10
        regles_declenchees.append("R6: impact financier moyen -> +10")
        facteurs_principaux.append("a un impact financier moyen")

    if solution_contournement == "non":
        score += 20
        regles_declenchees.append("R7: absence de solution de contournement -> +20")
        facteurs_principaux.append("ne dispose d'aucune solution de contournement")

    if anciennete_incident_h > 24:
        score += 15
        regles_declenchees.append("R8: incident ouvert depuis plus de 24 h -> +15")
        facteurs_principaux.append("reste ouvert depuis plus de 24 heures")

    if solution_contournement == "oui":
        score -= 10
        regles_declenchees.append("R9: solution de contournement disponible -> -10")
        facteurs_attenuants.append("une solution de contournement réduit la criticité")

    if nombre_utilisateurs_touches == 1:
        score -= 10
        regles_declenchees.append("R10: un seul utilisateur touché -> -10")
        facteurs_attenuants.append("un seul utilisateur est touché")

    if departement == "Direction" and service_bloque == "oui":
        score += 20
        regles_declenchees.append("R11: Direction avec service bloqué -> +20")
        facteurs_principaux.append("impacte la Direction avec un service bloqué")

    if categorie == "Sécurité":
        score += 30
        regles_declenchees.append("R12: catégorie Sécurité -> +30")
        facteurs_principaux.append("relève d'un incident de sécurité")

    if score < 0:
        score = 0

    priorite_finale = determiner_priorite(score)

    if facteurs_principaux:
        explication = (
            f"L'incident est classé {priorite_finale} car il "
            f"{joindre_en_francais(facteurs_principaux)}."
        )
    else:
        explication = (
            f"L'incident est classé {priorite_finale} car les indicateurs observés "
            "restent limités."
        )

    if facteurs_attenuants:
        explication += (
            f" Des éléments atténuants sont aussi présents : "
            f"{joindre_en_francais(facteurs_attenuants)}."
        )

    explication += f" Score final : {score}."

    return priorite_finale, score, regles_declenchees, explication


if __name__ == "__main__":
    incident_test = {
        "departement": "Finance",
        "categorie": "Application inaccessible",
        "nombre_utilisateurs_touches": 38,
        "service_bloque": "oui",
        "risque_securite": "non",
        "impact_financier": "élevé",
        "solution_contournement": "non",
        "anciennete_incident_h": 2,
    }

    priorite, score_total, regles, explication_detaillee = analyser_incident(incident_test)

    print("Incident de test")
    print(f"Score : {score_total}")
    print(f"Priorité : {priorite}")
    print("Règles déclenchées :")
    for regle in regles:
        print(f"- {regle}")
    print(f"Explication : {explication_detaillee}")
