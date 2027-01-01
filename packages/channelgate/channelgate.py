"""channelgate — channel-parity governance rail (ADR-0155).

A patient on USSD deserves the same refusal grammar as a
patient on glass. Channels and capabilities are closed
four-eyes data; parity is COMPUTED — a gap is NAMED by
channel and capability, never averaged into a score. A
channel claiming an undeclared capability REFUSES. Live
gateway behavior (Meta, telco USSD) is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "channelgate@" + __version__

CHANNELS = ("pwa", "whatsapp", "ussd", "voice")

CAPABILITIES = ("consent-proof", "refusal-grammar",
                "offline-queue", "identity-proof",
                "rich-media")

PARITY = {
    "pwa": {
        "capabilities": ("consent-proof", "refusal-grammar",
                         "offline-queue", "identity-proof",
                         "rich-media"),
        "ratified_by": ("ux-amara", "ux-tobi")},
    "whatsapp": {
        "capabilities": ("consent-proof", "refusal-grammar",
                         "identity-proof", "rich-media"),
        "ratified_by": ("ux-amara", "ux-chidi")},
    "ussd": {
        "capabilities": ("consent-proof", "refusal-grammar"),
        "ratified_by": ("ux-tobi", "ux-chidi")},
    "voice": {
        "capabilities": ("consent-proof", "refusal-grammar",
                         "identity-proof"),
        "ratified_by": ("ux-amara", "ux-chidi")},
}

POSTURE = {
    "asserts_parity": False,
    "averaged_scores": False,
    "silent_gaps": False,
    "unratified_channels": False,
    "undeclared_capabilities": False,
    "non_deterministic_parity": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/travelpass",)
ADOPTED_FROM_BIRTH = "wave 74 (ADR-0155)"
ADOPTION_SCOPE = ("travelpass vhchannel channel-parity-report "
                  "— first site, from the rail's demo wave")


class ChannelError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise ChannelError("channelgate refuses: " + msg)


def get_channel(code, registry=PARITY) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a channel is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown channel %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("channel %r is unratified — four eyes, not two"
                % (code,))
    undeclared = sorted(set(entry["capabilities"])
                        - set(CAPABILITIES))
    if undeclared:
        _refuse("channel %r claims undeclared capabilities %r "
                "— the registry is malformed"
                % (code, undeclared))
    return {"code": code, **entry}


def parity_report(registry=PARITY) -> dict:
    """Parity is COMPUTED: every channel's gaps NAMED by
    capability — the PWA is the reference set."""
    for c in registry:
        get_channel(c, registry)
    reference = set(CAPABILITIES)
    channels = {}
    for code in sorted(registry):
        caps = set(registry[code]["capabilities"])
        gaps = sorted(reference - caps)
        channels[code] = {
            "capabilities": sorted(caps),
            "gaps": gaps,
            "status": "FULL" if not gaps else "GAPPED"}
    gapped = sorted(c for c in channels
                    if channels[c]["status"] == "GAPPED")
    return {"engine": VERSION,
            "reference": sorted(reference),
            "channels": channels,
            "gapped_channels": gapped,
            "gap_names": {c: channels[c]["gaps"]
                          for c in gapped}}


def assert_capability(channel, capability,
                      registry=PARITY) -> dict:
    """A channel claiming a capability it does not have
    REFUSES NAMED — feature claims are evidence, not
    marketing."""
    ch = get_channel(channel, registry)
    if capability not in CAPABILITIES:
        _refuse("undeclared capability %r — candidates: %s"
                % (capability, sorted(CAPABILITIES)))
    if capability not in ch["capabilities"]:
        _refuse("channel %r does not hold %r — the claim is "
                "refused NAMED, never implied"
                % (channel, capability))
    return {"engine": VERSION, "channel": channel,
            "capability": capability, "status": "HELD"}


def census() -> dict:
    return {"version": VERSION,
            "channel_count": len(CHANNELS),
            "channels": sorted(PARITY),
            "capability_count": len(CAPABILITIES),
            "capabilities": sorted(CAPABILITIES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": "4 channels × 5 capabilities; parity "
                     "computed; gaps named by channel and "
                     "capability"}
