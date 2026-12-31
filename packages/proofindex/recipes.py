"""recipes.py — the ONE recipe book for regenerating every registered
evidence payload (ADR-0081).

The freshness gate (test_proofindex.TestExporterFreshness) and the
refresh rail (refresh.py) both read THIS module — a gate and its fix
must never drift apart. Two kinds:

- "file": the write snippet regenerates the committed file(s) in place
  (the demo's main() writes its own OUT; appmarket/charting/portal take
  an explicit out path).
- "hash": the write snippet exports into the tree; the probe snippet
  exports into a tmpdir and prints one sha256 per file in
  sorted-filename order (used by the gate for read-only comparison).

Stdlib only (ADR-0005). This module is DATA; it executes nothing.
"""

RECIPES = [
    {'name': 'tamperproof', 'package': 'packages/travelpass', 'kind': 'file', 'write': "__import__('demo_tamper').main()", 'paths': ['apps/pwa/tamperproof.json']},
    {'name': 'deployproof', 'package': 'packages/travelpass', 'kind': 'file', 'write': "__import__('demo_deploy').main()", 'paths': ['apps/pwa/deployproof.json']},
    {'name': 'anchorproof', 'package': 'packages/ledgeranchor', 'kind': 'file', 'write': "__import__('demo_ledgeranchor').main()", 'paths': ['apps/pwa/anchorproof.json']},
    {'name': 'shipproof', 'package': 'packages/shipgate', 'kind': 'file', 'write': "__import__('demo_shipgate').main()", 'paths': ['apps/pwa/shipproof.json']},
    {'name': 'inferproof', 'package': 'packages/inferlock', 'kind': 'file', 'write': "__import__('demo_inferlock').main()", 'paths': ['apps/pwa/inferproof.json']},
    {'name': 'kgproof', 'package': 'packages/kgraph', 'kind': 'file', 'write': "__import__('demo_kgraph').main()", 'paths': ['apps/pwa/kgproof.json']},
    {'name': 'geoproof', 'package': 'packages/geolock', 'kind': 'file', 'write': "__import__('demo_geolock').main()", 'paths': ['apps/pwa/geoproof.json']},
    {'name': 'geointproof', 'package': 'packages/geoint', 'kind': 'file', 'write': "__import__('demo_geoint').main()", 'paths': ['apps/pwa/geointproof.json']},
    {'name': 'geodesyproof', 'package': 'packages/geodesy', 'kind': 'file', 'write': "__import__('demo_geodesy').main()", 'paths': ['apps/pwa/geodesyproof.json']},
    {'name': 'geoexportproof', 'package': 'packages/geoexport', 'kind': 'file', 'write': "__import__('demo_geoexport').main()", 'paths': ['apps/pwa/geoexportproof.json']},
    {'name': 'geostructureproof', 'package': 'packages/geostructure', 'kind': 'file', 'write': "__import__('demo_geostructure').main()", 'paths': ['apps/pwa/geostructureproof.json']},
    {'name': 'georuntimeproof', 'package': 'packages/georuntime', 'kind': 'file', 'write': "__import__('demo_georuntime').main()", 'paths': ['apps/pwa/georuntimeproof.json']},
    {'name': 'idseamproof', 'package': 'packages/idseam', 'kind': 'file', 'write': "__import__('demo_idseam').main()", 'paths': ['apps/pwa/idseamproof.json']},
    {'name': 'freshproof', 'package': 'packages/freshproof', 'kind': 'file', 'write': "__import__('demo_freshproof').main()", 'paths': ['apps/pwa/freshproof.json']},
    {'name': 'refreshproof', 'package': 'packages/refreshproof', 'kind': 'file', 'write': "__import__('demo_refreshproof').main()", 'paths': ['apps/pwa/refreshproof.json']},
    {'name': 'shellproof', 'package': 'packages/shellproof', 'kind': 'file', 'write': "__import__('demo_shellproof').main()", 'paths': ['apps/pwa/shellproof.json']},
    {'name': 'adrproof', 'package': 'packages/adrchain', 'kind': 'file', 'write': "__import__('demo_adrchain').main()", 'paths': ['apps/pwa/adrproof.json']},
    {'name': 'ledgerproof', 'package': 'packages/ledgergate', 'kind': 'file', 'write': "__import__('demo_ledgergate').main()", 'paths': ['apps/pwa/ledgerproof.json']},

    {'name': 'atomproof', 'package': 'packages/payloadio', 'kind': 'file', 'write': "__import__('demo_payloadio').main()", 'paths': ['apps/pwa/atomproof.json']},
    {'name': 'storageproof', 'package': 'packages/storageport', 'kind': 'file', 'write': "__import__('demo_storageport').main()", 'paths': ['apps/pwa/storageproof.json']},
    {'name': 'sketchproof', 'package': 'packages/sketchport', 'kind': 'file', 'write': "__import__('demo_sketchport').main()", 'paths': ['apps/pwa/sketchproof.json']},
    {'name': 'medproof', 'package': 'packages/medgemma', 'kind': 'file', 'write': "__import__('demo_medgemma').main()", 'paths': ['apps/pwa/medproof.json']},
    {'name': 'csvproof', 'package': 'packages/csvpath', 'kind': 'file', 'write': "__import__('demo_csvpath').main()", 'paths': ['apps/pwa/csvproof.json']},
    {'name': 'xlsxproof', 'package': 'packages/xlsxport', 'kind': 'file', 'write': "__import__('demo_xlsxport').main()", 'paths': ['apps/pwa/xlsxproof.json']},
    {'name': 'docxproof', 'package': 'packages/docxport', 'kind': 'file', 'write': "__import__('demo_docxport').main()", 'paths': ['apps/pwa/docxproof.json']},
    {'name': 'slidesproof', 'package': 'packages/pptxport', 'kind': 'file', 'write': "__import__('demo_pptxport').main()", 'paths': ['apps/pwa/slidesproof.json']},
    {'name': 'dicomproof', 'package': 'packages/dicomport', 'kind': 'file', 'write': "__import__('demo_dicomport').main()", 'paths': ['apps/pwa/dicomproof.json']},
    {'name': 'hl7proof', 'package': 'packages/hl7port', 'kind': 'file', 'write': "__import__('demo_hl7port').main()", 'paths': ['apps/pwa/hl7proof.json']},
    {'name': 'mjepaproof', 'package': 'packages/mjepa', 'kind': 'file', 'write': "__import__('demo_mjepa').main()", 'paths': ['apps/pwa/mjepaproof.json']},
    {'name': 'vectorproof', 'package': 'packages/vectorport', 'kind': 'file', 'write': "__import__('demo_vectorport').main()", 'paths': ['apps/pwa/vectorproof.json']},
    {'name': 'groundproof', 'package': 'packages/groundcite', 'kind': 'file', 'write': "__import__('demo_groundcite').main()", 'paths': ['apps/pwa/groundproof.json']},
    {'name': 'deriveproof', 'package': 'packages/derive', 'kind': 'file', 'write': "__import__('demo_derive').main()", 'paths': ['apps/pwa/deriveproof.json']},
    {'name': 'imgproof', 'package': 'packages/imgfinding', 'kind': 'file', 'write': "__import__('demo_imgfinding').main()", 'paths': ['apps/pwa/imgproof.json']},
    {'name': 'toolproof', 'package': 'packages/mcptools', 'kind': 'file', 'write': "__import__('demo_mcptools').main()", 'paths': ['apps/pwa/toolproof.json']},
    {'name': 'cdsproof', 'package': 'packages/cdshooks', 'kind': 'file', 'write': "__import__('demo_cdshooks').main()", 'paths': ['apps/pwa/cdsproof.json']},
    {'name': 'chartproof', 'package': 'packages/charteval', 'kind': 'file', 'write': "__import__('demo_charteval').main()", 'paths': ['apps/pwa/chartproof.json']},
    {'name': 'disclosureproof', 'package': 'packages/disclosuregate', 'kind': 'file', 'write': "__import__('demo_disclosuregate').main()", 'paths': ['apps/pwa/disclosureproof.json']},
    {'name': 'deviceproof', 'package': 'packages/devicegate', 'kind': 'file', 'write': "__import__('demo_devicegate').main()", 'paths': ['apps/pwa/deviceproof.json']},
    {'name': 'reviewproof', 'package': 'packages/reviewgate', 'kind': 'file', 'write': "__import__('demo_reviewgate').main()", 'paths': ['apps/pwa/reviewproof.json']},
    {'name': 'challengeproof', 'package': 'packages/challengegate', 'kind': 'file', 'write': "__import__('demo_challengegate').main()", 'paths': ['apps/pwa/challengeproof.json']},
    {'name': 'siglipproof', 'package': 'packages/medsiglip', 'kind': 'file', 'write': "__import__('demo_medsiglip').main()", 'paths': ['apps/pwa/siglipproof.json']},
    {'name': 'pccpproof', 'package': 'packages/adaptgate', 'kind': 'file', 'write': "__import__('demo_adaptgate').main()", 'paths': ['apps/pwa/pccpproof.json']},
    {'name': 'hiproof', 'package': 'packages/charteval', 'kind': 'file', 'write': "__import__('demo_hiproof').main()", 'paths': ['apps/pwa/hiproof.json']},
    {'name': 'toxproof', 'package': 'packages/toxgate', 'kind': 'file', 'write': "__import__('demo_toxproof').main()", 'paths': ['apps/pwa/toxproof.json']},
    {'name': 'doseproof', 'package': 'packages/dosegate', 'kind': 'file', 'write': "__import__('demo_doseproof').main()", 'paths': ['apps/pwa/doseproof.json']},
    {'name': 'ucproof', 'package': 'packages/uccatalog', 'kind': 'file', 'write': "__import__('demo_ucproof').main()", 'paths': ['apps/pwa/ucproof.json']},
    {'name': 'affilproof', 'package': 'packages/affilgate', 'kind': 'file', 'write': "__import__('demo_affilproof').main()", 'paths': ['apps/pwa/affilproof.json']},
    {'name': 'tatproof', 'package': 'packages/tatgate', 'kind': 'file', 'write': "__import__('demo_tatproof').main()", 'paths': ['apps/pwa/tatproof.json']},
    {'name': 'occproof', 'package': 'packages/occgate', 'kind': 'file', 'write': "__import__('demo_occproof').main()", 'paths': ['apps/pwa/occproof.json']},
    {'name': 'prevproof', 'package': 'packages/prevgate', 'kind': 'file', 'write': "__import__('demo_prevproof').main()", 'paths': ['apps/pwa/prevproof.json']},
    {'name': 'equipproof', 'package': 'packages/equipgate', 'kind': 'file', 'write': "__import__('demo_equipproof').main()", 'paths': ['apps/pwa/equipproof.json']},
    {'name': 'hmoproof', 'package': 'packages/hmogate', 'kind': 'file', 'write': "__import__('demo_hmoproof').main()", 'paths': ['apps/pwa/hmoproof.json']},
    {'name': 'phigproof', 'package': 'packages/phiguard', 'kind': 'file', 'write': "__import__('demo_phigproof').main()", 'paths': ['apps/pwa/phigproof.json']},
    {'name': 'fieldproof', 'package': 'packages/fieldreview', 'kind': 'file', 'write': "__import__('demo_fieldproof').main()", 'paths': ['apps/pwa/fieldproof.json']},
    {'name': 'pseudproof', 'package': 'packages/pseudgate', 'kind': 'file', 'write': "__import__('demo_pseudproof').main()", 'paths': ['apps/pwa/pseudproof.json']},
    {'name': 'dshiftproof', 'package': 'packages/dshiftgate', 'kind': 'file', 'write': "__import__('demo_dshiftproof').main()", 'paths': ['apps/pwa/dshiftproof.json']},
    {'name': 'journeyproof', 'package': 'packages/journeygate', 'kind': 'file', 'write': "__import__('demo_journeyproof').main()", 'paths': ['apps/pwa/journeyproof.json']},
    {'name': 'schemaproof', 'package': 'packages/schemagate', 'kind': 'file', 'write': "__import__('demo_schemaproof').main()", 'paths': ['apps/pwa/schemaproof.json']},
    {'name': 'audioproof', 'package': 'packages/audiogate', 'kind': 'file', 'write': "__import__('demo_audioproof').main()", 'paths': ['apps/pwa/audioproof.json']},
    {'name': 'consentproof', 'package': 'packages/consentgate', 'kind': 'file', 'write': "__import__('demo_consentproof').main()", 'paths': ['apps/pwa/consentproof.json']},
    {'name': 'intakeproof', 'package': 'packages/intakegate', 'kind': 'file', 'write': "__import__('demo_intakeproof').main()", 'paths': ['apps/pwa/intakeproof.json']},
    {'name': 'mentionproof', 'package': 'packages/mentiongate', 'kind': 'file', 'write': "__import__('demo_mentionproof').main()", 'paths': ['apps/pwa/mentionproof.json']},
    {'name': 'evidenceproof', 'package': 'packages/evidencegate', 'kind': 'file', 'write': "__import__('demo_evidenceproof').main()", 'paths': ['apps/pwa/evidenceproof.json']},
    {'name': 'cohortproof', 'package': 'packages/cohortgate', 'kind': 'file', 'write': "__import__('demo_cohortproof').main()", 'paths': ['apps/pwa/cohortproof.json']},
    {'name': 'lineageproof', 'package': 'packages/lineagegate', 'kind': 'file', 'write': "__import__('demo_lineageproof').main()", 'paths': ['apps/pwa/lineageproof.json']},
    {'name': 'releaseproof', 'package': 'packages/releasegate', 'kind': 'file', 'write': "__import__('demo_releaseproof').main()", 'paths': ['apps/pwa/releaseproof.json']},
    {'name': 'nlqproof', 'package': 'packages/nlqgate', 'kind': 'file', 'write': "__import__('demo_nlqproof').main()", 'paths': ['apps/pwa/nlqproof.json']},
    {'name': 'protoproof', 'package': 'packages/protogate', 'kind': 'file', 'write': "__import__('demo_protoproof').main()", 'paths': ['apps/pwa/protoproof.json']},
    {'name': 'termproof', 'package': 'packages/termgate', 'kind': 'file', 'write': "__import__('demo_termgate').main()", 'paths': ['apps/pwa/termproof.json']},
    {'name': 'pdfproof', 'package': 'packages/pdfport', 'kind': 'file', 'write': "__import__('demo_pdfport').main()", 'paths': ['apps/pwa/pdfproof.json']},
    {'name': 'agentwrite', 'package': 'packages/agentwrite', 'kind': 'file', 'write': "__import__('demo_agentwrite').main()", 'paths': ['apps/pwa/agentwrite.json']},
    {'name': 'appmarket', 'package': 'packages/appmarket', 'kind': 'file', 'write': "import os; import demo_appmarket as d; d.export_appmarket(d.seed_appmarket(), os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa', 'appmarket.json'))", 'paths': ['apps/pwa/appmarket.json']},
    {'name': 'charting', 'package': 'packages/charting', 'kind': 'file', 'write': "import os; import demo_charting as d; d.export_charting(d.seed_charting(), os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa', 'charting.json'))", 'paths': ['apps/pwa/charting.json']},
    {'name': 'portal', 'package': 'packages/ips', 'kind': 'file', 'write': "import os; import demo_portal as d; d.export_record(os.path.join(os.getcwd(), '..', '..', 'apps', 'patient', 'record.json'))", 'paths': ['apps/patient/record.json']},
    {'name': 'dashboards', 'package': 'packages/travelpass', 'kind': 'hash', 'write': "import os, sys; _h = os.getcwd(); [sys.path.insert(0, os.path.abspath(os.path.join(_h, '..', p))) for p in ('crosslink', 'drugkb', 'surveillance', 'poe_screen', 'steward', 'medrec', 'inpatient', 'terminology', 'mammoprog', 'offlinespec', 'teachfile', 'formulary', 'earlywarn', 'cervixscreen', 'usguard', 'callrecall', 'sepsis', 'teleicu', 'acuity', 'telepath', 'teleread', 'reportkit', 'pacs', 'fertility', 'rota', 'triggers', 'vitals', 'mdt')]; from vhpilot import seed_pilot; from vhdash import export_dashboards; export_dashboards(seed_pilot(seed=42)['registries'], os.path.abspath(os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa')))", 'probe': "import tempfile, glob, hashlib, os, sys; _h = os.getcwd(); [sys.path.insert(0, os.path.abspath(os.path.join(_h, '..', p))) for p in ('crosslink', 'drugkb', 'surveillance', 'poe_screen', 'steward', 'medrec', 'inpatient', 'terminology', 'mammoprog', 'offlinespec', 'teachfile', 'formulary', 'earlywarn', 'cervixscreen', 'usguard', 'callrecall', 'sepsis', 'teleicu', 'acuity', 'telepath', 'teleread', 'reportkit', 'pacs', 'fertility', 'rota', 'triggers', 'vitals', 'mdt')]; from vhpilot import seed_pilot; from vhdash import export_dashboards; td = tempfile.mkdtemp(); export_dashboards(seed_pilot(seed=42)['registries'], td); print('\\n'.join(hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(td + '/*.json'))))", 'paths': ['apps/pwa/vhc-br10.json', 'apps/pwa/vhc-fund.json', 'apps/pwa/vhc-helpdesk.json']},
    {'name': 'growth', 'package': 'packages/travelpass', 'kind': 'hash', 'write': "import os; from vhdashx import seed_growth, export_growth; export_growth(seed_growth(), os.path.abspath(os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa')))", 'probe': "import tempfile, glob, hashlib; from vhdashx import seed_growth, export_growth; td = tempfile.mkdtemp(); export_growth(seed_growth(), td); print('\\n'.join(hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(td + '/*'))) )", 'paths': ['apps/pwa/vhc-growth.json']},
    {'name': 'emr', 'package': 'packages/emrdemo', 'kind': 'hash', 'write': "import os; __import__('demo_emr').export_all(os.path.abspath(os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa')), seed=42)", 'probe': "import tempfile, glob, hashlib; td = tempfile.mkdtemp(); __import__('demo_emr').export_all(td, seed=42); print('\\n'.join(hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(td + '/*.json'))))", 'paths': ['apps/pwa/inpatient.cv.json', 'apps/pwa/inpatient.ng.json', 'apps/pwa/specialty.cv.json', 'apps/pwa/specialty.ng.json']},
    {'name': 'national', 'package': 'packages/natdemo', 'kind': 'hash', 'write': "import os; __import__('demo_national').export_all(os.path.abspath(os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa')))", 'probe': "import tempfile, glob, hashlib; td = tempfile.mkdtemp(); __import__('demo_national').export_all(td); print('\\n'.join(hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(td + '/*.json'))))", 'paths': ['apps/pwa/national.cv.json', 'apps/pwa/national.ng.json']},
    {'name': 'sync', 'package': 'packages/syncmesh', 'kind': 'hash', 'write': "import os; __import__('demo_sync').export_all(os.path.abspath(os.path.join(os.getcwd(), '..', '..', 'apps', 'pwa')))", 'probe': "import tempfile, glob, hashlib; td = tempfile.mkdtemp(); __import__('demo_sync').export_all(td); print('\\n'.join(hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in sorted(glob.glob(td + '/*.json'))))", 'paths': ['apps/pwa/sync.cv.json', 'apps/pwa/sync.ng.json']},
]
