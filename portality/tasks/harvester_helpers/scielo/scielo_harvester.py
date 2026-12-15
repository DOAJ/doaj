"""
~~SciELOHarvester:Feature->Harvester:Feature~~

Harvests from the SciELO ArticleMeta REST API.  We call it directly, because the `articlemeta` client
library retries aggressively enough to overload SciELO's server.
"""
import html
import re
import time

from portality import models, regex
from portality.api.current.client import models as doaj
from portality.core import app
from portality.lib import dates, httputil
from portality.models.harvester import HarvesterPlugin
from portality.tasks.harvester_helpers.epmc.epmc_harvester import DefaultLogger

PAGE_SIZE = 100     # the maximum the API will return


class SciELOException(Exception):
    pass


# Only known tags with well-formed attributes, so that text such as "a<b and c>d" survives
TAG = re.compile(r"""</?(?:a|b|br|div|em|font|i|p|small|span|strong|sub|sup|u)
                     (?:\s+[\w:-]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>]+))*\s*/?>""", re.I | re.X)
SYMBOL_FONT = re.compile(r"""<font\s+face\s*=\s*["']?symbol["']?\s*>(.*?)</font>""", re.I | re.S)
# what each letter looks like in the Symbol font
GREEK = str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
                      "αβχδεφγηιϕκλμνοπθρστυϖωξψζΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ")


def _clean_text(text):
    """ SciELO leaves HTML tags and entities (e.g. &#8211;) in its text fields """
    text = re.sub(r"<(?:br|/p)\s*/?>", " ", text, flags=re.I)
    # other tags go first, as they may be nested inside a Symbol font tag
    text = TAG.sub(lambda m: m[0] if "font" in m[0].lower() else "", text)
    text = SYMBOL_FONT.sub(lambda m: m[1].translate(GREEK), text)
    # entities last, so that an escaped "&lt;b&gt;" stays as text
    return html.unescape(TAG.sub("", text))


def _clean(value):
    if isinstance(value, str):
        return _clean_text(value)
    if isinstance(value, list):
        return [_clean(v) for v in value]
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    return value


def _match_issns(article, journal, queried):
    """ DOAJ rejects an article unless each of its ISSNs is on the journal, as the same type """
    identifiers = article.data["bibjson"]["identifier"]
    sent = {i["id"].upper() for i in identifiers if i["type"] in ("pissn", "eissn")}
    on_journal = [(t, i) for t, i in (("pissn", journal.pissn), ("eissn", journal.eissn)) if i]
    matched = [(t, i) for t, i in on_journal if i.upper() in sent] \
        or [(t, i) for t, i in on_journal if i.upper() == queried.upper()]
    article.data["bibjson"]["identifier"] = [{"type": t, "id": i} for t, i in matched] \
        + [i for i in identifiers if i["type"] not in ("pissn", "eissn")]


class SciELOHarvester(HarvesterPlugin):

    def __init__(self, logger=None):
        self.logger = DefaultLogger() if logger is None else logger
        super(SciELOHarvester, self).__init__()

    def get_name(self):
        return "scielo"

    def iterate(self, issn, since, to=None):
        # SciELO's from/until are inclusive days, and filter on the date the record was last processed
        collections = app.config.get("SCIELO_COLLECTION")
        if isinstance(collections, str):
            collections = [collections]
        params = {
            # the API takes one collection at most, so for several we ask for all and filter below
            "collection": collections[0] if collections and len(collections) == 1 else None,
            "issn": issn,
            "from": dates.reformat(since, out_format=dates.FMT_DATE_STD),
            "until": dates.reformat(to or dates.now_str(), out_format=dates.FMT_DATE_STD),
            "body": "false",
            "limit": PAGE_SIZE,
            "offset": 0
        }

        journals = models.Journal.find_by_issn(issn, in_doaj=True)

        seen = set()    # the same article can be listed in several collections, with different codes but the same DOI
        while True:
            page = self._query(params)
            for record in page["objects"]:
                if collections and record.get("collection") not in collections:
                    continue
                article = self.crosswalk(record)
                doi = (article.get_identifier("doi") or "").lower()
                if doi in seen:
                    continue
                if doi:
                    seen.add(doi)
                if len(journals) == 1:      # otherwise leave it for DOAJ's validation to reject
                    _match_issns(article, journals[0].bibjson(), issn)
                # the caller resumes from this date; the API sorts its results by it
                yield article, record["processing_date"]

            params["offset"] += PAGE_SIZE
            if params["offset"] >= page["meta"]["total"] or not page["objects"]:
                break
            time.sleep(app.config.get("SCIELO_HARVESTER_THROTTLE"))

    def _query(self, params):
        url = app.config.get("SCIELO_API_URL") + "articles/"
        self.logger.log("Requesting {x} with {y}".format(x=url, y=params))
        # few retries and none on timeout, so that we don't pile load onto a struggling server
        resp = httputil.get(url, params=dict(params), timeout=app.config.get("SCIELO_HTTP_TIMEOUT"),
                            retries=2, back_off_factor=5, max_back_off=60, retry_on_timeout=False,
                            retry_codes=[429, 502, 503, 504])
        if resp is None or resp.status_code != 200:
            raise SciELOException("SciELO request failed with status {x}".format(
                x=None if resp is None else resp.status_code))
        return resp.json()

    def crosswalk(self, record):
        """ Convert a raw ArticleMeta record (ISIS field tags) to a DOAJ API article """
        data = _clean(record.get("article", {}))
        journal = record.get("title", {})

        def values(source, tag, key="_"):
            return [v[key] for v in source.get(tag) or [] if v.get(key)]

        def first(source, tag, key="_"):
            return next(iter(values(source, tag, key)), None)

        original_language = first(data, "v40")

        def preferred(by_language):
            """ English if we have it, otherwise the original language, otherwise whatever there is """
            for lang in ("en", original_language):
                if lang in by_language:
                    return by_language[lang]
            return next(iter(by_language.values()), None)

        bibjson = {"identifier": [], "journal": {}}

        title = preferred({t.get("l"): t["_"] for t in data.get("v12", []) if t.get("_")})
        if title:
            bibjson["title"] = title
        abstract = preferred({a.get("l"): a["a"] for a in data.get("v83", []) if a.get("a")})
        if abstract:
            bibjson["abstract"] = abstract

        issns = {i.get("t"): i.get("_") for i in journal.get("v435", [])}
        if not issns:
            issns = {first(journal, "v35"): first(journal, "v400")}
        for scielo_type, doaj_type in (("PRINT", "pissn"), ("ONLIN", "eissn")):
            if issns.get(scielo_type):
                bibjson["identifier"].append({"type": doaj_type, "id": issns[scielo_type]})
        doi = first(data, "v237") or record.get("doi")
        if doi:
            doi = re.sub(r"^\s*doi:\s*", "", doi, flags=re.I)
            bibjson["identifier"].append({"type": "doi", "id": doi})

        # publication_date is YYYY, YYYY-MM or YYYY-MM-DD
        date_parts = (record.get("publication_date") or "").split("-")
        if date_parts[0]:
            bibjson["year"] = date_parts[0]
        if len(date_parts) > 1 and int(date_parts[1]):
            bibjson["month"] = str(int(date_parts[1]))

        for field, value in (("title", first(journal, "v100")),
                             ("volume", first(data, "v31")),
                             ("number", first(data, "v32")),
                             ("start_page", first(data, "v14", "f") or first(data, "v14", "e")),    # e is the elocation id
                             ("end_page", first(data, "v14", "l"))):
            if value:
                bibjson["journal"][field] = value
        if original_language:
            bibjson["journal"]["language"] = [original_language]

        affiliations = {a.get("i"): a["_"] for a in data.get("v70", []) if a.get("_")}
        authors = []
        for a in data.get("v10", []):
            author = {"name": " ".join(x for x in (a.get("n"), a.get("s")) if x)}
            # "1" is a space separated list of affiliation ids, but DOAJ has a single affiliation string
            names = [affiliations[i] for i in a.get("1", "").split() if i in affiliations]
            if names:
                author["affiliation"] = "; ".join(dict.fromkeys(names))
            # "k" is a bare ORCID iD; DOAJ rejects the whole article if it is malformed, so drop bad ones
            orcid = "https://orcid.org/" + a.get("k", "").strip().split("/")[-1].upper()
            if regex.ORCID_COMPILED.match(orcid):
                author["orcid_id"] = orcid
            authors.append(author)
        authors += [{"name": name} for name in values(data, "v11")]    # corporate authors
        bibjson["author"] = [a for a in authors if a["name"]]

        keywords = {}
        for k in data.get("v85", []):
            if k.get("k"):
                keywords.setdefault(k.get("l"), []).append(k["k"])
        if keywords:
            bibjson["keywords"] = preferred(keywords)

        fulltexts = record.get("fulltexts", {})
        url = preferred(fulltexts.get("html", {})) or preferred(fulltexts.get("pdf", {}))
        if url:
            bibjson["link"] = [{"type": "fulltext", "url": url}]

        article = doaj.Article()
        # Not validated here: the workflow's process_article() runs is_api_valid(), which skips and
        # reports bad records (e.g. no title). Raising here would stop the rest of this ISSN's records.
        article.data["bibjson"] = bibjson
        return article
