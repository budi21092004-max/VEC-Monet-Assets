#!/usr/bin/env python3
"""
make_manifest.py - tambah skin baru ke manifest.json + versions.json (repo VEC-Monet-Assets).

Mode TAMBAH: skin yang sudah ada di manifest.json TIDAK disentuh (tidak perlu file lamanya).
Hanya file di folder models/ yang belum ada di manifest yang ditambahkan.

Pemakaian (di folder repo, mis. di Termux):
    python make_manifest.py              # tambah semua skin baru di models/
    python make_manifest.py --force      # hitung ulang skin yang namanya ada di models/ (untuk mengganti file skin lama)
    python make_manifest.py --tag v0.2.0 # pindah ke release lain (SEMUA file harus ada di release itu)

Langkah: taruh nama.dff + nama.txd (huruf kecil, nama sama) di models/, jalankan script,
unggah dff/txd baru ke GitHub Release, lalu unggah manifest.json + versions.json ke repo.
Gender perempuan: tulis nama skin di female.txt (satu per baris).
"""
import argparse, hashlib, json, os, sys

REPO = "budi21092004-max/VEC-Monet-Assets"
START_ID = 20000

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def write_text(path, text):
    # newline="\n": SHA manifest tidak berubah oleh CRLF
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

def entry(models, name, vec_id, female):
    d, t = os.path.join(models, name + ".dff"), os.path.join(models, name + ".txd")
    e = {"vec_id": vec_id, "name": name}
    if name in female:
        e["gender"] = "F"
    e["dff"] = {"file": name + ".dff", "bytes": os.path.getsize(d), "sha256": sha256(d)}
    e["txd"] = {"file": name + ".txd", "bytes": os.path.getsize(t), "sha256": sha256(t)}
    return e

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="models")
    ap.add_argument("--tag", default=None, help="tag Release (default: ikut base_url manifest lama, atau v0.1.0)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if not os.path.isdir(a.models):
        sys.exit("folder tidak ada: " + a.models)
    names = sorted({os.path.splitext(f)[0] for f in os.listdir(a.models) if f.lower().endswith((".dff", ".txd"))})
    bad = [n for n in names if not (os.path.isfile(os.path.join(a.models, n + ".dff")) and os.path.isfile(os.path.join(a.models, n + ".txd")))]
    if bad:
        sys.exit("dff/txd tidak lengkap untuk: " + ", ".join(bad))
    if not names:
        sys.exit("tidak ada file di " + a.models)

    manifest = {"schema": 1, "version": "0.1.0", "base_url": "", "skins": []}
    if os.path.isfile("manifest.json"):
        manifest = json.load(open("manifest.json", encoding="utf-8"))
    manifest.setdefault("skins", [])
    if a.tag:
        manifest["base_url"] = "https://github.com/%s/releases/download/%s/" % (REPO, a.tag)
        manifest["version"] = a.tag.lstrip("v")
    elif not manifest.get("base_url"):
        manifest["base_url"] = "https://github.com/%s/releases/download/v0.1.0/" % REPO

    female = set()
    if os.path.isfile("female.txt"):
        female = {l.strip() for l in open("female.txt", encoding="utf-8") if l.strip()}

    by_name = {s["name"]: i for i, s in enumerate(manifest["skins"])}
    next_id = max([START_ID] + [int(s["vec_id"]) for s in manifest["skins"]]) + 1
    added, updated = [], []
    for n in names:
        if n in by_name:
            if a.force:
                i = by_name[n]
                old = manifest["skins"][i]
                new = entry(a.models, n, old["vec_id"], female)
                if "engine_slot" in old:
                    new["engine_slot"] = old["engine_slot"]
                manifest["skins"][i] = new
                updated.append(n)
        else:
            manifest["skins"].append(entry(a.models, n, next_id, female))
            added.append("%s (vec_id %d)" % (n, next_id))
            next_id += 1

    if not added and not updated:
        sys.exit("tidak ada yang berubah (semua skin di models/ sudah ada di manifest; pakai --force untuk menggantinya)")

    mtxt = json.dumps(manifest, indent=2) + "\n"
    write_text("manifest.json", mtxt)
    versions = {}
    if os.path.isfile("versions.json"):
        try:
            versions = json.load(open("versions.json", encoding="utf-8"))
        except Exception:
            versions = {}
    versions["version"] = manifest.get("version", "0.1.0")
    versions["manifest"] = "manifest.json"
    versions["manifest_sha256"] = hashlib.sha256(mtxt.encode("utf-8")).hexdigest()
    write_text("versions.json", json.dumps(versions, indent=2) + "\n")

    print("Ditambah :", ", ".join(added) or "-")
    print("Diganti  :", ", ".join(updated) or "-")
    print("Base URL :", manifest["base_url"])
    print("Selesai. Unggah dff/txd BARU ke Release, lalu unggah manifest.json + versions.json ke repo.")

if __name__ == "__main__":
    main()
