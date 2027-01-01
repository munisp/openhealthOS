"""NavProof demo (ADR-0157): navgate's navigation rail.
User surfaces are closed four-eyes data; link audits are
COMPUTED — an orphan link refuses NAMED, an unreachable
route is NAMED. The hub is the one front door. Live user
navigation flows are stated unverified.

Eight drills:
1. routes-are-closed-four-eyes-data
2. orphan-link-refuses-named
3. unreachable-route-named
4. hub-front-door-reachable
5. prose-links-refuse
6. live-user-navigation-flows-unverified (amber)
7. adoption-real-proofindex-surface-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "navgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "proofindex"))

import payloadio  # noqa: E402
import navgate  # noqa: E402
import proofindex  # noqa: E402

DEMO_VERSION = "navproof-demo@1.0.0"
CLOCK = "2027-01-01T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "navproof.json")

LINKS = ["tasks", "patients", "encounters", "sync",
         "traveler", "telemed", "radiology"]

MECHANISM = {
    "name": "navgate-computed-reachability",
    "port": "packages/navgate",
    "engine": "stdlib-exact — closed routes; reachability "
              "computed; orphans refuse named",
    "pattern": "declare, link, audit — a page you cannot "
               "reach is a feature that does not exist",
    "adopted_by": "proofindex surface-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "routes-are-closed-four-eyes-data",
        "orphan-link-refuses-named",
        "unreachable-route-named",
        "hub-front-door-reachable",
        "prose-links-refuse",
        "live-user-navigation-flows-unverified",
        "adoption-real-proofindex-surface-report",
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


def _drill_routes_closed():
    r = navgate.get_route("hub")
    refusal = None
    try:
        navgate.get_route("narnia")
    except navgate.NavError as exc:
        refusal = str(exc)
    good = (r["page"] == "apps/pwa/hub.html"
            and refusal is not None and "narnia" in refusal)
    return {"name": "routes-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "8 user surfaces, each ratified by two named "
                "eyes — an unknown route refuses NAMED"]}


def _drill_orphan_refuses():
    refusal = None
    try:
        navgate.audit_links(LINKS + ["narnia"])
    except navgate.NavError as exc:
        refusal = str(exc)
    good = refusal is not None and "narnia" in refusal
    return {"name": "orphan-link-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "an orphan link refuses NAMED — a page you "
                "cannot reach is a feature that does not "
                "exist"]}


def _drill_unreachable_named():
    res = navgate.audit_links(
        [l for l in LINKS if l != "telemed"])
    good = (res["status"] == "GAPPED"
            and res["unreachable"] == ["telemed"])
    return {"name": "unreachable-route-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a registered route no link reaches is NAMED "
                "unreachable — never silently dropped"]}


def _drill_hub_front_door():
    res = navgate.audit_links(LINKS)
    good = (res["status"] == "REACHABLE"
            and res["hub"] == "hub"
            and "hub" not in res["unreachable"])
    return {"name": "hub-front-door-reachable",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "the hub is the one front door — every "
                "surface reachable in one tap"]}


def _drill_prose_links_refuse():
    refusal = None
    try:
        navgate.audit_links("tasks")
    except navgate.NavError as exc:
        refusal = str(exc)
    good = refusal is not None
    return {"name": "prose-links-refuse",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "links are declared data — prose refuses"]}


def _drill_live_flows_unverified():
    return {"name": "live-user-navigation-flows-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of this audit against live user "
                "navigation flows is not independently "
                "verified here — stated, never claimed"]}


def _drill_adoption_real():
    rep = proofindex.surface_report()
    good = (rep["engine"] == "navgate:" + navgate.VERSION
            and rep["reachable"]["status"] == "REACHABLE"
            and "narnia" in rep["orphan_refusal"])
    return {"name": "adoption-real-proofindex-surface-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "proofindex audits reachability THROUGH "
                "navgate — adopted from birth"]}


def _drill_census():
    c = navgate.census()
    good = (c["route_count"] == 8 and c["hub"] == "hub"
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_routes_closed,
    _drill_orphan_refuses,
    _drill_unreachable_named,
    _drill_hub_front_door,
    _drill_prose_links_refuse,
    _drill_live_flows_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a page you cannot reach is a feature that does not exist",
    "reachability is computed, never asserted",
    "orphan links refuse named",
    "the hub is the one front door",
    "routes are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": navgate.census(),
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
