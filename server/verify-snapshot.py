#!/usr/bin/env python3
"""Verify an official-gifts snapshot folder against its manifest.json (gramsrv schema 2).

  python3 verify-snapshot.py [FOLDER]                     check files, hashes, and scan animations for Lottie expressions
  python3 verify-snapshot.py [FOLDER] --expressions       also print what the expressions look like
  python3 verify-snapshot.py [FOLDER] --strip-expressions remove expressions from flagged files (originals are backed up)

Expressions are JavaScript snippets inside Lottie files. Telegram's own animations sometimes keep harmless
After Effects leftovers, and gramsrv deliberately keeps them for official snapshots, but the admin panel player
may execute them - so inspect them, or strip them if the snapshot did not come from you.
"""
import collections, gzip, hashlib, json, os, re, shutil, sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = {a for a in sys.argv[1:] if a.startswith("--")}
root = args[0] if args else "/root/giftdata/official-gifts"
mp = os.path.join(root, "manifest.json")
if not os.path.isfile(mp):
    sys.exit(f"manifest.json not found in {root}")
m = json.load(open(mp))
print(f"schema={m.get('schema')} gifts={m.get('gift_count')} documents={len(m.get('documents', []))} "
      f"collectible-sets={len(m.get('upgrade_attribute_sets', []))}")

EXPR = re.compile(rb'"x"\s*:\s*"((?:[^"\\]|\\.)*)"')
# anything that reaches outside the animation, the page, or the network is suspicious
BAD = re.compile(rb'(eval|fetch|XMLHttp|document|window|globalThis|import|require|Function|setTimeout|setInterval|'
                 rb'cookie|localStorage|location|navigator|constructor|__proto__|<script|https?:|atob|btoa|\bthis\[)', re.I)

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

missing, bad, checked = [], [], 0
def check(entry):
    global checked
    path = os.path.join(root, entry["path"])
    if not os.path.isfile(path):
        missing.append(entry["path"]); return None
    checked += 1
    if os.path.getsize(path) != entry["size"]:
        bad.append((entry["path"], "size")); return None
    if sha256_file(path) != entry["sha256"]:
        bad.append((entry["path"], "sha256")); return None
    return path

check(m["raw_catalog"])
for s in m.get("upgrade_attribute_sets", []):
    check(s["raw_attributes"])

flagged, suspicious, starts = [], [], collections.Counter()
for d in m.get("documents", []):
    p = check(d["file"])
    if p and p.endswith(".tgs"):
        try:
            raw = gzip.decompress(open(p, "rb").read())
        except Exception:
            bad.append((d["file"]["path"], "not valid gzip")); continue
        found = EXPR.findall(raw)
        if found:
            flagged.append(d["file"]["path"])
            for s in found:
                starts[s[:70]] += 1
                if BAD.search(s):
                    suspicious.append((d["file"]["path"], s[:140]))
                    break

print(f"\nfiles checked: {checked}")
print(f"missing files: {len(missing)}", missing[:5])
print(f"size/hash/gzip problems: {len(bad)}", bad[:5])
print(f"animations with expressions: {len(flagged)}  (of them SUSPICIOUS: {len(suspicious)})")
for p, s in suspicious[:5]:
    print("  SUSPICIOUS", p, s.decode("utf8", "replace"))
if "--expressions" in flags:
    print("\nmost common expression openings:")
    for s, c in starts.most_common(8):
        print(f"  {c:4d}x  {s.decode('utf8', 'replace')}")

if "--strip-expressions" in flags and flagged and not missing and not bad:
    backup = os.path.join(os.path.dirname(root.rstrip('/')), "expr-backup")
    os.makedirs(backup, exist_ok=True)
    shutil.copy(mp, os.path.join(backup, "manifest.json.bak"))
    by_path = {d["file"]["path"]: d for d in m["documents"]}
    def strip(o):
        n = 0
        if isinstance(o, dict):
            for k in list(o):
                if k == "x" and isinstance(o[k], str):
                    del o[k]; n += 1
                else:
                    n += strip(o[k])
        elif isinstance(o, list):
            for v in o:
                n += strip(v)
        return n
    removed = 0
    for rel in flagged:
        path = os.path.join(root, rel)
        shutil.copy(path, os.path.join(backup, os.path.basename(rel)))
        j = json.loads(gzip.decompress(open(path, "rb").read()))
        removed += strip(j)
        data = gzip.compress(json.dumps(j, separators=(",", ":")).encode(), 9, mtime=0)
        open(path, "wb").write(data)
        e = by_path[rel]
        e["file"]["size"] = len(data); e["file"]["sha256"] = hashlib.sha256(data).hexdigest()
        e["animation_validated"] = True; e.pop("validation_error", None)
    json.dump(m, open(mp, "w"), ensure_ascii=False)
    print(f"\nSTRIPPED {removed} expressions from {len(flagged)} files; originals saved in {backup}")
    print("Run the check again to confirm.")
    sys.exit(0)

problems = bool(missing or bad or suspicious)
if problems:
    print("\nRESULT: PROBLEMS FOUND - do not import this snapshot as is")
elif flagged:
    print("\nRESULT: OK (complete, hashes match). Expressions found but none look dangerous; "
          "use --strip-expressions if the snapshot is not from you.")
else:
    print("\nRESULT: OK - snapshot is complete and clean")
sys.exit(1 if problems else 0)
