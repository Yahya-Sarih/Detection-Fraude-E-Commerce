import pandas as pd #bibliotheque 
def preparer_frequence(df):   #Prépare les données nécessaires à la détection
                               #des anomalies de fréquence des commandes
    

    # Créer une copie pour ne pas modifier le DataFrame original
    df = df.copy()
    # Convertir les dates en format datetime
    df["_date"] = pd.to_datetime(
        df["date_commande"],
        errors="coerce"
    )
    # Trier les commandes par client et par date
    df = df.sort_values(["id_client", "_date"])

    # Calculer le nombre de commandes précédentes par client
    df["frequence_nb_precedentes"] = (
        df.groupby("id_client").cumcount()
    )
    # Calculer le temps écoulé depuis la commande précédente
    df["frequence_intervalle_precedent"] = (
        df.groupby("id_client")["_date"]
        .diff()
        .dt.total_seconds()
    )
    # Indiquer si la commande précédente date de 120 secondes ou moins
    df["frequence_commande_rapide"] = (
        df["frequence_intervalle_precedent"] <= 120
    )
    # Supprimer la colonne temporaire
    df = df.drop(columns=["_date"])

    # Restaurer l'ordre initial des commandes
    df = df.sort_index()
    return df


if __name__ == "__main__":
    # Charger le dataset pour tester la fonction
    df = pd.read_csv("data/orders1.csv")

    # Préparer les données de fréquence
    resultat = preparer_frequence(df)

    # Afficher les informations concernant un client
    print(
        resultat[resultat["id_client"] == "C001"][
            [
                "id_commande",
                "id_client",
                "date_commande",
                "frequence_nb_precedentes",
                "frequence_intervalle_precedent",
                "frequence_commande_rapide"
            ]
        ]
    )
