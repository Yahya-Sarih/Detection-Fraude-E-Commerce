
import pandas as pd

# ==========================================
# 1. CHARGEMENT DU DATASET
# ==========================================

df = pd.read_csv("data/orders1.csv")

print("=" * 50)
print("       FREQUENCY FRAUD DETECTION")
print("=" * 50)

# ==========================================
# 2. APERCU DU DATASET
# ==========================================

print("\n[1] APERCU DU DATASET")
print(df.head())

print("\nNombre de commandes :", len(df))
print("Nombre de colonnes :", len(df.columns))


# ==========================================
# 3. VERIFICATION DES COLONNES
# ==========================================

print("\n[2] VERIFICATION DES COLONNES")

colonnes_necessaires = [
    "id_commande",
    "id_client",
    "date_commande",
    "methode_paiement",
    "id_appareil"
]

for colonne in colonnes_necessaires:
    if colonne in df.columns:
        print(f"{colonne} : OK")
    else:
        print(f"{colonne} : ABSENTE")

# Vérifier que toutes les colonnes existent
colonnes_absentes = [
    col for col in colonnes_necessaires
    if col not in df.columns
]

if colonnes_absentes:
    raise ValueError(
        f"Colonnes manquantes : {colonnes_absentes}"
    )


# ==========================================
# 4. VERIFICATION DES VALEURS MANQUANTES
# ==========================================

print("\n[3] VALEURS MANQUANTES")

print(df[colonnes_necessaires].isnull().sum())


# ==========================================
# 5. CONVERSION DES DATES
# ==========================================

print("\n[4] CONVERSION DES DATES")

df["date_commande"] = pd.to_datetime(
    df["date_commande"],
    errors="coerce"
)

print("Type de date :", df["date_commande"].dtype)

print("\nExemples de dates :")
print(df["date_commande"].head())


# ==========================================
# 6. METHODES DE PAIEMENT
# ==========================================

print("\n[5] METHODES DE PAIEMENT")

print(
    df["methode_paiement"]
    .value_counts(dropna=False)
)


# ==========================================
# 7. NOMBRE DE COMMANDES PAR CLIENT
# ==========================================

print("\n[6] NOMBRE DE COMMANDES PAR CLIENT")

commandes_par_client = (
    df.groupby("id_client")["id_commande"]
    .count()
    .sort_values(ascending=False)
)

print(commandes_par_client.head(10))


# ==========================================
# 8. FREQUENCE DES COMMANDES
# ==========================================

print("\n[7] ANALYSE DE FREQUENCE")

# Trier les commandes par client et par date
df = df.sort_values(
    by=["id_client", "date_commande"]
)

# Calculer le temps entre deux commandes
df["intervalle_precedent"] = (
    df.groupby("id_client")["date_commande"]
    .diff()
    .dt.total_seconds()
)

print(
    df[
        [
            "id_client",
            "id_commande",
            "date_commande",
            "intervalle_precedent"
        ]
    ].head(15)
)


# ==========================================
# 9. COMMANDES RAPPROCHEES
# ==========================================

print("\n[8] COMMANDES EFFECTUEES EN MOINS DE 2 MINUTES")

commandes_rapprochees = df[
    df["intervalle_precedent"] <= 120
]

print(commandes_rapprochees[
    [
        "id_client",
        "id_commande",
        "date_commande",
        "intervalle_precedent"
    ]
])

print(
    "\nNombre de commandes rapprochees :",
    len(commandes_rapprochees)
)


# ==========================================
# 10. RESUME
# ==========================================

print("\n" + "=" * 50)
print("              RESUME")
print("=" * 50)

print("Total commandes :", len(df))
print("Total clients :", df["id_client"].nunique())

print(
    "Commandes avec dates invalides :",
    df["date_commande"].isnull().sum()
)

print(
    "Commandes rapprochees :",
    len(commandes_rapprochees)
)

print("\nAnalyse terminee avec succes.")





# ==========================================
# 11. PREPARATION DES DONNEES POUR PROLOG
# ==========================================

print("\n[9] PREPARATION DES DONNEES POUR PROLOG")

# Copier uniquement les colonnes nécessaires
df_prolog = df[
    [
        "id_commande",
        "id_client",
        "date_commande",
        "methode_paiement",
        "id_appareil"
    ]
].copy()

# Convertir les dates en timestamps (secondes)
df_prolog["date_commande"] = (
    df_prolog["date_commande"].astype("int64") // 10**9
)

# Vérifier les données préparées
print(df_prolog.head())

# Exporter les données
df_prolog.to_csv(
    "frequency_detection/frequency_data.csv",
    index=False
)

print("\nFichier frequency_data.csv cree avec succes.")
