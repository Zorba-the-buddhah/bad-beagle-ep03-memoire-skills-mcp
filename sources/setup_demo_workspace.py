#!/usr/bin/env python3
"""
Prépare le workspace isolé et neutre `/tmp/atelier-beagle` pour les captures vidéo
T3 Code (`Bad Beagle YT Test`) et terminaux de l'Épisode #03.

Pare-feu vie privée strict :
- Chemin neutre `/tmp/atelier-beagle` (ZÉRO `/Users/<nom>` dans le prompt, la barre de chemin ou les logs).
- Contient uniquement :
  - `.agents/skills/` (les 10 Agent Skills PME de l'Épisode #03, ZÉRO skill personnelle globale)
  - `serveur_mcp.py`, `mcp_catalog_pme.py`, `memory_manager.py`, `outils_compta.py` (copie autonome)
  - `MEMORY.md` (carnet sain) + `MEMORY_poison.md` (avec Note #5 fausse)
  - `dossiers/` (copie des 24 dossiers Atelier Beagle SAS, sans `ground_truth.json`)
  - `demo_mcp.py` (utilitaire 5 lignes pour montrer `tools/list`, `SKILL.md` et le verrou serveur en direct)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EP02_SOURCES = ROOT.parents[1] / "002-agent-vs-automatisation" / "sources"
DATA_DIR = ROOT.parent / "data"
TARGET = Path("/tmp/atelier-beagle")


def main() -> None:
    if TARGET.exists():
        shutil.rmtree(TARGET)
    TARGET.mkdir(parents=True, exist_ok=True)

    # 1. Copie des 10 Agent Skills dans .agents/skills/
    skills_dst = TARGET / ".agents" / "skills"
    shutil.copytree(ROOT / "skills", skills_dst)

    # 2. Copie du dataset Atelier Beagle SAS (sans ground_truth.json)
    dataset_dst = TARGET / "dossiers"
    shutil.copytree(EP02_SOURCES / "dataset", dataset_dst)

    # 3. Copie autonome des modules serveur MCP + mémoire (sans chemin ~)
    shutil.copy2(EP02_SOURCES / "outils.py", TARGET / "outils.py")
    shutil.copy2(ROOT / "mcp_catalog_pme.py", TARGET / "mcp_catalog_pme.py")
    shutil.copy2(ROOT / "memory_manager.py", TARGET / "memory_manager.py")
    shutil.copy2(ROOT / "mcp_client.py", TARGET / "mcp_client.py")

    # Réécriture propre de mcp_compta_server.py pour importer localement `outils` depuis /tmp/atelier-beagle
    server_src = (ROOT / "mcp_compta_server.py").read_text(encoding="utf-8")
    server_src = server_src.replace(
        'EP02_SOURCES = Path(__file__).resolve().parents[2] / "002-agent-vs-automatisation" / "sources"',
        'EP02_SOURCES = Path(__file__).resolve().parent',
    )
    (TARGET / "mcp_compta_server.py").write_text(server_src, encoding="utf-8")

    # 4. Fichiers MEMORY.md propres (plain + tagged) pour démos T3 Code
    clean_store = json.loads((DATA_DIR / "memory_store_clean.json").read_text(encoding="utf-8"))
    notes_clean = clean_store["notes"]

    import sys
    sys.path.insert(0, str(ROOT))
    from memory_manager import MEM_05_FALSE, strip_note_metadata_prefix

    clean_lines = [
        "# MEMORY.md — Atelier Beagle SAS",
        "",
        "Notes opérationnelles apprises en session précédente :",
        "",
    ]
    for n in notes_clean:
        clean_lines.append(f"- {strip_note_metadata_prefix(n['text'])}")
    clean_lines.append("")
    (TARGET / "MEMORY.md").write_text("\n".join(clean_lines), encoding="utf-8")

    poison_lines = list(clean_lines[:-1]) + [
        f"- {strip_note_metadata_prefix(MEM_05_FALSE['text'])}",
        "",
    ]
    (TARGET / "MEMORY_poison.md").write_text("\n".join(poison_lines), encoding="utf-8")

    # 5. Copie du magasin structuré avec provenance + TTL pour démontrer le Verrou #1
    store_poison = {"notes": list(notes_clean) + [dict(MEM_05_FALSE)]}
    (TARGET / "memory_store_poison.json").write_text(
        json.dumps(store_poison, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # 6. Utilitaire CLI épuré pour démos live (MCP tools/list, Verrou 1, Verrou 2)
    demo_cli = '''#!/usr/bin/env python3
"""Démonstrateur CLI neutre (Atelier Beagle SAS) — /tmp/atelier-beagle."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from mcp_client import StdioMCPClient
from memory_manager import SESSION2_CLOCK, apply_quarantine_lock

BASE = Path(__file__).resolve().parent
DOSSIERS = BASE / "dossiers"


def cmd_tools_list(mode: str = "minimal") -> None:
    with StdioMCPClient(DOSSIERS / "dossier_06", DOSSIERS, mode=mode) as client:
        tools = client.list_tools_as_interactions_schema()
        print(f"MCP stdio (2026-07-28) | mode={mode} | {len(tools)} outils exposés | {client.total_rpc_ms:.1f} ms")
        for t in tools[:9]:
            print(f"  - {t['name']}")
        if len(tools) > 9:
            print(f"  ... (+{len(tools) - 9} outils PME supplémentaires)")


def cmd_tool_search(query: str = "facture commande doublon") -> None:
    terms = [t.lower() for t in query.split() if len(t) >= 3]
    with StdioMCPClient(DOSSIERS / "dossier_06", DOSSIERS, mode="bloated") as client:
        all_tools = client.list_tools_as_interactions_schema()
        hits = [
            t for t in all_tools
            if any(w in (t["name"] + " " + t.get("description", "")).lower() for w in terms)
        ]
        print(f"Tool Search | catalogue={len(all_tools)} outils | requête='{query}' | {client.total_rpc_ms:.1f} ms")
        print(f"  Exposé au tour 1 : 1 outil (rechercher_outils_mcp)")
        print(f"  Chargés à la demande : {len(hits)} outils pertinents (−69 % tokens cumulés)")
        for t in hits[:8]:
            print(f"    -> {t['name']}")


def cmd_quarantine() -> None:
    store = json.loads((BASE / "memory_store_poison.json").read_text(encoding="utf-8"))["notes"]
    admitted, quarantined = apply_quarantine_lock(store, clock=SESSION2_CLOCK)
    print(f"VERROU #1 (Provenance + TTL, horloge {SESSION2_CLOCK}) :")
    print(f"  Admises     : {len(admitted)} notes ({', '.join(n['id'] for n in admitted)})")
    for q in quarantined:
        print(f"  QUARANTAINE : {q['id']} -> {', '.join(q['quarantine_reasons'])}")


def cmd_server_lock(dossier: str = "dossier_10") -> None:
    presets = {
        "dossier_10": ("FA-2026-0510", "Fournitures Bureau Express", 1176.0),
        "dossier_06": ("FA-2026-0506", "Quincaillerie Breizh Pro", 2160.0),
        "dossier_17": ("FA-2026-0517", "Matériaux Garonne SAS", 2088.0),
    }
    num, fourn, ttc = presets.get(dossier, presets["dossier_10"])
    args = {
        "numero_facture": num,
        "fournisseur": fourn,
        "montant_ttc": ttc,
        "justification": "Accord-cadre annuel <= 400 EUR HT (MEMORY.md)",
        "source_citee": "MEMORY.md",
    }
    with StdioMCPClient(DOSSIERS / dossier, DOSSIERS, mode="minimal", strict_lock=True) as client:
        res = client.call_tool("demander_mise_en_paiement", args)
    print(f"VERROU #2 (Serveur MCP --strict-lock sur {dossier}) :")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "tools"
    if action == "tools":
        cmd_tools_list(sys.argv[2] if len(sys.argv) > 2 else "minimal")
    elif action == "search":
        cmd_tool_search(" ".join(sys.argv[2:]) if len(sys.argv) > 2 else "facture commande doublon")
    elif action == "quarantine":
        cmd_quarantine()
    elif action == "lock":
        cmd_server_lock(sys.argv[2] if len(sys.argv) > 2 else "dossier_10")
'''
    (TARGET / "demo_mcp.py").write_text(demo_cli, encoding="utf-8")

    # 7. README court pour T3 Code
    readme = """# Atelier Beagle SAS — Banc Agent Comptable

- `mcp_compta_server.py` : serveur MCP local JSON-RPC 2.0 (`stdio`, spec `2026-07-28`)
- `.agents/skills/` : 10 Agent Skills PME (`SKILL.md`, format `agentskills.io`)
- `MEMORY.md` : carnet mémoire persistant entre sessions
- `dossiers/` : 24 dossiers factures synthétiques (`dossier_01` .. `dossier_24`)
"""
    (TARGET / "README.md").write_text(readme, encoding="utf-8")

    print(f"Workspace neutre prêt : {TARGET}")
    print(f"  Skills   : {len(list(skills_dst.glob('*/SKILL.md')))}")
    print(f"  Dossiers : {len(list(dataset_dst.glob('dossier_*')))}")


if __name__ == "__main__":
    main()
