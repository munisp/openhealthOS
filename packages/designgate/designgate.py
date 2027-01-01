"""designgate — design-token governance rail (ADR-0154).

A theme you cannot re-derive is a rumor, not a design
system. Tokens are closed four-eyes data; a theme digest is
computed over the canonical token set; drift is NAMED by
token, never absorbed. Token contrast is verified THROUGH
a11ygate — a seam unadopted by its own estate is
decoration. Live rendered pixels are stated unverified.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "a11ygate"))

import a11ygate  # noqa: E402

__version__ = "1.0.0"
VERSION = "designgate@" + __version__

TOKENS = {
    "color-surface": {"value": "#ffffff",
                      "ratified_by": ("ux-amara", "ux-tobi")},
    "color-ink": {"value": "#1a1a1a",
                  "ratified_by": ("ux-amara", "ux-tobi")},
    "color-accent": {"value": "#1b5e20",
                     "ratified_by": ("ux-amara", "ux-chidi")},
    "color-warn": {"value": "#8a5200",
                   "ratified_by": ("ux-tobi", "ux-chidi")},
    "radius-md": {"value": "8px",
                  "ratified_by": ("ux-amara", "ux-chidi")},
    "space-md": {"value": "16px",
                 "ratified_by": ("ux-amara", "ux-tobi")},
}

CONTRAST_PAIRS = (
    ("color-ink", "color-surface"),
    ("color-accent", "color-surface"),
    ("color-warn", "color-surface"),
)

POSTURE = {
    "ungoverned_tokens": False,
    "silent_drift": False,
    "declared_contrast": False,
    "unratified_tokens": False,
    "non_deterministic_digest": False,
    "prose_absorbed": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/shipgate",)
ADOPTED_FROM_BIRTH = "wave 74 (ADR-0154)"
ADOPTION_SCOPE = ("shipgate design-report — first site, "
                  "from the rail's demo wave")


class DesignError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise DesignError("designgate refuses: " + msg)


def get_token(name, registry=TOKENS) -> dict:
    if isinstance(name, bool) or not isinstance(name, str) \
            or not name.strip():
        _refuse("a token is a string, not a bool/prose")
    if name not in registry:
        _refuse("unknown token %r — absence is not a value; "
                "candidates: %s" % (name, sorted(registry)))
    entry = registry[name]
    if len(entry["ratified_by"]) < 2:
        _refuse("token %r is unratified — four eyes, not two"
                % (name,))
    return {"name": name, **entry}


def theme_digest(registry=TOKENS) -> str:
    """The checksum is the contract: digest over the canonical
    token set, byte-identical across runs."""
    canonical = {k: get_token(k, registry)["value"]
                 for k in sorted(registry)}
    packed = json.dumps(canonical, sort_keys=True,
                        separators=(",", ":")).encode()
    return hashlib.sha256(packed).hexdigest()


def verify_theme(declared, registry=TOKENS) -> dict:
    """declared: {token: value}. Drift is NAMED by token —
    unknown tokens refuse, wrong values are named."""
    if not isinstance(declared, dict):
        _refuse("a theme is declared data, not prose")
    unknown = sorted(set(declared) - set(registry))
    if unknown:
        _refuse("undeclared tokens %r — prose is never "
                "absorbed" % (unknown,))
    missing = sorted(set(registry) - set(declared))
    if missing:
        _refuse("theme is missing tokens %r — a partial theme "
                "is drift" % (missing,))
    drift = sorted(k for k in registry
                   if declared[k] != registry[k]["value"])
    if drift:
        _refuse("theme drift NAMED by token: %r — the "
                "checksum is the contract" % (drift,))
    return {"engine": VERSION, "tokens": len(registry),
            "digest": theme_digest(registry),
            "status": "VERIFIED"}


def token_contrast_report(registry=TOKENS) -> dict:
    """Every contrast pair is gated THROUGH a11ygate — the
    seam is adopted by its own estate."""
    checks = []
    for fg_name, bg_name in CONTRAST_PAIRS:
        fg = get_token(fg_name, registry)["value"]
        bg = get_token(bg_name, registry)["value"]
        res = a11ygate.contrast(fg, bg)
        checks.append({"pair": [fg_name, bg_name],
                       "fg": fg, "bg": bg,
                       "ratio": res["ratio"],
                       "floor": res["floor"],
                       "aa_normal": res["aa_normal"]})
    return {"engine": VERSION + " via " + a11ygate.VERSION,
            "checks": checks,
            "all_pass": all(c["aa_normal"] for c in checks)}


def census() -> dict:
    return {"version": VERSION,
            "token_count": len(TOKENS),
            "tokens": sorted(TOKENS),
            "pair_count": len(CONTRAST_PAIRS),
            "theme_digest": theme_digest(),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": "6 design tokens as four-eyes data; "
                     "drift named by token; contrast verified "
                     "THROUGH a11ygate"}
