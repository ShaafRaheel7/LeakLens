
from pathlib import Path
import pandas as pd

DATASET_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "generated"
    / "combined_dataset.csv"
)

df = pd.read_csv(DATASET_PATH)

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
