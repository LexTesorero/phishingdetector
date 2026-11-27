import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

import features as F

df = pd.read_csv(sys.argv[1], low_memory=False).sample(300, random_state=0)
df = df.reset_index(drop=True)


def names(url):
    parsed, ext = F._parse(url)
    reg = ext.top_domain_under_public_suffix or parsed.hostname or ""
    host = ext.fqdn or parsed.hostname or ""
    nowww = host[4:] if host.startswith("www.") else host
    return host, nowww, reg


def work(url):
    host, nowww, reg = names(url)
    return {
        "ns_host": F._ns_count(host) if host else -1,
        "ns_nowww": F._ns_count(nowww) if nowww else -1,
        "ns_reg": F._ns_count(reg) if reg else -1,
        "spf_host": F._spf_flag(host) if host else -1,
        "spf_nowww": F._spf_flag(nowww) if nowww else -1,
        "spf_reg": F._spf_flag(reg) if reg else -1,
        "has_sub": nowww != reg,
    }


with ThreadPoolExecutor(max_workers=16) as pool:
    live = pd.DataFrame(list(pool.map(work, df.url)))

print("Match rate vs CSV (higher is better)\n")
for label, mask in [
    ("ALL rows", pd.Series(True, index=df.index)),
    ("WITH subdomain", live.has_sub),
    ("NO subdomain", ~live.has_sub),
]:
    print(f"{label}  (n={int(mask.sum())})")
    for col, truth in [("ns_host", "qty_nameservers"), ("ns_nowww", "qty_nameservers"),
                       ("ns_reg", "qty_nameservers"), ("spf_host", "is_spf_domain"),
                       ("spf_nowww", "is_spf_domain"), ("spf_reg", "is_spf_domain")]:
        ok = (live.loc[mask, col] == df.loc[mask, truth]).mean()
        print(f"  {col:10} {ok:.3f}")
    print()