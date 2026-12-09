"""ToxProof demo (ADR-0116): toxgate's TxGemma ClinTox second-reader
rail + cdshooks' expected-abnormality suppression seam. A toxicity
screen is a second reader, never a prescriber; a suppressed alert is
stated, never deleted.

Eight drills:
1. weights-are-external-never-vendored — live screening without an
   operator-pinned sha256 refuses (weights absent); with one, the
   refusal is stated (live-adapter-unverified); the licence pins
   vendored=False and the PyTorch stack is refused for dependency
   purity.
2. threshold-is-data-never-hardcoded — zero never bites, one never
   passes, booleans and prose refuse, the pinned floor approves.
3. screen-is-draft-never-commits — commit=True refuses; an empty
   SMILES refuses; the canned screen recomputes byte-identical.
4. second-reader-never-overrules — agreement is recorded, disagreement
   ESCALATES, overruled is always False; self-review refuses; the
   SMILES is stored hashed, never in clear.
5. suppressed-never-deleted-needs-rule — cdshooks suppresses a NEWS2
   card ONLY through a four-eyes-ratified suppression rule; the
   suppressed card remains stated with the rule id, the audit records
   it, and without a ratified rule nothing is suppressed.
6. live-predictor-unverified (amber) — no live TxGemma endpoint has
   been verified against this estate; stated, never faked.
7. adoption-real-medgemma-second-reader — medgemma@2.3.0's
   second_reader_report computes THROUGH toxgate at call time,
   byte-identical on recompute.
8. census — the gate reports tasks, threshold, posture and adopters
   as computed data; scope is stated.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "toxgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cdshooks"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import toxgate  # noqa: E402
import cdshooks  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "toxproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "toxproof.json"
)

MECHANISM = {
    "name": "toxgate-clintox-second-reader",
    "port": "packages/toxgate",
    "engine": "stdlib-exact — the weights are an external artifact, "
              "the screen is a deterministic canned replay",
    "pattern": "a toxicity screen is a second reader: the clinician "
               "reads first, disagreement escalates, the gate never "
               "overrules; a suppressed alert is stated, never deleted",
    "adopted_by": "medgemma@2.3.0 second-reader-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "weights-are-external-never-vendored",
        "threshold-is-data-never-hardcoded",
        "screen-is-draft-never-commits",
        "second-reader-never-overrules",
        "suppressed-never-deleted-needs-rule",
        "live-predictor-unverified",
        "adoption-real-medgemma-second-reader",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

FIXTURE_SMILES = "CCO"


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_weights_external_never_vendored():
    refusals = []
    try:
        toxgate.screen(FIXTURE_SMILES, adapter=toxgate.ADAPTER_LIVE)
        refusals.append(None)
    except toxgate.ToxError as exc:
        refusals.append(str(exc))
    try:
        toxgate.screen(FIXTURE_SMILES, adapter=toxgate.ADAPTER_LIVE,
                       weights_sha256="a" * 64)
        refusals.append(None)
    except toxgate.ToxError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and "weights absent" in refusals[0]
            and "live-adapter-unverified" in refusals[1]
            and toxgate.LICENCE["vendored"] is False
            and sorted(toxgate.REFUSED_DEPENDENCIES)
            == ["torch", "transformers"])
    return {
        "name": "weights-are-external-never-vendored",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusals": refusals,
        "licence": dict(toxgate.LICENCE),
        "refused_dependencies": list(toxgate.REFUSED_DEPENDENCIES),
        "evidence": [
            "weights absent is a stated refusal — never a silent "
            "fallback",
            "with an operator pin the refusal is still stated: "
            "live-adapter-unverified",
            "the PyTorch stack is refused for dependency purity "
            "(ADR-0005), pinned as data",
        ],
    }


def _drill_threshold_is_data():
    refusals = []
    for bad in (0, 1, True, "half"):
        try:
            toxgate.assert_tox_threshold(bad)
            refusals.append(None)
        except toxgate.ToxError as exc:
            refusals.append(str(exc))
    good = (all(refusals)
            and toxgate.assert_tox_threshold(toxgate.TOX_THRESHOLD)
            is True)
    return {
        "name": "threshold-is-data-never-hardcoded",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "threshold": toxgate.TOX_THRESHOLD,
        "refusals": refusals,
        "evidence": [
            "zero never bites and one never passes — both refuse",
            "booleans and prose are not thresholds — refused",
            "exact floor %.1f approves" % toxgate.TOX_THRESHOLD,
        ],
    }


def _drill_screen_draft_never_commits():
    a = toxgate.screen(FIXTURE_SMILES)
    b = toxgate.screen(FIXTURE_SMILES)
    refusals = []
    try:
        toxgate.screen(FIXTURE_SMILES, commit=True)
        refusals.append(None)
    except toxgate.ToxError as exc:
        refusals.append(str(exc))
    try:
        toxgate.screen("")
        refusals.append(None)
    except toxgate.ToxError as exc:
        refusals.append(str(exc))
    good = (a == b and all(refusals) and a["draft"] is True
            and a["threshold"] == toxgate.TOX_THRESHOLD)
    return {
        "name": "screen-is-draft-never-commits",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "screen": a,
        "refusals": refusals,
        "evidence": [
            "commit=True refuses — a screen that lands unreviewed is "
            "a prescription wearing a lab coat",
            "an empty SMILES is not a compound — absence is not a "
            "value",
            "canned screen recomputes byte-identical (seed %d, "
            "temperature %.1f)" % (toxgate.SEED, toxgate.TEMPERATURE),
        ],
    }


def _drill_second_reader_never_overrules():
    draft = toxgate.screen(FIXTURE_SMILES)
    agree = toxgate.second_reader_review(
        FIXTURE_SMILES, draft["label"], reviewer_id="gate-1",
        clinician_id="dr-amina")
    other = ("not-toxic" if draft["label"] == "toxic" else "toxic")
    disagree = toxgate.second_reader_review(
        FIXTURE_SMILES, other, reviewer_id="gate-1",
        clinician_id="dr-amina")
    refusals = []
    try:
        toxgate.second_reader_review(
            FIXTURE_SMILES, draft["label"], reviewer_id="dr-amina",
            clinician_id="dr-amina")
        refusals.append(None)
    except toxgate.ToxError as exc:
        refusals.append(str(exc))
    try:
        toxgate.second_reader_review(
            FIXTURE_SMILES, "maybe", reviewer_id="gate-1",
            clinician_id="dr-amina")
        refusals.append(None)
    except toxgate.ToxError as exc:
        refusals.append(str(exc))
    good = (agree["agrees"] is True and agree["escalated"] is False
            and disagree["agrees"] is False
            and disagree["escalated"] is True
            and disagree["overruled"] is False
            and agree["overruled"] is False
            and len(agree["smiles_sha256"]) == 64
            and FIXTURE_SMILES not in str(agree)
            and all(refusals))
    return {
        "name": "second-reader-never-overrules",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "agree": agree,
        "disagree": disagree,
        "refusals": refusals,
        "evidence": [
            "agreement recorded, not escalated; disagreement escalates "
            "— overruled stays False in both",
            "self-review refuses: four eyes, not two",
            "an unknown clinician verdict refuses naming candidates",
            "the SMILES travels hashed — never in clear",
        ],
    }


def _registry_with_suppressions():
    reg = cdshooks.CDSRegistry()
    reg.load_builtins(proposer="dr-amina", approver="dr-bello")
    reg.load_builtin_suppressions(proposer="dr-amina",
                                  approver="dr-bello")
    return reg


def _drill_suppressed_never_deleted_needs_rule():
    reg = _registry_with_suppressions()
    card = cdshooks.make_card(summary="NEWS2 7 — medium risk",
                              indicator="warning",
                              source_label="earlywarn")
    out = reg.suppress([card], service="news2-early-warning",
                       context={"on_salbutamol": True},
                       caller="demo")
    suppressed = out["suppressed"]
    audit_ok = reg.verify_audit() and any(
        e["event"] == "suppression" and e["suppressed"] == 1
        for e in reg.audit_trail())
    # without ratified rules nothing is suppressed
    bare = cdshooks.CDSRegistry()
    bare.load_builtins(proposer="dr-amina", approver="dr-bello")
    unsuppressed = bare.suppress(
        [card], service="news2-early-warning",
        context={"on_salbutamol": True}, caller="demo")
    # self-ratification and unknown services refuse
    refusals = []
    try:
        reg.propose_suppression(
            {"id": "demo-self", "service": "news2-early-warning",
             "context_flag": "x", "summary_contains": "NEWS2"},
            proposer="dr-carol")
        reg.ratify_suppression("demo-self", approver="dr-carol")
        refusals.append(None)
    except cdshooks.CDSError as exc:
        refusals.append(str(exc))
    try:
        reg.propose_suppression(
            {"id": "demo-ghost", "service": "ghost-service",
             "context_flag": "x", "summary_contains": "x"},
            proposer="dr-carol")
        refusals.append(None)
    except cdshooks.CDSError as exc:
        refusals.append(str(exc))
    good = (len(out["cards"]) == 0
            and len(suppressed) == 1
            and suppressed[0]["suppressed"] is True
            and suppressed[0]["suppressed_by"]
            == "expected-tachycardia-on-salbutamol"
            and suppressed[0]["summary"] == card["summary"]
            and audit_ok
            and unsuppressed["suppressed"] == []
            and len(unsuppressed["cards"]) == 1
            and all(refusals))
    return {
        "name": "suppressed-never-deleted-needs-rule",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "suppressed": suppressed,
        "unsuppressed_kept": len(unsuppressed["cards"]),
        "refusals": refusals,
        "evidence": [
            "the NEWS2 card is suppressed ONLY through the ratified "
            "rule expected-tachycardia-on-salbutamol",
            "the suppressed card remains stated with the rule id — "
            "the hash-chained audit records it; nothing is deleted",
            "without a ratified rule the same card is kept untouched",
            "self-ratification refuses; a rule for a ghost service "
            "refuses",
        ],
    }


def _drill_live_predictor_unverified():
    return {
        "name": "live-predictor-unverified",
        "fate": "amber",
        "severity": "amber",
        "status": "live-adapter-unverified",
        "evidence": [
            "no live TxGemma endpoint has been verified against this "
            "estate — live screening needs an operator-pinned weights "
            "sha256 and a four-eyes verification report",
            "stated amber, never faked green — a screen the estate "
            "cannot recompute is a benchmark rumour (ADR-0045)",
        ],
    }


def _drill_adoption_real_medgemma_second_reader():
    report = medgemma.second_reader_report()
    direct = medgemma.second_reader_report()
    good = (report == direct
            and medgemma.__version__ == "2.3.0"
            and report["engine"] == "toxgate:" + toxgate.VERSION
            and report["overruled_count"] == 0
            and report["escalated_count"] == 1
            and report["escalated"] == ["compound-0002"]
            and len(report["reviews"]) == 2)
    return {
        "name": "adoption-real-medgemma-second-reader",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "report": report,
        "engine": report["engine"],
        "evidence": [
            "medgemma@%s second_reader_report computes THROUGH "
            "toxgate@%s at call time — byte-identical on recompute"
            % (medgemma.__version__, toxgate.VERSION),
            "compound-0002 disagrees and ESCALATES; overruled_count "
            "stays 0 — computed, never replayed",
        ],
    }


def _drill_census():
    c = toxgate.census()
    good = (c["version"] == "1.0.0"
            and c["tasks"] == ["clintox-toxicity"]
            and c["labels"] == ["not-toxic", "toxic"]
            and c["threshold"] == toxgate.TOX_THRESHOLD
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 9
            and c["adopters"] == ["packages/medgemma"]
            and c["adopter_count"] == 1
            and c["adopted_from_birth"] == "wave 52 (ADR-0116)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "version": c["version"],
        "tasks": c["tasks"],
        "labels": c["labels"],
        "threshold": c["threshold"],
        "posture": c["posture"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "scope": c["scope"],
        "evidence": [
            "posture 9 × false — prescribes/dispenses/overrules/"
            "confidence/vendored/generates/trains/fine-tunes/"
            "suppresses-silently",
            "floor %.1f as data; adopters: %s"
            % (c["threshold"], c["adopters"]),
            "scope: %s" % c["scope"][:96],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": toxgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_weights_external_never_vendored(),
            _drill_threshold_is_data(),
            _drill_screen_draft_never_commits(),
            _drill_second_reader_never_overrules(),
            _drill_suppressed_never_deleted_needs_rule(),
            _drill_live_predictor_unverified(),
            _drill_adoption_real_medgemma_second_reader(),
            _drill_census(),
        ],
        "doctrine": [
            "a toxicity screen is a second reader — the clinician "
            "reads first, disagreement escalates, the gate never "
            "overrules (ADR-0116)",
            "the weights are an external artifact — absent is a "
            "stated refusal, never a silent fallback",
            "the threshold is data — zero never bites and one never "
            "passes; both refuse",
            "a screen is DRAFT-only — commit refuses; a screen that "
            "lands unreviewed is a prescription wearing a lab coat",
            "a suppressed alert is stated with its rule id and kept "
            "in the audit — suppression without a ratified rule "
            "refuses; nothing is ever deleted silently",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@2.3.0's second-reader-report computes through "
            "this gate from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("toxproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
