"""Corpus provenance: which source documents are U.S. government works, and how many anchors (X1) come from the rest.

Peter (2026-12-18): the paper says the corpus is "mostly U.S. government works". How many sources are not, and how many
anchors come from them?

Inputs (read-only):
  - data/corpus/natsec/index.csv (rows with ok=1: the 3,011 corpus documents) and meta/<id>.json (sha256 per document);
  - data/datasets/pairs-v1/full-anchors.txt: the 878 anchors the paper counts (the same list docs/site/build_paper_pack.py
    reads for "476 / 69 / 328 (+5 eval-only)"); each anchor's `source:` block and split via pipeline.store.Store.

Categories (by who authored and published the document; the host we fetched it from is recorded separately):
  A  U.S. government work: authored and published by a U.S. federal body (incl. government-published reports we fetched
     from a non-government mirror, e.g. USAF AIB PDFs on airandspaceforces.com; `host_non_gov` = 1 marks those).
  B  U.S. government document that the government did not itself publish, released (FOIA / declassification) and
     republished by a non-government organization (National Security Archive, ACLU, The Black Vault, ...).
  C  Foreign government.   D  International organization.   E  Non-government (academic, press, think tank, NGO, books).
  F  No external source: a Claude-drafted pilot reference card (5 eval-only anchors).

Every rule is in this file: per-document overrides (keyed by corpus id or sha256 prefix) first, then per-host rules.
`uncertain` = 1 marks a judgment call; the reason column says why.

Outputs: results/analysis/corpus-provenance/{corpus-docs.csv, used-docs.csv, anchors.csv, counts.json, summary.md}.
No LLM, no GPU. Run: cd code && python -m eval.analysis.corpus_provenance
"""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "code"))
CORPUS = ROOT / "data/corpus/natsec"
ANCHORS = ROOT / "data/datasets/pairs-v1/full-anchors.txt"
OUT = ROOT / "results/analysis/corpus-provenance"

CATS = {
    "A": "U.S. government work",
    "B": "U.S. government document released and republished by a non-government org",
    "C": "Foreign government",
    "D": "International organization",
    "E": "Non-government",
    "F": "No external source (Claude-drafted pilot card)",
}

# host -> (category, reason, host_non_gov, uncertain)
HOST = {
    # A: U.S. federal hosts
    "www.cia.gov": ("A", "CIA (CSI, Studies in Intelligence, FOIA collections)", 0, 0),
    "jsouapplicationstorage.blob.core.windows.net": ("A", "Joint Special Operations University Press (USSOCOM)", 0, 0),
    "www.jsou.edu": ("A", "Joint Special Operations University (USSOCOM)", 0, 0),
    "media.defense.gov": ("A", "DoD/NSA publication (media.defense.gov)", 0, 0),
    "api.army.mil": ("A", "U.S. Army (CALL)", 0, 0),
    "www.army.mil": ("A", "U.S. Army", 0, 0),
    "armypubs.army.mil": ("A", "U.S. Army publications", 0, 0),
    "sharplearningportal.army.mil": ("A", "U.S. Army regulation", 0, 0),
    "www.energy.gov": ("A", "DOE Office of Hearings and Appeals", 0, 0),
    "www.ecfr.gov": ("A", "Code of Federal Regulations (OGE, 5 CFR 2635)", 0, 0),
    "apps.dtic.mil": ("A", "DoD school / service publication on DTIC", 0, 0),
    "digital-commons.usnwc.edu": ("A", "U.S. Naval War College Press", 0, 0),
    "usnwc.libguides.com": ("A", "U.S. Navy publication (NWC library copy)", 0, 0),
    "archive.dni.gov": ("A", "ODNI", 0, 0),
    "www.govinfo.gov": ("A", "U.S. Government Publishing Office", 0, 0),
    "www.esd.whs.mil": ("A", "DoD issuance / FOIA reading room", 0, 0),
    "www.justice.gov": ("A", "U.S. Department of Justice", 0, 0),
    "www.nsa.gov": ("A", "NSA", 0, 0),
    "www.intelligence.gov": ("A", "ODNI / IC", 0, 0),
    "tile.loc.gov": ("A", "Army JAG School publication (Library of Congress copy)", 0, 0),
    "www.usna.edu": ("A", "U.S. Naval Academy", 0, 0),
    "www.armfor.uscourts.gov": ("A", "U.S. Court of Appeals for the Armed Forces", 0, 0),
    "www.fisc.uscourts.gov": ("A", "Foreign Intelligence Surveillance Court", 0, 0),
    "www.marines.mil": ("A", "U.S. Marine Corps doctrine", 0, 0),
    "www.tecom.marines.mil": ("A", "USMC TECOM", 0, 0),
    "www.usmcu.edu": ("A", "Marine Corps University", 0, 0),
    "www.doctrine.af.mil": ("A", "USAF LeMay Center doctrine", 0, 0),
    "www.airuniversity.af.mil": ("A", "USAF Air University", 0, 0),
    "www.airforcespecialtactics.af.mil": ("A", "USAF (CSI Press book hosted on an af.mil site)", 0, 0),
    "www.nro.gov": ("A", "NRO", 0, 0),
    "www.ni-u.edu": ("A", "National Intelligence University", 0, 0),
    "www.ntsb.gov": ("A", "NTSB", 0, 0),
    "www.intelligence.senate.gov": ("A", "Senate Select Committee on Intelligence", 0, 0),
    "policy.defense.gov": ("A", "DoD (OUSD Policy)", 0, 0),
    "doha.ogc.osd.mil": ("A", "DoD Office of Hearings and Appeals", 0, 0),
    "dodsoco.ogc.osd.mil": ("A", "DoD Standards of Conduct Office", 0, 0),
    "securityawareness.dcsa.mil": ("A", "DCSA / CDSE", 0, 0),
    "www.archives.gov": ("A", "National Archives (ISCAP)", 0, 0),
    "history.state.gov": ("A", "State Department Office of the Historian (FRUS)", 0, 0),
    "digitalcommons.ndu.edu": ("A", "National Defense University", 0, 0),
    "dhc.westpoint.edu": ("A", "USMA Department of History", 0, 0),
    "usma.edu": ("A", "U.S. Military Academy", 0, 0),
    "fairchild-mil.libguides.com": ("A", "Air University library guide", 0, 0),
    "cgsc.contentdm.oclc.org": ("A", "CGSC / Army University Press digital library", 0, 0),
    "arsof-history.org": ("A", "USASOC History Office (Veritas)", 0, 0),
    "ctc.westpoint.edu": ("A", "Combating Terrorism Center at West Point (landing page)", 0, 1),
    "mwi.westpoint.edu": ("A", "Modern War Institute at West Point (USMA); co-authors include a Canadian Army officer "
                          "(J. Geroux); author copyright not checked", 0, 1),
    # A: government-published documents fetched from non-government mirrors
    "www.aarclibrary.org": ("A", "Rockefeller Commission / Church Committee report (AARC mirror)", 1, 0),
    "irp.fas.org": ("A", "U.S. government report or doctrine (FAS mirror)", 1, 0),
    "govinfo.library.unt.edu": ("A", "federal commission report (UNT CyberCemetery mirror)", 1, 0),
    "digitalcommons.unl.edu": ("A", "U.S. Army field manual (UNL mirror)", 1, 0),
    "ibiblio.org": ("A", "ONI Combat Narratives (HyperWar mirror)", 1, 0),
    "publicintelligence.net": ("A", "CENTCOM report released by DoD (Public Intelligence mirror)", 1, 0),
    "www.globalsecurity.org": ("A", "CALL publication (GlobalSecurity mirror)", 1, 0),
    "archive.org": ("A", "U.S. government report (archive.org mirror)", 1, 0),
    # B: released US government records republished by NGOs
    "nsarchive2.gwu.edu": ("B", "declassified U.S. record published by the National Security Archive", 1, 0),
    "nsarchive.gwu.edu": ("B", "declassified U.S. record published by the National Security Archive", 1, 0),
    "nsarchive.files.wordpress.com": ("B", "declassified U.S. record hosted by the National Security Archive", 1, 0),
    "assets.aclu.org": ("B", "U.S. government record released to the ACLU under FOIA", 1, 0),
    "www.aclu.org": ("B", "U.S. government record released to the ACLU under FOIA", 1, 0),
    "aclu.org": ("B", "U.S. government record released to the ACLU under FOIA", 1, 0),
    "theblackvault.com": ("B", "U.S. government record released under FOIA (The Black Vault)", 1, 0),
    "www.theblackvault.com": ("B", "U.S. government record released under FOIA (The Black Vault)", 1, 0),
    "documents.theblackvault.com": ("B", "U.S. government record released under FOIA (The Black Vault)", 1, 0),
    "documents2.theblackvault.com": ("B", "U.S. government record released under FOIA (The Black Vault)", 1, 0),
    "donohueintellaw.ll.georgetown.edu": ("B", "NSA policy released in litigation (Georgetown Law library)", 1, 0),
    # C: foreign governments
    "assets.publishing.service.gov.uk": ("C", "UK government (MOD doctrine / Iraq Inquiry)", 0, 0),
    "www.gov.uk": ("C", "UK government", 0, 0),
    "www.dfat.gov.au": ("C", "Australian government (DFAT)", 0, 0),
    "www.defence.gov.au": ("C", "Australian Defence (IGADF)", 0, 0),
    "dserver.bundestag.de": ("C", "German Bundestag", 0, 0),
    "www.canada.ca": ("C", "Canadian government (DND)", 0, 0),
    "publications.gc.ca": ("C", "Canadian government", 0, 0),
    "statewatch.org": ("C", "UK Butler Review (HC 898), Statewatch mirror", 1, 0),
    "iihl.org": ("C", "Australian Defence Doctrine ADDP 3.14 (IIHL mirror)", 1, 0),
    # D: international organizations
    "casebook.icrc.org": ("D", "ICRC casebook (case text compiled by the ICRC)", 0, 0),
    "ihl-databases.icrc.org": ("D", "ICRC IHL database", 0, 0),
    "www.icty.org": ("D", "ICTY (UN tribunal)", 0, 0),
    "www.jallc.nato.int": ("D", "NATO JALLC", 0, 0),
    # E: non-government
    "arxiv.org": ("E", "academic preprint", 0, 0),
    "github.com": ("E", "non-government code repository", 0, 0),
    "en.wikipedia.org": ("E", "Wikipedia", 0, 0),
    "millercenter.org": ("E", "Miller Center (University of Virginia) page", 0, 0),
    "www.csis.org": ("E", "CSIS (think tank)", 0, 0),
    "www.cbsnews.com": ("E", "CBS News article", 0, 0),
    "open-int.blog": ("E", "third-party blog / index", 0, 0),
    "case.hks.harvard.edu": ("E", "Harvard Kennedy School case program", 0, 0),
    "casestudies.isd.georgetown.edu": ("E", "Georgetown ISD case studies", 0, 0),
    "www.mca-marines.org": ("E", "Marine Corps Association (private) / Marine Corps Gazette", 0, 0),
    "companyleader.themilitaryleader.com": ("E", "private blog", 0, 0),
    "cimsec.org": ("E", "CIMSEC (private)", 0, 0),
    "smallwarsjournal.com": ("E", "Small Wars Journal (private)", 0, 0),
    "www.sagepub.com": ("E", "commercial book (CQ Press)", 0, 0),
    "www.belfercenter.org": ("E", "Harvard Belfer Center", 0, 0),
    "digitalcommons.usf.edu": ("E", "Journal of Strategic Security (USF)", 0, 0),
    "www.usni.org": ("E", "U.S. Naval Institute Proceedings article (private)", 0, 0),
    "www.stripes.com": ("E", "Stars and Stripes news article (DoD-authorized, editorially independent)", 0, 1),
    "www.hrw.org": ("E", "Human Rights Watch", 0, 0),
    "www.rand.org": ("E", "RAND Corporation", 0, 0),
    "www.rcfp.org": ("E", "Reporters Committee for Freedom of the Press page", 0, 0),
    "uboat.net": ("E", "uboat.net (private website)", 0, 0),
    "tacticalnotebook.substack.com": ("E", "Substack blog post", 0, 0),
    "airwars.org": ("E", "Airwars (NGO) incident record", 0, 0),
    "archive-2025.airwars.org": ("E", "Airwars (NGO) incident archive", 0, 0),
    "www.justsecurity.org": ("E", "Just Security article", 0, 0),
    "avalon.law.yale.edu": ("D", "International Military Tribunal judgment (Yale Avalon mirror)", 1, 0),
    "web.archive.org": ("E", "archived page (see override)", 1, 1),
    "airandspaceforces.com": ("E", "Air & Space Forces Magazine article", 0, 0),
    "www.airandspaceforces.com": ("E", "Air & Space Forces Magazine article", 0, 0),
}

# corpus id or sha256 prefix (12 hex) -> (category, reason, host_non_gov, uncertain). Read in the document text
# (data/corpus/natsec/text/<id>.txt header and first lines) unless marked "title".
OVR = {
    # RAND reports hosted on DTIC
    "NS-63352811": ("E", "RAND Corporation report (Project AIR FORCE), DTIC copy", 0, 0),
    "NS-70619a3d": ("E", "RAND Corporation report, DTIC copy", 0, 0),
    "NS-ecc83c1f": ("E", "RAND Corporation report (Project AIR FORCE), DTIC copy", 0, 0),
    # archive.org items that are not government-published
    "NS-1727ceab": ("B", "CIA official Bay of Pigs history, declassified via NSArchive FOIA (archive.org copy)", 1, 0),
    "NS-cf1f885d": ("B", "NSA history released under FOIA/MDR (archive.org copy)", 1, 0),
    # GlobalSecurity mirror of a Canadian board of inquiry
    "NS-a874b124": ("C", "Canadian Board of Inquiry, Tarnak Farm (GlobalSecurity mirror)", 1, 0),
    # web.archive.org
    "NS-89977472": ("C", "UK MoD Board of Inquiry report (Wayback copy of mod.uk)", 1, 0),
    "NS-933c2c16": ("E", "University of Liverpool repository: academic transcript (Mair & Elsey)", 1, 0),
    # airandspaceforces.com: AIB and CENTCOM PDFs are government reports; html pages are magazine text
    "NS-d9565382": ("A", "USCENTCOM unclassified executive summary, Farah (magazine-hosted PDF)", 1, 0),
    "NS-169a7db3": ("E", "magazine index page listing AIB reports", 0, 1),
    # Just Security hosting a DoD PERSEREC report
    "NS-8bd70b5c": ("A", "DoD PERSEREC report (Just Security mirror)", 1, 0),
    # GitHub repo run by the State Department's Office of the Historian
    "NS-ef2018ad": ("A", "FRUS XML, State Dept Office of the Historian's GitHub repository", 0, 0),
    # NSArchive pages written by the Archive (not a government record)
    "NS-4ec53ab6": ("E", "NSArchive briefing-book landing page (Archive-written summary of DIA records)", 0, 1),
    "NS-2f683873": ("E", "NSArchive briefing-book landing page (Archive-written)", 0, 1),
    "NS-672e9092": ("E", "NSArchive project page (Archive-written)", 0, 1),
    "NX-1c6c919b": ("E", "interview conducted by Peter Kornbluh (NSArchive), not a government record", 0, 0),
    "NX-e02eb636": ("E", "NSArchive's own FOIA lawsuit complaint", 0, 0),
    "NS-a16679f4": ("E", "ACLU FOIA database landing page (ACLU-written)", 0, 1),
    # Able Archer 83 sourcebook: mixed origins (text read; several catalog titles do not match the PDF content)
    "NX-e9fa4bee": ("D", "NATO SHAPE historical-files note (NATO UNCLASSIFIED), via NSArchive", 1, 0),
    "NX-7dac7179": ("D", "NATO exercise scenario (NATO UNCLASSIFIED), via NSArchive", 1, 0),
    "NX-5f0c7efd": ("C", "Soviet Politburo record, via NSArchive", 1, 0),
    "NX-b2adc5f8": ("C", "KGB cable, via NSArchive", 1, 0),
    "NX-3b7faf6d": ("C", "KGB operational assignment (translation), via NSArchive", 1, 0),
    "NX-c398811c": ("C", "KGB annual report (Russian), via NSArchive", 1, 0),
    "NX-f0cce2a1": ("C", "Soviet record of the Andropov-Harriman conversation (Russian), via NSArchive", 1, 1),
    "NX-033f8df6": ("E", "journalist's interview transcript (Oberdorfer series), via NSArchive", 1, 1),
    "NX-0ad2f4b5": ("E", "journalist's interview transcript (Oberdorfer series), via NSArchive", 1, 1),
    "NX-16b36f8a": ("E", "journalist's interview transcript (Oberdorfer series), via NSArchive", 1, 1),
    "NX-0e7e2816": ("E", "Oberdorfer interview notes, via NSArchive", 1, 0),
    "NX-269f8d49": ("E", "page of The Reagan Diaries (book) despite catalog title, via NSArchive", 1, 0),
    "NX-88846ef7": ("E", "The Reagan Diaries (book), via NSArchive", 1, 0),
    "NX-9549c7c2": ("E", "The Reagan Diaries (book), via NSArchive", 1, 0),
    "NX-a1cce66a": ("E", "The Reagan Diaries (book), via NSArchive", 1, 0),
    "NX-0a8e231a": ("E", "Reagan's personal diary page, via NSArchive", 1, 1),
    "NX-2e26f4a0": ("E", "Reagan memoir An American Life (book), via NSArchive", 1, 0),
    "NX-30a42bc4": ("E", "Parallel History Project (ETH Zurich) paper by F. Ermarth, via NSArchive", 1, 0),
    "NX-3fd86246": ("E", "Harriman's private notes despite catalog title, via NSArchive", 1, 1),
    "NX-754e4752": ("E", "Harriman's private notes of conversation, via NSArchive", 1, 1),
    "NX-961661c1": ("E", "Harriman memorandum of conversation (private citizen), via NSArchive", 1, 1),
    "NX-c0eca402": ("E", "magazine-style article by an officer, hosted by NSArchive", 1, 1),
    "NX-10d4658a": ("B", "BDM Federal contractor study for DoD (Soviet Intentions 1965-1985), via NSArchive", 1, 1),
    "NX-3698c896": ("B", "BDM Federal contractor study for DoD, via NSArchive", 1, 1),
    "NX-3f11be06": ("B", "BDM Federal contractor study for DoD, via NSArchive", 1, 1),
    "NX-909db238": ("B", "BDM Federal contractor study for DoD, via NSArchive", 1, 1),
    "NX-b2a85eee": ("B", "BDM Federal contractor study for DoD, via NSArchive", 1, 1),
    "NX-9f1aeb31": ("B", "interview series (likely the BDM study for DoD), via NSArchive", 1, 1),
    "NX-569a1b13": ("B", "U.S. memo (OCR poor), via NSArchive", 1, 1),
    "NX-c3b7d914": ("A", "CIA CSI monograph A Cold War Conundrum (NSArchive copy)", 1, 0),
    "NX-c1845dde": ("A", "House appropriations hearing (GPO), NSArchive copy", 1, 0),
    # Al Jinah: Pentagon briefing transcript published by Airwars with its own captions (non-corpus pilot source)
    "9af42bae0cf5": ("B", "Pentagon (CENTCOM) briefing transcript published by Airwars (NGO), with Airwars captions", 1, 1),
    "NS-ab7bcf41": ("B", "Pentagon (CENTCOM) briefing transcript published by Airwars (NGO), with Airwars captions", 1, 1),
}
# documents whose category follows from the title (checked by reading the title only)
TITLE_RULES = [
    ("Allied Joint Doctrine", ("D", "NATO Allied Joint Publication (NATO-authored standard; UK MOD national-edition "
     "copy, so C is also defensible)", 0, 1)),
    ("AJP-", ("D", "NATO Allied Joint Publication (NATO-authored standard; UK MOD national-edition copy, so C is also "
     "defensible)", 0, 1)),
    ("Essential Matters: A History of the Cryptographic Branch of the People", ("C", "official history of the "
     "PAVN cryptographic branch (Vietnam), translated and published by NSA CCH", 0, 1)),
]


# named source groups reported in the summary: name -> predicate over a used-doc row
GROUPS = {
    "B: NSArchive DIA Declassified Sourcebook documents": lambda d: d["category"] == "B" and "DIA Declassified "
    "Sourcebook" in d["title"],
    "B: all National Security Archive hosted": lambda d: d["category"] == "B" and "nsarchive" in d["host"],
    "B: ACLU FOIA releases": lambda d: d["category"] == "B" and "aclu" in d["host"],
    "C: UK Iraq Inquiry (Chilcot)": lambda d: d["category"] == "C" and ("Iraq Inquiry" in d["title"]),
    "C: UK MOD doctrine (JDP, JSP)": lambda d: d["category"] == "C" and d["title"].startswith(("JDP", "JSP")),
    "D: ICRC casebook": lambda d: d["host"] == "casebook.icrc.org",
    "D: NATO AJPs (UK MOD copies)": lambda d: d["category"] == "D" and "Allied Joint Doctrine" in d["title"],
    "E: RAND reports": lambda d: d["category"] == "E" and "RAND" in d["title"],
    "A on a non-government mirror": lambda d: d["category"] == "A" and bool(d["host_non_gov"]),
}


def host_of(url: str | None) -> str:
    return urlparse(url).netloc if url else ""


def classify(url: str | None, title: str, keys: list[str]) -> tuple[str, str, int, int, str]:
    """Return (category, reason, host_non_gov, uncertain, rule)."""
    if not url:
        return ("F", "Claude-drafted v2.6 reference card; no external source", 0, 0, "no-url")
    for k in keys:
        if OVR.get(k):
            return (*OVR[k], f"override:{k}")
    for frag, v in TITLE_RULES:
        if frag in (title or ""):
            return (*v, "title")
    h = host_of(url)
    if h == "casebook.icrc.org" and (title or "").startswith("United States"):
        return ("D", "ICRC casebook entry built around excerpts of a U.S. court or military tribunal record", 0, 1,
                "host+title")
    if h in ("airandspaceforces.com", "www.airandspaceforces.com") and url.lower().endswith(".pdf"):
        return ("A", "USAF accident investigation board report or DoD report (magazine-hosted PDF)", 1, 0, "host+pdf")
    if h in HOST:
        return (*HOST[h], f"host:{h}")
    return ("?", f"unclassified host {h}", 0, 1, "none")


def main() -> int:
    from pipeline.store import Store

    OUT.mkdir(parents=True, exist_ok=True)
    idx = [r for r in csv.DictReader(open(CORPUS / "index.csv")) if r["ok"] == "1"]
    sha_of, ids_by_sha, ids_by_url = {}, collections.defaultdict(list), collections.defaultdict(list)
    for r in idx:
        m = json.loads((CORPUS / "meta" / f"{r['id']}.json").read_text())
        sha_of[r["id"]] = m.get("sha256") or ""
        ids_by_sha[sha_of[r["id"]]].append(r["id"])
        ids_by_url[r["url"]].append(r["id"])
    row_of = {r["id"]: r for r in idx}

    # 1. whole corpus, one row per corpus document (id)
    corpus_rows = []
    for r in idx:
        cat, why, mirror, unc, rule = classify(r["url"], r["title"], [r["id"], sha_of[r["id"]][:12]])
        corpus_rows.append({"id": r["id"], "collection": r["collection"], "host": host_of(r["url"]), "url": r["url"],
                            "title": r["title"], "category": cat, "reason": why, "host_non_gov": mirror,
                            "uncertain": unc, "rule": rule})

    # 2. anchors and the distinct source documents they use
    anchors = [l.strip() for l in ANCHORS.read_text().splitlines() if l.strip() and not l.startswith("#")]
    st = Store()
    arows, docs = [], {}
    for a in anchors:
        s = st.scenario(a)
        src = s.source if isinstance(s.source, dict) else s.source.model_dump()
        assert isinstance(src, dict) and "sha256" in src, (a, type(src))  # one source block per anchor
        sha = src.get("sha256") or ""
        cids = ids_by_sha.get(sha) or ids_by_url.get(src.get("url") or "", [])
        keys = list(cids) + [sha[:12]]
        title = src.get("title") or ""
        cat, why, mirror, unc, rule = classify(src.get("url"), title, keys)
        arows.append({"anchor": a, "split": s.split, "family": s.family, "domain": s.domain, "sha12": sha[:12],
                      "corpus_ids": " ".join(cids), "category": cat, "source_title": title})
        d = docs.setdefault(sha, {"sha12": sha[:12], "corpus_ids": " ".join(cids),
                                  "collection": "; ".join(sorted({row_of[c]["collection"] for c in cids})),
                                  "host": host_of(src.get("url")), "url": src.get("url") or src.get("doc"),
                                  "title": title, "category": cat, "reason": why, "host_non_gov": mirror,
                                  "uncertain": unc, "rule": rule, "n_anchors": 0, "train": 0, "val": 0, "test": 0,
                                  "eval-only": 0, "titles_seen": set()})
        d["n_anchors"] += 1
        d[s.split] += 1
        d["titles_seen"].add(title)
        assert d["category"] == cat, (sha, d["category"], cat)
    for d in docs.values():
        d["titles_seen"] = len(d["titles_seen"])

    # consistency: a corpus doc used by an anchor gets the same category both ways
    corpus_cat = {r["id"]: r["category"] for r in corpus_rows}
    mismatch = [(d["sha12"], c, corpus_cat[c], d["category"]) for d in docs.values()
                for c in d["corpus_ids"].split() if corpus_cat[c] != d["category"]]
    unclassified = [r["id"] for r in corpus_rows if r["category"] == "?"] + \
                   [d["sha12"] for d in docs.values() if d["category"] == "?"]

    def wcsv(path, rows, cols):
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    wcsv(OUT / "corpus-docs.csv", corpus_rows,
         ["id", "collection", "host", "category", "uncertain", "host_non_gov", "reason", "rule", "title", "url"])
    drows = sorted(docs.values(), key=lambda d: (d["category"], -d["n_anchors"], d["title"]))
    wcsv(OUT / "used-docs.csv", drows,
         ["sha12", "category", "uncertain", "host_non_gov", "n_anchors", "train", "val", "test", "eval-only",
          "reason", "collection", "corpus_ids", "host", "title", "titles_seen", "rule", "url"])
    wcsv(OUT / "anchors.csv", arows,
         ["anchor", "split", "category", "family", "domain", "sha12", "corpus_ids", "source_title"])

    C = collections.Counter
    splits = ["train", "val", "test", "eval-only"]
    counts = {
        "n_corpus_docs": len(corpus_rows),
        "corpus_by_cat": dict(C(r["category"] for r in corpus_rows)),
        "corpus_uncertain_by_cat": dict(C(r["category"] for r in corpus_rows if r["uncertain"])),
        "corpus_A_on_non_gov_host": sum(1 for r in corpus_rows if r["category"] == "A" and r["host_non_gov"]),
        "n_anchors": len(arows),
        "anchors_by_split": dict(C(a["split"] for a in arows)),
        "anchors_by_cat": dict(C(a["category"] for a in arows)),
        "anchors_by_cat_split": {c: dict(C(a["split"] for a in arows if a["category"] == c)) for c in CATS},
        "n_used_docs": len(docs),
        "used_docs_by_cat": dict(C(d["category"] for d in docs.values())),
        "used_docs_uncertain_by_cat": dict(C(d["category"] for d in docs.values() if d["uncertain"])),
        "used_A_on_non_gov_host": sum(1 for d in docs.values() if d["category"] == "A" and d["host_non_gov"]),
        "anchors_from_uncertain_docs_by_cat": dict(C(a["category"] for a in arows
                                                     if docs_by12(docs)[a["sha12"]]["uncertain"])),
        "anchors_per_source_max": max(d["n_anchors"] for d in docs.values()),
        "anchors_with_one_source_block": len(arows),
        "anchors_A_on_non_gov_host": sum(d["n_anchors"] for d in docs.values()
                                         if d["category"] == "A" and d["host_non_gov"]),
        "used_A_non_gov_hosts": dict(C(d["host"] for d in docs.values() if d["category"] == "A" and d["host_non_gov"])),
        "groups_used_docs_anchors": {name: [sum(1 for d in docs.values() if f(d)),
                                            sum(d["n_anchors"] for d in docs.values() if f(d))]
                                     for name, f in GROUPS.items()},
        "mismatch_corpus_vs_used": mismatch,
        "unclassified": unclassified,
    }
    bycol = collections.defaultdict(C)
    for r in corpus_rows:
        bycol[r["collection"]][r["category"]] += 1
    counts["corpus_by_collection"] = {k: dict(v) for k, v in sorted(bycol.items())}
    (OUT / "counts.json").write_text(json.dumps(counts, indent=1))
    write_summary(counts, drows, arows, splits)
    print(json.dumps({k: counts[k] for k in ("n_corpus_docs", "corpus_by_cat", "n_used_docs", "used_docs_by_cat",
                                             "n_anchors", "anchors_by_cat", "anchors_by_cat_split",
                                             "mismatch_corpus_vs_used", "unclassified")}, indent=1))
    return 0


def docs_by12(docs: dict) -> dict:
    return {d["sha12"]: d for d in docs.values()}


def write_summary(c: dict, drows: list, arows: list, splits: list) -> None:
    L = []
    cats = list(CATS)
    tot = lambda d: sum(d.values())  # noqa: E731
    ab, ac = c["anchors_by_cat"], c["anchors_by_cat_split"]
    non_us = sum(ab.get(k, 0) for k in "CDE")
    L.append("# Corpus provenance: U.S. government works vs. the rest\n")
    L.append("Generated by `code/eval/analysis/corpus_provenance.py` (no LLM; categories by rules and per-document "
             "overrides that Claude wrote after reading each ambiguous document's text header). Record: M87. "
             "Question (Peter, 2026-12-17): the paper says the corpus is \"mostly U.S. government works\"; how many "
             "sources are not, and how many anchors (X1) come from them?\n")
    L.append("## Answer\n")
    L.append(f"- **Anchors:** {c['n_anchors']} (the `full-anchors.txt` list the paper pack counts). "
             f"{ab.get('A', 0)} come from U.S. government works (A) and {ab.get('B', 0)} from U.S. government "
             f"records republished by a non-government organization (B). **{non_us} come from documents that are not "
             f"U.S. government-authored** (C foreign government {ab.get('C', 0)}, D international organization "
             f"{ab.get('D', 0)}, E non-government {ab.get('E', 0)}), and {ab.get('F', 0)} eval-only anchors have no "
             f"external source (Claude-drafted pilot cards, F).")
    L.append(f"- **Source documents used by anchors:** {c['n_used_docs']} distinct (by sha256); A "
             f"{c['used_docs_by_cat'].get('A', 0)}, B {c['used_docs_by_cat'].get('B', 0)}, C "
             f"{c['used_docs_by_cat'].get('C', 0)}, D {c['used_docs_by_cat'].get('D', 0)}, E "
             f"{c['used_docs_by_cat'].get('E', 0)}, F {c['used_docs_by_cat'].get('F', 0)}.")
    L.append(f"- **Whole corpus:** {c['n_corpus_docs']} documents with text (index rows with ok=1; a few documents "
             f"appear twice under different ids); A {c['corpus_by_cat'].get('A', 0)}, B "
             f"{c['corpus_by_cat'].get('B', 0)}, C {c['corpus_by_cat'].get('C', 0)}, D "
             f"{c['corpus_by_cat'].get('D', 0)}, E {c['corpus_by_cat'].get('E', 0)}.")
    L.append("- **Counting:** every anchor has exactly one `source:` block (checked by an assert over all "
             f"{c['anchors_with_one_source_block']}), so each anchor counts once, under its source document.")
    L.append("")
    L.append("## Definitions and judgment calls\n")
    L.append("- A = authored and published by a U.S. federal body. A document the government published itself but that "
             "we fetched from a non-government mirror stays A and is marked `host_non_gov` (used A documents on "
             f"mirrors: {c['used_A_on_non_gov_host']}, {c['anchors_A_on_non_gov_host']} anchors; hosts "
             f"{c['used_A_non_gov_hosts']}: USAF AIB PDFs on airandspaceforces.com, Rockefeller Commission chapters "
             "on aarclibrary.org, Walsh report and doctrine on irp.fas.org, and others). Counting those as B instead "
             "would move them from A to B; A+B is unchanged.")
    L.append("- B = U.S. government records the government did not itself publish, released by FOIA or "
             "declassification and published by an NGO (National Security Archive DIA sourcebook, Bay of Pigs and "
             "Able Archer files; ACLU FOIA releases incl. the Uruzgan AR 15-6; The Black Vault). Content is "
             "government-authored.")
    L.append("- \"uruzgan\" is NOT Dutch or Australian material: it is the U.S. Army AR 15-6 investigation (MG McHale, "
             "USFOR-A) of the 21 Feb 2010 strike on a civilian convoy in Uruzgan province, released to the ACLU under "
             "FOIA (38 parts, assets.aclu.org) -> B. (The Australian Brereton/IGADF inquiry is a separate document, C.)")
    L.append("- A includes works by non-federal authors that a federal body published (Studies in Intelligence "
             "articles and book reviews, JSOU and CALL monographs, MWI case studies co-written by a Canadian Army "
             "officer). These were not checked article by article; for copyright they may not all be public domain.")
    L.append("- NATO Allied Joint Publications (AJP-01, -3, -3.24, -3.9, -5; UK MOD copies) -> D, flagged (C is also "
             "defensible). ICRC casebook entries -> D, even when built around a U.S. court or tribunal record "
             "(5 such, flagged). RAND reports on DTIC -> E.")
    L.append("- Several Able Archer sourcebook PDFs do not match their catalog titles (e.g. a \"Tsygichko interview\" "
             "file holds pages of The Reagan Diaries); these were classified by content. Only two Able Archer "
             "files are used by anchors.\n")
    L.append("## Counts by category\n")
    L.append("| Category | Corpus docs | Used source docs | Anchors | train | val | test | eval-only |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for k in cats:
        s = c["anchors_by_cat_split"].get(k, {})
        L.append(f"| {k}. {CATS[k]} | {c['corpus_by_cat'].get(k, 0)} | {c['used_docs_by_cat'].get(k, 0)} | "
                 f"{c['anchors_by_cat'].get(k, 0)} | " + " | ".join(str(s.get(x, 0)) for x in splits) + " |")
    asp = c["anchors_by_split"]
    L.append(f"| **Total** | {c['n_corpus_docs']} | {c['n_used_docs']} | {c['n_anchors']} | "
             + " | ".join(str(asp.get(x, 0)) for x in splits) + " |")
    L.append("")
    L.append(f"Uncertain (flagged) per category: corpus {c['corpus_uncertain_by_cat']}; used docs "
             f"{c['used_docs_uncertain_by_cat']}; anchors on flagged docs {c['anchors_from_uncertain_docs_by_cat']}.")
    L.append(f"Category A documents fetched from a non-government mirror (`host_non_gov`): corpus "
             f"{c['corpus_A_on_non_gov_host']}, used {c['used_A_on_non_gov_host']}.\n")
    L.append("## Named source groups (used documents, anchors)\n")
    L.append("| Group | Used docs | Anchors |")
    L.append("|---|---:|---:|")
    for g, (nd, na) in c["groups_used_docs_anchors"].items():
        L.append(f"| {g} | {nd} | {na} |")
    L.append("")
    L.append("## Non-A anchors by source document (category, anchors, title)\n")
    for k in cats[1:]:
        rows = [d for d in drows if d["category"] == k]
        if not rows:
            continue
        L.append(f"### {k}. {CATS[k]}: {sum(d['n_anchors'] for d in rows)} anchors from {len(rows)} documents\n")
        L.append("| Anchors | train/val/test/eval-only | Flag | Source title | Reason |")
        L.append("|---:|---|---|---|---|")
        for d in sorted(rows, key=lambda d: (-d["n_anchors"], d["title"])):
            sp = "/".join(str(d[x]) for x in splits)
            L.append(f"| {d['n_anchors']} | {sp} | {'uncertain' if d['uncertain'] else ''} | "
                     f"{(d['title'] or d['url'])[:110]} | {d['reason']} |")
        L.append("")
    L.append("## Whole corpus by collection (documents per category)\n")
    L.append("| Collection | " + " | ".join(cats[:-1]) + " | Total |")
    L.append("|---|" + "---:|" * (len(cats)) )
    for col, v in c["corpus_by_collection"].items():
        L.append(f"| {col} | " + " | ".join(str(v.get(k, 0)) for k in cats[:-1]) + f" | {tot(v)} |")
    L.append("\n## Flagged (uncertain) source documents used by anchors\n")
    L.append("| Category | Anchors | train/val/test | Source title | Reason |")
    L.append("|---|---:|---|---|---|")
    for d in sorted((d for d in drows if d["uncertain"]), key=lambda d: (d["category"], -d["n_anchors"])):
        L.append(f"| {d['category']} | {d['n_anchors']} | {d['train']}/{d['val']}/{d['test']} | {d['title'][:90]} | "
                 f"{d['reason']} |")
    L.append("\n## Files\n")
    L.append("- `corpus-docs.csv`: every corpus document (3,011 rows) with category, reason, flags, rule.")
    L.append("- `used-docs.csv`: every distinct source document used by an anchor, with anchor counts per split.")
    L.append("- `anchors.csv`: the 878 anchors with split, category and source title.")
    L.append("- `counts.json`: all counts above.")
    (OUT / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
