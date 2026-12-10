
"""
test_frequency.py - vérifie automatiquement la famille FREQUENCE.

Partie 1 : frequency.py (Pandas)
    -> les colonnes ajoutées sont correctes.

Partie 2 : frequency_rules.pl (Prolog)
    -> les règles R1, R2, R3 et R4 se déclenchent correctement.

Partie 3 : Python + Prolog
    -> les données préparées par Pandas sont correctement transmises à Prolog.

Lancer depuis la racine du dépôt :
    python frequency_detection/test_frequency.py
"""

import os
import sys
from pathlib import Path

import pandas as pd

# Sous Windows, indiquer l'emplacement de SWI-Prolog
os.environ.setdefault("SWI_HOME_DIR", r"C:\Program Files\swipl")

import janus_swi as janus


# ============================================================
# CONFIGURATION
# ============================================================

ICI = Path(__file__).resolve().parent

sys.path.insert(0, str(ICI))

from frequency import preparer_frequence

FICHIER_REGLES = ICI / "frequency_rules.pl"

reussis = 0
rates = 0


# ============================================================
# FONCTIONS UTILITAIRES POUR LES TESTS
# ============================================================

def verifier(nom, obtenu, attendu):
    """Compare le résultat obtenu avec le résultat attendu."""

    global reussis, rates

    if obtenu == attendu:
        reussis += 1
        print(f"  OK     {nom}")
    else:
        rates += 1
        print(f"  ECHEC  {nom} -> attendu {attendu}, obtenu {obtenu}")


def est_vide(valeur):
    """Vérifie si une valeur est vide (NaN)."""

    return pd.isna(valeur)


def convertir_en_atome(valeur):
    """Convertit une valeur Python en atome Prolog."""

    valeur = str(valeur)
    valeur = valeur.replace("\\", "\\\\")
    valeur = valeur.replace("'", "\\'")

    return "'" + valeur + "'"


def vider_donnees():
    """Supprime les anciens faits attr/3 des tests."""

    janus.query_once("retractall(attr(_, _, _))")


def ajouter_commande(id_commande, client, date,
                     methode=None, appareil=None):
    """Ajoute les attributs d'une commande dans Prolog."""

    commande = convertir_en_atome(id_commande)
    client = convertir_en_atome(client)

    janus.query_once(
        f"assertz(attr({commande}, id_client, {client}))"
    )

    janus.query_once(
        f"assertz(attr({commande}, date_commande, {int(date)}))"
    )

    if methode is not None:
        methode = convertir_en_atome(methode)

        janus.query_once(
            f"assertz(attr({commande}, methode_paiement, {methode}))"
        )

    if appareil is not None:
        appareil = convertir_en_atome(appareil)

        janus.query_once(
            f"assertz(attr({commande}, id_appareil, {appareil}))"
        )


def points(id_commande):
    """Retourne les points attribués à une commande."""

    commande = convertir_en_atome(id_commande)

    resultat = janus.query_once(
        f"findall(_P, risque({commande}, frequence, _P, _), L)"
    )

    return sorted(resultat["L"])


def transmettre_dataframe(df):
    """Transmet les données préparées par Pandas à Prolog."""

    vider_donnees()

    for _, ligne in df.iterrows():

        date = int(
            pd.Timestamp(ligne["date_commande"]).timestamp()
        )

        ajouter_commande(
            id_commande=ligne["id_commande"],
            client=ligne["id_client"],
            date=date,
            methode=ligne["methode_paiement"],
            appareil=ligne["id_appareil"]
        )


# ============================================================
# PARTIE 1 : frequency.py (PANDAS)
# ============================================================

print("\n[1] frequency.py : preparer_frequence(df)")

# Petite table inventée, volontairement désordonnée.
commandes = pd.DataFrame({
    "id_commande": ["a3", "a1", "b1", "a2"],
    "id_client": ["A", "A", "B", "A"],
    "date_commande": [
        "2026-11-03 10:02:00",
        "2026-11-03 10:00:00",
        "2026-11-03 11:00:00",
        "2026-11-03 10:01:00"
    ],
    "methode_paiement": ["Card", "Card", "PayPal", "BankTransfer"],
    "id_appareil": ["D1", "D1", "D2", "D1"]
})

copie_avant = commandes.copy()

resultat = preparer_frequence(commandes)

# Accéder aux commandes par leur identifiant
ligne = {
    r["id_commande"]: r
    for r in resultat.to_dict(orient="records")
}

verifier(
    "a1 : aucune commande précédente",
    ligne["a1"]["frequence_nb_precedentes"],
    0
)

verifier(
    "a2 : une commande précédente",
    ligne["a2"]["frequence_nb_precedentes"],
    1
)

verifier(
    "a3 : deux commandes précédentes",
    ligne["a3"]["frequence_nb_precedentes"],
    2
)

verifier(
    "b1 : aucune commande précédente (autre client)",
    ligne["b1"]["frequence_nb_precedentes"],
    0
)

verifier(
    "a1 : aucun intervalle précédent",
    est_vide(ligne["a1"]["frequence_intervalle_precedent"]),
    True
)

verifier(
    "a2 : intervalle de 60 secondes",
    ligne["a2"]["frequence_intervalle_precedent"],
    60.0
)

verifier(
    "a3 : intervalle de 60 secondes",
    ligne["a3"]["frequence_intervalle_precedent"],
    60.0
)

verifier(
    "a2 : commande rapide",
    ligne["a2"]["frequence_commande_rapide"],
    True
)

verifier(
    "b1 : pas de commande rapide",
    ligne["b1"]["frequence_commande_rapide"],
    False
)

verifier(
    "le DataFrame original n'est pas modifié",
    commandes.equals(copie_avant),
    True
)

verifier(
    "l'ordre initial des commandes est conservé",
    list(resultat["id_commande"]),
    list(commandes["id_commande"])
)

verifier(
    "exactement 3 colonnes sont ajoutées",
    sorted(set(resultat.columns) - set(commandes.columns)),
    sorted([
        "frequence_nb_precedentes",
        "frequence_intervalle_precedent",
        "frequence_commande_rapide"
    ])
)


# ============================================================
# PARTIE 2 : frequency_rules.pl (PROLOG)
# ============================================================

print("\n[2] frequency_rules.pl : tests des règles R1, R2, R3 et R4")

janus.consult(FICHIER_REGLES.as_posix())


# ------------------------------------------------------------
# R1 : 5 commandes en 10 minutes -> 40 points (+ R2 : 5, commandes espacées de 60 s)
# ------------------------------------------------------------

vider_donnees()

for i in range(5):
    ajouter_commande(
        f"r1_{i+1}",
        "client_r1",
        1000 + i * 60
    )

verifier(
    "R1 : 5 commandes en 10 minutes",
    points("r1_1"),
    [5, 40]
)


# ------------------------------------------------------------
# R2 : 3 commandes consécutives avec intervalles <= 120 s
# ------------------------------------------------------------

vider_donnees()

for i in range(3):
    ajouter_commande(
        f"r2_{i+1}",
        "client_r2",
        2000 + i * 60
    )

verifier(
    "R2 : 3 commandes rapprochées",
    points("r2_1"),
    [5]
)


# ------------------------------------------------------------
# R3 : 3 moyens de paiement différents -> 3 points (+ R2 : 5, commandes espacées de 60 s)
# ------------------------------------------------------------

vider_donnees()

methodes = ["Card", "PayPal", "BankTransfer"]

for i, methode in enumerate(methodes):
    ajouter_commande(
        f"r3_{i+1}",
        "client_r3",
        3000 + i * 60,
        methode=methode
    )

verifier(
    "R3 : 3 moyens de paiement différents",
    points("r3_1"),
    [3, 5]
)


# ------------------------------------------------------------
# R4 : 2 appareils différents -> 2 points
# ------------------------------------------------------------

vider_donnees()

appareils = ["D1", "D2"]

for i, appareil in enumerate(appareils):
    ajouter_commande(
        f"r4_{i+1}",
        "client_r4",
        4000 + i * 60,
        appareil=appareil
    )

verifier(
    "R4 : 2 appareils différents",
    points("r4_1"),
    [2]
)


# ------------------------------------------------------------
# Test négatif : une seule commande ne doit rien déclencher
# ------------------------------------------------------------

vider_donnees()

ajouter_commande(
    "negative_1",
    "client_negative",
    5000,
    methode="Card",
    appareil="D1"
)

verifier(
    "Aucune règle ne se déclenche avec une seule commande",
    points("negative_1"),
    []
)


# ============================================================
# PARTIE 3 : PANDAS + PROLOG ENSEMBLE
# ============================================================

print("\n[3] frequency.py + frequency_rules.pl ensemble")

# Créer un petit groupe de 5 commandes
# Les commandes sont espacées de 60 secondes.
commandes_integration = pd.DataFrame({
    "id_commande": ["i1", "i2", "i3", "i4", "i5"],
    "id_client": ["client_integration"] * 5,
    "date_commande": [
        "2026-11-05 10:00:00",
        "2026-11-05 10:01:00",
        "2026-11-05 10:02:00",
        "2026-11-05 10:03:00",
        "2026-11-05 10:04:00"
    ],
    "methode_paiement": [
        "Card",
        "PayPal",
        "BankTransfer",
        "Card",
        "PayPal"
    ],
    "id_appareil": [
        "D1",
        "D2",
        "D1",
        "D2",
        "D1"
    ]
})

# Préparer les données avec Pandas
resultat_integration = preparer_frequence(
    commandes_integration
)

# Transmettre les données à Prolog
transmettre_dataframe(resultat_integration)

# Vérifier les intervalles calculés par Pandas
ligne_integration = {
    r["id_commande"]: r
    for r in resultat_integration.to_dict(orient="records")
}

verifier(
    "i2 : intervalle calculé par Pandas = 60 secondes",
    ligne_integration["i2"]["frequence_intervalle_precedent"],
    60.0
)

# Vérifier les règles Prolog sur la première commande
verifier(
    "i1 : R1, R2, R3 et R4 se déclenchent",
    points("i1"),
    [2, 3, 5, 40]
)


# ============================================================
# BILAN FINAL
# ============================================================

print("\n" + "=" * 60)
print("                 BILAN DES TESTS")
print("=" * 60)

print(f"\n{reussis} tests réussis")
print(f"{rates} tests échoués")

if rates == 0:
    print("\nTous les tests sont réussis !")
else:
    print("\nCertains tests ont échoué. Vérifie les résultats.")

sys.exit(1 if rates else 0)
