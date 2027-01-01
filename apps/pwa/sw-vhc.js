/* sw-vhc.js — offline shell for the VHC surfaces.
 *
 * Doctrine at the border: a border post with zero connectivity still
 * renders the console and the last-known payload cache. App shell is
 * cache-first; payloads are network-first with cache fallback — a
 * stale payload renders with its checksum and a STALE badge, never as
 * if it were fresh. Absence is not a value; staleness is stated. */
const SHELL = "vhc-shell-v65";
const PAYLOADS = "vhc-payloads-v1";
const SHELL_URLS = [
  "./vhc-verify.html", "./traveler.html", "./dispatch.html",
  "./vhc-fund.html", "./vhc-br10.html", "./vhc-helpdesk.html",
  "./vhc-demo.html", "./vhc-tour.html", "./vhc-growth.html",
  "./clinical-depth.html", "./inpatient-depth.html",
  "./national-depth.html", "./national.ng.json", "./national.cv.json",
  "./sync-depth.html", "./sync.ng.json", "./sync.cv.json",
  "./css/depth-theme.css", "./css/brand.ng.css", "./css/brand.cv.css",
  "./js/depth-strings.json", "./js/depth-i18n.js",
  "./specialty-depth.html", "../design-tokens.css",
  "./agentwrite.html", "./agentwrite.json",
  "./deployproof.html", "./deployproof.json",
  "./tamperproof.html", "./tamperproof.json",
  "./proofindex.html", "./proofindex.json",
  "./anchorproof.html", "./anchorproof.json",
  "./shipproof.html", "./shipproof.json",
  "./inferproof.html", "./inferproof.json",
  "./kgproof.html", "./kgproof.json",
  "./geoproof.html", "./geoproof.json",
  "./geointproof.html", "./geointproof.json",
  "./geodesyproof.html", "./geodesyproof.json",
  "./geoexportproof.html", "./geoexportproof.json",
  "./geostructureproof.html", "./geostructureproof.json",
  "./georuntimeproof.html", "./georuntimeproof.json",
  "./idseamproof.html", "./idseamproof.json",
  "./freshproof.html", "./freshproof.json",
  "./refreshproof.html", "./refreshproof.json",
  "./shellproof.html", "./shellproof.json",
  "./adrproof.html", "./adrproof.json",
  "./ledgerproof.html", "./ledgerproof.json",
  "./atomproof.html", "./atomproof.json",
  "./storageproof.html", "./storageproof.json",
  "./sketchproof.html", "./sketchproof.json",
  "./medproof.html", "./medproof.json",
  "./csvproof.html", "./csvproof.json",
  "./xlsxproof.html", "./xlsxproof.json",
  "./docxproof.html", "./docxproof.json", "./pdfproof.html", "./pdfproof.json",
  "./slidesproof.html", "./slidesproof.json",
  "./dicomproof.html", "./dicomproof.json",
  "./hl7proof.html", "./hl7proof.json",
  "./mjepaproof.html", "./mjepaproof.json",
  "./vectorproof.html", "./vectorproof.json",
  "./groundproof.html", "./groundproof.json",
  "./deriveproof.html", "./deriveproof.json",
  "./imgproof.html", "./imgproof.json",
  "./toolproof.html", "./toolproof.json",
  "./cdsproof.html", "./cdsproof.json",
  "./chartproof.html", "./chartproof.json",
  "./disclosureproof.html", "./disclosureproof.json",
  "./reviewproof.html", "./reviewproof.json",
  "./challengeproof.html", "./challengeproof.json",
  "./siglipproof.html", "./siglipproof.json",
  "./pccpproof.html", "./pccpproof.json",
  "./hiproof.html", "./hiproof.json",
  "./toxproof.html", "./toxproof.json",
  "./doseproof.html", "./doseproof.json",
  "./ucproof.html", "./ucproof.json",
  "./affilproof.html", "./affilproof.json",
  "./tatproof.html", "./tatproof.json",
  "./occproof.html", "./occproof.json",
  "./prevproof.html", "./prevproof.json",
  "./equipproof.html", "./equipproof.json",
  "./hmoproof.html", "./hmoproof.json",
  "./phigproof.html", "./phigproof.json",
  "./fieldproof.html", "./fieldproof.json",
  "./pseudproof.html", "./pseudproof.json",
  "./dshiftproof.html", "./dshiftproof.json",
  "./journeyproof.html", "./journeyproof.json",
  "./schemaproof.html", "./schemaproof.json",
  "./audioproof.html", "./audioproof.json",
  "./consentproof.html", "./consentproof.json",
  "./intakeproof.html", "./intakeproof.json",
  "./mentionproof.html", "./mentionproof.json",
  "./evidenceproof.html", "./evidenceproof.json",
  "./cohortproof.html", "./cohortproof.json",
  "./lineageproof.html", "./lineageproof.json",
  "./releaseproof.html", "./releaseproof.json",
  "./nlqproof.html", "./nlqproof.json",
  "./protoproof.html", "./protoproof.json",
  "./guideproof.html", "./guideproof.json",
  "./limitproof.html", "./limitproof.json",
  "./archeproof.html", "./archeproof.json",
  "./omopproof.html", "./omopproof.json",
  "./mcpproof.html", "./mcpproof.json",
  "./benchproof.html", "./benchproof.json",
  "./dhisproof.html", "./dhisproof.json",
  "./packproof.html", "./packproof.json",
  "./loadproof.html", "./loadproof.json",
  "./distproof.html", "./distproof.json",
  "./opsproof.html", "./opsproof.json",
  "./a11yproof.html", "./a11yproof.json",
  "./designproof.html", "./designproof.json",
  "./chanproof.html", "./chanproof.json",
  "./huskproof.html", "./huskproof.json",
  "./navproof.html", "./navproof.json",
  "./stateproof.html", "./stateproof.json",
  "./hub.html",
  "./deviceproof.html", "./deviceproof.json",
  "./termproof.html", "./termproof.json",
  "./appmarket.json", "./charting.json",
  "./inpatient.ng.json", "./inpatient.cv.json",
  "./specialty.ng.json", "./specialty.cv.json",
  "./vhc-br10.json", "./vhc-fund.json",
  "./vhc-growth.json", "./vhc-helpdesk.json",
  "./js/geodesy.js",
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL)
    .then((c) => c.addAll(SHELL_URLS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((k) => ![SHELL, PAYLOADS].includes(k))
        .map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (url.pathname.endsWith(".json")) {
    // payload: network-first, cache fallback, stamp the response date
    e.respondWith(
      fetch(e.request, { cache: "no-store" }).then((resp) => {
        const copy = resp.clone();
        caches.open(PAYLOADS).then((c) => c.put(e.request, copy));
        return resp;
      }).catch(() => caches.match(e.request).then((cached) => {
        if (!cached) throw new Error("offline and no cached payload");
        const h = new Headers(cached.headers);
        h.set("X-VHC-Served", "stale-cache");
        return cached.text().then((body) =>
          new Response(body, { status: 200, headers: h }));
      })));
    return;
  }
  // shell: cache-first
  e.respondWith(
    caches.match(e.request).then((hit) => hit || fetch(e.request)));
});
