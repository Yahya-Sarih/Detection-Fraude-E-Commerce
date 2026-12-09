import pandas as pd


def preparer_incoherence(df):
    df = df.copy()

    # Dates converties dans des colonnes TEMPORAIRES :
    # date_creation_compte et date_commande restent intactes pour Prolog.
    df["_date_creation"] = pd.to_datetime(df["date_creation_compte"])
    df["_date_commande"] = pd.to_datetime(df["date_commande"])

    # Âge du compte en jours au moment de la commande
    df["incoherence_age_compte_jours"] = (
        df["_date_commande"].dt.normalize() - df["_date_creation"]
    ).dt.days

    df = df.drop(columns=["_date_creation", "_date_commande"])
    return df


if __name__ == "__main__":
    df = pd.read_csv("data/orders1.csv")
    resultat = preparer_incoherence(df)
    print(resultat[["id_commande", "id_client", "incoherence_age_compte_jours"]].to_string())
    print("Nombre de commandes :", len(resultat))
