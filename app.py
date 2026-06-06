from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from moteur_regles import analyser_incident


CSV_PATH = Path(__file__).resolve().parent / "incidents_ti_synthetiques.csv"
PRIORITY_ORDER = ["Faible", "Moyenne", "Élevée", "Critique"]
DISPLAY_COLUMNS = [
    "incident_id",
    "departement",
    "categorie",
    "nombre_utilisateurs_touches",
    "service_bloque",
    "risque_securite",
    "impact_financier",
    "solution_contournement",
    "score_calcule",
    "priorite_calculee",
    "regles_declenchees",
    "explication",
]
FORECAST_COLUMNS = [
    "incident_id",
    "date_creation",
    "departement",
    "categorie",
    "nombre_utilisateurs_touches",
    "impact_financier",
    "score_calcule",
    "priorite_calculee",
    "probabilite_estimee",
    "explication",
]


@st.cache_data
def charger_incidents() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)


def analyser_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    lignes_analysees = []

    for _, incident in df.iterrows():
        priorite_finale, score, regles_declenchees, explication = analyser_incident(incident)
        ligne = incident.to_dict()
        ligne["score_calcule"] = score
        ligne["priorite_calculee"] = priorite_finale
        ligne["regles_declenchees"] = " | ".join(regles_declenchees) if regles_declenchees else "Aucune"
        ligne["explication"] = explication
        lignes_analysees.append(ligne)

    return pd.DataFrame(lignes_analysees)


def valeur_la_plus_probable(serie: pd.Series) -> str:
    modes = serie.mode(dropna=True)
    if not modes.empty:
        return str(modes.iloc[0])
    return str(serie.iloc[0])


def filtrer_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    col1, col2, col3 = st.columns(3)

    with col1:
        departement = st.selectbox(
            "Filtrer par département",
            ["Tous"] + sorted(df["departement"].unique().tolist()),
        )
    with col2:
        categorie = st.selectbox(
            "Filtrer par catégorie",
            ["Tous"] + sorted(df["categorie"].unique().tolist()),
        )
    with col3:
        priorite = st.selectbox(
            "Filtrer par priorité calculée",
            ["Tous"] + PRIORITY_ORDER,
        )

    resultat = df.copy()
    if departement != "Tous":
        resultat = resultat[resultat["departement"] == departement]
    if categorie != "Tous":
        resultat = resultat[resultat["categorie"] == categorie]
    if priorite != "Tous":
        resultat = resultat[resultat["priorite_calculee"] == priorite]

    return resultat


def repartir_allocation(proportions: pd.Series, total: int) -> pd.Series:
    if total <= 0 or proportions.empty:
        return pd.Series(dtype=int)

    brute = proportions * total
    allocation = brute.astype(int)
    reste = total - int(allocation.sum())

    if reste > 0:
        decimales = (brute - allocation).sort_values(ascending=False)
        for index in decimales.index[:reste]:
            allocation.loc[index] += 1

    return allocation.astype(int)


def prevoir_incidents(df: pd.DataFrame, horizon_jours: int) -> tuple[pd.DataFrame, dict]:
    historique = df.copy()
    historique["date_creation"] = pd.to_datetime(historique["date_creation"])
    historique["jour_incident"] = historique["date_creation"].dt.floor("D")

    jours_ordonnes = sorted(historique["jour_incident"].unique())
    poids_jours = {jour: index + 1 for index, jour in enumerate(jours_ordonnes)}
    historique["poids_recence"] = historique["jour_incident"].map(poids_jours)

    incidents_par_jour = historique.groupby("jour_incident").size().sort_index()
    poids_series = pd.Series(
        range(1, len(incidents_par_jour) + 1),
        index=incidents_par_jour.index,
        dtype=float,
    )
    moyenne_journaliere = float((incidents_par_jour * poids_series).sum() / poids_series.sum())
    total_prevu = max(1, int(round(moyenne_journaliere * horizon_jours)))

    stats = (
        historique.groupby(["categorie", "departement"])
        .agg(
            poids_total=("poids_recence", "sum"),
            occurrences_historiques=("incident_id", "size"),
            utilisateurs_moyens=("nombre_utilisateurs_touches", "mean"),
            anciennete_moyenne_h=("anciennete_incident_h", "mean"),
            taux_service_bloque=("service_bloque", lambda s: (s == "oui").mean()),
            taux_risque_securite=("risque_securite", lambda s: (s == "oui").mean()),
            taux_solution_contournement=("solution_contournement", lambda s: (s == "oui").mean()),
            impact_financier_mode=("impact_financier", valeur_la_plus_probable),
            priorite_reference_mode=("priorite_reference", valeur_la_plus_probable),
        )
        .reset_index()
    )

    stats["probabilite_estimee"] = stats["poids_total"] / stats["poids_total"].sum()
    stats["incidents_prevus"] = repartir_allocation(stats["probabilite_estimee"], total_prevu)
    stats = stats[stats["incidents_prevus"] > 0].sort_values(
        ["probabilite_estimee", "occurrences_historiques"],
        ascending=False,
    )

    date_depart = historique["jour_incident"].max() + pd.Timedelta(days=1)
    dates_futures = pd.date_range(start=date_depart, periods=horizon_jours, freq="D")

    predictions = []
    compteur = 1
    for _, ligne in stats.iterrows():
        for iteration in range(int(ligne["incidents_prevus"])):
            date_future = dates_futures[(compteur - 1) % horizon_jours] + pd.Timedelta(
                hours=9 + (iteration % 8)
            )
            incident_prevu = {
                "incident_id": f"PREV-{compteur:04d}",
                "date_creation": date_future.strftime("%Y-%m-%d %H:%M:%S"),
                "departement": ligne["departement"],
                "categorie": ligne["categorie"],
                "nombre_utilisateurs_touches": max(1, int(round(ligne["utilisateurs_moyens"]))),
                "service_bloque": "oui" if ligne["taux_service_bloque"] >= 0.5 else "non",
                "risque_securite": "oui" if ligne["taux_risque_securite"] >= 0.5 else "non",
                "impact_financier": ligne["impact_financier_mode"],
                "solution_contournement": (
                    "oui" if ligne["taux_solution_contournement"] >= 0.5 else "non"
                ),
                "anciennete_incident_h": max(1, int(round(ligne["anciennete_moyenne_h"]))),
                "description": (
                    f"Prévision d'un incident probable de type {ligne['categorie']} pour le "
                    f"département {ligne['departement']} selon les tendances historiques."
                ),
                "priorite_reference": ligne["priorite_reference_mode"],
            }
            priorite, score, regles, explication = analyser_incident(incident_prevu)
            incident_prevu["score_calcule"] = score
            incident_prevu["priorite_calculee"] = priorite
            incident_prevu["regles_declenchees"] = " | ".join(regles) if regles else "Aucune"
            incident_prevu["explication"] = explication
            incident_prevu["probabilite_estimee"] = f"{ligne['probabilite_estimee'] * 100:.1f}%"
            incident_prevu["occurrences_historiques"] = int(ligne["occurrences_historiques"])
            predictions.append(incident_prevu)
            compteur += 1

    previsions = pd.DataFrame(predictions).sort_values(
        ["date_creation", "score_calcule", "categorie"],
        ascending=[True, False, True],
    )

    categories_ponderees = (
        historique.groupby("categorie")["poids_recence"].sum().sort_values(ascending=False)
    )
    departements_ponderes = (
        historique.groupby("departement")["poids_recence"].sum().sort_values(ascending=False)
    )

    resume = {
        "total_prevu": total_prevu,
        "moyenne_journaliere": round(moyenne_journaliere, 2),
        "incidents_critiques": int(
            (previsions["priorite_calculee"] == "Critique").sum() if not previsions.empty else 0
        ),
        "categorie_dominante": (
            categories_ponderees.index[0] if not categories_ponderees.empty else "N/A"
        ),
        "departement_dominant": (
            departements_ponderes.index[0] if not departements_ponderes.empty else "N/A"
        ),
    }
    return previsions.reset_index(drop=True), resume


def afficher_graphiques(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    priorites = (
        df["priorite_calculee"]
        .value_counts()
        .reindex(PRIORITY_ORDER, fill_value=0)
    )
    departements = df["departement"].value_counts().sort_index()

    priorites.plot(kind="bar", ax=axes[0], color=["#9ecae1", "#fdd0a2", "#fc9272", "#de2d26"])
    axes[0].set_title("Incidents par priorité")
    axes[0].set_xlabel("Priorité")
    axes[0].set_ylabel("Nombre d'incidents")
    axes[0].tick_params(axis="x", rotation=0)

    departements.plot(kind="bar", ax=axes[1], color="#6baed6")
    axes[1].set_title("Incidents par département")
    axes[1].set_xlabel("Département")
    axes[1].set_ylabel("Nombre d'incidents")
    axes[1].tick_params(axis="x", rotation=45)

    priorites_non_nulles = priorites[priorites > 0]
    couleurs_priorite = ["#9ecae1", "#fdd0a2", "#fc9272", "#de2d26"]
    if not priorites_non_nulles.empty:
        couleurs_pie = couleurs_priorite[: len(priorites_non_nulles)]
        axes[2].pie(
            priorites_non_nulles,
            labels=priorites_non_nulles.index,
            autopct="%1.1f%%",
            startangle=90,
            colors=couleurs_pie,
        )
        axes[2].set_title("Répartition des priorités")
    else:
        axes[2].text(0.5, 0.5, "Aucune donnée", ha="center", va="center")
        axes[2].set_title("Répartition des priorités")
        axes[2].axis("off")

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def afficher_graphiques_prevision(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    priorites = df["priorite_calculee"].value_counts().reindex(PRIORITY_ORDER, fill_value=0)
    categories = df["categorie"].value_counts().head(5)

    priorites.plot(kind="bar", ax=axes[0], color=["#c7e9c0", "#fdd49e", "#fdae6b", "#e6550d"])
    axes[0].set_title("Incidents futurs prévus par priorité")
    axes[0].set_xlabel("Priorité")
    axes[0].set_ylabel("Nombre d'incidents")
    axes[0].tick_params(axis="x", rotation=0)

    categories.plot(kind="bar", ax=axes[1], color="#74c476")
    axes[1].set_title("Catégories futures les plus probables")
    axes[1].set_xlabel("Catégorie")
    axes[1].set_ylabel("Nombre d'incidents")
    axes[1].tick_params(axis="x", rotation=45)

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def afficher_detail_incident(df: pd.DataFrame) -> None:
    incident_ids = df["incident_id"].tolist()
    incident_id = st.selectbox("Sélectionner un incident", incident_ids)
    incident = df[df["incident_id"] == incident_id].iloc[0]

    st.write("### Détails de l'incident")
    st.write(f"**Incident ID** : {incident['incident_id']}")
    st.write(f"**Date de création** : {incident['date_creation']}")
    st.write(f"**Département** : {incident['departement']}")
    st.write(f"**Catégorie** : {incident['categorie']}")
    st.write(f"**Description** : {incident['description']}")
    st.write(f"**Nombre d'utilisateurs touchés** : {incident['nombre_utilisateurs_touches']}")
    st.write(f"**Service bloqué** : {incident['service_bloque']}")
    st.write(f"**Risque sécurité** : {incident['risque_securite']}")
    st.write(f"**Impact financier** : {incident['impact_financier']}")
    st.write(f"**Solution de contournement** : {incident['solution_contournement']}")
    st.write(f"**Ancienneté de l'incident (h)** : {incident['anciennete_incident_h']}")
    st.write(f"**Score calculé** : {incident['score_calcule']}")
    st.write(f"**Priorité finale** : {incident['priorite_calculee']}")
    st.write(f"**Règles déclenchées** : {incident['regles_declenchees']}")
    st.write(f"**Explication** : {incident['explication']}")


def afficher_prevision_incidents(df: pd.DataFrame) -> None:
    st.subheader("Prévision des incidents futurs")
    st.caption(
        "Cette prévision repose sur les tendances observées dans les incidents actuellement "
        "visibles après filtres. Elle projette des incidents probables, mais ne remplace pas "
        "un modèle de machine learning sur données réelles."
    )

    if len(df) < 10:
        st.warning(
            "Le sous-ensemble filtré contient peu d'incidents. La prévision reste possible, "
            "mais sera moins fiable."
        )

    horizon_jours = st.slider("Horizon de prévision (jours)", min_value=1, max_value=14, value=7)
    previsions, resume = prevoir_incidents(df, horizon_jours)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Incidents prévus", resume["total_prevu"])
    col2.metric("Moyenne journalière estimée", resume["moyenne_journaliere"])
    col3.metric("Incidents critiques probables", resume["incidents_critiques"])
    col4.metric("Catégorie dominante", resume["categorie_dominante"])

    st.write(
        f"Département le plus exposé selon la tendance actuelle : "
        f"**{resume['departement_dominant']}**."
    )

    st.dataframe(previsions[FORECAST_COLUMNS], use_container_width=True)
    afficher_graphiques_prevision(previsions)


def main() -> None:
    st.set_page_config(page_title="Système expert incidents TI", layout="wide")
    st.title("Système expert de priorisation des incidents informatiques")
    st.write(
        "Cette application charge 200 incidents fictifs, applique un moteur de règles IF-THEN "
        "et présente une priorité calculée avec explication, puis une prévision statistique "
        "des incidents futurs probables."
    )

    if not CSV_PATH.exists():
        st.error(
            "Le fichier incidents_ti_synthetiques.csv est introuvable. "
            "Exécutez d'abord python generer_donnees.py."
        )
        return

    incidents = charger_incidents()

    st.subheader("Tableau initial des incidents")
    st.dataframe(incidents, use_container_width=True)

    if st.button("Analyser les incidents"):
        st.session_state["incidents_analyses"] = analyser_dataframe(incidents)

    if "incidents_analyses" not in st.session_state:
        st.info(
            "Cliquez sur le bouton Analyser les incidents pour afficher les colonnes calculées, "
            "les filtres, les graphiques, l'analyse détaillée et la prévision des incidents futurs."
        )
        return

    incidents_analyses = st.session_state["incidents_analyses"]

    st.subheader("Incidents analysés et filtres")
    incidents_filtres = filtrer_dataframe(incidents_analyses)

    if incidents_filtres.empty:
        st.warning("Aucun incident ne correspond aux filtres sélectionnés.")
        return

    st.dataframe(incidents_filtres[DISPLAY_COLUMNS], use_container_width=True)

    st.subheader("Graphiques")
    afficher_graphiques(incidents_filtres)

    st.subheader("Analyse détaillée d'un incident")
    afficher_detail_incident(incidents_filtres)
    afficher_prevision_incidents(incidents_filtres)


if __name__ == "__main__":
    main()
