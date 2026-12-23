
import pandas as pd

df = pd.read_csv(
    "data/generated/combined_dataset.csv"
)

print("\nFIRST 5 RECORDS")
print(df.head())

print("\nDATASET INFORMATION")
print(df.info())

print("\nLABEL DISTRIBUTION")
print(df["label"].value_counts())

print("\nSOURCE DISTRIBUTION")
print(df["source"].value_counts())

print("\nMISSING VALUES")
print(df.isnull().sum())
