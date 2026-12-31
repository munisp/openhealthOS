"""AudioProof demo (ADR-0131): audiogate's audio & burned-in-
text PHI redaction rail. A detector that mutes what no human
ratified is an editor with a finger on the button and no name
on the record — media profiles are four-eyes closed data,
detections PROPOSE spans as DRAFT data (they never apply), a
named human ratifies per span, a redaction carrying unapproved
spans REFUSES and names them, and redacting touches ONLY the
approved spans — the residual is stated, never claimed clean.
Live ASR/OCR is stated unverified.

Eight drills:
1. media-profiles-are-closed-four-eyes-data
2. detections-propose-draft-never-applies
3. ratification-names-unapproved-never-silent
4. redact-refuses-with-unapproved-naming-them
5. redact-mutes-only-approved-residual-named
6. live-asr-ocr-unverified (amber)
7. adoption-real-docclean-audio-redaction-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "audiogate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "docclean"))

import payloadio  # noqa: E402
import audiogate  # noqa: E402
import docclean  # noqa: E402

DEMO_VERSION = "audioproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "audioproof.json")

MECHANISM = {
    "name": "audiogate-audio-burned-in-redaction",
    "port": "packages/audiogate",
    "engine": "stdlib-exact — deterministic DRAFT proposals; "
              "media profiles are four-eyes closed data",
    "pattern": "detections propose, a named human ratifies, an "
               "unapproved span is named and the redaction "
               "refuses to run",
    "adopted_by": "docclean audio-redaction-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "media-profiles-are-closed-four-eyes-data",
        "detections-propose-draft-never-applies",
        "ratification-names-unapproved-never-silent",
        "redact-refuses-with-unapproved-naming-them",
        "redact-mutes-only-approved-residual-named",
        "live-asr-ocr-unverified",
        "adoption-real-docclean-audio-redaction-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

VOICE_CANDIDATES = [
    {"cls": "person-name", "start_s": 1.0, "end_s": 2.5},
    {"cls": "phone-number", "start_s": 5.0, "end_s": 8.0},
    {"cls": "location", "start_s": 30.0, "end_s": 31.5},
]


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_profiles_closed_four_eyes():
    refusals = []
    try:
        audiogate.get_profile("random-mp3")
        refusals.append(None)
    except audiogate.AudioError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(audiogate.MEDIA_PROFILES)
    ghost["random-mp3"] = {"name": "g", "kind": "audio",
                           "duration_s": 10,
                           "ratified_by": ("one",)}
    try:
        audiogate.get_profile("random-mp3", ghost)
        refusals.append(None)
    except audiogate.AudioError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in audiogate.MEDIA_PROFILES.values()))
    return {"name": "media-profiles-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "profiles": sorted(audiogate.MEDIA_PROFILES),
            "refusals": refusals,
            "evidence": [
                "an unknown profile refuses naming candidates — "
                "absence is not a value",
                "an unratified profile refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_detections_propose_draft_never_applies():
    p = audiogate.propose_spans("clinic-voice-note",
                                VOICE_CANDIDATES)
    refusals = []
    for bad in ([], "the transcript", True):
        try:
            audiogate.propose_spans("clinic-voice-note", bad)
            refusals.append(None)
        except audiogate.AudioError as exc:
            refusals.append(str(exc))
    good = (all(refusals) and p["status"] == "DRAFT"
            and p["applied"] is False
            and p["proposed_count"] == 3)
    return {"name": "detections-propose-draft-never-applies",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "proposal": p, "refusals": refusals,
            "evidence": [
                "3 declared candidate spans validate against "
                "the closed classes and the 42s duration — "
                "invents_spans is False",
                "a detection is DRAFT data — applied is False, "
                "always"]}


def _drill_ratification_names_unapproved():
    p = audiogate.propose_spans("clinic-voice-note",
                                VOICE_CANDIDATES)
    r = audiogate.ratify_spans(p, approved_indices=[0, 2],
                               by="aud-sade")
    refusals = []
    try:
        audiogate.ratify_spans(p, approved_indices=[7],
                               by="aud-sade")
        refusals.append(None)
    except audiogate.AudioError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and r["unapproved"] == [1]
            and r["approved"] == [0, 2])
    return {"name": "ratification-names-unapproved-never-silent",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "ratified": r, "refusals": refusals,
            "evidence": [
                "span index 1 (phone-number) is NAMED "
                "unapproved — redacts_without_named_human is "
                "False",
                "ratifying an index the proposal never observed "
                "refuses naming it"]}


def _drill_redact_refuses_with_unapproved():
    p = audiogate.propose_spans("clinic-voice-note",
                                VOICE_CANDIDATES)
    r = audiogate.ratify_spans(p, approved_indices=[0],
                               by="aud-sade")
    refusals = []
    try:
        audiogate.redact(r)
        refusals.append(None)
    except audiogate.AudioError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and "UNAPPROVED" in refusals[0]
            and "[1, 2]" in refusals[0])
    return {"name": "redact-refuses-with-unapproved-naming-them",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a redaction carrying unapproved spans refuses "
                "and names every index — an editor with no name "
                "on the record mutes nothing"]}


def _drill_redact_mutes_only_approved():
    p = audiogate.propose_spans("clinic-voice-note",
                                VOICE_CANDIDATES)
    r = audiogate.ratify_spans(p, approved_indices=[0, 1, 2],
                               by="aud-sade")
    out = audiogate.redact(r)
    good = (out["redacted_s"] == 6.0
            and [m["cls"] for m in out["muted"]]
            == ["person-name", "phone-number", "location"]
            and "residual" in out)
    return {"name": "redact-mutes-only-approved-residual-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "redaction": out,
            "evidence": [
                "only ratified spans are muted — 6.0s of the "
                "42s voice note, computed from declared bounds",
                "the residual is STATED — claims_media_clean "
                "is False; absence of detections is not "
                "absence of PHI"]}


def _drill_live_asr_ocr_unverified():
    refusals = []
    try:
        audiogate.propose_spans("clinic-voice-note",
                                "live-transcript")
        refusals.append(None)
    except audiogate.AudioError as exc:
        refusals.append(str(exc))
    live_status = "live-asr-ocr-unverified"
    good = all(refusals) and live_status == "live-asr-ocr-unverified"
    return {"name": "live-asr-ocr-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live ASR/OCR connectivity is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail redacts DECLARED spans and says so; "
                "never faked green"]}


def _drill_adoption_real_docclean_audio_redaction_report():
    rep = docclean.audio_redaction_report()
    direct = docclean.audio_redaction_report()
    good = (rep == direct
            and rep["engine"] == "audiogate:" + audiogate.VERSION
            and rep["commits"] == 0
            and len(rep["profiles"]) == 3
            and rep["sample_redaction"]["redacted_s"] == 6.0)
    return {"name": "adoption-real-docclean-audio-redaction-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "docclean audio_redaction_report computes THROUGH "
                "audiogate@%s at call time — byte-identical on "
                "recompute" % audiogate.VERSION,
                "commits stay 0 — the rail names the unapproved; "
                "computed, never replayed"]}


def _drill_census():
    c = audiogate.census()
    good = (c["version"] == "1.0.0" and c["profile_count"] == 3
            and c["span_class_count"] == 5
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/docclean"]
            and c["adopted_from_birth"] == "wave 67 (ADR-0131)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "profiles": c["profiles"],
            "profile_count": c["profile_count"],
            "span_classes": c["span_classes"],
            "span_class_count": c["span_class_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — auto-applies-detections/"
                "redacts-without-named-human/invents-spans/"
                "rewrites-media-content/claims-media-clean/"
                "mixes-provenance/sells-audio",
                "profiles %d; span classes %d; adopters: %s"
                % (c["profile_count"], c["span_class_count"],
                   c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": audiogate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_profiles_closed_four_eyes(),
            _drill_detections_propose_draft_never_applies(),
            _drill_ratification_names_unapproved(),
            _drill_redact_refuses_with_unapproved(),
            _drill_redact_mutes_only_approved(),
            _drill_live_asr_ocr_unverified(),
            _drill_adoption_real_docclean_audio_redaction_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a detector that mutes what no human ratified is "
            "an editor with a finger on the button and no name "
            "on the record (ADR-0131)",
            "detections propose — DRAFT data, never applied",
            "unapproved spans are NAMED — a redaction that "
            "carries them refuses to run",
            "only ratified spans are muted or blocked — the "
            "media itself is never rewritten",
            "the residual is stated — absence of detections is "
            "not absence of PHI; never claimed clean",
            "live ASR/OCR is stated unverified — never a "
            "silent fallback",
            "a seam unadopted by its own estate is decoration "
            "— docclean's audio-redaction-report computes "
            "through this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("audioproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
