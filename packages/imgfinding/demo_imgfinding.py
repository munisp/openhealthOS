"""ImgProof demo (ADR-0104): the image-finding evidence rail — MedGemma
2's multimodal headline answered. An LLM image finding is a draft coded
observation bound byte-exactly to its source image: the image is the
evidence, the finding is a proposal, and a finding unbound to evidence
is not a finding.

Eight drills:
1. bound-finding-verifies-byte-exact — the pinned canned chest X-ray
   binds two findings through the rail, twice, byte-identical; the
   digest is the identity the findings verify against.
2. fabricated-digest-refuses — tampered source bytes refuse the
   binding, naming the image reference: a fabricated binding is a
   forgery, and the checksum is the contract.
3. draft-never-exported — a proposed (unratified) finding refuses
   export, naming its code: draft is not a diagnosis, and no draft
   ever leaves the estate.
4. four-eyes-hand — the hand that proposes never ratifies; a different
   approver succeeds and the finding exports. Four-eyes is enforced,
   not documented.
5. absence-is-not-a-value — an unknown finding code refuses naming
   candidates; a fundus code on a chest X-ray refuses naming both
   declared modalities; a missing laterality refuses (declared, never
   guessed); an empty source refuses (absence is not evidence).
6. live-multimodal-unverified (amber) — MedGemma 2's multimodal
   weights are operator-supplied and absent in the suite; the canned
   path is verified, the live tier unverified — stated amber, never
   silently green.
7. adoption-real-medgemma-image-finding — the estate adoption is
   real: medgemma@1.3.0's image-finding-draft proposes, ratifies
   four-eyes, and binds findings THROUGH this rail at execution time.
8. census — the rail reports posture, vocabularies, adopters, and
   adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "imgfinding"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import imgfinding  # noqa: E402
import medgemma  # noqa: E402
from inferlock import ArtifactRegistry  # noqa: E402

DEMO_VERSION = "imgproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "imgproof.json"
)

MECHANISM = {
    "name": "imgfinding-image-evidence-rail",
    "port": "packages/imgfinding",
    "engine": "stdlib-exact — closed-vocabulary findings bound to "
              "pinned bytes; no seed because there is no randomness",
    "pattern": "MedGemma 2 multimodal image interpretation "
               "(2026-12-03) answered: the image is the evidence, the "
               "finding is a proposal",
    "adopted_by": "medgemma@1.3.0 image-finding-draft — first site, "
                  "from the rail's birth wave",
}

TRUTH = {
    "drill_names": [
        "bound-finding-verifies-byte-exact",
        "fabricated-digest-refuses",
        "draft-never-exported",
        "four-eyes-hand",
        "absence-is-not-a-value",
        "live-multimodal-unverified",
        "adoption-real-medgemma-image-finding",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green", "amber",
                   "green", "green"],
}


def _canned_bytes():
    return hashlib.sha256(b"imgfinding-canned:cxr-0117").digest() * 4


def _source():
    return imgfinding.make_source_image(
        "cxr-0117", _canned_bytes(), modality="chest-xray")


def _propose(code, laterality):
    return imgfinding.propose_finding(
        _source(), code, proposer="dr-amina", laterality=laterality)


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_bound_finding_verifies_byte_exact():
    """The pinned canned CXR binds two findings, twice, byte-identical;
    the digest is the identity the findings verify against."""
    def _run():
        out = []
        for code in ("cxr-consolidation", "cxr-pleural-effusion"):
            f = imgfinding.ratify_finding(
                _propose(code, "right"), approver="dr-bello")
            imgfinding.verify_binding(f, _canned_bytes())
            out.append(f)
        return out
    first, second = _run(), _run()
    same = json.dumps(first, sort_keys=True) == json.dumps(
        second, sort_keys=True)
    good = (same
            and [f["code"] for f in first] == ["cxr-consolidation",
                                               "cxr-pleural-effusion"]
            and all(f["status"] == "ratified" for f in first)
            and all(f["laterality"] == "right" for f in first)
            and all(f["source_sha256"] == _source()["sha256"]
                    for f in first))
    return {
        "name": "bound-finding-verifies-byte-exact",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "codes": [f["code"] for f in first],
        "source_ref": first[0]["source_ref"],
        "source_sha256": first[0]["source_sha256"],
        "bindings_verified": len(first),
        "evidence": [
            "2 findings bound to %r, digest %s… — the digest is the "
            "identity" % (first[0]["source_ref"],
                          first[0]["source_sha256"][:12]),
            "two runs byte-identical; the binding is data, not a "
            "process",
        ],
    }


def _drill_fabricated_digest_refuses():
    """Tampered source bytes refuse the binding, naming the image
    reference: a fabricated binding is a forgery."""
    f = imgfinding.ratify_finding(
        _propose("cxr-consolidation", "right"), approver="dr-bello")
    try:
        imgfinding.verify_binding(f, b"tampered" + _canned_bytes())
        return {"name": "fabricated-digest-refuses", "fate": "red",
                "severity": "red",
                "evidence": ["tampered bytes verified — binding broken"]}
    except imgfinding.ImgRefusal as exc:
        msg = str(exc)
        good = "cxr-0117" in msg and "checksum is the contract" in msg
        return {
            "name": "fabricated-digest-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": msg,
            "evidence": [
                "refusal names the image reference: %s" % msg[:110],
                "a fabricated binding is a forgery, and the checksum "
                "is the contract",
            ],
        }


def _drill_draft_never_exported():
    """A proposed finding refuses export, naming its code; after
    four-eyes ratification the same finding exports."""
    draft = _propose("cxr-consolidation", "right")
    try:
        imgfinding.export_findings([draft])
        draft_ok, draft_msg = False, ""
    except imgfinding.ImgRefusal as exc:
        draft_msg = str(exc)
        draft_ok = ("draft is not a diagnosis" in draft_msg
                    and "cxr-consolidation" in draft_msg)
    ratified = imgfinding.ratify_finding(draft, approver="dr-bello")
    export = imgfinding.export_findings([ratified])
    good = draft_ok and export["count"] == 1
    return {
        "name": "draft-never-exported",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "draft_refusal": draft_msg,
        "export_count": export["count"],
        "evidence": [
            "draft export refusal: %s" % draft_msg[:110],
            "after ratification the same finding exports — draft is "
            "not a diagnosis, and no draft ever leaves the estate",
        ],
    }


def _drill_four_eyes_hand():
    """The hand that proposes never ratifies; a different approver
    succeeds. Four-eyes is enforced, not documented."""
    draft = _propose("cxr-pneumothorax", "left")
    try:
        imgfinding.ratify_finding(draft, approver="dr-amina")
        self_ok, self_msg = False, ""
    except imgfinding.ImgRefusal as exc:
        self_msg = str(exc)
        self_ok = "the hand that proposes never ratifies" in self_msg
    ratified = imgfinding.ratify_finding(draft, approver="dr-bello")
    good = self_ok and ratified["status"] == "ratified"
    return {
        "name": "four-eyes-hand",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "self_ratify_refusal": self_msg,
        "ratified_by": ratified["ratified_by"],
        "code": ratified["code"],
        "evidence": [
            "proposer ratifying own finding: %s" % self_msg[:96],
            "different approver ratifies; export then succeeds — "
            "four-eyes is enforced, not documented",
        ],
    }


def _drill_absence_is_not_a_value():
    """Unknown code refuses naming candidates; modality mismatch refuses
    naming both; missing laterality refuses; empty source refuses."""
    results = {}
    try:
        _propose("cxr-mass", "right")
        results["code"] = (False, "")
    except imgfinding.ImgRefusal as exc:
        msg = str(exc)
        results["code"] = ("never freeform" in msg
                           and "cxr-consolidation" in msg, msg)
    try:
        _propose("fundus-diabetic-retinopathy", "not-applicable")
        results["modality"] = (False, "")
    except imgfinding.ImgRefusal as exc:
        msg = str(exc)
        results["modality"] = ("fundus" in msg and "chest-xray" in msg,
                               msg)
    try:
        _propose("cxr-consolidation", None)
        results["laterality"] = (False, "")
    except imgfinding.ImgRefusal as exc:
        msg = str(exc)
        results["laterality"] = ("never guessed" in msg, msg)
    try:
        imgfinding.make_source_image(
            "cxr-empty", b"", modality="chest-xray")
        results["empty"] = (False, "")
    except imgfinding.ImgRefusal as exc:
        msg = str(exc)
        results["empty"] = ("absence is not evidence" in msg, msg)
    good = all(ok for ok, _ in results.values())
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "code_refusal": results["code"][1],
        "modality_refusal": results["modality"][1],
        "laterality_refusal": results["laterality"][1],
        "empty_refusal": results["empty"][1],
        "evidence": [
            "unknown code: %s" % results["code"][1][:72],
            "modality mismatch names both: %s"
            % results["modality"][1][:72],
            "laterality declared, never guessed; empty source is not "
            "evidence",
        ],
    }


def _drill_live_multimodal_unverified():
    """MedGemma 2's multimodal weights are operator-supplied and absent
    in the suite; the canned path is verified, the live tier
    unverified — stated amber."""
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    try:
        medgemma.run_task(
            "image-finding-draft", {"image_ref": "cxr-0117"}, reg,
            executor=medgemma.live_executor(), executed_at=CLOCK)
        return {"name": "live-multimodal-unverified", "fate": "red",
                "severity": "red",
                "evidence": ["live path ran without weights — "
                             "refusal broken"]}
    except medgemma.MedRefusal as exc:
        msg = str(exc)
        good = "weights absent" in msg
        return {
            "name": "live-multimodal-unverified",
            "fate": "amber",
            "severity": "amber",
            "refusal": msg,
            "weights_present": medgemma.weights_present(),
            "evidence": [
                "live refusal: %s" % msg[:96],
                "weights are operator-supplied under HAI-DEF and "
                "absent in the suite — canned path verified, live "
                "tier unverified; stated amber, never silently green",
            ],
        }


def _drill_adoption_real_medgemma_image_finding():
    """The estate adoption is real: medgemma@1.3.0's
    image-finding-draft proposes, ratifies four-eyes, and binds
    findings THROUGH imgfinding at execution time."""
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    run = medgemma.run_task(
        "image-finding-draft", {"image_ref": "cxr-0117"}, reg,
        executed_at=CLOCK)
    direct = imgfinding.verify_binding(
        imgfinding.ratify_finding(
            _propose("cxr-consolidation", "right"),
            approver="dr-bello"),
        _canned_bytes())
    c = medgemma.census()["imaging"]
    good = (run["task"] == "image-finding-draft"
            and direct["binding"] == "verified"
            and c["engine"] == "imgfinding"
            and c["adopted_from_birth"] == "wave 40 (ADR-0104)")
    return {
        "name": "adoption-real-medgemma-image-finding",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "task": run["task"],
        "adapter": run["adapter"],
        "binding": direct["binding"],
        "evidence_engine": "imgfinding:" + imgfinding.__version__,
        "pattern": c["pattern"],
        "evidence": [
            "medgemma run_task image-finding-draft executed; record "
            "sha %s" % run["record"]["output_sha256"][:12],
            "binding recomputed through imgfinding: %s — findings are "
            "bound, never replayed" % direct["binding"],
            "adopter census names engine %r, adopted from birth: %s"
            % (c["engine"], c["adopted_from_birth"]),
        ],
    }


def _drill_census():
    """The census is computed, not asserted: posture, vocabularies,
    adopters, adoption scope."""
    c = imgfinding.census()
    p = c["posture"]
    good = (c["codes"] == 6
            and p["draft_is_diagnosis"] is False
            and p["confidence_scored"] is False
            and p["unbound_finding"] is False
            and p["fetches_images"] is False
            and p["laterality_guessed"] is False
            and c["adopters"] == ["packages/medgemma"])
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "codes": c["codes"],
        "modalities": c["modalities"],
        "lateralities": c["lateralities"],
        "posture": p,
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — %d declared codes across %s"
            % (c["adapter"], c["codes"], ", ".join(c["modalities"])),
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": imgfinding.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_bound_finding_verifies_byte_exact(),
            _drill_fabricated_digest_refuses(),
            _drill_draft_never_exported(),
            _drill_four_eyes_hand(),
            _drill_absence_is_not_a_value(),
            _drill_live_multimodal_unverified(),
            _drill_adoption_real_medgemma_image_finding(),
            _drill_census(),
        ],
        "doctrine": [
            "the image is the evidence, the finding is a proposal — "
            "an image finding is a draft coded observation bound "
            "byte-exactly to its source image",
            "a finding unbound to evidence is not a finding — every "
            "finding pins the source digest, and a fabricated binding "
            "refuses naming the image reference",
            "draft is not a diagnosis — a proposed finding never "
            "leaves the estate; export refuses unratified findings "
            "naming their codes",
            "four-eyes is enforced, not documented — the hand that "
            "proposes never ratifies",
            "confidence is never minted — the clinician's evidence is "
            "the pinned image, not a probability the rail invents",
            "code and laterality are declared, never guessed — an "
            "unknown code refuses naming candidates, a fundus code on "
            "a chest X-ray refuses naming both modalities, and a "
            "missing laterality refuses: laterality silently defaulted "
            "is the classic imaging wrong-side error",
            "absence is not a value — an empty source image is not "
            "evidence, and an empty findings list exports as a stated "
            "empty",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.3.0's image-finding-draft binds findings "
            "through this rail from the rail's birth wave",
        ],
    }
    body["self_integrity"] = {"contract": "compact"}
    _stamp(body)
    return body


def main():
    body = run_demo()
    payloadio.write_text(
        OUT, json.dumps(body, sort_keys=True, separators=(",", ":")))
    print("imgproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], os.path.normpath(OUT)))
    return body


if __name__ == "__main__":
    main()
