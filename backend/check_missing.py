import sys

import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "best_latest_dataset_extended.csv"
df = pd.read_csv(path, low_memory=False)
cols = ["qty_nameservers", "is_spf_domain", "time_domain_activation"]

print("NaN count:\n", df[cols].isna().sum())
print("\nNegative count:\n", (df[cols] < 0).sum())
print("\nZero count:\n", (df[cols] == 0).sum())
print("\nMin:\n", df[cols].min())

neg = df.loc[df.time_domain_activation < 0, "time_domain_activation"]
print(neg.value_counts().head(10))