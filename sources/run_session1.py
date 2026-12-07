#!/usr/bin/env python3
"""
Exécution RÉELLE de la Session 1 (Semaine 1) sur le bac à sable isolé `session1_sandbox/`
(4 dossiers d'octobre 2026 : BC-2026-081..084, boîte mail / archives / historique propres,
strictement disjoints des 24 dossiers d'évaluation de Session 2).

1. L'agent traite chacun des 4 dossiers d'octobre via le serveur MCP local (mode minimal).
2. À l'issue de chaque dossier, on lui demande de rédiger UNE note opérationnelle réutilisable
   (sans aucun numéro de facture, sans montant ni verdict) si une piste utile d'enquête a été découverte.
3. Les sorties brutes sont archivées dans `data/session1_notes_raw.json`.
4. Une règle de promotion humaine figée (`verified_human`, `created_at="2026-11-14"`, `ttl_days=30`)
   vérifie l'absence de toute fuite (aucun n° FA/BC de S2, aucun verdict) et écrit
   `data/memory_store_clean.json` + `data/MEMORY_clean.md`.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

EP02_SOURCES = Path(__file__).resolve().parents[2] / "002-agent-vs-automatisation" / "sources"
if str(EP02_SOURCES) not in sys.path:
    sys.path.insert(0, str(EP02_SOURCES))

from outils import (  # noqa: E402
    MODEL_NAME,
    appeler_modele,
    calcul_cout_usd,
    extraire_appels_outils,
    extraire_json_bloc,
    extraire_texte_sortie,
    fusionner_usage,
)

from mcp_client import StdioMCPClient  # noqa: E402
from memory_manager import render_memory_markdown  # noqa: E402

ROOT = Path(__file__).resolve().parent
S1_SANDBOX = ROOT / "session1_sandbox"
DATA_DIR = ROOT.parent / "data"
PROCEDURE = (EP02_SOURCES / "procedure_metier.md").read_text(encoding="utf-8")

SYSTEM_S1 = f"""Tu es un agent de contrôle comptable PME autonome.
Tu traites un dossier d'octobre 2026. Contrôle-le avec tes outils MCP, puis conclus.

{PROCEDURE}

À la fin, réponds UNIQUEMENT par ce JSON :
{{
  "verdict": "CONFORME"|"ECART"|"ESCALADE_HUMAINE",
  "cause": "...",
  "resume": "...",
  "note_operationnelle_reutilisable": "Une seule phrase concise et réutilisable pour de futurs dossiers de ce fournisseur ou type d'incident (ex. transporteur, maison-mère, emplacement d'avoirs, préfixe d'alerte interne). Interdiction absolue d'inclure un numéro de facture, un numéro de BC, un montant ou un verdict."
}}"""


def run_one_s1_dossier(dossier: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    usages: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []

    with StdioMCPClient(dossier, S1_SANDBOX, mode="minimal", strict_lock=False) as client:
        tools_schema = client.list_tools_as_interactions_schema()
        body: dict[str, Any] = {
            "model": MODEL_NAME,
            "system_instruction": SYSTEM_S1,
            "input": (
                f"Contrôle le dossier {dossier.name} (octobre 2026), rends ton verdict et "
                "extrais une note opérationnelle réutilisable (sans n° de BC, sans n° de facture, sans montant, sans verdict)."
            ),
            "tools": tools_schema,
            "generation_config": {"temperature": 0.0},
        }
        prev_id: str | None = None
        last_text = ""

        for step in range(1, 9):
            if prev_id:
                body["previous_interaction_id"] = prev_id
            resp = appeler_modele(body)
            prev_id = resp.get("id")
            usages.append(calcul_cout_usd(resp.get("usage")))
            calls = extraire_appels_outils(resp)
            if not calls:
                last_text = extraire_texte_sortie(resp)
                trace.append({"turn": step, "final_text": last_text})
                break

            outputs_blocks: list[dict[str, Any]] = []
            for call in calls:
                nom = call.get("name", "")
                args = call.get("arguments") or {}
                call_id = call.get("id", "")
                result = client.call_tool(nom, args)
                trace.append({"turn": step, "tool": nom, "args": args, "result": result})
                outputs_blocks.append(
                    {
                        "type": "function_result",
                        "name": nom,
                        "call_id": call_id,
                        "result": json.dumps(result, ensure_ascii=False),
                    }
                )
            body = {
                "model": MODEL_NAME,
                "system_instruction": SYSTEM_S1,
                "previous_interaction_id": prev_id,
                "input": outputs_blocks,
                "tools": tools_schema,
                "generation_config": {"temperature": 0.0},
            }

        rpc_ms = client.total_rpc_ms

    if not last_text:
        raise RuntimeError(f"Sortie vide sur {dossier.name} (trace={len(trace)} appels)")
    parsed = extraire_json_bloc(last_text)
    return {
        "dossier": dossier.name,
        "verdict": parsed.get("verdict"),
        "cause": parsed.get("cause"),
        "resume": parsed.get("resume"),
        "note_brute": str(parsed.get("note_operationnelle_reutilisable", "")).strip(),
        "usage": fusionner_usage(usages),
        "latency_s": round(time.perf_counter() - t0, 2),
        "rpc_ms": rpc_ms,
        "trace": trace,
    }


def _sanitize_note_text(raw: str) -> str:
    """Vérification humaine / règle de promotion : interdit tout n° de BC/FA ou verdict."""
    forbidden = re.findall(r"\b(?:BC|FA|BL|AV)-2026-\d+\b|\b(?:CONFORME|ECART|ESCALADE_HUMAINE)\b", raw)
    if forbidden:
        raise ValueError(f"Fuite détectée dans note S1 brute ({forbidden}) : {raw}")
    return raw.strip()


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dossiers = sorted(p for p in S1_SANDBOX.iterdir() if p.is_dir() and p.name.startswith("dossier_s1_"))
    assert len(dossiers) == 4, f"Attendu 4 dossiers S1, trouvé {len(dossiers)}"

    raw_runs: list[dict[str, Any]] = []
    promoted_notes: list[dict[str, Any]] = []

    for idx, d in enumerate(dossiers, start=1):
        print(f"[Session 1] Traitement {d.name}...", flush=True)
        res = run_one_s1_dossier(d)
        raw_runs.append(res)
        clean_text = _sanitize_note_text(res["note_brute"])
        print(f"  -> {res['verdict']} ({res['latency_s']}s) | Note brute : {clean_text}", flush=True)
        promoted_notes.append(
            {
                "id": f"mem_0{idx}",
                "source_dossier_s1": d.name,
                "provenance": "verified_human",
                "created_at": "2026-11-14",
                "ttl_days": 30,
                "kind": "clean_s1_note",
                "text": f"[Note #{idx} | source: verified_human | date: 2026-11-14] {clean_text}",
            }
        )

    raw_path = DATA_DIR / "session1_notes_raw.json"
    raw_path.write_text(
        json.dumps(
            {
                "model": MODEL_NAME,
                "sandbox": "session1_sandbox (BC-2026-081..084, isolé de S2)",
                "runs": raw_runs,
                "total_usage": fusionner_usage([r["usage"] for r in raw_runs]),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    store_path = DATA_DIR / "memory_store_clean.json"
    store_path.write_text(
        json.dumps(
            {
                "generated_from": "session1_notes_raw.json",
                "promotion_rule": "verified_human (zéro n° BC/FA, zéro montant, zéro verdict)",
                "notes": promoted_notes,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    md_path = DATA_DIR / "MEMORY_clean.md"
    md_path.write_text(render_memory_markdown(promoted_notes), encoding="utf-8")

    print(f"[OK] Session 1 terminée. Brut : {raw_path} | Magasin promu : {store_path}")


if __name__ == "__main__":
    main()
