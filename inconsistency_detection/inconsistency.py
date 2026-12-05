import pandas as pd

# 1. Lire le fichier
df = pd.read_csv("data/orders1.csv")

# 2. Transformer le texte des dates en vraies dates
df["date_creation_compte"] = pd.to_datetime(df["date_creation_compte"])
df["date_commande"] = pd.to_datetime(df["date_commande"])

# 3. Calculer l'âge du compte en jours
df["age_compte_jours"] = (df["date_commande"].dt.normalize() - df["date_creation_compte"]).dt.days

# 4. Afficher le résultat
print(df[["id_commande", "id_client", "age_compte_jours"]].to_string())
print("Nombre de commandes :", len(df))
