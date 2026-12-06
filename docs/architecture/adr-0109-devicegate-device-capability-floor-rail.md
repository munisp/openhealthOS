# ADR-0109: DeviceGate — the device-capability floor rail

- Status: accepted
- Date: 2026-12-06
- Wave: 45 (README row 250)

## Context

Wave 44 (ADR-0108) operationalized MedGemma 2's *terms* as checked
data. The same requirements spec carries a *capability* twin: R2.3 —
the small tier targets on-device hardware with a floor (≥12GB RAM).
Before this wave the estate had no answer to "may this tier serve on
this device?": a tier below its hardware floor would have been a
silent degradation, an unprofiled device would have been "probably
fine", and a capability shortfall could have been papered over with a
cloud fallback — which in this estate is not a degradation story but a
PHI breach (R2.2, R2.4).

## Decision

1. **Floors are data, never code branches.** `TIER_FLOORS` pins the
   mobile-4b floor (12GB RAM, 8GB free storage, no accelerator) and
   the hub-27b floor (64GB RAM, 60GB storage, accelerator required).
   A floor change is a registry change, reviewed like one.
2. **Capability is probed and registered four-eyes.**
   `register_device` demands the prober, the witness (never the same
   hand), the timestamp, and positive probed numbers. Self-witnessed
   probes, zero RAM, booleans-as-numbers, and duplicates refuse.
3. **The floor recomputes at serve time.** `assert_tier_allowed`
   refuses an unprofiled device NAMING the registered candidates, and
   refuses a below-floor tier NAMING the shortfall (`RAM 8GB < floor
   12GB`). A tier below its floor is not degraded — it is refused.
4. **Cloud is not a fallback.** `FALLBACK_VOCABULARY` is exactly
   `(refuse, retained-tier)`; `cloud` refuses naming R2.2/R2.4. The
   offline estate refuses or retains — PHI never leaves.
5. **A spec sheet is not a benchmark.** `VENDOR_DEVICE_CLAIMS` are
   pinned DATA with status `vendor-claim-unverified`;
   `cite_device_claim_as_fact` refuses. Claims graduate only through
   an estate-run benchmark.
6. **Adoption from the demo wave.** medgemma@1.8.0 `device_report()`
   computes the admission THROUGH devicegate at call time against the
   pinned `edge-tablet-12gb` fixture — first adopter, from birth.
7. **stdlib-exact.** ADR-0005 holds: no hardware-probe library, no
   benchmark SDK. The admission is checked data; no seed because
   there is no randomness.

## Alternatives refused

- **Runtime auto-probe inside the gate** — the gate would own hidden
  state and platform-specific probe code; probed data is injected
  instead, and the probe itself is four-eyes.
- **Degraded-mode serving below floor** — a silent degradation is an
  unstated posture; refused.
- **Cloud fallback for weak devices** — inverts the offline posture;
  PHI never leaves. Refused.
- **Vendor spec-sheet numbers as admission criteria** — a spec sheet
  is a claim, not evidence; statused amber until the estate benchmarks.

## Consequences

- New package `packages/devicegate` (engine + 33 unit tests + demo +
  14 demo tests); suite 4,112 → 4,159 (+47).
- medgemma@1.8.0: `DEVICE` block, `DEVICE_FIXTURE`, `device_report()`,
  census `+device`; medproof-demo@1.8.0.
- `deviceproof-demo@1.0.0`: 8 drills, severities
  `[g×5, amber(spec-sheet-is-not-a-benchmark), g×2]`; board
  `apps/pwa/deviceproof.html` screenshot-verified.
- Cascade pins: proofindex 54→55 (compact×47), refresh recipes 47→48
  (43 file-kind), adrchain 108→109, ledgergate 249→250 (247 parent),
  payloadio 55→56 scans / 48→49 writers (scans constant bumped same
  wave), sw vhc-shell-v43→v44, README row 250.
