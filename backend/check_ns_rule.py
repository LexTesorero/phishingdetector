import sys

import pandas as pd

import features as F

df = pd.read_csv(sys.argv[1], low_memory=False)


def split(u):
    parsed, ext = F._parse(u)
    reg = ext.top_domain_under_public_suffix or parsed.hostname or ""
    sub = ext.subdomain.lower()
    if sub.startswith("www."):
        sub = sub[4:]
    elif sub == "www":
        sub = ""
    return reg, bool(sub)


parts = df.url.map(split)
df["reg"] = [p[0] for p in parts]
df["has_sub"] = [p[1] for p in parts]

sub = df[df.has_sub]
print("Subdomained rows: NS==0 share by label")
print(sub.groupby("phishing").qty_nameservers.apply(lambda s: (s == 0).mean()).round(3))

print("\nTop registrable domains among subdomained rows")
g = sub.groupby("reg").agg(
    n=("url", "size"),
    ns_zero=("qty_nameservers", lambda s: (s == 0).mean()),
    ns_fail=("qty_nameservers", lambda s: (s == -1).mean()),
    ns_mean=("qty_nameservers", "mean"),
    phish=("phishing", "mean"),
)
print(g.sort_values("n", ascending=False).head(25).round(3).to_string())