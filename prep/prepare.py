#!/usr/bin/env python3
"""Task 2 preprocessing.

Reads raw PDB files from prep/raw/, applies the chain/water filtering required
by the assessment, computes 5 A contact residues from heavy atoms only, and
writes prep/data.json ready to be inlined into index.html.

Only the Python standard library is required. Run from the repository root:

    python prep/prepare.py
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
OUT = ROOT / "data.json"
SUMMARY = ROOT / "contacts_summary.txt"

CUTOFF_A = 5.0
CUTOFF_SQ = CUTOFF_A * CUTOFF_A

SYSTEMS = {
    "1EMA": {
        "file": "1ema.pdb",
        "chains": ["A"],
        "keep_het": ["CRO"],
        "target": "het",
        "target_label": "CRO (chromophore)",
        "name": "Green fluorescent protein",
        "desc": "GFP 发色团 CRO 共价嵌在 A 链内，高亮其周围 5 Å 接触残基。",
    },
    "1M17": {
        "file": "1m17.pdb",
        "chains": ["A"],
        "keep_het": ["AQ4"],
        "target": "het",
        "target_label": "AQ4 (erlotinib)",
        "name": "EGFR kinase + erlotinib",
        "desc": "肺癌靶向药 AQ4 结合于 EGFR 激酶 A 链，高亮药物周围 5 Å 接触残基。",
    },
    "1BRS": {
        "file": "1brs.pdb",
        "chains": ["A", "D"],
        "keep_het": [],
        "target": "opposite_chain",
        "target_label": "opposing chain",
        "name": "Barnase / barstar complex",
        "desc": "A 链 barnase 与 D 链 barstar 紧密结合，高亮两条链界面上的 5 Å 接触残基。",
    },
}


def element_of(line, atom_name):
    """Element symbol from columns 77-78, with a name-based fallback."""
    elem = line[76:78].strip().upper()
    if elem:
        return elem
    cleaned = "".join(ch for ch in atom_name if ch.isalpha())
    if not cleaned:
        return ""
    two = cleaned[:2].upper()
    if two in {"CL", "BR", "FE", "ZN", "MG", "CA", "MN", "CU", "NA", "SE", "HG"}:
        return two
    return cleaned[0].upper()


def parse_atom(line):
    """Parse one ATOM/HETATM line into a dict, or return None if it must be dropped."""
    record = line[0:6].strip()
    if record not in {"ATOM", "HETATM"}:
        return None

    atom_name = line[12:16].strip()
    altloc = line[16]
    resn = line[17:20].strip().upper()
    chain = line[21]
    resi = line[22:26].strip()
    icode = line[26]
    elem = element_of(line, atom_name)

    # Keep only the primary (or 'A') alternate location.
    if altloc not in (" ", "A"):
        return None
    # Heavy atoms only.
    if not elem or elem in {"H", "D"}:
        return None
    # Remove water.
    if resn == "HOH":
        return None

    try:
        x = float(line[30:38])
        y = float(line[38:46])
        z = float(line[46:54])
    except ValueError:
        return None

    return {
        "record": record,
        "atom": atom_name,
        "resn": resn,
        "chain": chain,
        "resi": resi,
        "icode": icode,
        "elem": elem,
        "x": x,
        "y": y,
        "z": z,
        "line": line.rstrip("\n"),
    }


def load_system(cfg):
    text = (RAW / cfg["file"]).read_text(encoding="utf-8", errors="replace")
    kept_lines = []
    atoms = []

    for line in text.splitlines():
        rec = line[0:6].strip()
        if rec == "END":
            break
        if rec == "TER":
            continue  # rebuilt below
        atom = parse_atom(line)
        if atom is None:
            continue

        if atom["record"] == "HETATM":
            if atom["resn"] not in cfg["keep_het"]:
                continue
        else:  # ATOM
            if atom["chain"] not in cfg["chains"]:
                continue

        kept_lines.append(atom["line"])
        atoms.append(atom)

    # Rebuild explicit TER records between chains so 3Dmol parses chains cleanly.
    ordered = []
    last_chain = None
    for atom, raw in zip(atoms, kept_lines):
        if last_chain is not None and atom["chain"] != last_chain:
            ordered.append("TER")
        ordered.append(raw)
        last_chain = atom["chain"]
    ordered.append("TER")
    ordered.append("END")

    return "\n".join(ordered) + "\n", atoms


def residue_key(a):
    return (a["chain"], a["resi"], a["icode"], a["resn"])


def min_sq_distance(res_atoms, target_atoms):
    best = float("inf")
    for a in res_atoms:
        ax, ay, az = a["x"], a["y"], a["z"]
        for b in target_atoms:
            dx = ax - b["x"]
            dy = ay - b["y"]
            dz = az - b["z"]
            d2 = dx * dx + dy * dy + dz * dz
            if d2 < best:
                best = d2
                if best == 0.0:
                    return 0.0
    return best


def compute_contacts(cfg, atoms):
    protein = [a for a in atoms if a["record"] == "ATOM"]
    het = [a for a in atoms if a["record"] == "HETATM"]

    # Group candidate residues (protein atoms only).
    groups = {}
    for a in protein:
        groups.setdefault(residue_key(a), []).append(a)

    chain_atoms = {}
    for c in cfg["chains"]:
        chain_atoms[c] = [a for a in protein if a["chain"] == c]

    contacts = []
    for key, res_atoms in groups.items():
        chain, resi, icode, resn = key
        if cfg["target"] == "het":
            target = het
        else:  # opposite_chain
            other = [c for c in cfg["chains"] if c != chain]
            target = []
            for c in other:
                target.extend(chain_atoms.get(c, []))

        if not target:
            continue

        d2 = min_sq_distance(res_atoms, target)
        if d2 <= CUTOFF_SQ:
            # Stable label anchor: CA atom when available, otherwise centroid.
            ca = next((a for a in res_atoms if a["atom"] == "CA"), None)
            if ca is not None:
                pos = {"x": ca["x"], "y": ca["y"], "z": ca["z"]}
            else:
                n = len(res_atoms)
                pos = {
                    "x": sum(a["x"] for a in res_atoms) / n,
                    "y": sum(a["y"] for a in res_atoms) / n,
                    "z": sum(a["z"] for a in res_atoms) / n,
                }
            contacts.append({
                "chain": chain,
                "resi": int(resi) if resi.lstrip("-").isdigit() else resi,
                "icode": icode.strip(),
                "resn": resn,
                "minDist": round(math.sqrt(d2), 3),
                "pos": {"x": round(pos["x"], 3),
                        "y": round(pos["y"], 3),
                        "z": round(pos["z"], 3)},
            })

    contacts.sort(key=lambda r: (r["chain"], r["resi"], r["resn"]))
    return contacts


def main():
    data = {}
    summary = ["PDB  preprocessing summary", "cutoff = 5.0 A (heavy atoms only)", ""]

    for pdb_id, cfg in SYSTEMS.items():
        pdb_text, atoms = load_system(cfg)
        contacts = compute_contacts(cfg, atoms)
        if not contacts:
            raise RuntimeError(f"{pdb_id}: no contact residues found, check parsing rules")

        data[pdb_id] = {
            "name": cfg["name"],
            "desc": cfg["desc"],
            "targetLabel": cfg["target_label"],
            "chains": cfg["chains"],
            "pdbText": pdb_text,
            "contacts": contacts,
        }

        summary.append(f"{pdb_id}: {len(atoms):5d} atoms kept, "
                       f"{len(contacts):3d} contact residues, "
                       f"minDist range {min(c['minDist'] for c in contacts):.2f}-"
                       f"{max(c['minDist'] for c in contacts):.2f} A")
        summary.append("   " + ", ".join(
            f"{c['chain']}:{c['resn']}{c['resi']}({c['minDist']:.2f})"
            for c in contacts[:8]
        ) + (" ..." if len(contacts) > 8 else ""))

    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                   encoding="utf-8")
    SUMMARY.write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    print(f"\nwrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
