# ADR-0138: A release is a chain of custody

**Status:** accepted · **Wave:** 69 · **Rail:** releasegate@1.0.0

releasegate makes a data release a recorded four-eyes act: the
approver is never the requester (self-approval refuses); the
manifest pins dataset, rule, mapping and model versions;
changing one fact VOIDS a pending approval — approvals never
transfer across snapshot revisions; an expired download
refuses naming the days over; revocation is recorded and names
prior deliveries for follow-up.

Posture (all False): self_approval,
transfers_to_new_snapshot, expires_silently,
unpinned_manifest, silent_revocation, embeds_documents,
overridden_releases. Adopted from birth by xrelease
controlled-release-report.
