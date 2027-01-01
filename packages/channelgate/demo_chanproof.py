"""ChanProof demo (ADR-0155): channelgate's parity rail.
Channels and capabilities are closed four-eyes data; parity
is COMPUTED — gaps are NAMED by channel and capability,
never averaged. A channel claiming an undeclared capability
REFUSES. Live gateway behavior is stated unverified.

Eight drills:
1. channels-are-closed-four-eyes-data
2. gaps-named-by-channel-capability
3. undeclared-capability-refuses
4. parity-computed-not-asserted
5. unheld-claim-refuses-named
6. live-gateway-behavior-unverified (amber)
7. adoption-real-travelpass-channel-parity-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "channelgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "travelpass"))

import payloadio  # noqa: E402
import channelgate  # noqa: E402
import vhchannel  # noqa: E402

DEMO_VERSION = "chanproof-demo@1.0.0"
CLOCK = "2027-01-01T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "chanproof.json")

MECHANISM = {
    "name": "channelgate-computed-parity",
    "port": "packages/channelgate",
    "engine": "stdlib-exact — closed channels; parity "
              "computed; gaps named by capability",
    "pattern": "declare, compute, name — a patient on USSD "
               "deserves the same refusal grammar as a "
               "patient on glass",
    "adopted_by": "travelpass vhchannel channel-parity-report "
                  "— first site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "channels-are-closed-four-eyes-data",
        "gaps-named-by-channel-capability",
        "undeclared-capability-refuses",
        "parity-computed-not-asserted",
        "unheld-claim-refuses-named",
        "live-gateway-behavior-unverified",
        "adoption-real-travelpass-channel-parity-report",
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


def _drill_channels_closed():
    ch = channelgate.get_channel("ussd")
    refusal = None
    try:
        channelgate.get_channel("smoke-signals")
    except channelgate.ChannelError as exc:
        refusal = str(exc)
    good = (sorted(ch["capabilities"])
            == ["consent-proof", "refusal-grammar"]
            and refusal is not None
            and "smoke-signals" in refusal)
    return {"name": "channels-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "4 channels × 5 capabilities, each ratified "
                "by two named eyes — an unknown channel "
                "refuses NAMED"]}


def _drill_gaps_named():
    rep = channelgate.parity_report()
    good = (rep["gap_names"]["ussd"]
            == ["identity-proof", "offline-queue",
                "rich-media"])
    return {"name": "gaps-named-by-channel-capability",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "parity gaps are NAMED by channel and "
                "capability — never averaged into a score"]}


def _drill_undeclared_capability_refuses():
    refusal = None
    try:
        channelgate.assert_capability("pwa", "telepathy")
    except channelgate.ChannelError as exc:
        refusal = str(exc)
    good = refusal is not None and "telepathy" in refusal
    return {"name": "undeclared-capability-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "an undeclared capability refuses NAMED — "
                "feature claims are evidence, not marketing"]}


def _drill_parity_computed():
    rep = channelgate.parity_report()
    good = (rep["channels"]["pwa"]["status"] == "FULL"
            and rep["channels"]["whatsapp"]["status"] == "GAPPED"
            and rep["channels"]["voice"]["status"] == "GAPPED")
    return {"name": "parity-computed-not-asserted",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "parity is COMPUTED from the registry — the "
                "PWA reference set, gaps derived never "
                "declared"]}


def _drill_unheld_claim_refuses():
    refusal = None
    try:
        channelgate.assert_capability("ussd", "rich-media")
    except channelgate.ChannelError as exc:
        refusal = str(exc)
    good = (refusal is not None and "ussd" in refusal
            and "rich-media" in refusal)
    return {"name": "unheld-claim-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a channel claiming a capability it does not "
                "hold refuses NAMED — never implied"]}


def _drill_live_gateway_unverified():
    return {"name": "live-gateway-behavior-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "behavior against live Meta WhatsApp and "
                "telco USSD gateways is not independently "
                "verified here — stated, never claimed"]}


def _drill_adoption_real():
    rep = vhchannel.channel_parity_report()
    good = (rep["engine"] == "channelgate:" + channelgate.VERSION
            and rep["parity"]["channels"]["pwa"]["status"]
            == "FULL"
            and "rich-media" in rep["refusal"])
    return {"name": "adoption-real-travelpass-channel-parity-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "travelpass computes parity and refuses "
                "unheld claims THROUGH channelgate — adopted "
                "from birth"]}


def _drill_census():
    c = channelgate.census()
    good = (c["channel_count"] == 4 and c["capability_count"] == 5
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_channels_closed,
    _drill_gaps_named,
    _drill_undeclared_capability_refuses,
    _drill_parity_computed,
    _drill_unheld_claim_refuses,
    _drill_live_gateway_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a patient on USSD deserves the same refusal grammar",
    "parity is computed, never asserted",
    "gaps are named by channel and capability",
    "feature claims are evidence, not marketing",
    "channels are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": channelgate.census(),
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
