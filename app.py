
import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import random
from collections import deque

# ==========================================
# 1. PARAMETRES GENERAUX
# ==========================================

NB_PERSONNES = 150
TEMPS_MAX = 600
NB_REPETITIONS = 40

LIGNES = 55
COLONNES = 105

GRAINE = 42

SCENARIOS = [
    "Situation normale",
    "Sortie indisponible",
    "Forte concentration"
]

# ==========================================
# 2. INTERFACE STREAMLIT
# ==========================================

st.set_page_config(
    page_title="Simulation d'évacuation",
    layout="wide"
)

st.title("Simulation de l'évacuation des bâtiments")

st.write(
    "Étude de l'influence de différentes situations "
    "sur le déroulement de l'évacuation."
)

st.info(
    "Trois scénarios sont étudiés : situation normale, "
    "sortie indisponible et forte concentration."
)

# ==========================================
# 3. CONSTRUCTION DU PLAN
# ==========================================

def creer_plan():

    plan = np.zeros((LIGNES, COLONNES), dtype=int)

    plan[10:43, 5:30] = 1
    plan[10:43, 38:63] = 1
    plan[10:43, 71:96] = 1

    plan[24:29, 29:39] = 1
    plan[24:29, 62:72] = 1

    sorties = (
        [(y, 5) for y in range(15, 18)] +
        [(y, 5) for y in range(35, 38)] +
        [(10, x) for x in range(48, 51)] +
        [(42, x) for x in range(50, 53)] +
        [(y, 95) for y in range(15, 18)] +
        [(y, 95) for y in range(35, 38)]
    )

    return plan, set(sorties)

# ==========================================
# 4. CREATION DES SCENARIOS
# ==========================================

def creer_scenario(nom):

    plan, sorties = creer_plan()

    sorties_fermees = set()

    if nom == "Sortie indisponible":

        sorties_fermees = {
            (y, 95)
            for y in list(range(15, 18)) + list(range(35, 38))
        }

        sorties = sorties - sorties_fermees

        for y, x in sorties_fermees:
            plan[y, x] = 0

    return plan, sorties, sorties_fermees

# ==========================================
# 5. CALCUL DES DISTANCES
# ==========================================

def calculer_distances(plan, sorties):

    distances = np.full(plan.shape, np.inf)

    file = deque()

    for y, x in sorties:
        distances[y, x] = 0
        file.append((y, x))

    directions = [
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1)
    ]

    while file:

        y, x = file.popleft()

        for dy, dx in directions:

            ny = y + dy
            nx = x + dx

            if (
                0 <= ny < LIGNES
                and 0 <= nx < COLONNES
                and plan[ny, nx] == 1
                and distances[ny, nx] == np.inf
            ):

                distances[ny, nx] = distances[y, x] + 1
                file.append((ny, nx))

    return distances

# ==========================================
# 6. POSITIONS INITIALES
# ==========================================

def generer_positions(plan, sorties, nom, rng):

    cases = [
        (y, x)
        for y in range(LIGNES)
        for x in range(COLONNES)
        if plan[y, x] == 1
        and (y, x) not in sorties
    ]

    if nom == "Forte concentration":

        cases = [
            (y, x)
            for y in range(18, 36)
            for x in range(43, 59)
            if plan[y, x] == 1
            and (y, x) not in sorties
        ]

    return rng.sample(cases, NB_PERSONNES)

# ==========================================
# 7. VOISINS
# ==========================================

def voisins(y, x):

    return [
        (y - 1, x),
        (y + 1, x),
        (y, x - 1),
        (y, x + 1)
    ]

# ==========================================
# 8. SIMULATION D'UNE EVACUATION
# ==========================================

def simuler(nom, graine):

    rng = random.Random(graine)

    plan, sorties, sorties_fermees = creer_scenario(nom)

    distances = calculer_distances(plan, sorties)

    positions = generer_positions(
        plan, sorties, nom, rng
    )

    personnes = {
        i: position
        for i, position in enumerate(positions)
    }

    temps_evacuation = []

    for temps in range(1, TEMPS_MAX + 1):

        ordre = list(personnes.keys())
        rng.shuffle(ordre)

        occupees = set(personnes.values())

        for identifiant in ordre:

            if identifiant not in personnes:
                continue

            y, x = personnes[identifiant]

            candidats = []

            for ny, nx in voisins(y, x):

                if not (
                    0 <= ny < LIGNES
                    and 0 <= nx < COLONNES
                ):
                    continue

                if plan[ny, nx] != 1:
                    continue

                if distances[ny, nx] >= distances[y, x]:
                    continue

                candidats.append((ny, nx))

            if not candidats:
                continue

            candidats.sort(
                key=lambda p: distances[p[0], p[1]]
            )

            destination = None

            for case in candidats:

                if case in sorties:
                    destination = case
                    break

                if case not in occupees:
                    destination = case
                    break

            if destination is None:
                continue

            occupees.remove((y, x))

            if destination in sorties:

                del personnes[identifiant]
                temps_evacuation.append(temps)

            else:

                personnes[identifiant] = destination
                occupees.add(destination)

        if len(personnes) == 0:
            break

    evacues = NB_PERSONNES - len(personnes)

    temps_moyen = (
        np.mean(temps_evacuation)
        if temps_evacuation else 0
    )

    temps_maximal = (
        max(temps_evacuation)
        if temps_evacuation else 0
    )

    return {
        "évacués": evacues,
        "restants": len(personnes),
        "temps_moyen": temps_moyen,
        "temps_maximal": temps_maximal,
        "taux": evacues / NB_PERSONNES * 100
    }

# ==========================================
# 9. EXECUTION DES REPETITIONS
# ==========================================

@st.cache_data
def executer_experiences():

    resultats = []

    for scenario in SCENARIOS:

        repetitions = []

        for r in range(NB_REPETITIONS):

            resultat = simuler(
                scenario,
                GRAINE + r
            )

            repetitions.append(resultat)

        resultats.append({
            "Scénario": scenario,
            "Évacués moyens": np.mean(
                [x["évacués"] for x in repetitions]
            ),
            "Personnes restantes": np.mean(
                [x["restants"] for x in repetitions]
            ),
            "Taux d'évacuation (%)": np.mean(
                [x["taux"] for x in repetitions]
            ),
            "Temps moyen (s)": np.mean(
                [x["temps_moyen"] for x in repetitions]
            ),
            "Temps maximal moyen (s)": np.mean(
                [x["temps_maximal"] for x in repetitions]
            )
        })

    return pd.DataFrame(resultats)

# ==========================================
# 10. LANCEMENT DE LA SIMULATION
# ==========================================

if st.button("Lancer les 40 répétitions"):

    with st.spinner("Simulation en cours..."):

        df = executer_experiences()

    st.session_state["resultats"] = df

    st.success("Les simulations sont terminées !")

# ==========================================
# 11. TABLEAU COMPARATIF
# ==========================================

if "resultats" in st.session_state:

    df = st.session_state["resultats"]

    st.header("Synthèse des indicateurs")

    st.dataframe(
        df.round(2),
        use_container_width=True,
        hide_index=True
    )

    # ======================================
    # 12. GRAPHIQUE DES TEMPS MOYENS
    # ======================================

    st.subheader("Comparaison des temps moyens")

    graphique = df.set_index("Scénario")[
        ["Temps moyen (s)"]
    ]

    st.bar_chart(graphique)

    # ======================================
    # 13. MEILLEUR SCENARIO
    # ======================================

    meilleur = df.loc[
        df["Temps moyen (s)"].idxmin()
    ]

    st.success(
        f"Meilleur scénario : {meilleur['Scénario']} "
        f"avec un temps moyen de "
        f"{meilleur['Temps moyen (s)']:.2f} secondes."
    )

    # ======================================
    # 14. GAIN PAR RAPPORT A LA SITUATION NORMALE
    # ======================================

    temps_initial = df.iloc[0]["Temps moyen (s)"]

    st.subheader("Gain par rapport à la situation normale")

    gains = []

    for _, ligne in df.iterrows():

        if temps_initial > 0:

            gain = (
                (temps_initial - ligne["Temps moyen (s)"])
                / temps_initial
            ) * 100

        else:
            gain = 0

        gains.append(gain)

    df["Gain (%)"] = gains

    st.dataframe(
        df[["Scénario", "Gain (%)"]].round(2),
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "Cliquez sur « Lancer les 40 répétitions » "
        "pour afficher les résultats."
    )
