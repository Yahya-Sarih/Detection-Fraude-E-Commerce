import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# 1. Let Python find the engine (dashboard/ -> repo root -> integration/)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "integration"))
from fraud_engine import analyser


# 2. Run the engine once and keep the result
#    (Streamlit re-runs the whole file on every click; the cache avoids re-running Prolog each time)
@st.cache_data
def charger():
    return analyser()


st.set_page_config(page_title="Détection de fraude", layout="wide")
st.title("Détection de fraude e-commerce")
st.caption("Python (pandas) + Prolog (règles heuristiques) — Groupe 5")

df = charger()

# 3. Big numbers
c1, c2, c3 = st.columns(3)
c1.metric("Commandes", len(df))
c2.metric("Commandes avec un score", int((df["Points"] > 0).sum()))
c3.metric("Alertes (score ≥ 40)", int(df["alerte"].sum()))

# 4. Alerts table, most suspicious first
st.subheader("Commandes en alerte")
alertes = df[df["alerte"]].sort_values("Points", ascending=False).copy()
alertes["Raison"] = alertes["Raison"].apply(" | ".join)   # list -> readable text
st.dataframe(alertes[["id_commande", "Points", "Raison"]], use_container_width=True, hide_index=True)

# 5. Did we catch the frauds? (labels used ONLY to measure, never in the rules)
st.subheader("Évaluation : fraudes détectées par type")
st.dataframe(pd.crosstab(df["type_fraude"], df["alerte"]), use_container_width=True)
