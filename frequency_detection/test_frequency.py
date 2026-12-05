
import pandas as pd
import janus_swi as janus

from pathlib import Path
from frequency import preparer_frequence


# ============================================================
# 1. CONFIGURATION DES FICHIERS
# ============================================================

# Recuperer le dossier contenant ce script
DOSSIER = Path(__file__).resolve().parent

# Chemins des fichiers necessaires
FICHIER_CSV = DOSSIER.parent / "data" / "orders1.csv"
FICHIER_PROLOG = DOSSIER / "frequency_rules.pl"


# ============================================================
# 2. CONVERSION DES VALEURS EN ATOMES PROLOG
# ============================================================

def convertir_en_atome(valeur):
    """
    Convertir une valeur Python en atome Prolog.
    Les caracteres speciaux sont proteges.
    """

    valeur = str(valeur)
    valeur = valeur.replace("\\", "\\\\")
    valeur = valeur.replace("'", "\\'")

    return "'" + valeur + "'"


# ============================================================
# 3. CHARGEMENT DU DATASET
# ============================================================

def charger_dataset():

    print("\n[1] CHARGEMENT DU DATASET")

    if not FICHIER_CSV.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {FICHIER_CSV}"
        )

    df = pd.read_csv(FICHIER_CSV)

    print("Dataset charge avec succes.")
    print("Nombre de commandes :", len(df))

    return df


# ============================================================
# 4. VERIFICATION DES DONNEES
# ============================================================

def verifier_dataset(df):

    print("\n[2] VERIFICATION DES DONNEES")

    colonnes = [
        "id_commande",
        "id_client",
        "date_commande",
        "methode_paiement",
        "id_appareil"
    ]

    for colonne in colonnes:

        if colonne not in df.columns:
            raise ValueError(
                f"Colonne manquante : {colonne}"
            )

        print(f"{colonne} : OK")

    # Convertir les dates en format datetime
    df["date_commande"] = pd.to_datetime(
        df["date_commande"],
        errors="coerce"
    )

    # Supprimer les commandes avec des donnees obligatoires manquantes
    df = df.dropna(
        subset=[
            "id_commande",
            "id_client",
            "date_commande"
        ]
    ).copy()

    print("\nNombre de commandes valides :", len(df))

    return df


# ============================================================
# 5. CHARGEMENT DES REGLES PROLOG
# ============================================================

def charger_regles():

    print("\n[3] CHARGEMENT DES REGLES PROLOG")

    if not FICHIER_PROLOG.exists():
        raise FileNotFoundError(
            f"Fichier Prolog introuvable : {FICHIER_PROLOG}"
        )

    janus.consult(str(FICHIER_PROLOG))

    print("Regles Prolog chargees avec succes.")


# ============================================================
# 6. TRANSMISSION DES DONNEES A PROLOG
# ============================================================

def transmettre_donnees(df):

    print("\n[4] TRANSMISSION DES DONNEES A PROLOG")

    # Supprimer les anciennes donnees de test
    janus.query_once(
        "retractall(attr(_, _, _))"
    )

    faits = []

    for _, ligne in df.iterrows():

        commande = convertir_en_atome(
            ligne["id_commande"]
        )

        client = convertir_en_atome(
            ligne["id_client"]
        )

        # Convertir la date en timestamp Unix
        date = int(
            pd.Timestamp(ligne["date_commande"]).timestamp()
        )

        # Attributs obligatoires
        faits.append(
            f"attr({commande}, id_client, {client})"
        )

        faits.append(
            f"attr({commande}, date_commande, {date})"
        )

        # Moyen de paiement
        methode = ligne["methode_paiement"]

        if pd.notna(methode):

            methode = convertir_en_atome(methode)

            faits.append(
                f"attr({commande}, methode_paiement, {methode})"
            )

        # Identifiant de l'appareil
        appareil = ligne["id_appareil"]

        if pd.notna(appareil):

            appareil = convertir_en_atome(appareil)

            faits.append(
                f"attr({commande}, id_appareil, {appareil})"
            )

    # Ajouter tous les faits dans la base Prolog
    requete = "maplist(assertz, [" + ",".join(faits) + "])"

    resultat = janus.query_once(requete)

    if resultat["truth"] is not True:
        raise RuntimeError(
            "Erreur lors de la transmission des donnees."
        )

    print("Transmission terminee avec succes.")
    print("Nombre de faits transmis :", len(faits))


# ============================================================
# 7. EXECUTION DES REGLES DE DETECTION
# ============================================================

def executer_detection():

    print("\n[5] EXECUTION DES REGLES DE DETECTION")

    resultats = []

    requete = janus.query(
        "risque(Id, frequence, Points, Raison)"
    )

    for resultat in requete:

        detection = {
            "id_commande": resultat["Id"],
            "points": resultat["Points"],
            "raison": resultat["Raison"]
        }

        resultats.append(detection)

    return resultats


# ============================================================
# 8. AFFICHAGE DES RESULTATS INDIVIDUELS
# ============================================================

def afficher_resultats(resultats):

    print("\n" + "=" * 60)
    print("          RESULTATS DE LA DETECTION")
    print("=" * 60)

    if not resultats:

        print("\nAucune anomalie de frequence detectee.")

        return

    for resultat in resultats:

        print("\nCommande :", resultat["id_commande"])
        print("Points de risque :", resultat["points"])
        print("Raison :", resultat["raison"])

        print("-" * 60)

    print("\nNombre total de detections :", len(resultats))


# ============================================================
# 9. CALCUL DU SCORE DE RISQUE PAR COMMANDE
# ============================================================

def calculer_scores_commandes(resultats):

    scores = {}

    # Correspondance entre les raisons et les regles
    regles = {
        "Frequence elevee": "R1",
        "Commandes rapprochees": "R2",
        "Moyens de paiement multiples": "R3",
        "Appareils multiples": "R4"
    }

    for resultat in resultats:

        commande = resultat["id_commande"]
        points = resultat["points"]
        raison = resultat["raison"]

        # Identifier la regle declenchee
        nom_regle = None

        for mot_cle, regle in regles.items():

            if mot_cle in raison:
                nom_regle = regle
                break

        if nom_regle is None:
            continue

        # Initialiser la commande si elle n'existe pas
        if commande not in scores:

            scores[commande] = {
                "R1": 0,
                "R2": 0,
                "R3": 0,
                "R4": 0
            }

        # Ne pas compter plusieurs fois la meme regle
        scores[commande][nom_regle] = max(
            scores[commande][nom_regle],
            points
        )

    # Calculer le score total de chaque commande
    for commande in scores:

        total = sum(scores[commande].values())

        # Le score maximal est de 50 points
        scores[commande]["total"] = min(total, 50)

    return scores


# ============================================================
# 10. AFFICHAGE DES SCORES PAR COMMANDE
# ============================================================

def afficher_scores_commandes(scores):

    print("\n" + "=" * 65)
    print("          SCORE DE RISQUE PAR COMMANDE")
    print("=" * 65)

    if not scores:

        print("\nAucune commande suspecte.")

        return

    for commande, details in sorted(scores.items()):

        print("\nCommande :", commande)

        print("R1 - Frequence elevee :", details["R1"], "points")
        print("R2 - Commandes rapprochees :", details["R2"], "points")
        print("R3 - Moyens de paiement :", details["R3"], "points")
        print("R4 - Appareils multiples :", details["R4"], "points")

        print("-" * 45)

        print(
            "SCORE FINAL :",
            details["total"],
            "/ 50"
        )

        print("-" * 65)

    print("\nNombre de commandes suspectes :", len(scores))


# ============================================================
# 11. RESUME DES DETECTIONS
# ============================================================

def afficher_resume(resultats, scores):

    print("\n" + "=" * 60)
    print("                  RESUME")
    print("=" * 60)

    total = len(resultats)

    score_total = sum(
        resultat["points"]
        for resultat in resultats
    )

    print("Nombre de detections :", total)
    print("Somme des points des detections :", score_total)

    # Nombre de detections par regle
    for nom_regle, mot_cle in [
        ("R1 - Frequence elevee", "Frequence elevee"),
        ("R2 - Commandes rapprochees", "Commandes rapprochees"),
        ("R3 - Moyens de paiement multiples", "Moyens de paiement multiples"),
        ("R4 - Appareils multiples", "Appareils multiples")
    ]:

        nombre = sum(
            mot_cle in resultat["raison"]
            for resultat in resultats
        )

        print(f"{nom_regle} : {nombre}")

    # Statistiques des scores par commande
    if scores:

        score_max = max(
            details["total"]
            for details in scores.values()
        )

        print(
            "\nNombre de commandes avec au moins une detection :",
            len(scores)
        )

        print("Score maximal observe :", score_max, "/ 50")

    print("\nAnalyse terminee.")


# ============================================================
# 12. PROGRAMME PRINCIPAL
# ============================================================

def main():

    print("=" * 60)
    print("       FREQUENCY FRAUD DETECTION")
    print("              PYTHON + JANUS")
    print("=" * 60)

    # Charger le dataset original
    df = charger_dataset()

    # Verifier les donnees
    df = verifier_dataset(df)

    # Preparer les donnees avec Pandas
    df = preparer_frequence(df)

    # Charger les regles Prolog
    charger_regles()

    # Transmettre les donnees
    transmettre_donnees(df)

    # Executer la detection
    resultats = executer_detection()

    # Afficher les detections individuelles
    afficher_resultats(resultats)

    # Calculer les scores par commande
    scores = calculer_scores_commandes(resultats)

    # Afficher les scores finaux
    afficher_scores_commandes(scores)

    # Afficher le resume
    afficher_resume(resultats, scores)


# ============================================================
# POINT D'ENTREE DU PROGRAMME
# ============================================================

if __name__ == "__main__":

    main()
