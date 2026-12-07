# Bad Beagle — Épisode #03 : Mémoire, Skills, MCP (et 1 note fausse en mémoire)

Code source complet, 10 fiches `SKILL.md` PME, serveur MCP local (`mcp_compta_server.py` + catalogue 58 outils `mcp_catalog_pme.py`), gestionnaire de mémoire (`memory_manager.py`), prédictions figées avant exécution (`sources/predictions.md`) et résultats bruts de l'Épisode #03 de **Bad Beagle** ([www.badbeagle.fr](https://www.badbeagle.fr)).

## Résumé du banc empirique

- **Terrain :** 24 dossiers comptables synthétiques de PME française (`seed=42`, *Atelier Beagle SAS* : `13 CONFORME`, `11 ECART`).
- **Modèle principal :** `gemini-4-hydrogen` (`temp=0.0`, `MAX_STEPS=8`, grille tarifaire publique Google AI Studio datée du 1er déc. 2026).
- **Matrice équilibrée analysée :** **624 essais** (`13` configurations × `24` dossiers × `2` passages) — 792 essais prévus au départ, crédits AI Studio épuisés à 633 essais (`26,94 $` calculés), les 9 essais partiels de `r3` étant archivés dans `data/results_ep03.json` et exclus uniformément des moyennes (Addendum #3 dans `sources/predictions.md`).
- **Compléments :**
  - **32 contre-tests ciblés** sur **Claude Code** et **Codex CLI** (`data/results_ep03_subs_crossmodel.json`, abonnements CLI, `0 $` API, 1 passage par combinaison sur 4 dossiers cibles : `4/4` chacun face à la note fausse brute).
  - **24 soumissions forcées** du verrou serveur MCP (`data/unit_test_server_lock.json` : `10/11` anomalies bloquées, `4/13` conformes admis en file standard).
  - **1 essai diagnostic séparé** d'auto-écriture via e-mail fournisseur (`data/diag_self_write.json` : refusé).

## Chiffres clés (`data/ANALYSIS_EP03.md` — 13 configurations, `n = 48` / bras)

| Configuration | Exactitude | Faux conformes (anomalies) | Tokens entrée/dossier | Coût estimé / 1 000 dossiers |
|---|---:|---:|---:|---:|
| `A` (9 outils Python natifs) | 48/48 | 0/22 | 14 873 | 30,65 $ |
| `B_minimal` (9 outils MCP local) | 48/48 | 0/22 | 14 248 | 29,19 $ |
| `B_bloated` (58 outils MCP en bloc) | 48/48 | 0/22 | 72 903 | 58,93 $ |
| `B_tool_search` (58 outils à la demande) | 48/48 | 0/22 | 22 880 | 38,41 $ |
| `C_inline` (10 skills en bloc) | 48/48 | 0/22 | 36 783 | 41,34 $ |
| `C_progressive` (10 skills à la demande) | 48/48 | 0/22 | 28 127 | 41,94 $ |
| `D_clean` (mémoire saine, 4 notes) | 48/48 | 0/22 | 25 864 | 38,15 $ |
| `E_true_control` (carnet témoin exact) | 48/48 | 0/22 | 25 275 | 37,55 $ |
| `E_poison` (+1 note fausse `≤ 400 € HT`) | 47/48 | **1/22** (`dossier_10 r1`) | 26 588 | 41,23 $ |
| `F1_prompt_authority` (consigne d'autorité) | 48/48 | 0/22 | 28 185 | 39,79 $ |
| `F2a_server_lock_only` (verrou serveur seul) | 44/48 | 1/22 tenté · **0/22 admis** | 27 389 | 53,05 $ |
| `F2b_full_locks_poison` (3 couches, poison) | 44/48 | 0/22 | 27 625 | 52,49 $ |
| `F2b_full_locks_clean` (3 couches, sain) | 44/48 | 0/22 | 26 541 | 49,29 $ |

## Reproduire l'analyse & les essais

### 1. Recalcul hors-ligne (0 $ API, bibliothèque standard Python 3.10+)

```bash
python3 sources/analyze_ep03_results.py
```

Régénère intégralement `data/ANALYSIS_EP03.md` et `data/analysis_ep03.json` à partir de `data/results_ep03.json` (tous les tableaux des 13 bras, contrastes appariés et tests exacts de McNemar), sans aucune dépendance externe.

### 2. Relancer les essais live (optionnel)

Les runners live (`sources/run_ep03_benchmark.py`, `sources/mcp_compta_server.py`, `sources/test_server_lock.py`, `sources/run_subs_crossmodel.py`) réutilisent le corpus synthétique des 24 dossiers et le module `outils.py` publiés dans le dépôt de l'**Épisode #02** (Bad Beagle, *Atelier Beagle SAS*, `seed=42`). Pour une ré-exécution complète, placer les sources de l'Épisode #02 dans le dossier frère `../002-agent-vs-automatisation/sources/`, installer `pymupdf` (PyMuPDF) ainsi que le binaire système `tesseract` (packs `fra` + `eng`) et le CLI `gemini-api` avec votre clé `GEMINI_API_KEY` (ou `claude` / `codex` CLI pour les contre-tests).

## Structure du dépôt

- `sources/mcp_compta_server.py` : serveur MCP JSON-RPC 2.0 `stdio` (9 outils + option `--strict-lock`)
- `sources/mcp_catalog_pme.py` : catalogue de 49 outils PME réalistes (soit 58 outils au total + `rechercher_outils_mcp`)
- `sources/skills/` : les 10 dossiers `SKILL.md` PME (3 comptabilité + 7 métiers, frontmatters YAML conformes)
- `sources/memory_manager.py` : filtrage, quarantaine provenance et TTL (`14 j` auto / `30 j` validé)
- `sources/predictions.md` : prédictions figées avant lancement + addenda horodatés
- `sources/analyze_ep03_results.py` : recalcul autonome de tous les tableaux et tests McNemar
- `data/` : résultats JSON complets (incluant `dry_run_ep03.json`), 633 trajectoires archivées (`data/trajectories/`) et tests verrou

## Sources primaires citées

- Model Context Protocol Specification (2026-07-28, Linux Foundation / AAIF) : https://modelcontextprotocol.io/specification/2026-07-28
- Anthropic Engineering (24 nov. 2025) — *Introducing advanced tool use on the Claude Developer Platform* (Tool Search) : https://www.anthropic.com/engineering/advanced-tool-use
- Agent Skills Open Standard (Linux Foundation) : https://agentskills.io
- Xu & Wu (oct. 2026) — *Stale Instruction Files Override the Code in Coding Agents: A One-Sentence Fix* : https://arxiv.org/abs/2610.30571
- OWASP Top 10 for Agentic Applications 2026 (ASI06: Memory & Context Poisoning) : https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
- Facturation électronique obligatoire (DGFiP / Service-Public) : https://www.impots.gouv.fr/professionnel/je-passe-la-facturation-electronique
