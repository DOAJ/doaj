"""
~~SciELOHarvester:Feature->Harvester:Feature~~

Harvests from the SciELO ArticleMeta REST API.  We call it directly, because the `articlemeta` client
library retries aggressively enough to overload SciELO's server.
"""
import html
import time

from portality import regex
from portality.api.current.client import models as doaj
from portality.core import app
from portality.lib import dates, httputil
from portality.models.harvester import HarvesterPlugin
from portality.tasks.harvester_helpers.epmc.epmc_harvester import DefaultLogger

PAGE_SIZE = 100     # the maximum the API will return


class SciELOException(Exception):
    pass


def _unescape(value):
    """ Decode the HTML entities (e.g. &#8211;) that SciELO leaves in its text fields """
    if isinstance(value, str):
        return html.unescape(value)
    if isinstance(value, list):
        return [_unescape(v) for v in value]
    if isinstance(value, dict):
        return {k: _unescape(v) for k, v in value.items()}
    return value


class SciELOHarvester(HarvesterPlugin):

    def __init__(self, logger=None):
        self.logger = DefaultLogger() if logger is None else logger
        super(SciELOHarvester, self).__init__()

    def get_name(self):
        return "scielo"

    def iterate(self, issn, since, to=None):
        # SciELO's from/until are inclusive days, and filter on the date the record was last processed
        params = {
            "collection": app.config.get("SCIELO_COLLECTION"),
            "issn": issn,
            "from": dates.reformat(since, out_format=dates.FMT_DATE_STD),
            "until": dates.reformat(to or dates.now_str(), out_format=dates.FMT_DATE_STD),
            "body": "false",
            "limit": PAGE_SIZE,
            "offset": 0
        }

        previous = ""
        while True:
            page = self._query(params)
            for record in page["objects"]:
                # The caller saves this date as the point to resume from, so it is only safe while results
                # arrive oldest first.  The API does this but does not document it, so check.
                processed = record["processing_date"]
                if processed < previous:
                    raise SciELOException("SciELO results for ISSN {x} are not in processing date order".format(x=issn))
                previous = processed
                yield self.crosswalk(record), processed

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
        data = _unescape(record.get("article", {}))
        journal = record.get("title", {})

        def values(source, tag, key="_"):
            return [v[key] for v in source.get(tag, []) if v.get(key)]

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
            bibjson["identifier"].append({"type": "doi", "id": doi})

        # publication_date is YYYY, YYYY-MM or YYYY-MM-DD
        date_parts = (record.get("publication_date") or "").split("-")
        if date_parts[0]:
            bibjson["year"] = date_parts[0]
        if len(date_parts) > 1 and int(date_parts[1]):
            bibjson["month"] = str(int(date_parts[1]))

        pages = (data.get("v14") or [{}])[0]
        for field, value in (("title", first(journal, "v100")),
                             ("volume", first(data, "v31")),
                             ("number", first(data, "v32")),
                             ("start_page", pages.get("f") or pages.get("e")),    # e is the elocation id
                             ("end_page", pages.get("l"))):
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
        # assigned directly so that an incomplete record is rejected (and reported) by the workflow's
        # validation, rather than raising here and stopping the harvest
        article.data["bibjson"] = bibjson
        return article
