import pandas as pd
from fraud_engine import analyser

df = analyser()

# combien d'alertes ?

print(df["alerte"].sum(), "alertes sur", len(df), "commandes")

# top 10 most suspicious orders with their reasons 

pd.set_option("display.max_colwidth", None)   # don't cut the reasons
top = df.sort_values("Points", ascending=False).head(10)
print(top[["id_commande", "Points", "Raison"]].to_string(index=False))

#did we catch the frauds ?

print(pd.crosstab(df["type_fraude"], df["alerte"]))

