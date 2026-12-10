import pandas as pd # import of the pandas library


def preparer_montant(df): # here i chose a function that will take a data frame and ads the blocs i would need to it , the engine would feed the data frame later .
    df = df.copy()
    df["_date"] = pd.to_datetime(df["date_commande"])#changing the type of date from string to actual date so we can sort based on it 
    df = df.sort_values(["id_client" , "_date"])# sorting by client and date that way the orders would be in order
    df["montant_nb_precedentes"] = df.groupby("id_client").cumcount()# counting how many orders were made by the client at the time of the order
    df["montant_mediane_precedente"] = df.groupby("id_client")["montant"].transform(
        lambda s: s.expanding().median().shift()) # calculating the mediane per each order based on the past orders
    df["montant_p95"] = df["montant"].quantile(0.95) 
    df["montant_p80"] = df["montant"].quantile(0.80)
    df = df.drop(columns = ["_date"])
    df = df.sort_index()
    return df 
if __name__ == "__main__":
    df = pd.read_csv("data/orders1.csv")
    resultat = preparer(df)
    print(resultat[resultat["id_client"]=="C001"][["montant" , "montant_nb_precedentes" , "montant_mediane_precedente" , "montant_p95" , "montant_p80"]])