"""ProtoProof demo (ADR-0140): protogate's trial-criteria
import rail. Protocol documents extract DRAFT candidate
criteria with VERBATIM spans — paraphrase is not evidence and
refuses; import is a per-criterion human ceremony that refuses
NAMING the unapproved; approved criteria register THROUGH
trialmatch. Live protocol-document fidelity is stated
unverified.

Eight drills:
1. kinds-are-closed-four-eyes-data
2. quotes-are-verbatim-never-paraphrased
3. import-refuses-naming-unapproved
4. extract-is-deterministic-byte-identical
5. approved-criteria-register-through-trialmatch
6. live-protocol-document-unverified (amber)
7. adoption-real-trialmatch-protocol-import-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "protogate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trialmatch"))

import payloadio  # noqa: E402
import protogate  # noqa: E402
import trialmatch  # noqa: E402

DEMO_VERSION = "protoproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "protoproof.json")

DOC = ("PROTOCOL NCT-DEMO-80 version 3\n"
       "Inclusion: participants must have dementia and be "
       "aged 80 or over at enrolment.\n"
       "Exclusion: participants with delirium are excluded.\n"
       "Endpoint: change in MMSE at 12 weeks.\n")

Q_AGE = "aged 80 or over"
Q_DEL = "participants with delirium are excluded"

MECHANISM = {
    "name": "protogate-verbatim-import",
    "port": "packages/protogate",
    "engine": "stdlib-exact — declared candidates carry verbatim "
              "spans; import is a human ceremony",
    "pattern": "declare, quote, approve — a criterion you "
               "cannot quote is a rumor",
    "adopted_by": "trialmatch protocol-import-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "kinds-are-closed-four-eyes-data",
        "quotes-are-verbatim-never-paraphrased",
        "import-refuses-naming-unapproved",
        "extract-is-deterministic-byte-identical",
        "approved-criteria-register-through-trialmatch",
        "live-protocol-document-unverified",
        "adoption-real-trialmatch-protocol-import-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _span(q):
    return [DOC.index(q), DOC.index(q) + len(q)]


def _candidates():
    return [
        protogate.declare_candidate(
            DOC, "inclusion",
            {"field": "age", "op": "gte", "value": 80},
            Q_AGE, _span(Q_AGE)),
        protogate.declare_candidate(
            DOC, "exclusion",
            {"field": "has_delirium", "op": "eq", "value": True},
            Q_DEL, _span(Q_DEL)),
    ]


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_kinds_closed():
    refusals = []
    try:
        protogate.get_kind("vibe")
        refusals.append(None)
    except protogate.ProtoError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(protogate.SECTION_KINDS)
    ghost["vibe"] = {"name": "v", "ratified_by": ("one",)}
    try:
        protogate.get_kind("vibe", ghost)
        refusals.append(None)
    except protogate.ProtoError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in protogate.SECTION_KINDS.values()))
    return {"name": "kinds-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "kinds": sorted(protogate.SECTION_KINDS),
            "refusals": refusals,
            "evidence": [
                "an unknown section kind refuses naming "
                "candidates",
                "a singly-ratified kind refuses — four eyes, "
                "not two"]}


def _drill_verbatim():
    refusals = []
    try:
        protogate.declare_candidate(
            DOC, "inclusion",
            {"field": "age", "op": "gte", "value": 80},
            "aged eighty or over", [0, 5])
        refusals.append(None)
    except protogate.ProtoError as exc:
        refusals.append(str(exc))
    try:
        protogate.declare_candidate(
            DOC, "inclusion",
            {"field": "age", "op": "gte", "value": 80},
            Q_AGE, [10, 5])
        refusals.append(None)
    except protogate.ProtoError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "quotes-are-verbatim-never-paraphrased",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a paraphrased quote refuses — paraphrase is "
                "not evidence",
                "an out-of-bounds span refuses — provenance is "
                "a proof obligation"]}


def _drill_import_refuses():
    cands = protogate.approve(_candidates(), 0, reviewer="dr-ayo")
    try:
        protogate.import_criteria(
            cands, protocol_id="NCT-DEMO-80",
            protocol_version="3")
        refusal = None
    except protogate.ProtoError as exc:
        refusal = str(exc)
    good = refusal is not None and "[1]" in refusal
    return {"name": "import-refuses-naming-unapproved",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "the unapproved exclusion is NAMED by index — "
                "import is a human ceremony, never bulk "
                "autocomplete"]}


def _drill_deterministic():
    a = protogate.extract_digest(_candidates())
    b = protogate.extract_digest(_candidates())
    good = a == b
    return {"name": "extract-is-deterministic-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "extract_digest": a,
            "evidence": [
                "the same document yields the same candidate "
                "digest — extraction is a pure function"]}


def _drill_registers_through_trialmatch():
    cands = protogate.approve(_candidates(), 0, reviewer="dr-ayo")
    cands = protogate.approve(cands, 1, reviewer="dr-funke")
    imp = protogate.import_criteria(
        cands, protocol_id="NCT-DEMO-80",
        protocol_version="3")
    reg = trialmatch.TrialRegistry()
    reg.register("NCT-DEMO-80",
                 protocol_version=imp["protocol_version"],
                 inclusion=imp["inclusion"],
                 exclusion=imp["exclusion"],
                 site="lagos",
                 ratified_by=("dr-ayo", "dr-funke"))
    out = trialmatch.screen(
        reg, "NCT-DEMO-80",
        {"P-1": {"age": 81, "has_delirium": False},
         "P-2": {"age": 81, "has_delirium": True}})
    good = ([s["verdict"] for s in out]
            == ["eligible", "excluded"]
            and out[0]["protocol_version"] == "3")
    return {"name": "approved-criteria-register-through-trialmatch",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "import": imp,
            "verdicts": [{"patient_ref": s["patient_ref"],
                          "verdict": s["verdict"]} for s in out],
            "evidence": [
                "approved criteria register and screen THROUGH "
                "trialmatch — the protocol version rides every "
                "verdict",
                "the delirium exclusion overrides — safety "
                "first"]}


def _drill_live_document_unverified():
    return {"name": "live-protocol-document-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against a production protocol PDF is "
                "not independently verified here — stated, "
                "never claimed"]}


def _drill_adoption_real():
    rep = trialmatch.protocol_import_report()
    good = (rep["engine"] == "protogate:" + protogate.VERSION
            and [s["verdict"] for s in rep["screened"]]
            == ["eligible", "excluded"]
            and "paraphrase" in rep["paraphrase_refusal"])
    return {"name": "adoption-real-trialmatch-protocol-import-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "trialmatch imports and screens its fixture "
                "protocol THROUGH protogate — adopted from "
                "birth"]}


def _drill_census():
    c = protogate.census()
    good = (c["kind_count"] == 4
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_kinds_closed,
    _drill_verbatim,
    _drill_import_refuses,
    _drill_deterministic,
    _drill_registers_through_trialmatch,
    _drill_live_document_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a criterion you cannot quote is a rumor",
    "paraphrase is not evidence",
    "import is a human ceremony — named, per-criterion",
    "extraction is deterministic or the drift is named",
    "approved criteria register THROUGH trialmatch",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": protogate.census(),
            "source": {"truth": TRUTH},
            "drills": [d() for d in DRILLS],
            "doctrine": DOCTRINE,
            "self_integrity": {"contract": "compact"}}
    return _stamp(body)


def main():
    payload = run_demo()
    payloadio.write_text(OUT, json.dumps(payload, indent=2,
                                         sort_keys=True) + "\n")
    return payload


if __name__ == "__main__":
    main()
