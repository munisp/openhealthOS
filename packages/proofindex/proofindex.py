"""proofindex@1.1.0 — the meta-layer for "the checksum is the contract".

Every demo surface on the platform carries a sha256 stamp over its own
canonical body. Until now each board asked the reader to trust that the
stamp matched. proofindex closes that loop: it re-reads every committed
evidence payload, recomputes the stamp, and publishes a verdict per
payload — green "verified", red "drift", or a named refusal.

Doctrines enforced here:

- The checksum is the contract — and the contract covers the STRING,
  not just the bytes (row 201). A stamp that is not 64 lowercase hex
  characters is "non-canonical-stamp", a named verdict, never a silent
  mismatch.
- Fail closed, never crash (row 202): a missing file is "absent", a
  corrupt file is "malformed", a missing stamp is "unstamped", a
  non-ASCII stamp is "malformed-stamp" — all stated verdicts. The
  hmac.compare_digest TypeError hole is guarded at construction time:
  the presented stamp is proven str+ASCII before any comparison.
- Absence is not a value: a payload that is not on disk is reported
  absent, never treated as verified, never treated as drift.
- Coverage is a gate, not a hope (row 205 lesson — wave 6 shipped
  anchorproof.json without registering it here, and for one wave the
  estate had a stamped payload the index did not know about):
  scan_stamped() walks the surface directories, and coverage() names
  every stamped file the registry does NOT know as "unregistered". A
  registry that can silently fall behind is a blind spot; the scan
  makes falling behind loud.
- The self-exclusion is declared data, not a hidden skip:
  SELF_EXCLUDED names proofindex.json with its reason — the index
  cannot stamp its own stamp. The coverage report must account for
  every stamped file on disk as registered OR declared self-excluded;
  anything else is unregistered, and unregistered is a failure.
- Two canonicalization contracts exist in the estate, pinned here as
  data, not discovered by accident:
    "compact"      — json.dumps(body, sort_keys=True,
                                 separators=(",", ":"))          [ensure_ascii=True]
    "spaced-utf8"  — json.dumps(body, sort_keys=True,
                                ensure_ascii=False)              [default separators]
  A payload that verifies under a DIFFERENT contract than its registry
  entry records is "contract-mismatch" (amber): the evidence is intact
  but the registry is stale — stated, never silent.
- Freshness is a gate, not a hope (ADR-0080 — the wave-17 blind
  spot: routing moved to @1.2.0 and geointproof.json kept claiming
  @1.1.0 while every gate stayed green, because the determinism meta
  gate compares run-vs-run, never run-vs-committed). freshness_report
  takes an INJECTED runner — proofindex never spawns a subprocess,
  the executor is injected like a clock — and names every payload
  whose committed bytes differ from what its exporter produces today
  as "stale" (red). Determinism proves run-to-run sameness; freshness
  proves the committed evidence IS the current machinery's output.
- The index cannot stamp its own stamp. proofindex.json carries a
  compact-contract stamp over everything except the sha256 key; its
  integrity is pinned by the determinism + stamp-contract tests in
  test_proofindex.py, and it appears in SELF_EXCLUDED, not PAYLOADS.

Stdlib only (ADR-0005). No clocks are read here — verify_all takes the
timestamp from its caller.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os

PROOFINDEX_VERSION = "proofindex@1.2.0"

_HEX = frozenset("0123456789abcdef")


def _canon_compact(body: dict) -> str:
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"))
        .encode()).hexdigest()


def _canon_spaced_utf8(body: dict) -> str:
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False)
        .encode()).hexdigest()


#: The two stamp contracts in the estate, as data. Any future payload
#: must pick one and register below — a third variant is a defect.
CONTRACTS = {
    "compact": _canon_compact,
    "spaced-utf8": _canon_spaced_utf8,
}

#: Every stamped evidence payload in the tree, in stable display order.
#: path is repo-relative; contract is the one its exporter uses;
#: exporter is the module that produces it (evidence provenance).
PAYLOADS = [
    {"path": "apps/pwa/tamperproof.json", "contract": "compact",
     "exporter": "packages/travelpass/demo_tamper.py",
     "title": "Tamper-gate evidence"},
    {"path": "apps/pwa/deployproof.json", "contract": "compact",
     "exporter": "packages/travelpass/demo_deploy.py",
     "title": "Deployment-seam proof"},
    {"path": "apps/pwa/anchorproof.json", "contract": "compact",
     "exporter": "packages/ledgeranchor/demo_ledgeranchor.py",
     "title": "External notary proof"},
    {"path": "apps/pwa/shipproof.json", "contract": "compact",
     "exporter": "packages/shipgate/demo_shipgate.py",
     "title": "Production-readiness gate"},
    {"path": "apps/pwa/inferproof.json", "contract": "compact",
     "exporter": "packages/inferlock/demo_inferlock.py",
     "title": "Deterministic-inference proof"},
    {"path": "apps/pwa/kgproof.json", "contract": "compact",
     "exporter": "packages/kgraph/demo_kgraph.py",
     "title": "Knowledge-graph seam proof"},
    {"path": "apps/pwa/geoproof.json", "contract": "compact",
     "exporter": "packages/geolock/demo_geolock.py",
     "title": "Coordinate-governance proof"},
    {"path": "apps/pwa/geointproof.json", "contract": "compact",
     "exporter": "packages/geoint/demo_geoint.py",
     "title": "Geospatial-pipeline proof"},
    {"path": "apps/pwa/geodesyproof.json", "contract": "compact",
     "exporter": "packages/geodesy/demo_geodesy.py",
     "title": "Geodesy-convergence proof"},
    {"path": "apps/pwa/geoexportproof.json", "contract": "compact",
     "exporter": "packages/geoexport/demo_geoexport.py",
     "title": "Export-gate proof"},
    {"path": "apps/pwa/geostructureproof.json", "contract": "compact",
     "exporter": "packages/geostructure/demo_geostructure.py",
     "title": "Structure-gate proof"},
    {"path": "apps/pwa/georuntimeproof.json", "contract": "compact",
     "exporter": "packages/georuntime/demo_georuntime.py",
     "title": "Cross-runtime geodesy proof"},
    {"path": "apps/pwa/idseamproof.json", "contract": "compact",
     "exporter": "packages/idseam/demo_idseam.py",
     "title": "Identity-seam proof"},
    {"path": "apps/pwa/freshproof.json", "contract": "compact",
     "exporter": "packages/freshproof/demo_freshproof.py",
     "title": "Freshness-gate proof"},
    {"path": "apps/pwa/refreshproof.json", "contract": "compact",
     "exporter": "packages/refreshproof/demo_refreshproof.py",
     "title": "Refresh-rail proof"},
    {"path": "apps/pwa/shellproof.json", "contract": "compact",
     "exporter": "packages/shellproof/demo_shellproof.py",
     "title": "Shell-gate proof"},
    {"path": "apps/pwa/adrproof.json", "contract": "compact",
     "exporter": "packages/adrchain/demo_adrchain.py",
     "title": "ADR-chain proof"},
    {"path": "apps/pwa/ledgerproof.json", "contract": "compact",
     "exporter": "packages/ledgergate/demo_ledgergate.py",
     "title": "Ledger-gate proof"},
    {"path": "apps/pwa/atomproof.json", "contract": "compact",
     "exporter": "packages/payloadio/demo_payloadio.py",
     "title": "Atomic-write proof"},
    {"path": "apps/pwa/storageproof.json", "contract": "compact",
     "exporter": "packages/storageport/demo_storageport.py",
     "title": "Storage-port proof"},
    {"path": "apps/pwa/sketchproof.json", "contract": "compact",
     "exporter": "packages/sketchport/demo_sketchport.py",
     "title": "Sketch-rollup proof"},
    {"path": "apps/pwa/medproof.json", "contract": "compact",
     "exporter": "packages/medgemma/demo_medgemma.py",
     "title": "MedGemma external-inference proof"},
    {"path": "apps/pwa/csvproof.json", "contract": "compact",
     "exporter": "packages/csvpath/demo_csvpath.py",
     "title": "CSVPath clean-room validation proof"},
    {"path": "apps/pwa/xlsxproof.json", "contract": "compact",
     "exporter": "packages/xlsxport/demo_xlsxport.py",
     "title": "XLSXPort clean-room workbook proof"},
    {"path": "apps/pwa/docxproof.json", "contract": "compact",
     "exporter": "packages/docxport/demo_docxport.py",
     "title": "DOCXPort clean-room document proof"},
    {"path": "apps/pwa/pdfproof.json", "contract": "compact",
     "exporter": "packages/pdfport/demo_pdfport.py",
     "title": "PDFPort clean-room document proof"},
    {"path": "apps/pwa/slidesproof.json", "contract": "compact",
     "exporter": "packages/pptxport/demo_pptxport.py",
     "title": "PPTXPort clean-room presentation proof"},
    {"path": "apps/pwa/dicomproof.json", "contract": "compact",
     "exporter": "packages/dicomport/demo_dicomport.py",
     "title": "DICOMPort clean-room imaging proof"},
    {"path": "apps/pwa/hl7proof.json", "contract": "compact",
     "exporter": "packages/hl7port/demo_hl7port.py",
     "title": "HL7v2Port clean-room messaging proof"},
    {"path": "apps/pwa/mjepaproof.json", "contract": "compact",
     "exporter": "packages/mjepa/demo_mjepa.py",
     "title": "MJEPA external-encoder proof"},
    {"path": "apps/pwa/vectorproof.json", "contract": "compact",
     "exporter": "packages/vectorport/demo_vectorport.py",
     "title": "VectorPort clean-room embedding-index proof"},
    {"path": "apps/pwa/groundproof.json", "contract": "compact",
     "exporter": "packages/groundcite/demo_groundcite.py",
     "title": "GroundCite citation-verification proof"},
    {"path": "apps/pwa/deriveproof.json", "contract": "compact",
     "exporter": "packages/derive/demo_derive.py",
     "title": "DeriveProof ratified-score-registry proof"},
    {"path": "apps/pwa/imgproof.json", "contract": "compact",
     "exporter": "packages/imgfinding/demo_imgfinding.py",
     "title": "ImgProof image-finding evidence-rail proof"},
    {"path": "apps/pwa/toolproof.json", "contract": "compact",
     "exporter": "packages/mcptools/demo_mcptools.py",
     "title": "ToolProof governed tool-call rail proof"},
    {"path": "apps/pwa/cdsproof.json", "contract": "compact",
     "exporter": "packages/cdshooks/demo_cdshooks.py",
     "title": "CDSProof decision-support suggestion rail proof"},
    {"path": "apps/pwa/chartproof.json", "contract": "compact",
     "exporter": "packages/charteval/demo_charteval.py",
     "title": "ChartProof draft-evaluation rail proof"},
    {"path": "apps/pwa/disclosureproof.json", "contract": "compact",
     "exporter": "packages/disclosuregate/demo_disclosuregate.py",
     "title": "DisclosureProof error-rate disclosure rail proof"},
    {"path": "apps/pwa/deviceproof.json", "contract": "compact",
     "exporter": "packages/devicegate/demo_devicegate.py",
     "title": "DeviceProof device-capability floor proof"},
    {"path": "apps/pwa/reviewproof.json", "contract": "compact",
     "exporter": "packages/reviewgate/demo_reviewgate.py",
     "title": "ReviewProof human-in-the-loop provenance rail proof"},
    {"path": "apps/pwa/challengeproof.json", "contract": "compact",
     "exporter": "packages/challengegate/demo_challengegate.py",
     "title": "ChallengeProof adversarial-stability rail proof"},
    {"path": "apps/pwa/siglipproof.json", "contract": "compact",
     "exporter": "packages/medsiglip/demo_medsiglip.py",
     "title": "SigLipProof zero-shot pre-screen port proof"},
    {"path": "apps/pwa/pccpproof.json", "contract": "compact",
     "exporter": "packages/adaptgate/demo_adaptgate.py",
     "title": "PCCPProof adapter registry + change control plan proof"},
    {"path": "apps/pwa/hiproof.json", "contract": "compact",
     "exporter": "packages/charteval/demo_hiproof.py",
     "title": "HIProof human-impact + escalation metrics proof"},
    {"path": "apps/pwa/toxproof.json", "contract": "compact",
     "exporter": "packages/toxgate/demo_toxproof.py",
     "title": "ToxProof TxGemma second-reader + suppression proof"},
    {"path": "apps/pwa/doseproof.json", "contract": "compact",
     "exporter": "packages/dosegate/demo_doseproof.py",
     "title": "DoseProof dose-calculation verification proof"},
    {"path": "apps/pwa/ucproof.json", "contract": "compact",
     "exporter": "packages/uccatalog/demo_ucproof.py",
     "title": "UCProof external Unity Catalog seam proof"},
    {"path": "apps/pwa/affilproof.json", "contract": "compact",
     "exporter": "packages/affilgate/demo_affilproof.py",
     "title": "AffilProof affiliate diagnostics network proof"},
    {"path": "apps/pwa/tatproof.json", "contract": "compact",
     "exporter": "packages/tatgate/demo_tatproof.py",
     "title": "TatProof diagnostic turnaround proof"},
    {"path": "apps/pwa/occproof.json", "contract": "compact",
     "exporter": "packages/occgate/demo_occproof.py",
     "title": "OccProof occupational-health mandate proof"},
    {"path": "apps/pwa/prevproof.json", "contract": "compact",
     "exporter": "packages/prevgate/demo_prevproof.py",
     "title": "PrevProof preventive-membership screening proof"},
    {"path": "apps/pwa/equipproof.json", "contract": "compact",
     "exporter": "packages/equipgate/demo_equipproof.py",
     "title": "EquipProof equipment provenance proof"},
    {"path": "apps/pwa/hmoproof.json", "contract": "compact",
     "exporter": "packages/hmogate/demo_hmoproof.py",
     "title": "HmoProof HMO authorization proof"},
    {"path": "apps/pwa/phigproof.json", "contract": "compact",
     "exporter": "packages/phiguard/demo_phigproof.py",
     "title": "PHIGProof post-de-id leak-scoring proof"},
    {"path": "apps/pwa/fieldproof.json", "contract": "compact",
     "exporter": "packages/fieldreview/demo_fieldproof.py",
     "title": "FieldProof field-level HITL review proof"},
    {"path": "apps/pwa/pseudproof.json", "contract": "compact",
     "exporter": "packages/pseudgate/demo_pseudproof.py",
     "title": "PseudProof stable-pseudonym de-id proof"},
    {"path": "apps/pwa/dshiftproof.json", "contract": "compact",
     "exporter": "packages/dshiftgate/demo_dshiftproof.py",
     "title": "DShiftProof DICOM date-shift contract proof"},
    {"path": "apps/pwa/journeyproof.json", "contract": "compact",
     "exporter": "packages/journeygate/demo_journeyproof.py",
     "title": "JourneyProof patient-journey intelligence proof"},
    {"path": "apps/pwa/schemaproof.json", "contract": "compact",
     "exporter": "packages/schemagate/demo_schemaproof.py",
     "title": "SchemaProof schema-scan approved-map proof"},
    {"path": "apps/pwa/audioproof.json", "contract": "compact",
     "exporter": "packages/audiogate/demo_audioproof.py",
     "title": "AudioProof audio burned-in redaction proof"},
    {"path": "apps/pwa/consentproof.json", "contract": "compact",
     "exporter": "packages/consentgate/demo_consentproof.py",
     "title": "ConsentProof patient-consent directive proof"},
    {"path": "apps/pwa/intakeproof.json", "contract": "compact",
     "exporter": "packages/intakegate/demo_intakeproof.py",
     "title": "IntakeProof intake accounting proof"},
    {"path": "apps/pwa/mentionproof.json", "contract": "compact",
     "exporter": "packages/mentiongate/demo_mentionproof.py",
     "title": "MentionProof clinical-context proof"},
    {"path": "apps/pwa/evidenceproof.json", "contract": "compact",
     "exporter": "packages/evidencegate/demo_evidenceproof.py",
     "title": "EvidenceProof conflicting-fact resolution proof"},
    {"path": "apps/pwa/cohortproof.json", "contract": "compact",
     "exporter": "packages/cohortgate/demo_cohortproof.py",
     "title": "CohortProof reproducible cohort proof"},
    {"path": "apps/pwa/lineageproof.json", "contract": "compact",
     "exporter": "packages/lineagegate/demo_lineageproof.py",
     "title": "LineageProof lineage resolution proof"},
    {"path": "apps/pwa/releaseproof.json", "contract": "compact",
     "exporter": "packages/releasegate/demo_releaseproof.py",
     "title": "ReleaseProof controlled release proof"},
    {"path": "apps/pwa/nlqproof.json", "contract": "compact",
     "exporter": "packages/nlqgate/demo_nlqproof.py",
     "title": "NlqProof declared natural-language parse proof"},
    {"path": "apps/pwa/protoproof.json", "contract": "compact",
     "exporter": "packages/protogate/demo_protoproof.py",
     "title": "ProtoProof verbatim criteria import proof"},
    {"path": "apps/pwa/guideproof.json", "contract": "compact",
     "exporter": "packages/guidegate/demo_guideproof.py",
     "title": "GuideProof guideline concordance proof"},
    {"path": "apps/pwa/limitproof.json", "contract": "compact",
     "exporter": "packages/limitgate/demo_limitproof.py",
     "title": "LimitProof disclosure limit proof"},
    {"path": "apps/pwa/archeproof.json", "contract": "compact",
     "exporter": "packages/archegate/demo_archeproof.py",
     "title": "ArcheProof archetyped record proof"},
    {"path": "apps/pwa/omopproof.json", "contract": "compact",
     "exporter": "packages/omopgate/demo_omopproof.py",
     "title": "OmopProof OMOP projection proof"},
    {"path": "apps/pwa/mcpproof.json", "contract": "compact",
     "exporter": "packages/mcpgate/demo_mcpproof.py",
     "title": "McpProof PJI tool descriptor proof"},
    {"path": "apps/pwa/benchproof.json", "contract": "compact",
     "exporter": "packages/benchgate/demo_benchproof.py",
     "title": "BenchProof latency budget proof"},
    {"path": "apps/pwa/dhisproof.json", "contract": "compact",
     "exporter": "packages/dhisgate/demo_dhisproof.py",
     "title": "DhisProof DHIS2 export proof"},
    {"path": "apps/pwa/packproof.json", "contract": "compact",
     "exporter": "packages/regpack/demo_packproof.py",
     "title": "PackProof compliance pack proof"},
    {"path": "apps/pwa/loadproof.json", "contract": "compact",
     "exporter": "packages/loadgate/demo_loadproof.py",
     "title": "LoadProof load evidence proof"},
    {"path": "apps/pwa/distproof.json", "contract": "compact",
     "exporter": "packages/distgate/demo_distproof.py",
     "title": "DistProof distribution floor proof"},
    {"path": "apps/pwa/opsproof.json", "contract": "compact",
     "exporter": "packages/opsgate/demo_opsproof.py",
     "title": "OpsProof operations evidence proof"},
    {"path": "apps/pwa/a11yproof.json", "contract": "compact",
     "exporter": "packages/a11ygate/demo_a11yproof.py",
     "title": "A11yProof accessibility governance proof"},
    {"path": "apps/pwa/designproof.json", "contract": "compact",
     "exporter": "packages/designgate/demo_designproof.py",
     "title": "DesignProof design-token governance proof"},
    {"path": "apps/pwa/chanproof.json", "contract": "compact",
     "exporter": "packages/channelgate/demo_chanproof.py",
     "title": "ChanProof channel parity proof"},
    {"path": "apps/pwa/huskproof.json", "contract": "compact",
     "exporter": "packages/huskgate/demo_huskproof.py",
     "title": "HuskProof shell bundle integrity proof"},
    {"path": "apps/pwa/navproof.json", "contract": "compact",
     "exporter": "packages/navgate/demo_navproof.py",
     "title": "NavProof navigation governance proof"},
    {"path": "apps/pwa/stateproof.json", "contract": "compact",
     "exporter": "packages/stategate/demo_stateproof.py",
     "title": "StateProof surface-state governance proof"},
    {"path": "apps/pwa/termproof.json", "contract": "compact",
     "exporter": "packages/termgate/demo_termgate.py",
     "title": "TermProof terms-compliance rail proof"},
    {"path": "apps/pwa/agentwrite.json", "contract": "compact",
     "exporter": "packages/agentwrite/demo_agentwrite.py",
     "title": "Agent-write stack"},
    {"path": "apps/pwa/appmarket.json", "contract": "compact",
     "exporter": "packages/appmarket/demo_appmarket.py",
     "title": "App marketplace"},
    {"path": "apps/pwa/charting.json", "contract": "compact",
     "exporter": "packages/charting/demo_charting.py",
     "title": "Clinical charting"},
    {"path": "apps/patient/record.json", "contract": "compact",
     "exporter": "packages/ips/demo_portal.py",
     "title": "Patient record portal"},
    {"path": "apps/pwa/vhc-br10.json", "contract": "compact",
     "exporter": "packages/travelpass/vhdash.py",
     "title": "BR-10 gate dashboard"},
    {"path": "apps/pwa/vhc-fund.json", "contract": "compact",
     "exporter": "packages/travelpass/vhdash.py",
     "title": "Fund dashboard"},
    {"path": "apps/pwa/vhc-helpdesk.json", "contract": "compact",
     "exporter": "packages/travelpass/vhdash.py",
     "title": "Helpdesk dashboard"},
    {"path": "apps/pwa/vhc-growth.json", "contract": "compact",
     "exporter": "packages/travelpass/vhdashx.py",
     "title": "Growth book"},
    {"path": "apps/pwa/inpatient.ng.json", "contract": "spaced-utf8",
     "exporter": "packages/emrdemo/demo_emr.py",
     "title": "Inpatient depth (NG)"},
    {"path": "apps/pwa/inpatient.cv.json", "contract": "spaced-utf8",
     "exporter": "packages/emrdemo/demo_emr.py",
     "title": "Inpatient depth (CV)"},
    {"path": "apps/pwa/specialty.ng.json", "contract": "spaced-utf8",
     "exporter": "packages/emrdemo/demo_emr.py",
     "title": "Specialty depth (NG)"},
    {"path": "apps/pwa/specialty.cv.json", "contract": "spaced-utf8",
     "exporter": "packages/emrdemo/demo_emr.py",
     "title": "Specialty depth (CV)"},
    {"path": "apps/pwa/national.ng.json", "contract": "spaced-utf8",
     "exporter": "packages/natdemo/demo_national.py",
     "title": "National rails (NG)"},
    {"path": "apps/pwa/national.cv.json", "contract": "spaced-utf8",
     "exporter": "packages/natdemo/demo_national.py",
     "title": "National rails (CV)"},
    {"path": "apps/pwa/sync.ng.json", "contract": "spaced-utf8",
     "exporter": "packages/syncmesh/demo_sync.py",
     "title": "Sync depth (NG)"},
    {"path": "apps/pwa/sync.cv.json", "contract": "spaced-utf8",
     "exporter": "packages/syncmesh/demo_sync.py",
     "title": "Sync depth (CV)"},
]

#: Directories scanned for stamped payloads. Every demo surface lives
#: under one of these; a new surface directory must be added here or
#: the coverage gate cannot see it.
SCAN_DIRS = ("apps/pwa", "apps/patient", "apps/dashboards")

#: Stamped files that are deliberately NOT in PAYLOADS, each with its
#: stated reason. The only member is the index itself — the index
#: cannot stamp its own stamp. An exclusion that is not declared here
#: is not an exclusion; it is an unregistered payload, and the
#: coverage gate fails on it.
SELF_EXCLUDED = [
    {"path": "apps/pwa/proofindex.json",
     "reason": "the index cannot stamp its own stamp — its sha256 is "
               "pinned by the determinism + stamp-contract tests in "
               "test_proofindex.py"},
]


def scan_stamped(*, root: str = ".") -> list:
    """Every JSON file under SCAN_DIRS whose top-level object carries a
    string sha256 key, repo-relative, sorted. Never raises: a file that
    cannot be read or parsed is not a stamped payload (if it is
    registered, verify_payload gives it its own named verdict)."""
    found = []
    for base in SCAN_DIRS:
        start = os.path.join(root, base)
        if not os.path.isdir(start):
            continue
        for dirpath, _dirs, files in os.walk(start):
            for name in files:
                if not name.endswith(".json"):
                    continue
                full = os.path.join(dirpath, name)
                try:
                    with open(full, encoding="utf-8") as fh:
                        doc = json.load(fh)
                except (OSError, UnicodeDecodeError,
                        json.JSONDecodeError):
                    continue
                if (isinstance(doc, dict)
                        and isinstance(doc.get("sha256"), str)):
                    found.append(os.path.relpath(full, root))
    return sorted(found)


def coverage(*, root: str = ".") -> dict:
    """Registry-vs-disk accounting. Every stamped file on disk must be
    either registered or declared self-excluded; anything else is
    unregistered, and unregistered is never OK — the gate fails closed
    on it (the wave-6 lesson: anchorproof.json spent one wave stamped
    but unindexed)."""
    on_disk = scan_stamped(root=root)
    registered = {e["path"] for e in PAYLOADS}
    excluded = {e["path"] for e in SELF_EXCLUDED}
    unregistered = [p for p in on_disk
                    if p not in registered and p not in excluded]
    return {
        "stamped_on_disk": len(on_disk),
        "registered": len(registered),
        "self_excluded": [
            {"path": e["path"], "reason": e["reason"]}
            for e in SELF_EXCLUDED if e["path"] in on_disk
        ],
        "unregistered": unregistered,
        "complete": not unregistered,
    }


_RED = {"drift", "absent", "malformed", "unstamped", "malformed-stamp",
        "non-canonical-stamp", "unreadable"}
_AMBER = {"contract-mismatch"}


def _verdict(entry: dict, status: str, **extra) -> dict:
    return {"path": entry["path"], "title": entry["title"],
            "contract": entry["contract"], "exporter": entry["exporter"],
            "status": status, "severity": ("red" if status in _RED else
                                           "amber" if status in _AMBER
                                           else "green"), **extra}


def verify_dict(payload: object, entry: dict) -> dict:
    """Verify an already-parsed payload against its registry entry.

    Never raises on attacker-shaped input — every bad shape is a named
    verdict. This is the trust gate; behave like one.
    """
    if not isinstance(payload, dict):
        return _verdict(entry, "malformed",
                        detail="payload is not a JSON object")
    presented = payload.get("sha256")
    if presented is None:
        return _verdict(entry, "unstamped",
                        detail="no sha256 key — absence is not a value")
    # Guard BEFORE compare_digest: non-str or non-ASCII would raise
    # TypeError at the gate (row 202 lesson, applied at construction).
    if not isinstance(presented, str) or not presented.isascii():
        return _verdict(entry, "malformed-stamp",
                        detail="stamp is not an ASCII string — refused, "
                               "never compared")
    if (len(presented) != 64
            or any(c not in _HEX for c in presented)):
        return _verdict(entry, "non-canonical-stamp",
                        detail="stamp is not 64 lowercase hex — the "
                               "string is the contract")
    body = {k: v for k, v in payload.items() if k != "sha256"}
    matches = [name for name, fn in CONTRACTS.items()
               if hmac.compare_digest(fn(body), presented)]
    if not matches:
        return _verdict(entry, "drift",
                        detail="recomputed digest matches neither "
                               "contract — the bytes changed after "
                               "stamping",
                        presented=presented)
    if entry["contract"] not in matches:
        return _verdict(entry, "contract-mismatch",
                        detail="verifies under %s but the registry "
                               "records %s — evidence intact, registry "
                               "stale" % (matches[0], entry["contract"]),
                        presented=presented,
                        verifies_under=matches[0])
    return _verdict(entry, "verified",
                    detail="sha256 matches the recorded %s contract"
                           % entry["contract"],
                    presented=presented,
                    payload_version=payload.get("version"))


def verify_payload(entry: dict, *, root: str = ".") -> dict:
    """Read and verify one registered payload from disk. Never raises:
    absence and corruption are verdicts, not exceptions."""
    full = os.path.join(root, entry["path"])
    if not os.path.exists(full):
        return _verdict(entry, "absent",
                        detail="file not found — absence is stated, "
                               "never faked")
    try:
        with open(full, encoding="utf-8") as fh:
            raw = fh.read()
    except OSError as exc:
        return _verdict(entry, "unreadable", detail=str(exc))
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        return _verdict(entry, "malformed",
                        detail="invalid JSON: %s" % exc)
    return verify_dict(payload, entry)


def verify_all(*, root: str = ".", generated_at: str) -> dict:
    """Verify every registered payload and account for every stamped
    file on disk. `generated_at` is injected — this module never reads
    a clock."""
    verdicts = [verify_payload(e, root=root) for e in PAYLOADS]
    reds = [v for v in verdicts if v["severity"] == "red"]
    ambers = [v for v in verdicts if v["severity"] == "amber"]
    cov = coverage(root=root)
    return {
        "version": PROOFINDEX_VERSION,
        "generated_at": generated_at,
        "payloads": verdicts,
        "summary": {
            "total": len(verdicts),
            "verified": sum(1 for v in verdicts
                            if v["status"] == "verified"),
            "drift": sum(1 for v in verdicts if v["status"] == "drift"),
            "absent": sum(1 for v in verdicts if v["status"] == "absent"),
            "red": len(reds),
            "amber": len(ambers),
            "all_verified": not reds and not ambers,
        },
        "coverage": cov,
        "contracts": {name: sum(1 for e in PAYLOADS
                                if e["contract"] == name)
                      for name in CONTRACTS},
    }


# ---------------------------------------------------------------------------
# The freshness gate (ADR-0080) — committed-vs-current accounting.
# ---------------------------------------------------------------------------

_FRESH_RED = {"stale", "runner-error", "absent"}
_FRESH_AMBER = {"no-exporter"}


def _fverdict(entry, status, **extra):
    return {"path": entry["path"], "title": entry["title"],
            "exporter": entry["exporter"],
            "status": status,
            "severity": ("red" if status in _FRESH_RED else
                         "amber" if status in _FRESH_AMBER else "green"),
            **extra}


def freshness_report(fresh, *, root: str = ".", payloads=None) -> dict:
    """Compare every registered payload's committed bytes to what its
    exporter produces TODAY. `fresh` is an injected runner:
    fresh(entry) -> bytes (or str) of a fresh export, None where the
    payload has no deterministic exporter (stated, never hidden); a
    raise is a runner-error verdict, never a crash. This module never
    spawns a subprocess — the executor is injected like a clock.

    Verdicts: fresh (green) — committed bytes equal a fresh export;
    stale (red) — the machinery moved and the evidence was not
    regenerated and committed (the wave-17 lesson, now loud);
    runner-error (red) — the exporter could not run at all;
    no-exporter (amber) — no deterministic recipe registered, so
    freshness rests on manual discipline — stated as data;
    absent (red) — the committed file is not on disk at all.
    """
    verdicts = []
    for entry in (payloads if payloads is not None else PAYLOADS):
        full = os.path.join(root, entry["path"])
        if not os.path.exists(full):
            verdicts.append(_fverdict(
                entry, "absent",
                detail="committed payload not on disk — absence is "
                       "stated, never faked"))
            continue
        try:
            with open(full, "rb") as fh:
                committed = fh.read()
        except OSError as exc:
            verdicts.append(_fverdict(entry, "absent", detail=str(exc)))
            continue
        try:
            produced = fresh(entry)
        except Exception as exc:  # the runner's failure is a verdict
            verdicts.append(_fverdict(
                entry, "runner-error",
                detail="exporter raised: %s: %s"
                       % (type(exc).__name__, exc)))
            continue
        if produced is None:
            verdicts.append(_fverdict(
                entry, "no-exporter",
                detail="no deterministic exporter registered — "
                       "freshness is manual discipline, stated"))
            continue
        if isinstance(produced, str):
            produced = produced.encode()
        if produced == committed:
            verdicts.append(_fverdict(
                entry, "fresh",
                detail="committed bytes equal a fresh export"))
        else:
            verdicts.append(_fverdict(
                entry, "stale",
                detail="exporter output differs from the committed "
                       "payload — the machinery moved and the evidence "
                       "was not regenerated",
                committed_sha256=hashlib.sha256(committed).hexdigest(),
                fresh_sha256=hashlib.sha256(produced).hexdigest()))
    reds = [v for v in verdicts if v["severity"] == "red"]
    ambers = [v for v in verdicts if v["severity"] == "amber"]
    return {
        "payloads": verdicts,
        "summary": {
            "total": len(verdicts),
            "fresh": sum(1 for v in verdicts if v["status"] == "fresh"),
            "stale": sum(1 for v in verdicts if v["status"] == "stale"),
            "runner_error": sum(1 for v in verdicts
                                if v["status"] == "runner-error"),
            "no_exporter": sum(1 for v in verdicts
                               if v["status"] == "no-exporter"),
            "absent": sum(1 for v in verdicts
                          if v["status"] == "absent"),
            "red": len(reds),
            "amber": len(ambers),
            "all_fresh": not reds and not ambers,
        },
    }


def compliance_pack_report():
    """Compliance pack report — computed THROUGH regpack
    (ADR-0148). NDPC requirements map to live proofindex
    payloads; a hole would refuse NAMED, never waived."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "regpack"))
    import regpack
    evidence = {"consent-records": "apps/pwa/consentproof.json",
                "data-minimization": "apps/pwa/limitproof.json",
                "breach-notification": "apps/pwa/limitproof.json",
                "subject-access": "apps/pwa/archeproof.json"}
    pack = regpack.assemble("ndpc-2023", evidence)
    hole_refusal = None
    try:
        regpack.assemble("ndpc-2023",
                         {k: v for k, v in evidence.items()
                          if k != "breach-notification"})
    except regpack.RegpackError as exc:
        hole_refusal = str(exc)
    return {"engine": "regpack:" + regpack.VERSION,
            "draft": True, "commits": 0,
            "pack": pack,
            "hole_refusal": hole_refusal,
            "adopted_from_birth": regpack.ADOPTED_FROM_BIRTH}


def surface_report():
    """Surface navigation report — computed THROUGH navgate
    (ADR-0157). The hub's canonical link set audits
    REACHABLE; an orphan link refuses NAMED; a dropped route
    is NAMED unreachable."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "navgate"))
    import navgate
    links = ["tasks", "patients", "encounters", "sync",
             "traveler", "telemed", "radiology"]
    reachable = navgate.audit_links(links)
    orphan_refusal = None
    try:
        navgate.audit_links(links + ["narnia"])
    except navgate.NavError as exc:
        orphan_refusal = str(exc)
    return {"engine": "navgate:" + navgate.VERSION,
            "draft": True, "commits": 0,
            "reachable": reachable,
            "orphan_refusal": orphan_refusal,
            "adopted_from_birth": navgate.ADOPTED_FROM_BIRTH}
