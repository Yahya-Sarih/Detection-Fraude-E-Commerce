# here we import what the dashboard needs : sys and Path to find our engine, pandas for the tables and streamlit for the web page
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# same trick as in the fraud engine : we go up from dashboard/ to the root of the project then into integration/
ROOT = Path(__file__).resolve().parent.parent
INTEGRATION_DIR = ROOT / "integration"
sys.path.insert(0, str(INTEGRATION_DIR))

# now python can find our engine so we import the analyser() function that runs the whole detection
from fraud_engine import analyser


# here we set the title of the browser tab and use the whole width of the screen
st.set_page_config(
    page_title="FraudGuard | E-Commerce Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

# this is just the design of the page (fonts, colors, cards) written in CSS , it doesnt change any result
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }
    .block-container {
        padding-top: 1.7rem;
        padding-bottom: 2.5rem;
        max-width: 1500px;
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128,128,128,.18);
    }
    .hero {
        padding: 1.25rem 1.45rem;
        border: 1px solid rgba(128,128,128,.22);
        border-radius: 16px;
        background: linear-gradient(115deg, rgba(36, 91, 140, .16), rgba(36, 91, 140, .025));
        margin-bottom: 1.25rem;
    }
    .hero-kicker {
        font-size: .72rem;
        font-weight: 700;
        letter-spacing: .13em;
        opacity: .7;
        text-transform: uppercase;
    }
    .hero-title {
        font-size: 1.8rem;
        font-weight: 700;
        margin: .25rem 0;
    }
    .hero-subtitle {
        font-size: .92rem;
        opacity: .72;
    }
    div[data-testid="stMetric"] {
        border: 1px solid rgba(128,128,128,.22);
        padding: 15px 16px;
        border-radius: 13px;
        background: rgba(128,128,128,.035);
    }
    div[data-testid="stMetricLabel"] {
        font-weight: 600;
    }
    .section-note {
        opacity: .68;
        font-size: .85rem;
        margin-top: -.45rem;
        margin-bottom: .8rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# here we call our engine inside a function with a cache
# streamlit reruns the whole file every time we click something, the cache keeps the results so prolog doesnt rerun every click
@st.cache_data(show_spinner="Analyse des commandes par le moteur Python / Prolog...")
def charger_resultats():
    return analyser()


# this function cleans the table we got from the engine so the dashboard can use it safely
def preparer_dataframe(data):
    df = data.copy()

    # first we check that the engine gave us the 4 columns we need, if one is missing we stop with a clear error
    required = ["id_commande", "Points", "Raison", "alerte"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(
            "Colonnes absentes du résultat du moteur : " + ", ".join(missing)
        )

    # then we make sure every column has the right type (numbers, dates, booleans)
    df["Points"] = pd.to_numeric(df["Points"], errors="coerce").fillna(0)
    df["alerte"] = df["alerte"].fillna(False).astype(bool)

    if "montant" in df.columns:
        df["montant"] = pd.to_numeric(df["montant"], errors="coerce")

    if "date_commande" in df.columns:
        df["date_commande"] = pd.to_datetime(
            df["date_commande"], errors="coerce"
        )

    if "est_fraude" in df.columns:
        df["est_fraude"] = pd.to_numeric(
            df["est_fraude"], errors="coerce"
        ).fillna(0).astype(int)

    # if a column doesnt exist we create it with a default value so the pages dont crash
    if "type_fraude" not in df.columns:
        df["type_fraude"] = "Non renseigné"

    if "Raison" not in df.columns:
        df["Raison"] = [[] for _ in range(len(df))]

    return df


# the Raison column is a list of reasons per order , this function always gives back a clean list even if the value is empty
def extraire_raisons(value):
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if pd.isna(value):
        return []
    value = str(value).strip()
    return [value] if value else []


# here we measure how good our detection is by comparing the alerts to the real labels (est_fraude)
# the labels are only used here to measure , the prolog rules never see them
def calculer_indicateurs_evaluation(data):
    if "est_fraude" not in data.columns:
        return None

    y_true = data["est_fraude"].astype(int)
    y_pred = data["alerte"].astype(int)

    # TP = real fraud and alert , TN = normal and no alert , FP = normal but alert (false alarm) , FN = fraud we missed
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())

    # precision = out of our alerts how many are real frauds , recall = out of the real frauds how many we caught , f1 = a mix of both
    # the 'if ... else 0' is there so we never divide by zero
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0
    )

    return {
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


# now we run the engine and clean its table , if something goes wrong (prolog, janus ...) we show the error on the page instead of crashing
try:
    raw_df = charger_resultats()
    df = preparer_dataframe(raw_df)
except Exception as exc:
    st.error("Impossible de lancer le moteur de détection.")
    st.exception(exc)
    st.info(
        "Vérifie SWI-Prolog, SWI_HOME_DIR, Janus et les dépendances du projet."
    )
    st.stop()

# if the engine gave us no orders at all there is nothing to show so we stop here
if df.empty:
    st.warning("Le moteur n'a retourné aucune commande.")
    st.stop()


# everything inside this block is shown in the sidebar on the left (navigation + filters)
with st.sidebar:
    st.markdown("## FraudGuard")
    st.caption("E-COMMERCE FRAUD INTELLIGENCE")
    st.divider()

    # here the user chooses which of the 4 pages he wants to see
    page = st.radio(
        "NAVIGATION",
        ["Overview", "Fraud analysis", "Transactions", "Model performance"],
        label_visibility="visible",
    )

    st.divider()
    st.markdown("### Filtres")

    # we start from a copy of all the orders then each filter below removes the rows that dont match
    # we never touch df itself so we can always come back to all the orders
    filtered = df.copy()

    # filter 1 : keep only the orders between the two dates chosen
    if "date_commande" in filtered.columns:
        dates = filtered["date_commande"].dropna()
        if not dates.empty:
            min_date = dates.min().date()
            max_date = dates.max().date()
            selected_dates = st.date_input(
                "Période des commandes",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
            )
            if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
                start_date, end_date = selected_dates
                filtered = filtered[
                    filtered["date_commande"].dt.date.between(
                        start_date, end_date
                    )
                ]

    # filter 2 : keep only the orders whose score is inside the range of the slider
    # careful : this only filters what we display , it doesnt change the prolog thresholds
    max_score = max(1, int(df["Points"].max()))
    score_range = st.slider(
        "Score de risque",
        min_value=0,
        max_value=max_score,
        value=(0, max_score),
    )
    filtered = filtered[
        filtered["Points"].between(score_range[0], score_range[1])
    ]

    # filter 3 : all orders , only alerts or only the ones without alert
    alert_choice = st.selectbox(
        "Statut de détection",
        ["Toutes les commandes", "Alertes uniquement", "Sans alerte"],
    )
    if alert_choice == "Alertes uniquement":
        filtered = filtered[filtered["alerte"]]
    elif alert_choice == "Sans alerte":
        filtered = filtered[~filtered["alerte"]]

    # filter 4 : payment methods , all of them are selected by default
    if "methode_paiement" in filtered.columns:
        methods = sorted(
            filtered["methode_paiement"].dropna().astype(str).unique().tolist()
        )
        selected_methods = st.multiselect(
            "Moyen de paiement", methods, default=methods
        )
        filtered = filtered[
            filtered["methode_paiement"].astype(str).isin(selected_methods)
        ]

    # filter 5 : billing countries , same idea
    if "pays_facturation" in filtered.columns:
        countries = sorted(
            filtered["pays_facturation"].dropna().astype(str).unique().tolist()
        )
        selected_countries = st.multiselect(
            "Pays de facturation", countries, default=countries
        )
        filtered = filtered[
            filtered["pays_facturation"].astype(str).isin(selected_countries)
        ]

    st.divider()
    st.caption("Moteur : Python · Pandas · SWI-Prolog · Janus")
    # this button empties the cache and reruns the engine , useful if we changed the rules or the csv
    if st.button("↻ Recalculer les détections", use_container_width=True):
        charger_resultats.clear()
        st.rerun()


# the big title at the top , shown on every page
st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Fraud intelligence platform</div>
      <div class="hero-title">E-Commerce Fraud Detection</div>
      <div class="hero-subtitle">
        Surveillance des transactions · Analyse des risques · Raisonnement hybride Python / Prolog
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# here we tell the user how many orders are left after the filters
st.caption(
    f"Affichage de **{len(filtered):,}** commande(s) sur **{len(df):,}** "
    "après application des filtres."
)


# PAGE 1 : overview , the big numbers and two charts
if page == "Overview":
    # first we compute the numbers we want to show (number of orders, alerts, orders with a score, average score)
    total = len(filtered)
    alerts = int(filtered["alerte"].sum())
    flagged = int((filtered["Points"] > 0).sum())
    alert_rate = alerts / total * 100 if total else 0
    avg_score = filtered["Points"].mean() if total else 0
    amount_total = (
        filtered["montant"].sum()
        if "montant" in filtered.columns
        else None
    )

    # then we show them in 4 cards side by side
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total transactions", f"{total:,}")
    k2.metric("Fraud alerts", f"{alerts:,}", f"{alert_rate:.1f}% du total")
    k3.metric("Transactions à risque", f"{flagged:,}")
    k4.metric("Score moyen", f"{avg_score:.1f}/100")

    if amount_total is not None:
        st.metric("Montant total des commandes", f"{amount_total:,.2f} DH")

    st.markdown("## Vue globale")
    st.markdown(
        '<div class="section-note">Évolution temporelle et répartition des niveaux de risque.</div>',
        unsafe_allow_html=True,
    )

    # two columns : the left one a bit wider than the right one
    left, right = st.columns([1.55, 1])

    with left:
        st.markdown("### Volume des commandes")
        if "date_commande" in filtered.columns:
            temporal = filtered.dropna(subset=["date_commande"]).copy()
            if not temporal.empty:
                # we keep only the day of each order then count how many orders per day with groupby
                temporal["Jour"] = temporal["date_commande"].dt.date
                daily = (
                    temporal.groupby("Jour")
                    .size()
                    .rename("Transactions")
                    .to_frame()
                )
                st.line_chart(daily, use_container_width=True)
            else:
                st.info("Aucune date exploitable dans la sélection.")
        else:
            st.info("La colonne date_commande n'est pas disponible.")

    with right:
        st.markdown("### Distribution du risque")
        risk_df = filtered.copy()
        # pd.cut puts each score in a level : 0-19 low , 20-39 moderate , 40+ high (40 is our alert threshold)
        risk_df["Niveau de risque"] = pd.cut(
            risk_df["Points"],
            bins=[-float("inf"), 19, 39, float("inf")],
            labels=["Faible (0–19)", "Modéré (20–39)", "Élevé (40+)"],
        )
        risk_distribution = (
            risk_df["Niveau de risque"]
            .value_counts(sort=False)
            .rename("Transactions")
            .to_frame()
        )
        st.bar_chart(risk_distribution, use_container_width=True)

    st.markdown("## Dernières commandes à risque")
    # the 8 alerts with the highest score
    alerts_df = filtered[filtered["alerte"]].sort_values(
        "Points", ascending=False
    ).head(8)

    if alerts_df.empty:
        st.success("Aucune alerte ne correspond aux filtres sélectionnés.")
    else:
        display_cols = [
            c
            for c in [
                "id_commande",
                "id_client",
                "montant",
                "Points",
                "alerte",
                "date_commande",
            ]
            if c in alerts_df.columns
        ]
        st.dataframe(
            alerts_df[display_cols],
            use_container_width=True,
            hide_index=True,
        )


# PAGE 2 : fraud analysis , what reasons prolog gives the most
elif page == "Fraud analysis":
    st.markdown("## Analyse des signaux de fraude")
    st.markdown(
        '<div class="section-note">Analyse des raisons retournées par les règles Prolog et des catégories présentes dans le dataset.</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)

    with left:
        st.markdown("### Raisons de détection les plus fréquentes")
        # we put all the reasons of all the orders in one big list then count each one with value_counts
        reason_rows = []
        for reasons in filtered["Raison"].apply(extraire_raisons):
            reason_rows.extend(reasons)

        if reason_rows:
            reason_counts = (
                pd.Series(reason_rows)
                .value_counts()
                .head(10)
                .rename("Occurrences")
                .to_frame()
            )
            st.bar_chart(reason_counts, use_container_width=True)
        else:
            st.info("Aucun signal de détection dans cette sélection.")

    with right:
        st.markdown("### Catégories de fraude du dataset")
        # right side : how many frauds of each type are in the dataset (labels , only to compare)
        if "type_fraude" in filtered.columns:
            labels = filtered["type_fraude"].fillna("Non renseigné").astype(str)
            labels = labels[labels.str.lower() != "aucune"]
            if not labels.empty:
                category_counts = (
                    labels.value_counts()
                    .rename("Transactions")
                    .to_frame()
                )
                st.bar_chart(category_counts, use_container_width=True)
                st.caption(
                    "Ces catégories proviennent des étiquettes du dataset ; "
                    "elles servent à l'analyse et non aux règles de détection."
                )
            else:
                st.info("Aucune catégorie de fraude renseignée.")
        else:
            st.info("La colonne type_fraude n'est pas disponible.")

    st.markdown("### Score de risque par transaction")
    # same levels as in the overview but shown as a table
    score_data = filtered[["Points"]].copy()
    score_data["Niveau"] = pd.cut(
        score_data["Points"],
        bins=[-float("inf"), 19, 39, float("inf")],
        labels=["Faible", "Modéré", "Élevé"],
    )
    st.dataframe(
        score_data["Niveau"].value_counts().rename_axis("Niveau").to_frame("Nombre"),
        use_container_width=True,
    )

    st.markdown("### Détail des signaux")
    # every order that has at least one reason , with its reasons joined in one readable text
    reasons_detail = filtered[
        filtered["Raison"].apply(lambda x: len(extraire_raisons(x)) > 0)
    ][["id_commande", "Points", "Raison"]].copy()
    reasons_detail["Raison"] = reasons_detail["Raison"].apply(
        lambda x: " • ".join(extraire_raisons(x))
    )
    st.dataframe(
        reasons_detail.sort_values("Points", ascending=False),
        use_container_width=True,
        hide_index=True,
    )


# PAGE 3 : transactions , search an order and see why it was flagged
elif page == "Transactions":
    st.markdown("## Explorateur des transactions")
    st.markdown(
        '<div class="section-note">Rechercher, filtrer et examiner les commandes analysées par le moteur.</div>',
        unsafe_allow_html=True,
    )

    search = st.text_input(
        "Rechercher une commande ou un client",
        placeholder="Ex. ORD0122 ou C016",
    )

    # the search keeps the orders whose id or client id contains what the user typed (not case sensitive)
    table_df = filtered.copy()
    if search.strip():
        search_value = search.strip().lower()
        mask = pd.Series(False, index=table_df.index)
        for col in ["id_commande", "id_client"]:
            if col in table_df.columns:
                mask |= table_df[col].astype(str).str.lower().str.contains(
                    search_value, na=False
                )
        table_df = table_df[mask]

    # the user chooses to sort by score or by amount
    sort_col = st.selectbox(
        "Trier les transactions",
        ["Points", "montant"] if "montant" in table_df.columns else ["Points"],
        index=0,
    )
    table_df = table_df.sort_values(sort_col, ascending=False)

    preferred_cols = [
        "id_commande",
        "id_client",
        "date_commande",
        "montant",
        "methode_paiement",
        "Points",
        "alerte",
        "type_fraude",
    ]
    visible_cols = [c for c in preferred_cols if c in table_df.columns]

    st.dataframe(
        table_df[visible_cols],
        use_container_width=True,
        hide_index=True,
    )

    # this button lets us download the table we see as a csv file
    st.download_button(
        "⬇ Télécharger les transactions filtrées (CSV)",
        data=table_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="transactions_analysees.csv",
        mime="text/csv",
        use_container_width=True,
    )

    # the order card : we pick one order and show its info on the left and the engine result on the right
    st.markdown("### Fiche détaillée d'une commande")
    if "id_commande" in table_df.columns and not table_df.empty:
        selected_order = st.selectbox(
            "Sélectionner une commande",
            table_df["id_commande"].astype(str).tolist(),
        )
        selected_row = table_df[
            table_df["id_commande"].astype(str) == selected_order
        ].iloc[0]

        detail_left, detail_right = st.columns(2)
        with detail_left:
            st.markdown("**Informations de la commande**")
            basic_fields = [
                "id_commande",
                "id_client",
                "montant",
                "date_commande",
                "methode_paiement",
                "id_appareil",
            ]
            for field in basic_fields:
                if field in selected_row.index:
                    st.write(f"**{field} :** {selected_row[field]}")

        with detail_right:
            st.markdown("**Résultat de l'analyse**")
            st.metric("Score de risque", f"{selected_row['Points']:.0f}")
            # red if alert , orange if it has points but under 40 , green if nothing was detected
            if bool(selected_row["alerte"]):
                st.error("Alerte déclenchée — score ≥ 40")
            elif selected_row["Points"] > 0:
                st.warning("Signaux détectés, sous le seuil d'alerte.")
            else:
                st.success("Aucun signal de risque détecté.")

            st.markdown("**Raisons retournées par Prolog**")
            # here we show the justifications prolog gave for this order , one per line
            reasons = extraire_raisons(selected_row["Raison"])
            if reasons:
                for reason in reasons:
                    st.write(f"• {reason}")
            else:
                st.write("Aucune raison enregistrée.")
    else:
        st.info("Aucune transaction disponible pour cette recherche.")


# PAGE 4 : model performance , how good our rules are compared to the real labels
elif page == "Model performance":
    st.markdown("## Évaluation du système de détection")
    st.markdown(
        '<div class="section-note">Comparaison des alertes produites par Prolog avec la vérité terrain du dataset.</div>',
        unsafe_allow_html=True,
    )

    # we use the function from the top of the file , careful : it is computed on the filtered orders only
    evaluation = calculer_indicateurs_evaluation(filtered)

    if evaluation is None:
        st.warning(
            "La colonne est_fraude n'est pas disponible. "
            "Impossible de calculer les métriques d'évaluation."
        )
    else:
        st.info(
            "Important : est_fraude et type_fraude sont utilisés uniquement "
            "pour mesurer les résultats. Le moteur Prolog ne les utilise pas "
            "pour décider si une commande déclenche une alerte."
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Precision", f"{evaluation['precision']:.1%}")
        m2.metric("Recall", f"{evaluation['recall']:.1%}")
        m3.metric("F1-score", f"{evaluation['f1']:.1%}")

        st.markdown("### Matrice de confusion")
        # the confusion matrix : real answer on the rows , what our engine said on the columns
        confusion = pd.DataFrame(
            [
                [evaluation["TN"], evaluation["FP"]],
                [evaluation["FN"], evaluation["TP"]],
            ],
            index=["Réel : non fraude", "Réel : fraude"],
            columns=["Prédit : sans alerte", "Prédit : alerte"],
        )
        st.dataframe(confusion, use_container_width=True)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("True positives", evaluation["TP"])
        c2.metric("True negatives", evaluation["TN"])
        c3.metric("False positives", evaluation["FP"])
        c4.metric("False negatives", evaluation["FN"])

        st.markdown("### Alertes par catégorie réelle")
        if "type_fraude" in filtered.columns:
            # alerts per real fraud type , this is how we saw that frequence only catches 20/50
            evaluation_df = filtered.copy()
            evaluation_df["Résultat moteur"] = evaluation_df["alerte"].map(
                {True: "Alerte", False: "Sans alerte"}
            )
            category_matrix = pd.crosstab(
                evaluation_df["type_fraude"],
                evaluation_df["Résultat moteur"],
            )
            st.dataframe(category_matrix, use_container_width=True)

        st.caption(
            "Precision = part des alertes correspondant à une fraude réelle. "
            "Recall = part des fraudes réelles détectées. "
            "F1-score = moyenne harmonique de la precision et du recall."
        )


# a small line at the bottom of every page with the tools we used
st.divider()
st.caption(
    "FraudGuard · Projet académique de détection de fraude e-commerce · "
    "Python + Pandas + SWI-Prolog + Janus + Streamlit"
)
