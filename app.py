
import streamlit as st
import numpy as np
import pandas as pd
import networkx as nx
import plotly.express as px
import plotly.graph_objects as go
import random

# =====================================================
# 1. CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Simulation d'évacuation",
    page_icon="🚨",
    layout="wide"
)

NB_BATIMENTS = 3
NB_ETAGES = 5
NB_SALLES = 4
NB_PERSONNES = 150

TEMPS_MAX = 1200

SCENARIOS = [
    "Situation normale",
    "Sortie indisponible",
    "Forte concentration"
]

COULEURS = {
    "Situation normale": "#16A085",
    "Sortie indisponible": "#E74C3C",
    "Forte concentration": "#F39C12"
}

# =====================================================
# 2. INTERFACE
# =====================================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #edf5ff, #ffffff);
}
h1, h2, h3 {
    color: #123B70;
}
div[data-testid="stMetric"] {
    background-color: #e5f1ff;
    border: 1px solid #b8d8ff;
    padding: 15px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("🚨 Simulation et optimisation de l'évacuation")

st.markdown("""
Cette application étudie l'évacuation de 150 personnes réparties
dans trois bâtiments indépendants.
""")

st.info(
    "Modèle : 3 bâtiments | 5 étages | 4 salles par étage | "
    "2 escaliers et 2 sorties par bâtiment."
)

# =====================================================
# 3. PARAMÈTRES DE SIMULATION
# =====================================================

st.sidebar.header("⚙️ Paramètres")

nb_repetitions = st.sidebar.slider(
    "Nombre de répétitions par scénario",
    min_value=5,
    max_value=100,
    value=40,
    step=5
)

nb_personnes = st.sidebar.slider(
    "Nombre de personnes",
    min_value=30,
    max_value=300,
    value=150,
    step=10
)

graine = st.sidebar.number_input(
    "Graine aléatoire",
    min_value=1,
    max_value=99999,
    value=42
)

# =====================================================
# 4. CONSTRUCTION DU GRAPHE
# =====================================================

def construire_graphe(scenario):

    G = nx.Graph()

    sorties = []

    for b in range(NB_BATIMENTS):

        # Création des salles et des couloirs
        for f in range(NB_ETAGES):

            couloir = ("C", b, f)
            G.add_node(couloir, type="couloir", capacite=12)

            for r in range(NB_SALLES):

                salle = ("R", b, f, r)

                G.add_node(
                    salle,
                    type="salle",
                    capacite=10
                )

                G.add_edge(
                    salle,
                    couloir,
                    weight=1.0
                )

        # Création des deux escaliers
        for s in range(2):

            for f in range(NB_ETAGES):

                escalier = ("S", b, s, f)

                G.add_node(
                    escalier,
                    type="escalier",
                    capacite=10
                )

                G.add_edge(
                    escalier,
                    ("C", b, f),
                    weight=1.0
                )

                # Liaison verticale entre les étages
                if f > 0:

                    precedent = ("S", b, s, f - 1)

                    G.add_edge(
                        escalier,
                        precedent,
                        weight=3.0
                    )

        # Création des deux sorties
        for e in range(2):

            sortie = ("E", b, e)

            G.add_node(
                sortie,
                type="sortie",
                capacite=8
            )

            escalier = ("S", b, e, 0)

            G.add_edge(
                escalier,
                sortie,
                weight=1.0
            )

            sorties.append(sortie)

    # Scénario : une sortie indisponible par bâtiment
    if scenario == "Sortie indisponible":

        for b in range(NB_BATIMENTS):

            sortie_fermee = ("E", b, 1)

            if sortie_fermee in G:
                G.remove_node(sortie_fermee)

                sorties.remove(sortie_fermee)

    return G, sorties


# =====================================================
# 5. GÉNÉRATION DES PERSONNES
# =====================================================

def generer_personnes(scenario, nombre, rng):

    personnes = []

    salles = []

    for b in range(NB_BATIMENTS):
        for f in range(NB_ETAGES):
            for r in range(NB_SALLES):
                salles.append(("R", b, f, r))

    if scenario == "Forte concentration":

        # Concentration dans les étages intermédiaires
        salles_concentrees = [
            salle for salle in salles
            if salle[2] in [2, 3]
        ]

        choix = [
            rng.choice(salles_concentrees)
            for _ in range(nombre)
        ]

    else:

        choix = [
            rng.choice(salles)
            for _ in range(nombre)
        ]

    for i, salle in enumerate(choix):

        personnes.append({
            "id": i,
            "position": salle,
            "reaction": rng.uniform(0, 5),
            "vitesse": rng.uniform(0.8, 1.4),
            "temps_prochain": 0
        })

    return personnes


# =====================================================
# 6. CHOIX DE LA SORTIE LA PLUS PROCHE
# =====================================================

def trouver_chemin(G, position, sorties):

    chemins = []

    for sortie in sorties:

        try:

            chemin = nx.shortest_path(
                G,
                source=position,
                target=sortie,
                weight="weight"
            )

            distance = nx.shortest_path_length(
                G,
                source=position,
                target=sortie,
                weight="weight"
            )

            chemins.append((distance, chemin))

        except nx.NetworkXNoPath:
            continue

        except nx.NodeNotFound:
            continue

    if not chemins:
        return None

    chemins.sort(key=lambda x: x[0])

    return chemins[0][1]


# =====================================================
# 7. SIMULATION D'UNE TENTATIVE
# =====================================================

def simuler(scenario, nombre, seed):

    rng = random.Random(seed)

    G, sorties = construire_graphe(scenario)

    personnes = generer_personnes(
        scenario,
        nombre,
        rng
    )

    actives = {
        p["id"]: p
        for p in personnes
    }

    temps_evacuation = []

    historique = []

    trajectoires = {}

    for p in personnes[:8]:
        trajectoires[p["id"]] = [p["position"]]

    for temps in range(TEMPS_MAX + 1):

        if not actives:
            break

        ordre = list(actives.keys())
        rng.shuffle(ordre)

        # Occupation actuelle des nœuds
        occupation = {}

        for p in actives.values():

            position = p["position"]

            occupation[position] = (
                occupation.get(position, 0) + 1
            )

        for identifiant in ordre:

            if identifiant not in actives:
                continue

            p = actives[identifiant]

            # Temps de réaction
            if temps < p["reaction"]:
                continue

            if temps < p["temps_prochain"]:
                continue

            chemin = trouver_chemin(
                G,
                p["position"],
                sorties
            )

            if chemin is None or len(chemin) < 2:
                continue

            prochaine_position = chemin[1]

            capacite = G.nodes[
                prochaine_position
            ].get("capacite", 10)

            occ = occupation.get(
                prochaine_position,
                0
            )

            # Vérification de la capacité
            if occ >= capacite:
                continue

            ancienne_position = p["position"]

            occupation[ancienne_position] = max(
                0,
                occupation.get(ancienne_position, 0) - 1
            )

            occupation[prochaine_position] = (
                occupation.get(prochaine_position, 0) + 1
            )

            p["position"] = prochaine_position

            # Temps nécessaire pour le déplacement
            p["temps_prochain"] = (
                temps + 1 / p["vitesse"]
            )

            if identifiant in trajectoires:
                trajectoires[identifiant].append(
                    prochaine_position
                )

            # La personne a atteint une sortie
            if prochaine_position in sorties:

                temps_evacuation.append(temps)

                del actives[identifiant]

        historique.append({
            "Temps": temps,
            "Personnes évacuées": len(temps_evacuation),
            "Personnes restantes": len(actives)
        })

    evacues = len(temps_evacuation)

    restantes = len(actives)

    taux = evacues / nombre * 100

    if evacues > 0:
        temps_moyen = np.mean(temps_evacuation)
        temps_maximal = np.max(temps_evacuation)
    else:
        temps_moyen = np.nan
        temps_maximal = np.nan

    return {
        "evacues": evacues,
        "restantes": restantes,
        "taux": taux,
        "temps_moyen": temps_moyen,
        "temps_maximal": temps_maximal,
        "historique": historique,
        "trajectoires": trajectoires
    }


# =====================================================
# 8. RÉPÉTITION DES SIMULATIONS
# =====================================================

def lancer_experiences(nombre, repetitions, seed):

    resultats = []

    historiques = {}

    trajectoires_finales = {}

    progression = st.progress(0)

    total = len(SCENARIOS) * repetitions
    compteur = 0

    for scenario in SCENARIOS:

        historiques[scenario] = []
        trajectoires_finales[scenario] = None

        for repetition in range(repetitions):

            resultat = simuler(
                scenario,
                nombre,
                seed + compteur
            )

            resultats.append({
                "Scénario": scenario,
                "Tentative": repetition + 1,
                "Évacués": resultat["evacues"],
                "Restants": resultat["restantes"],
                "Taux (%)": resultat["taux"],
                "Temps moyen (s)": resultat["temps_moyen"],
                "Temps maximal (s)": resultat["temps_maximal"]
            })

            historiques[scenario].append(
                resultat["historique"]
            )

            if repetition == 0:
                trajectoires_finales[scenario] = (
                    resultat["trajectoires"]
                )

            compteur += 1
            progression.progress(compteur / total)

    progression.empty()

    return (
        pd.DataFrame(resultats),
        historiques,
        trajectoires_finales
    )


# =====================================================
# 9. BOUTON DE LANCEMENT
# =====================================================

if st.button(
    "🚀 Lancer les simulations",
    use_container_width=True
):

    with st.spinner("Simulation des évacuations en cours..."):

        donnees, historiques, trajectoires = (
            lancer_experiences(
                nb_personnes,
                nb_repetitions,
                int(graine)
            )
        )

        st.session_state["donnees"] = donnees
        st.session_state["historiques"] = historiques
        st.session_state["trajectoires"] = trajectoires

    st.success("Toutes les simulations sont terminées !")


# =====================================================
# 10. AFFICHAGE DES RÉSULTATS
# =====================================================

if "donnees" in st.session_state:

    donnees = st.session_state["donnees"]

    historiques = st.session_state["historiques"]

    trajectoires = st.session_state["trajectoires"]

    st.header("📊 Synthèse des indicateurs")

    synthese = donnees.groupby("Scénario").agg(
        **{
            "Évacués moyens": ("Évacués", "mean"),
            "Personnes restantes": ("Restants", "mean"),
            "Taux d'évacuation (%)": ("Taux (%)", "mean"),
            "Temps moyen (s)": ("Temps moyen (s)", "mean"),
            "Temps maximal moyen (s)": ("Temps maximal (s)", "mean")
        }
    ).reindex(SCENARIOS).reset_index()

    st.dataframe(
        synthese.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Les indicateurs sont calculés à partir de toutes "
        "les répétitions réalisées pour chaque scénario."
    )

    # Indicateurs principaux
    c1, c2, c3 = st.columns(3)

    meilleur = synthese.loc[
        synthese["Temps moyen (s)"].idxmin()
    ]

    c1.metric(
        "Meilleur scénario",
        meilleur["Scénario"]
    )

    c2.metric(
        "Temps moyen",
        f'{meilleur["Temps moyen (s)"]:.2f} s'
    )

    c3.metric(
        "Répétitions",
        nb_repetitions
    )

    # =================================================
    # 11. COMPARAISON DES TEMPS
    # =================================================

    st.header("📈 Comparaison des temps moyens")

    fig = px.bar(
        synthese,
        x="Scénario",
        y="Temps moyen (s)",
        color="Scénario",
        color_discrete_map=COULEURS,
        text_auto=".2f",
        title="Temps moyen d'évacuation selon le scénario"
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Scénario",
        yaxis_title="Temps moyen (secondes)",
        plot_bgcolor="white"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # =================================================
    # 12. TAUX D'ÉVACUATION
    # =================================================

    st.header("✅ Taux d'évacuation")

    fig2 = px.bar(
        synthese,
        x="Scénario",
        y="Taux d'évacuation (%)",
        color="Scénario",
        color_discrete_map=COULEURS,
        text_auto=".1f",
        title="Pourcentage de personnes évacuées"
    )

    fig2.update_layout(
        yaxis_range=[0, 100],
        showlegend=False,
        plot_bgcolor="white"
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

    # =================================================
    # 13. ÉVOLUTION DE L'ÉVACUATION
    # =================================================

    st.header("⏱️ Évolution de l'évacuation")

    scenario_choisi = st.selectbox(
        "Choisir un scénario",
        SCENARIOS
    )

    liste_historiques = historiques[scenario_choisi]

    courbes = []

    for numero, hist in enumerate(liste_historiques):

        if not hist:
            continue

        df_hist = pd.DataFrame(hist)

        df_hist["Tentative"] = numero + 1

        courbes.append(df_hist)

    if courbes:

        tous_hist = pd.concat(
            courbes,
            ignore_index=True
        )

        moyenne_hist = tous_hist.groupby(
            "Temps"
        )["Personnes évacuées"].mean().reset_index()

        fig3 = px.line(
            moyenne_hist,
            x="Temps",
            y="Personnes évacuées",
            title=f"Progression moyenne — {scenario_choisi}"
        )

        fig3.update_traces(
            line=dict(color="#1769AA", width=3)
        )

        fig3.update_layout(
            xaxis_title="Temps (secondes)",
            yaxis_title="Nombre moyen de personnes évacuées",
            plot_bgcolor="white"
        )

        st.plotly_chart(
            fig3,
            use_container_width=True
        )

    # =================================================
    # 14. ANALYSE DES TENTATIVES
    # =================================================

    st.header("🔬 Analyse des répétitions")

    scenario_detail = st.selectbox(
        "Scénario à analyser",
        SCENARIOS,
        key="detail"
    )

    details = donnees[
        donnees["Scénario"] == scenario_detail
    ]

    st.dataframe(
        details.round(2),
        use_container_width=True,
        hide_index=True
    )

    fig4 = px.box(
        details,
        y="Temps moyen (s)",
        points="all",
        title=f"Dispersion des temps — {scenario_detail}"
    )

    fig4.update_traces(
        marker_color=COULEURS[scenario_detail]
    )

    st.plotly_chart(
        fig4,
        use_container_width=True
    )

    # =================================================
    # 15. GAIN PAR RAPPORT À LA SITUATION NORMALE
    # =================================================

    st.header("🎯 Gain par rapport à la situation normale")

    temps_normal = synthese.loc[
        synthese["Scénario"] == "Situation normale",
        "Temps moyen (s)"
    ].iloc[0]

    gains = synthese.copy()

    gains["Gain (%)"] = (
        (temps_normal - gains["Temps moyen (s)"])
        / temps_normal
    ) * 100

    st.dataframe(
        gains[["Scénario", "Temps moyen (s)", "Gain (%)"]].round(2),
        use_container_width=True,
        hide_index=True
    )

    # =================================================
    # 16. VALEURS DE RÉFÉRENCE
    # =================================================

    st.header("📌 Comparaison avec les résultats de référence")

    reference = pd.DataFrame({
        "Scénario": [
            "Situation normale",
            "Sortie indisponible",
            "Forte concentration"
        ],
        "Temps de référence (s)": [
            16.68,
            31.06,
            21.52
        ]
    })

    comparaison = synthese[
        ["Scénario", "Temps moyen (s)"]
    ].merge(
        reference,
        on="Scénario"
    )

    comparaison["Écart (s)"] = (
        comparaison["Temps moyen (s)"]
        - comparaison["Temps de référence (s)"]
    )

    st.dataframe(
        comparaison.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Les temps de référence proviennent des captures "
        "d'écran fournies. Ils servent de comparaison et "
        "ne sont pas imposés aux nouvelles simulations."
    )

    # =================================================
    # 17. EXPORTATION
    # =================================================

    st.header("📥 Exporter les résultats")

    csv = donnees.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "Télécharger les résultats en CSV",
        data=csv,
        file_name="resultats_evacuation.csv",
        mime="text/csv",
        use_container_width=True
    )

else:

    st.warning(
        "Cliquez sur « Lancer les simulations » "
        "pour afficher les résultats."
    )
