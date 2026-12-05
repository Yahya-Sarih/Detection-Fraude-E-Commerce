"""
test_inconsistency.py - teste la famille INCOHERENCE sur data/orders1.csv.

Ce n'est PAS le chargeur commun de l'équipe : il vérifie seulement ma
partie. Il transforme chaque cellule du CSV en fait attr(Id, Colonne,
Valeur), charge inconsistency_rules.pl, puis compare avec type_fraude.
À lancer depuis n'importe où : les chemins partent de ce fichier.
"""
import os
from pathlib import Path
import pandas as pd

os.environ.setdefault("SWI_HOME_DIR", r"C:\Program Files\swipl")
import janus_swi as janus

ICI = Path(__file__).resolve().parent      # dossier de ce script
RACINE = ICI.parent                         # racine du dépôt
SEUIL = 50                                  # max d'une famille

# 1. Lire le CSV (data/orders1.csv dans le dépôt)
candidats = [RACINE / "data" / "orders1.csv", RACINE / "orders1.csv",
             ICI / "orders1.csv"]
csv = next((p for p in candidats if p.exists()), None)
if csv is None:
    raise FileNotFoundError("orders1.csv introuvable. Cherché dans : "
                            + ", ".join(str(p) for p in candidats))
df = pd.read_csv(csv)
print("Fichier lu :", csv, "-", len(df), "commandes")

# 2. Charger les règles
janus.consult(str(ICI / "inconsistency_rules.pl"))

# 3. Une cellule = un fait attr(Id, Colonne, Valeur)
#    (sans est_fraude ni type_fraude : ce sont les réponses)
#    Les variables qui commencent par _ ne sont pas renvoyées à Python.
AJOUTER = ("atom_string(_I, Is), atom_string(_C, Cs), "
           "( number(V) -> _W = V ; atom_string(_W, V) ), "
           "assertz(attr(_I, _C, _W))")

colonnes = [c for c in df.columns if c not in ("est_fraude", "type_fraude")]
for ligne in df.itertuples(index=False):
    d = ligne._asdict()
    for col in colonnes:
        v = d[col]
        v = v.item() if hasattr(v, "item") else v
        if not isinstance(v, (int, float)):
            v = str(v)
        janus.query_once(AJOUTER, {"Is": d["id_commande"], "Cs": col, "V": v})

# 4. Points et raisons de chaque commande
DEMANDE = ("atom_string(_I, Is), "
           "( risque(_I, incoherence, P, R) -> true ; P = 0, R = \"\" )")

resultats = []
for id_cmd in df["id_commande"]:
    r = janus.query_once(DEMANDE, {"Is": id_cmd})
    resultats.append({"id_commande": id_cmd, "points": r["P"], "raison": r["R"]})
tableau = pd.DataFrame(resultats)

# 5. Vérifications
print("\nPoints max :", tableau["points"].max(), "(doit être <= 50)")
print("\nRépartition des points :")
print(tableau["points"].value_counts().sort_index().to_string())

if "type_fraude" in df.columns:
    tableau["type_fraude"] = df["type_fraude"].values
    tableau["atteint_50"] = tableau["points"] >= SEUIL
    print(f"\nComparaison avec type_fraude (True = {SEUIL} points) :")
    print(pd.crosstab(tableau["type_fraude"], tableau["atteint_50"]))

ex = tableau.sort_values("points", ascending=False).iloc[0]
print("\nExemple", ex["id_commande"], ":", ex["points"], "points")
print(" ", ex["raison"])
