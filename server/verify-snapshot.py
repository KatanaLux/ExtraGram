#!/usr/bin/env python3
"""Verify an official-gifts snapshot folder against its manifest.json (gramsrv schema 2).

Checks: every referenced file exists, size and SHA-256 match, TGS files are valid gzip,
and (security) that no animation contains Lottie *expressions* (JavaScript) - official TGS never do,
and the admin panel player could execute them.
Usage: python3 verify-snapshot.py [/root/giftdata/official-gifts]
"""
import gzip, hashlib, json, os, re, sys

root = sys.argv[1] if len(sys.argv) > 1 else "/root/giftdata/official-gifts"
mp = os.path.join(root, "manifest.json")
if not os.path.isfile(mp):
    sys.exit(f"manifest.json not found in {root}")
m = json.load(open(mp))
print(f"schema={m.get('schema')} gifts={m.get('gift_count')} documents={len(m.get('documents', []))} "
      f"collectible-sets={len(m.get('upgrade_attribute_sets', []))}")

missing, bad, expr, checked = [], [], [], 0

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def check(entry):
    global checked
    path = os.path.join(root, entry["path"])
    if not os.path.isfile(path):
        missing.append(entry["path"]); return None
    checked += 1
    if os.path.getsize(path) != entry["size"]:
        bad.append((entry["path"], "size")); return None
    if sha256(path) != entry["sha256"]:
        bad.append((entry["path"], "sha256")); return None
    return path

check(m["raw_catalog"])
for s in m.get("upgrade_attribute_sets", []):
    check(s["raw_attributes"])
pat = re.compile(rb'"x"\s*:\s*"[^"\s]')
for d in m.get("documents", []):
    p = check(d["file"])
    if p and p.endswith(".tgs"):
        try:
            if pat.search(gzip.decompress(open(p, "rb").read())):
                expr.append(d["file"]["path"])
        except Exception:
            bad.append((d["file"]["path"], "not valid gzip"))

print(f"\nfiles checked: {checked}")
print(f"missing files: {len(missing)}", missing[:5])
print(f"size/hash/gzip problems: {len(bad)}", bad[:5])
print(f"animations with JavaScript expressions: {len(expr)}", expr[:5])
ok = not missing and not bad and not expr
print("\nRESULT:", "OK - snapshot is complete and clean" if ok else "PROBLEMS FOUND - do not import this snapshot as is")
sys.exit(0 if ok else 1)
