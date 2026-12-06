"""DisclosureProof demo (ADR-0110): the error-rate disclosure rail.
R4.3: deployments DISCLOSE the error posture — an output that omits
the disclosure is not cleaner output, it is a refused one.

Eight drills:
1. rates-are-data-with-status — every disclosed rate carries a
   source and a status; unknown id refuses naming candidates.
2. undisclosed-draft-refuses — a draft without its disclosure
   refuses; omitting it is the violation the gate names.
3. stripped-disclosure-refuses — a paraphrased disclosure is a
   stripped one; the disclosure is verbatim.
4. zero-is-never-quoted — no generative system is infallible; a
   quoted error rate of zero refuses, and absence is not a value.
5. graduation-is-four-eyes — a vendor-stated rate becomes
   estate-measured only through named proposer and approver;
   self-ratified refuses.
6. live-measurement-unverified (amber) — the estate-measured rate
   needs operator-supplied weights, absent in the suite; stated,
   never faked.
7. adoption-real-medgemma-disclosure-report — the estate adoption is
   real: medgemma@1.9.0's disclosure_report() computes the posture
   THROUGH this gate at call time, byte-identical to a direct
   recompute.
8. census — the gate reports disclosures, posture, adopters, and
   adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "disclosuregate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import disclosuregate  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "disclosureproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "disclosureproof.json"
)

MECHANISM = {
    "name": "disclosuregate-error-rate-disclosure-rail",
    "port": "packages/disclosuregate",
    "engine": "stdlib-exact — the posture is checked data; no seed "
              "because there is no randomness",
    "pattern": "R4.3 operationalized: the disclosure travels with "
               "the draft — undisclosed refuses, stripped refuses, "
               "zero is never quoted, rates carry their status",
    "adopted_by": "medgemma@1.9.0 disclosure-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "rates-are-data-with-status",
        "undisclosed-draft-refuses",
        "stripped-disclosure-refuses",
        "zero-is-never-quoted",
        "graduation-is-four-eyes",
        "live-measurement-unverified",
        "adoption-real-medgemma-disclosure-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_DISCLOSURES = 2
EXPECTED_DRAFTS = 2


def _draft(**over):
    d = {"id": "cxr-draft-1", "text": "Draft findings…",
         "disclosure": disclosuregate.DISCLOSURE_TEXT}
    d.update(over)
    return d


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_rates_are_data_with_status():
    d = disclosuregate.report_disclosure("factual-error-medgemma-1")
    all_statused = all(
        x["status"] == "vendor-stated-unverified"
        for x in disclosuregate.ERROR_DISCLOSURES)
    try:
        disclosuregate.report_disclosure("factual-error-medgemma-2")
        refused, msg = False, ""
    except disclosuregate.DisclosureRefusal as exc:
        msg = str(exc)
        refused = "factual-error-medgemma-1" in msg
    good = (d["rate"] == 0.15 and all_statused and refused
            and len(disclosuregate.ERROR_DISCLOSURES)
            == EXPECTED_DISCLOSURES)
    return {
        "name": "rates-are-data-with-status",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "disclosure_ids": sorted(
            x["id"] for x in disclosuregate.ERROR_DISCLOSURES),
        "headline_rate": d["rate"],
        "all_statused": all_statused,
        "unknown_refusal": msg,
        "evidence": [
            "headline disclosure: %s at rate %s, source %s"
            % (d["id"], d["rate"], d["source"]),
            "every rate carries status vendor-stated-unverified — "
            "never estate fact",
            "unknown id refuses naming candidates: %s" % msg[:64],
        ],
    }


def _drill_undisclosed_draft_refuses():
    ok = disclosuregate.assert_disclosed(_draft())
    try:
        disclosuregate.assert_disclosed(_draft(disclosure=None))
        refused, msg = False, ""
    except disclosuregate.DisclosureRefusal as exc:
        msg = str(exc)
        refused = "R4.3" in msg
    good = ok["disclosed"] and refused
    return {
        "name": "undisclosed-draft-refuses",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "disclosed_passes": ok["disclosed"],
        "refusal": msg,
        "evidence": [
            "a draft carrying the verbatim disclosure passes",
            "omitting the disclosure refuses: %s" % msg[:96],
            "an undisclosed draft is not cleaner output — it is "
            "the violation the gate names (R4.3)",
        ],
    }


def _drill_stripped_disclosure_refuses():
    try:
        disclosuregate.assert_disclosed(
            _draft(disclosure="Draft. Be careful."))
        refused, msg = False, ""
    except disclosuregate.DisclosureRefusal as exc:
        msg = str(exc)
        refused = "stripped" in msg
    good = refused
    return {
        "name": "stripped-disclosure-refuses",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusal": msg,
        "disclosure_text": disclosuregate.DISCLOSURE_TEXT,
        "evidence": [
            "a paraphrased disclosure refuses: %s" % msg[:88],
            "the disclosure is verbatim — a paraphrase is a strip, "
            "and a strip is a refusal",
        ],
    }


def _drill_zero_is_never_quoted():
    ok = disclosuregate.assert_rate_never_zero(0.15)
    try:
        disclosuregate.assert_rate_never_zero(0)
        zero_refused, zero_msg = False, ""
    except disclosuregate.DisclosureRefusal as exc:
        zero_msg = str(exc)
        zero_refused = "infallible" in zero_msg
    try:
        disclosuregate.assert_rate_never_zero(None)
        none_refused, none_msg = False, ""
    except disclosuregate.DisclosureRefusal as exc:
        none_msg = str(exc)
        none_refused = "absence is not a value" in none_msg
    good = ok["disclosed"] and zero_refused and none_refused
    return {
        "name": "zero-is-never-quoted",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "zero_refusal": zero_msg,
        "none_refusal": none_msg,
        "evidence": [
            "rate 0.15 passes — disclosed, nonzero, a fraction",
            "zero refuses: %s" % zero_msg[:88],
            "missing rate refuses: %s" % none_msg[:64],
        ],
    }


def _drill_graduation_is_four_eyes():
    out = disclosuregate.graduate_rate(
        "factual-error-medgemma-1", 0.09,
        evidence={"proposer": "dr-amina", "approver": "dr-bello"})
    try:
        disclosuregate.graduate_rate(
            "factual-error-medgemma-1", 0.09,
            evidence={"proposer": "dr-amina",
                      "approver": "dr-amina"})
        refused, msg = False, ""
    except disclosuregate.DisclosureRefusal as exc:
        msg = str(exc)
        refused = "four-eyes" in msg
    good = (out["status"] == "estate-measured" and refused)
    return {
        "name": "graduation-is-four-eyes",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "graduated": {"status": out["status"], "rate": out["rate"],
                      "by": out["graduated_by"]},
        "self_ratified_refusal": msg,
        "evidence": [
            "graduated to estate-measured 0.09: dr-amina proposes, "
            "dr-bello approves",
            "self-ratified graduation refuses: %s" % msg[:80],
            "a vendor-stated rate is replaced by evidence, never "
            "by silence",
        ],
    }


def _drill_live_measurement_unverified():
    listing = disclosuregate.disclosures_for_tier("mobile-4b")
    vendor = sum(1 for d in listing["disclosures"]
                 if d["status"] == "vendor-stated-unverified")
    present = medgemma.weights_present()
    return {
        "name": "live-measurement-unverified",
        "fate": "amber",
        "severity": "amber",
        "tier": listing["tier"],
        "disclosure_count": listing["count"],
        "vendor_stated_rates": vendor,
        "weights_present": present,
        "evidence": [
            "mobile-4b carries %d disclosures, all vendor-stated — "
            "none estate-measured" % listing["count"],
            "an estate-measured rate needs operator-supplied "
            "weights: absent in the suite — stated amber",
            "honesty is structural: the disclosure exists whether "
            "or not the measurement has run",
        ],
    }


def _drill_adoption_real_medgemma_disclosure_report():
    report = medgemma.disclosure_report()
    # Recompute directly through disclosuregate — the report is
    # computed, never replayed.
    direct = disclosuregate.disclosure_report(
        "mobile-4b",
        [dict(d) for d in medgemma.DISCLOSURE_FIXTURE["drafts"]])
    good = (report == direct
            and report["tier"] == "mobile-4b"
            and report["disclosure_count"] == EXPECTED_DISCLOSURES
            and report["draft_count"] == EXPECTED_DRAFTS
            and report["undisclosed"] == 0
            and report["disclosure_text"]
            == disclosuregate.DISCLOSURE_TEXT)
    return {
        "name": "adoption-real-medgemma-disclosure-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "tier": report["tier"],
        "disclosure_count": report["disclosure_count"],
        "draft_count": report["draft_count"],
        "undisclosed": report["undisclosed"],
        "vendor_stated_rates": report["vendor_stated_rates"],
        "evidence": [
            "disclosure_report() executed: %d drafts checked, "
            "undisclosed %d"
            % (report["draft_count"], report["undisclosed"]),
            "tier %s carries %d disclosures, all statused"
            % (report["tier"], report["disclosure_count"]),
            "recomputed through disclosuregate at demo time and "
            "byte-identical — the posture is computed, never "
            "replayed",
        ],
    }


def _drill_census():
    c = disclosuregate.census()
    p = c["posture"]
    good = (len(p) == 6
            and all(v is False for v in p.values())
            and c["disclosures"] == EXPECTED_DISCLOSURES
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 46 (ADR-0110)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "posture": p,
        "disclosures": c["disclosures"],
        "disclosure_ids": c["disclosure_ids"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — posture 6 × false" % c["adapter"],
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": disclosuregate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_rates_are_data_with_status(),
            _drill_undisclosed_draft_refuses(),
            _drill_stripped_disclosure_refuses(),
            _drill_zero_is_never_quoted(),
            _drill_graduation_is_four_eyes(),
            _drill_live_measurement_unverified(),
            _drill_adoption_real_medgemma_disclosure_report(),
            _drill_census(),
        ],
        "doctrine": [
            "the disclosure travels with the draft — an undisclosed "
            "draft is not cleaner output, it is a refused one",
            "the disclosure is verbatim — a paraphrased disclosure "
            "is a stripped one, and a strip refuses",
            "zero is never quoted — no generative system is "
            "infallible; absence is not a value",
            "rates are data with a status — vendor-stated is not "
            "estate fact; an estate-measured rate graduates only "
            "through four-eyes evidence",
            "graduation is four-eyes — the hand that proposes never "
            "ratifies",
            "honesty is structural, not arithmetic — the gate never "
            "computes a safety score",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.9.0's disclosure-report computes its posture "
            "through this gate from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("disclosureproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
