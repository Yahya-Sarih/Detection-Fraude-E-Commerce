"""
test_amount.py - vérifie automatiquement la famille MONTANT.

Partie 1 : amount.py (pandas)        -> les 4 colonnes ajoutées sont justes
Partie 2 : amount_rules.pl (Prolog)  -> chaque règle se déclenche quand il faut
Partie 3 : les deux ensemble         -> les noms de colonnes Python = ceux lus par Prolog

Lancer depuis la racine du dépôt :
    python amount_detection/test_amount.py
"""

import math
import os
import sys
from pathlib import Path

import pandas as pd

# Sous Windows, janus doit savoir où SWI-Prolog est installé, sinon :
# "FATAL ERROR: Could not find system resources". (Même réglage que Douae.)
os.environ.setdefault("SWI_HOME_DIR", r"C:\Program Files\swipl")
import janus_swi as janus

ICI = Path(__file__).resolve().parent            # dossier amount_detection
sys.path.insert(0, str(ICI))                     # pour pouvoir importer amount.py
from amount import preparer

FICHIER_REGLES = ICI / "amount_rules.pl"

reussis = 0
rates = 0


def verifier(nom, obtenu, attendu):
    """Compare un résultat à ce qu'on attendait et affiche OK ou ECHEC."""
    global reussis, rates
    if obtenu == attendu:
        reussis += 1
        print(f"  OK     {nom}")
    else:
        rates += 1
        print(f"  ECHEC  {nom} -> attendu {attendu}, obtenu {obtenu}")


def est_vide(valeur):
    return isinstance(valeur, float) and math.isnan(valeur)


# =====================================================================
# PARTIE 1 : amount.py
# =====================================================================
print("\n[1] amount.py : preparer(df)")

# Petite table inventée, volontairement PAS dans l'ordre des dates.
# Client A : 100, 50, 80, puis 4000.   Client B : une seule commande.
commandes = pd.DataFrame({
    "id_commande":   ["a4", "a1", "b1", "a3", "a2"],
    "id_client":     ["A", "A", "B", "A", "A"],
    "montant":       [4000, 100, 600, 80, 50],
    "date_commande": ["2026-11-04 10:00", "2026-11-01 10:00", "2026-11-02 12:00",
                      "2026-11-03 10:00", "2026-11-02 10:00"],
})
copie_avant = commandes.copy()

resultat = preparer_montant(commandes)
ligne = {r["id_commande"]: r for r in resultat.to_dict(orient="records")}

verifier("a1 : 0 commande avant", ligne["a1"]["montant_nb_precedentes"], 0)
verifier("a2 : 1 commande avant", ligne["a2"]["montant_nb_precedentes"], 1)
verifier("a4 : 3 commandes avant", ligne["a4"]["montant_nb_precedentes"], 3)
verifier("b1 : 0 commande avant (autre client)", ligne["b1"]["montant_nb_precedentes"], 0)

verifier("a1 : pas de médiane (1re commande)", est_vide(ligne["a1"]["montant_mediane_precedente"]), True)
verifier("a3 : médiane de 100 et 50 = 75", ligne["a3"]["montant_mediane_precedente"], 75.0)
verifier("a4 : médiane de 100, 50, 80 = 80", ligne["a4"]["montant_mediane_precedente"], 80.0)

verifier("p95 = 95e percentile des montants",
         ligne["a1"]["montant_p95"], commandes["montant"].quantile(0.95))
verifier("p80 = 80e percentile des montants",
         ligne["a1"]["montant_p80"], commandes["montant"].quantile(0.80))

verifier("la table reçue n'est pas modifiée", commandes.equals(copie_avant), True)
verifier("l'ordre des lignes est conservé",
         list(resultat["id_commande"]), list(commandes["id_commande"]))
verifier("date_commande est inchangée",
         list(resultat["date_commande"]), list(commandes["date_commande"]))
verifier("exactement 4 colonnes ajoutées",
         sorted(set(resultat.columns) - set(commandes.columns)),
         sorted(["montant_nb_precedentes", "montant_mediane_precedente",
                 "montant_p95", "montant_p80"]))


# =====================================================================
# PARTIE 2 : amount_rules.pl
# =====================================================================
print("\n[2] amount_rules.pl : les règles b, c, d")

janus.consult(FICHIER_REGLES.as_posix())


def nouvelle_commande(id_commande, colonnes):
    """Efface les anciennes commandes, puis ajoute une commande inventée (faits attr)."""
    janus.query_once("retractall(attr(_, _, _))")
    for colonne, valeur in colonnes.items():
        janus.query_once(f"assertz(attr('{id_commande}', {colonne}, {valeur}))")


def points(id_commande):
    """Liste triée des points donnés par les règles montant pour cette commande."""
    # _P commence par _ : janus ne le renvoie pas à Python (il reste libre après findall)
    r = janus.query_once(f"findall(_P, risque('{id_commande}', montant, _P, _), L)")
    return sorted(r["L"])


P95, P80 = 5618.95, 243.96

nouvelle_commande("t1", {"montant": 9000, "montant_p95": P95})
verifier("c se déclenche (9000 > p95)", points("t1"), [10])

nouvelle_commande("t2", {"montant": 500, "montant_p95": P95})
verifier("c silencieuse (500 < p95)", points("t2"), [])

nouvelle_commande("t3", {"montant": 600, "montant_nb_precedentes": 1, "montant_p80": P80})
verifier("d se déclenche (nouveau client, 600 > p80)", points("t3"), [30])

nouvelle_commande("t4", {"montant": 600, "montant_nb_precedentes": 5, "montant_p80": P80})
verifier("d silencieuse (client connu)", points("t4"), [])

nouvelle_commande("t5", {"montant": 9000, "montant_nb_precedentes": 0,
                         "montant_p80": P80, "montant_p95": P95})
verifier("c et d ensemble (nouveau client, très gros montant)", points("t5"), [10, 30])

nouvelle_commande("t6", {"montant": 4000, "montant_nb_precedentes": 3,
                         "montant_mediane_precedente": 100})
verifier("b se déclenche (40 fois la médiane)", points("t6"), [40])

nouvelle_commande("t7", {"montant": 500, "montant_nb_precedentes": 3,
                         "montant_mediane_precedente": 100})
verifier("b silencieuse (sous le minimum de 1000 DH)", points("t7"), [])

nouvelle_commande("t8", {"montant": 1500, "montant_nb_precedentes": 3,
                         "montant_mediane_precedente": 1000})
verifier("b silencieuse (seulement 1.5 fois la médiane)", points("t8"), [])

nouvelle_commande("t9", {"montant": 4000, "montant_nb_precedentes": 1})
verifier("b silencieuse (pas d'historique)", points("t9"), [])

# Seuil dynamique : facteur 50 -> la règle b ne doit plus se déclencher
janus.query_once("retract(seuil(montant_facteur_mediane, _))")
janus.query_once("assertz(seuil(montant_facteur_mediane, 50))")
nouvelle_commande("t10", {"montant": 4000, "montant_nb_precedentes": 3,
                          "montant_mediane_precedente": 100})
verifier("seuil dynamique : facteur 50 rend b silencieuse", points("t10"), [])
janus.query_once("retract(seuil(montant_facteur_mediane, _))")
janus.query_once("assertz(seuil(montant_facteur_mediane, 3))")   # valeur d'origine


# =====================================================================
# PARTIE 3 : pandas puis Prolog, avec la petite table de la partie 1
# =====================================================================
print("\n[3] amount.py + amount_rules.pl ensemble")

janus.query_once("retractall(attr(_, _, _))")
for r in resultat.to_dict(orient="records"):
    for colonne in ["montant", "montant_nb_precedentes", "montant_mediane_precedente",
                    "montant_p95", "montant_p80"]:
        valeur = r[colonne]
        if not est_vide(valeur):
            janus.query_once(f"assertz(attr('{r['id_commande']}', {colonne}, {valeur}))")

verifier("a4 (4000 DH, médiane 80) reçoit b", 40 in points("a4"), True)
verifier("a2 (50 DH) ne reçoit rien", points("a2"), [])


# =====================================================================
print(f"\n{reussis} réussis, {rates} échoués")
sys.exit(1 if rates else 0)
