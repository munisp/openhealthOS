"""DistProof demo (ADR-0150): distgate's distribution-floor
rail. Channels and device floors are closed four-eyes data;
a build that breaches the low-end floor REFUSES NAMING the
metric, observed value, and floor — a breach is never
shipped quietly. Live store review is stated unverified.

Eight drills:
1. channels-and-floors-are-closed-four-eyes-data
2. breach-refuses-named
3. missing-metric-refuses
4. mid-floor-distinguishes
5. assess-is-deterministic
6. live-store-review-unverified (amber)
7. adoption-real-appmarket-distribution-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "distgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "appmarket"))

import payloadio  # noqa: E402
import distgate  # noqa: E402
import appmarket  # noqa: E402

DEMO_VERSION = "distproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "distproof.json")

LEAN = {"apk_mb": 32, "cold_start_ms": 2900}
FAT = {"apk_mb": 55, "cold_start_ms": 5200}

MECHANISM = {
    "name": "distgate-device-floors",
    "port": "packages/distgate",
    "engine": "stdlib-exact — closed channels and floors; "
              "assess is a pure function of declared data",
    "pattern": "declare, assess, refuse — a breach is never "
               "shipped quietly",
    "adopted_by": "appmarket distribution-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "channels-and-floors-are-closed-four-eyes-data",
        "breach-refuses-named",
        "missing-metric-refuses",
        "mid-floor-distinguishes",
        "assess-is-deterministic",
        "live-store-review-unverified",
        "adoption-real-appmarket-distribution-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_registries_closed():
    ch = distgate.get_channel("direct-apk")
    fl = distgate.get_floor("low-end-android-10")
    refusal = None
    try:
        distgate.get_channel("side-channel")
    except distgate.DistError as exc:
        refusal = str(exc)
    good = (len(ch["ratified_by"]) >= 2
            and fl["max_apk_mb"] == 40
            and refusal is not None and "side-channel" in refusal)
    return {"name": "channels-and-floors-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "channels and floors are closed four-eyes "
                "data — an unknown channel refuses NAMING "
                "candidates"]}


def _drill_breach_refuses():
    res = distgate.assess(FAT, "direct-apk",
                          "low-end-android-10")
    good = (res["verdict"] == "REFUSED"
            and "apk_mb" in res["refusal"]
            and "cold_start_ms" in res["refusal"])
    return {"name": "breach-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a 55MB build on a 40MB floor REFUSES NAMING "
                "both breached metrics — never shipped "
                "quietly"]}


def _drill_missing_metric_refuses():
    refusal = None
    try:
        distgate.assess({"apk_mb": 32}, "direct-apk",
                        "low-end-android-10")
    except distgate.DistError as exc:
        refusal = str(exc)
    good = refusal is not None and "cold_start_ms" in refusal
    return {"name": "missing-metric-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a manifest missing a metric refuses NAMED — "
                "absence is not a value"]}


def _drill_mid_floor_distinguishes():
    fat_mid = {"apk_mb": 55, "cold_start_ms": 2400}
    mid = distgate.assess(fat_mid, "play-store",
                          "mid-android-13")
    low = distgate.assess(fat_mid, "play-store",
                          "low-end-android-10")
    good = (mid["verdict"] == "WITHIN-FLOOR"
            and low["verdict"] == "REFUSED")
    return {"name": "mid-floor-distinguishes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "mid": mid, "low": low,
            "evidence": [
                "the same build passes mid and fails low — "
                "the floor is a gate, not a blanket"]}


def _drill_deterministic():
    a = distgate.assess(LEAN, "direct-apk",
                        "low-end-android-10")
    b = distgate.assess(dict(LEAN), "direct-apk",
                        "low-end-android-10")
    good = a == b and a["verdict"] == "WITHIN-FLOOR"
    return {"name": "assess-is-deterministic",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "replay_identical": a == b,
            "evidence": [
                "assess is a pure function of declared data — "
                "same manifest, same verdict"]}


def _drill_live_review_unverified():
    return {"name": "live-store-review-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "acceptance by a live app store review is not "
                "independently verified here — stated, never "
                "claimed"]}


def _drill_adoption_real():
    rep = appmarket.distribution_report()
    good = (rep["engine"] == "distgate:" + distgate.VERSION
            and rep["within_floor"]["verdict"] == "WITHIN-FLOOR"
            and rep["breach"]["verdict"] == "REFUSED")
    return {"name": "adoption-real-appmarket-distribution-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "appmarket assesses its fixture builds THROUGH "
                "distgate — adopted from birth"]}


def _drill_census():
    c = distgate.census()
    good = (c["channel_count"] == 3 and c["floor_count"] == 2
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_registries_closed,
    _drill_breach_refuses,
    _drill_missing_metric_refuses,
    _drill_mid_floor_distinguishes,
    _drill_deterministic,
    _drill_live_review_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a build that busts its floor is a recall, not a release",
    "a breach is never shipped quietly",
    "the floor is a gate, not a blanket",
    "absence of a metric is not a value",
    "assess is a pure function of declared data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": distgate.census(),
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
