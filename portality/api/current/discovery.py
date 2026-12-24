# ~~APISearch:Feature->API:Feature~~
import portality.dao
from portality.api.common import Api
from portality import util
from portality.core import app
from portality.lib import dates
from portality import models
import re, json, uuid, os
from copy import deepcopy
from flask import url_for
from portality.ui.messages import Messages
from portality.bll.doaj import DOAJ
from portality.models.article import authors_with_legacy_affiliations


def _present_legacy_affiliations(source):
    # present any unmigrated legacy "affiliation" in the "affiliations" list (until the 2959 migration has run)
    bibjson = source.get("bibjson", {}) if isinstance(source, dict) else {}
    if "author" in bibjson:
        bibjson["author"] = authors_with_legacy_affiliations(bibjson["author"])


class DiscoveryException(Exception):
    pass


class SearchResult(object):
    def __init__(self, raw=None):
        self.data = raw if raw is not None else {}


def query_substitute(query, substitutions):
    if len(list(substitutions.keys())) == 0:
        return query

    # apply the regex escapes to the substitutions, so we know they
    # are ready to be matched
    escsubs = {}
    for k, v in substitutions.items():
        escsubs[k.replace(":", "\\:")] = v

    # define a function which takes the match group and returns the
    # substitution if there is one
    def rep(match):
        for k, v in escsubs.items():
            if k == match.group(1):
                return v
        return match.group(1)

    # define the regular expressions for splitting and then extracting
    # the field to be substituted
    split_rx = "([^\\\\]:)"
    field_rx = "([^\s\+\-\(\)\"]+?):$"

    # split the query around any unescaped colons
    bits = re.split(split_rx, query)

    # stitch back together the split sections and the separators
    segs = [bits[i] + bits[i+1] for i in range(0, len(bits), 2) if i+1 < len(bits)] + [bits[len(bits) - 1]] if len(bits) % 2 == 1 else []

    # substitute the fields as required
    subs = []
    for seg in segs:
        if seg.endswith(":"):
            subs.append(re.sub(field_rx, rep, seg))
        else:
            subs.append(seg)

    return ":".join(subs)


def lowercase_field_value(query, field):
    """
    Lower-case the value(s) associated with an exact `field:` prefix in a Lucene-syntax
    query string, so that field-specific searches (e.g. doi:) can be matched against
    normalised (lower-cased) index values, regardless of the case the user searched in.

    Handles both bare tokens (doi:10.1234/ABC) and quoted phrases (doi:"10.1234/ABC"),
    and leaves the rest of the query (including other fields) untouched.
    """
    pattern = r'\b{0}:("[^"]*"|\S+)'.format(re.escape(field))
    return re.sub(pattern, lambda m: "{0}:{1}".format(field, m.group(1).lower()), query)


def allowed(query, wildcards=False, fuzzy=False):
    if not wildcards:
        rx = "(.+[^\\\\][\?\*]+.*)"
        if re.search(rx, query):
            return False

    if not fuzzy:
        # this covers both fuzzy searching and proximity searching
        rx = "(.+[^\\\\]~[0-9]{0,1}[\.]{0,1}[0-9]{0,1})"
        if re.search(rx, query):
            return False

    return True


def escape(query):
    # just escapes all instances of "/" in the query with "\\/"
    # amd all instances of ":" with "\\:

    # Functions which does the replacements
    def slasher(m):
        data = m.group(0)[0] + "\\/"
        return data

    def colon_escaper(q):
        # we need to escape every colon that is not after keyword and is not already escaped
        # colons after keywords are: first one and every first after AND or OR
        parts = q.split(":")
        for i in range(1, len(parts)-1):
            if not parts[i].endswith('\\') and ' AND ' not in parts[i] and ' OR ' not in parts[i]:
                parts[i] = parts[i] + "\\"
        query = ":".join(parts)
        return query

    # the regular expression which looks for an unescaped /
    slash_rx = "[^\\\\]/"

    # because the regex matches two characters, neighbouring /s will not both
    # get replaced at the same time because re.sub looks at "non overlapping matches".
    # This means "//" will not be properly escaped.  So, we run the re.subn
    # function repeatedly until the number of replacements drops to 0
    count = 1
    while count > 0:
        query, count = re.subn(slash_rx, slasher, query)

    query = colon_escaper(query)
    return query


# ~~->Swagger:Feature~~
# ~~->API:Documentation~~
DISCOVERY_API_SWAG = {
    'application': json.loads(util.load_file(os.path.join(app.config['BASE_FILE_PATH'], 'api', 'current', 'discovery_api_application_swag.json'))),
    'journal': json.loads(util.load_file(os.path.join(app.config['BASE_FILE_PATH'], 'api', 'current', 'discovery_api_journal_swag.json'))),
    'article': json.loads(util.load_file(os.path.join(app.config['BASE_FILE_PATH'], 'api', 'current', 'discovery_api_article_swag.json')))
}
max_page_size = str(app.config.get("DISCOVERY_MAX_PAGE_SIZE", 100))


class DiscoveryApi(Api):

    @staticmethod
    def get_application_swag():

        description = DISCOVERY_API_SWAG['application']["parameters"][3]["description"]
        DISCOVERY_API_SWAG['application']["parameters"][3]["description"] = \
            ''.join([description, " The page size limit is ", max_page_size])
        return deepcopy(DISCOVERY_API_SWAG['application'])

    @staticmethod
    def get_journal_swag():

        description = DISCOVERY_API_SWAG['journal']["parameters"][2]["description"]
        DISCOVERY_API_SWAG['journal']["parameters"][2]["description"] = \
            ''.join([description, " The page size limit is ", max_page_size])
        return deepcopy(DISCOVERY_API_SWAG['journal'])

    @staticmethod
    def get_article_swag():

        description = DISCOVERY_API_SWAG['article']["parameters"][2]["description"]
        DISCOVERY_API_SWAG['article']["parameters"][2]["description"] = \
            ''.join([description, " The page size limit is ", max_page_size])
        return deepcopy(DISCOVERY_API_SWAG['article'])

    @classmethod
    def _sanitise(cls, q, page, page_size, sort, search_subs, sort_subs, bulk):
        if q is not None:
            if not allowed(q):
                raise DiscoveryException("Query contains disallowed Lucene features")

            if "doi" in search_subs:
                q = lowercase_field_value(q, "doi")

            q = query_substitute(q, search_subs)
            q = escape(q)

        # sanitise the page size information
        if page < 1:
            page = 1

        if bulk:
            max_page_size = app.config.get("DISCOVERY_BULK_PAGE_SIZE", 1000)
        else:
            max_page_size = app.config.get("DISCOVERY_MAX_PAGE_SIZE", 100)
        if page_size > max_page_size:
            page_size = max_page_size
        elif page_size < 1:
            page_size = 10

        # calculate the position of the from cursor in the document set
        fro = (page - 1) * page_size
        # If fro is greater than the max allowed, throw error
        # using bulk to provide an override when needed
        max_records = app.config.get("DISCOVERY_MAX_RECORDS_SIZE", 1000)
        if fro >= max_records:
            message = Messages.PREVENT_DEEP_PAGING_IN_API.format(
                max_records=max_records,
                data_dump_url=app.config.get("BASE_URL") + url_for("doaj.public_data_dump"),
                oai_journal_url=app.config.get("BASE_URL") + url_for("oaipmh.oaipmh"),
                oai_article_url=app.config.get("BASE_URL") + url_for("oaipmh.oaipmh", specified="article")
            )
            raise DiscoveryException(message)

        # interpret the sort field into the form required by the query
        sortby = None
        sortdir = None
        if sort is not None:
            if ":" in sort:
                bits = sort.split(":")
                if len(bits) != 2:
                    raise DiscoveryException("Malformed sort parameter")

                sortby = bits[0]
                if sortby in sort_subs:
                    sortby = sort_subs[sortby]

                if bits[1] in ["asc", "desc"]:
                    sortdir = bits[1]
                else:
                    raise DiscoveryException("Sort direction must be 'asc' or 'desc'")
            else:
                sortby = sort
                if sortby in sort_subs:
                    sortby = sort_subs[sortby]

        return q, page, fro, page_size, sortby, sortdir

    @classmethod
    def _make_query(cls, q, page, page_size, sort, index_type, bulk):
        if index_type == 'article':
            search_subs = app.config.get("DISCOVERY_ARTICLE_SEARCH_SUBS", {})
            sort_subs = app.config.get("DISCOVERY_ARTICLE_SORT_SUBS", {})
        elif index_type == 'journal':
            search_subs = app.config.get("DISCOVERY_JOURNAL_SEARCH_SUBS", {})
            sort_subs = app.config.get("DISCOVERY_JOURNAL_SORT_SUBS", {})
        else:
            search_subs = app.config.get("DISCOVERY_APPLICATION_SEARCH_SUBS", {})
            sort_subs = app.config.get("DISCOVERY_APPLICATION_SORT_SUBS", {})

        # sanitise and prep the inputs
        q, page, fro, page_size, sortby, sortdir = cls._sanitise(q, page, page_size, sort, search_subs, sort_subs, bulk)

        search_query = SearchQuery(q, fro, page_size, sortby, sortdir)
        raw_query = search_query.query()
        return raw_query, page, page_size

    @staticmethod
    def _calc_pagination(total, page_size, requested_page):
        """
        Calculate pagination for API results like # of pages and the last page.

        Modified from https://github.com/Pylons/paginate/blob/master/paginate/__init__.py#L260 ,
        a pagination library. (__init__.py, Page.__init__)
        """
        FIRST_PAGE = 1

        if total == 0:
            return 1, None, None, 1

        page_count = ((total - 1) // page_size) + 1
        last_page = FIRST_PAGE + page_count - 1

        # Links to previous and next page
        if requested_page > FIRST_PAGE:
            previous_page = requested_page - 1
        else:
            previous_page = None

        if requested_page < last_page:
            next_page = requested_page + 1
        else:
            next_page = None

        return page_count, previous_page, next_page, last_page

    @classmethod
    def _make_response(cls, endpoint, res, q, page, page_size, sort, obs):
        total = res.get("hits", {}).get("total", {}).get('value', 0)

        page_count, previous_page, next_page, last_page = cls._calc_pagination(total, page_size, page)

        # build the response object
        result = {
            "total": total,
            "page": page,
            "pageSize": page_size,
            "timestamp": dates.now_str_with_microseconds(),
            "query": q,
            "results": obs
        }

        if previous_page is not None:
            result["prev"] = app.config['BASE_URL'] + url_for(app.config['API_CURRENT_BLUEPRINT_NAME'] + '.' + endpoint, search_query=q, page=previous_page, pageSize=page_size, sort=sort)

        if next_page is not None:
            result["next"] = app.config['BASE_URL'] + url_for(app.config['API_CURRENT_BLUEPRINT_NAME'] + '.' + endpoint, search_query=q, page=next_page, pageSize=page_size, sort=sort)

        if last_page is not None:
            result["last"] = app.config['BASE_URL'] + url_for(app.config['API_CURRENT_BLUEPRINT_NAME'] + '.' + endpoint, search_query=q, page=last_page, pageSize=page_size, sort=sort)

        if sort is not None:
            result["sort"] = sort

        return SearchResult(result)

    @classmethod
    def search(cls, index_type, account, q, page, page_size, sort=None):
        if index_type not in ['article', 'journal', 'application']:
            raise DiscoveryException("There was an error executing your query for {0}. Unknown type.)".format(index_type))

        if index_type == 'article':
            endpoint = 'search_articles'
            klass = models.Article  # ~~->Article:Model~~
        elif index_type == 'journal':
            endpoint = 'search_journals'
            klass = models.Journal  # ~~->Journal:Model~~
        else:
            endpoint = 'search_applications'
            klass = models.Suggestion   #~~->Application:Model~~

        raw_query, page, page_size = cls._make_query(q, page, page_size, sort, index_type, False)

        # execute the query against the articles
        # ~~->Query:Service~~
        query_service = DOAJ.queryService()
        try:
            res = query_service.search('api_query', index_type, raw_query, account, None)
        except Exception as e:
            magic = uuid.uuid1()
            msg = e.error if hasattr(e, "error") else e.message if hasattr(e, "message") else str(e)
            app.logger.error(u"Error executing discovery query search for {i}: {x} (ref: {y})".format(i=index_type, x=msg, y=magic))
            raise DiscoveryException("There was an error executing your query (ref: {y})".format(y=magic))

        if index_type == "article":
            for hit in res.get("hits", {}).get("hits", []):
                _present_legacy_affiliations(hit.get("_source", {}))
        obs = klass.handle_es_raw_response(res, wrap=True)
        return cls._make_response(endpoint, res, q, page, page_size, sort, obs)

    @classmethod
    def scroll(cls, index_type, account, q, page_size, sort=None, scan=False):
        if index_type not in ['article', 'journal', 'application']:
            raise DiscoveryException("There was an error executing your query for {0}. Unknown type.)".format(index_type))

        page = 1  # Not used in scroll
        raw_query, page, page_size = cls._make_query(q, page, page_size, sort, index_type, True)

        # execute the query against the articles
        query_service = DOAJ.queryService()
        for result in query_service.scroll('api_query', index_type, raw_query, account, page_size, scan=scan):
            if index_type == "article":
                _present_legacy_affiliations(result)
            yield result


class SearchQuery(object):
    """
    ~~->Search:Query~~
    ~~Search:Query->Elasticsearch:Technology~~
    """
    def __init__(self, qs, fro, psize, sortby=None, sortdir=None):
        self.qs = qs
        self.fro = fro
        self.psize = psize
        self.sortby = sortby
        self.sortdir = sortdir if sortdir is not None else "asc"

    def query(self):
        q = {
            "track_total_hits" : True,
            "from": self.fro,
            "size": self.psize
        }
        if self.qs is not None:
            q["query"] = {
                "query_string": {
                    "query": self.qs,
                    "default_operator": "AND"
                }
            }
        else:
            q["query"] = {"match_all": {}}

        if self.sortby is not None:
            q["sort"] = [{self.sortby: {"order": self.sortdir, "mode": "min"}}]

        return q
