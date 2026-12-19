# ADR-0118: uccatalog external Unity Catalog seam

Status: accepted (wave 54)
Date: 2026-12-10

## Context

The estate's lakehouse (packages/lakehouse: bronze/silver/gold
medallion, sketchport rollups) writes governed data — but nothing
NAMES it. A table nobody can name is a dataset nobody governs: there
is no registry answering "what assets exist, under whose authority,
in which layer, ratified by whom." Unity Catalog (LF AI & Data,
Apache-2.0) is the open governed front door — a universal catalog for
tables, volumes, functions, and models with credential vending and an
Iceberg REST API. Adopting it naively would violate two estate
disciplines: ADR-0005 (stdlib-only packages — UC is a Java/Scala
server with its own backend) and the external-artifact doctrine (a
service nobody pinned is a screen nobody verified).

## Decisions

1. **The server is external — never vendored, never embedded, never a
   dependency.** uccatalog is a thin stdlib seam; the posture pins
   embeds_server=False. A live endpoint lands only through a
   four-eyes registration wave; until then the live adapter is stated
   live-catalog-unverified.
2. **Server absent is a stated refusal, never a silent fallback.** The
   live adapter refuses naming the condition; it never computes a
   fake green.
3. **The registry is four-eyes closed data.** Every asset carries two
   named ratifiers; unknown assets refuse naming candidates (absence
   is not a value); unratified entries refuse; propose returns a DRAFT
   that never applies; self-ratification refuses — four eyes, not two.
4. **Qualified names are a contract.** catalog.schema.asset, exactly
   three parts; bools, prose, and two-part assumptions refuse; unknown
   catalogs refuse naming candidates.
5. **Registration plans are DRAFT, digested as data.** commit=True
   refuses — a plan that writes is a mutation, and mutations are
   four-eyes operational acts, not computations. Plans recompute
   byte-identically and carry a plan_sha256.
6. **The seam never vends or holds credentials, never mutates schemas,
   never executes queries, never discovers silently** — posture 7
   false, stated as data.
7. **Verification is four-eyes, drift is named.** verify_registration
   records agreement; drift ESCALATES naming expected vs recomputed
   digests; overridden is always False; self-audit refuses.
8. **Adopted from birth.** lakehouse@1.1.0's catalog_manifest computes
   THROUGH uccatalog at call time — a seam unadopted by its own
   estate is decoration.

## Refused alternatives

- **Embed a catalog client library as a dependency** — refused:
  ADR-0005; the seam is stdlib-only, the server external.
- **Silent fallback to canned plans when the server is absent** —
  refused: an unstated fallback is a lie with good uptime.
- **Auto-discovery of assets** — refused: discovers_silently=False;
  an asset enters governance by four-eyes registration, never by a
  crawler's guess.
- **Direct credential vending through the estate** — refused: the
  seam holds no storage credentials; vending is the deployment's
  operational act, out of the computation's scope.
- **Two-part or free-text asset names** — refused: an ambiguous name
  is an assumption, and assumptions are refused.

## Consequences

- uccatalog@1.0.0 ships the seam; lakehouse@1.1.0 adopts it
  (catalog_manifest, DRAFT, commits=0).
- ucproof demo (8 drills, amber = live-catalog-unverified) is the
  demo surface; board ucproof.html; README row 259.
- A future live Unity Catalog deployment lands only through a
  four-eyes registration wave pinning the endpoint sha — stated,
  never silent.
