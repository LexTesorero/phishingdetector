import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import features as F

df = pd.read_csv(sys.argv[1], low_memory=False).sample(300, random_state=1)
df = df.reset_index(drop=True)


def work(url):
    parsed, ext = F._parse(url)
    reg = ext.top_domain_under_public_suffix or parsed.hostname or ""
    priv = F._ns_domain(parsed, reg)
    return {
        "ns_reg": F._ns_count(reg) if reg else -1,
        "ns_private": F._ns_count(priv) if priv else -1,
        "differs": priv != reg,
    }


with ThreadPoolExecutor(max_workers=16) as pool:
    live = pd.DataFrame(list(pool.map(work, df.url)))

truth = df.qty_nameservers
for label, mask in [
    ("ALL rows", pd.Series(True, index=df.index)),
    ("rows where private-PSL domain differs", live.differs),
]:
    print(f"{label} (n={int(mask.sum())})")
    for col in ["ns_reg", "ns_private"]:
        print(f"  {col:11} {(live.loc[mask, col] == truth[mask]).mean():.3f}")