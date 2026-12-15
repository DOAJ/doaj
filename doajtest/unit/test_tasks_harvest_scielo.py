from datetime import timedelta
from copy import deepcopy
from unittest.mock import Mock, patch

from doajtest.fixtures import AccountFixtureFactory, JournalFixtureFactory
from doajtest.helpers import DoajTestCase, with_es
from portality import models
from portality.background import BackgroundApi
from portality.bll.services.article import ArticleService
from portality.core import app
from portality.lib import dates
from portality.lib.thread_utils import wait_until
from portality.tasks.harvester import HarvesterBackgroundTask
from portality.tasks.harvester_helpers.workflow import HarvesterWorkflow
from portality.tasks.harvester_helpers.scielo.scielo_harvester import SciELOHarvester, SciELOException

# trimmed from a real ArticleMeta response, with the ISSNs of the journal fixture
RECORD = {
    "processing_date": "2026-11-03",
    "publication_date": "2026-04",
    "fulltexts": {
        "pdf": {"en": "http://www.scielo.br/pdf/a-en.pdf"},
        "html": {"pt": "http://www.scielo.br/a-pt", "en": "http://www.scielo.br/a-en"}
    },
    "title": {
        "v100": [{"_": "My Journal"}],
        "v435": [{"t": "PRINT", "_": "1234-5678"}, {"t": "ONLIN", "_": "9876-5432"}]
    },
    "article": {
        "v40": [{"_": "pt"}],
        "v12": [{"_": "Título", "l": "pt"}, {"_": "SciELO Test Article", "l": "en"}],
        "v83": [{"_": "", "a": "Resumo", "l": "pt"}, {"_": "", "a": "Abstract", "l": "en"}],
        "v237": [{"_": "10.1590/scielo-test"}],
        "v31": [{"_": "42"}],
        "v14": [{"_": "", "e": "e00263225"}],
        "v10": [{"n": "Ana", "s": "Silva", "_": "", "1": "aff1 aff2", "k": "0000-0002-1385-795x"}],
        "v70": [{"i": "aff1", "_": "University A"}, {"i": "aff2", "_": "University B"}],
        "v85": [{"k": "Saúde", "l": "pt", "_": ""}, {"k": "Health", "l": "en", "_": ""},
                {"k": "Ageing", "l": "en", "_": ""}, {"i": "1", "d": "nd", "_": ""}]
    }
}


def response(records, total=None):
    resp = Mock(status_code=200)
    resp.json.return_value = {"meta": {"total": len(records) if total is None else total}, "objects": records}
    return resp


class TestSciELOHarvester(DoajTestCase):

    def test_01_crosswalk(self):
        article = SciELOHarvester().crosswalk(RECORD)
        article.is_api_valid()
        bj = article.data["bibjson"]
        assert bj["title"] == "SciELO Test Article"
        assert bj["abstract"] == "Abstract"
        assert bj["year"] == "2026"
        assert bj["month"] == "4"
        assert bj["journal"] == {"title": "My Journal", "volume": "42", "start_page": "e00263225", "language": ["pt"]}
        assert bj["author"] == [{"name": "Ana Silva", "affiliation": "University A; University B",
                                 "orcid_id": "https://orcid.org/0000-0002-1385-795X"}]
        assert bj["keywords"] == ["Health", "Ageing"]
        assert bj["link"] == [{"type": "fulltext", "url": "http://www.scielo.br/a-en"}]
        assert article.get_identifier("pissn") == "1234-5678"
        assert article.get_identifier("eissn") == "9876-5432"
        assert article.get_identifier("doi") == "10.1590/scielo-test"

    def test_02_language_fallback(self):
        record = deepcopy(RECORD)
        record["article"]["v12"] = [{"_": "Título en español", "l": "es"}, {"_": "Título", "l": "pt"}]
        record["article"]["v83"] = [{"a": "Resumen", "l": "es"}]
        record["fulltexts"] = {"pdf": {"pt": "http://www.scielo.br/a.pdf"}}
        bj = SciELOHarvester().crosswalk(record).data["bibjson"]
        assert bj["title"] == "Título"      # original language
        assert bj["abstract"] == "Resumen"  # all there is
        assert bj["link"][0]["url"] == "http://www.scielo.br/a.pdf"

    def test_06_html_entities_are_decoded(self):
        record = deepcopy(RECORD)
        record["article"]["v12"] = [{"_": "SYHDA &#8211; Hydrology", "l": "en"}]
        record["article"]["v83"] = [{"a": "Earth&#8217;s O&amp;M", "l": "en"}]
        record["article"]["v10"] = [{"n": "Ricardo", "s": "Dal&#8217;Agnol", "1": "aff1"}]
        record["article"]["v70"] = [{"i": "aff1", "_": "Centro &#8220;Celso&#8221;"}]
        record["article"]["v85"] = [{"k": "d&#8217;água", "l": "en"}]
        bj = SciELOHarvester().crosswalk(record).data["bibjson"]
        assert bj["title"] == "SYHDA – Hydrology"
        assert bj["abstract"] == "Earth’s O&M"
        assert bj["author"] == [{"name": "Ricardo Dal’Agnol", "affiliation": "Centro “Celso”"}]
        assert bj["keywords"] == ["d’água"]

    def test_07_doi_prefix_is_stripped(self):
        record = deepcopy(RECORD)
        record["article"]["v237"] = [{"_": "DOI: 10.4322/actalb.02203004"}]
        article = SciELOHarvester().crosswalk(record)
        article.is_api_valid()
        assert article.get_identifier("doi") == "10.4322/actalb.02203004"

    def test_08_html_tags_are_removed(self):
        record = deepcopy(RECORD)
        record["article"]["v12"] = [{"_": 'E. coli <FONT FACE=Symbol>a</FONT>-hemolysin <i>in vitro</i>', "l": "en"}]
        record["article"]["v83"] = [{"a": '0.2 <FONT FACE="Symbol">m</font>m, <font face=symbol><i>b</i></font>,<br>'
                                          '<a HREF="mailto:a@b.c">mail</a> H<sub>2</sub>O', "l": "en"}]
        bj = SciELOHarvester().crosswalk(record).data["bibjson"]
        assert bj["title"] == "E. coli α-hemolysin in vitro"
        assert bj["abstract"] == "0.2 μm, β, mail H2O"

        # things that look a bit like tags, but are the author's text
        for text in ("p < 0.05 and q > 1", "if a<b and c>d", "O&M", "10<x<20", "the <b> allele".replace("<b>", "&lt;b&gt;")):
            record["article"]["v12"] = [{"_": text, "l": "en"}]
            assert SciELOHarvester().crosswalk(record).data["bibjson"]["title"] == text.replace("&lt;", "<").replace("&gt;", ">")

    def test_09_pages_split_across_entries(self):
        record = dict(RECORD, article=dict(RECORD["article"], v14=[{"f": "10"}, {"l": "12"}]))
        journal = SciELOHarvester().crosswalk(record).data["bibjson"]["journal"]
        assert (journal["start_page"], journal["end_page"]) == ("10", "12")

        record["article"]["v14"] = None
        assert "start_page" not in SciELOHarvester().crosswalk(record).data["bibjson"]["journal"]

    def test_05_bad_author_data_is_dropped(self):
        record = deepcopy(RECORD)
        record["article"]["v10"] = [{"n": "Ana", "s": "Silva", "k": "not-an-orcid", "1": "missing"}]
        record["article"]["v85"] = [{"k": "Saúde", "l": "pt"}]
        article = SciELOHarvester().crosswalk(record)
        article.is_api_valid()
        assert article.data["bibjson"]["author"] == [{"name": "Ana Silva"}]
        assert article.data["bibjson"]["keywords"] == ["Saúde"]

    @patch('portality.tasks.harvester_helpers.workflow.Report')
    @patch('portality.tasks.harvester_helpers.workflow.ArticlesCrudApi.create')
    def test_10_incomplete_record_is_skipped_by_the_workflow(self, mock_create, mock_report):
        record = deepcopy(RECORD)
        del record["article"]["v12"]    # no title

        # the crosswalk doesn't raise, so the harvest of the ISSN carries on ...
        article = SciELOHarvester().crosswalk(record)

        # ... and the workflow skips the record and reports it, without sending it to DOAJ
        assert HarvesterWorkflow().process_article("acc", article) is False
        assert mock_report.record_error.called
        assert not mock_create.called

    @patch('portality.tasks.harvester_helpers.scielo.scielo_harvester.time.sleep')
    @patch('portality.lib.httputil.requests.get')
    def test_03_paging(self, mock_get, mock_sleep):
        later = deepcopy(RECORD)
        later["processing_date"] = "2026-11-04"
        later["article"]["v237"] = [{"_": "10.1590/scielo-test-2"}]
        mock_get.side_effect = [response([RECORD], total=101), response([later], total=101)]

        results = list(SciELOHarvester().iterate("1234-5678", "2026-11-01T00:00:00Z", "2026-11-30T00:00:00Z"))

        assert [d for a, d in results] == ["2026-11-03", "2026-11-04"]
        assert mock_get.call_count == 2
        params = mock_get.call_args.kwargs["params"]
        assert (params["from"], params["until"], params["offset"]) == ("2026-11-01", "2026-11-30", 100)
        assert mock_get.call_args.kwargs["timeout"] == app.config["SCIELO_HTTP_TIMEOUT"]

    @patch('portality.lib.httputil.requests.get')
    def test_11_collection_setting(self, mock_get):
        def record(collection, doi):
            r = deepcopy(RECORD)
            r["collection"] = collection
            r["article"]["v237"] = [{"_": doi}]
            return r

        mock_get.return_value = response([record("scl", "10.1/a"), record("spa", "10.1/b"), record("mex", "10.1/c")])

        def run(setting):
            old = app.config["SCIELO_COLLECTION"]
            app.config["SCIELO_COLLECTION"] = setting
            try:
                n = len(list(SciELOHarvester().iterate("1234-5678", "2026-11-01")))
            finally:
                app.config["SCIELO_COLLECTION"] = old
            return n, mock_get.call_args.kwargs["params"]["collection"]

        assert run(None) == (3, None)
        assert run("scl") == (1, "scl")     # a single collection is also sent to the API
        assert run(["scl"]) == (1, "scl")
        assert run(["scl", "spa"]) == (2, None)     # several are only filtered here

    @patch('portality.lib.httputil.requests.get')
    def test_04_failures(self, mock_get):
        mock_get.return_value = Mock(status_code=500)
        with self.assertRaises(SciELOException):
            list(SciELOHarvester().iterate("1234-5678", "2026-11-01"))
        assert mock_get.call_count == 1


class TestSciELOHarvestTask(DoajTestCase):

    def setUp(self):
        super(TestSciELOHarvestTask, self).setUp()
        self.publisher = models.Account(**AccountFixtureFactory.make_publisher_source())
        self.journal = models.Journal(**JournalFixtureFactory.make_journal_source(True))
        self.publisher.add_journal(self.journal.id)
        self.publisher.save()
        self.journal.save(blocking=True)
        self.old = {k: app.config.get(k) for k in ("HARVEST_ACCOUNTS", "HARVEST_ACCOUNT_SOURCES", "INITIAL_HARVEST_DATE")}

    def tearDown(self):
        super(TestSciELOHarvestTask, self).tearDown()
        app.config.update(self.old)

    @with_es(indices=[models.Article.__type__, models.Journal.__type__],
             warm_mappings=[models.Article.__type__])
    @patch('portality.tasks.harvester_helpers.epmc.client.EuropePMC.query')
    @patch('portality.lib.httputil.requests.get')
    def test_01_scielo_account_only_queries_scielo(self, mock_get, mock_epmc):
        app.config['HARVEST_ACCOUNTS'] = [self.publisher.id]
        app.config['HARVEST_ACCOUNT_SOURCES'] = {self.publisher.id: ["scielo"]}
        mock_get.return_value = response([RECORD])

        job = HarvesterBackgroundTask.prepare("testuser")
        BackgroundApi.execute(HarvesterBackgroundTask(job))

        wait_until(lambda: len(list(self.journal.all_articles())) > 0)
        assert [a.bibjson().title for a in self.journal.all_articles()] == ["SciELO Test Article"]
        assert not mock_epmc.called
        # SciELO has its own start date
        assert mock_get.call_args.kwargs["params"]["from"] == "1998-01-01"
        state = models.HarvestState.find_by_issn(self.publisher.id, "1234-5678")
        assert state.get_last_harvest("scielo") == "2026-11-03T00:00:00Z"
        assert state.get_last_harvest("epmc") is None

    @with_es(indices=[models.Article.__type__, models.Journal.__type__],
             warm_mappings=[models.Article.__type__])
    @patch('portality.tasks.harvester_helpers.epmc.client.EuropePMC.query')
    @patch('portality.lib.httputil.requests.get')
    def test_04_account_can_be_harvested_from_both_sources(self, mock_get, mock_epmc):
        app.config['HARVEST_ACCOUNTS'] = [self.publisher.id]
        app.config['HARVEST_ACCOUNT_SOURCES'] = {self.publisher.id: ["epmc", "scielo"]}
        # EPMC is queried a day at a time, so keep its range short
        app.config['INITIAL_HARVEST_DATE'] = dates.format(dates.now() - timedelta(days=2))
        mock_get.return_value = response([RECORD])
        mock_epmc.return_value = ([], None)

        job = HarvesterBackgroundTask.prepare("testuser")
        BackgroundApi.execute(HarvesterBackgroundTask(job))

        wait_until(lambda: len(list(self.journal.all_articles())) > 0)
        assert mock_epmc.called
        assert mock_get.called
        state = models.HarvestState.find_by_issn(self.publisher.id, "1234-5678")
        assert state.get_last_harvest("scielo") == "2026-11-03T00:00:00Z"

    @patch('portality.lib.httputil.requests.get')
    def test_03_only_issns_doaj_has_are_sent(self, mock_get):
        mock_get.return_value = response([RECORD])

        def sent(pissn, eissn, queried):
            bj = self.journal.bibjson()
            del bj.pissn, bj.eissn
            if pissn:
                bj.pissn = pissn
            if eissn:
                bj.eissn = eissn
            self.journal.save(blocking=True)
            article = next(SciELOHarvester().iterate(queried, "2026-11-01"))[0]
            ids = {i["type"]: i["id"] for i in article.data["bibjson"]["identifier"] if i["type"] != "doi"}
            # the check DOAJ makes on upload
            identifiers = {"identifier": article.data["bibjson"]["identifier"]}
            ArticleService.match_journal_with_validation(models.ArticleBibJSON(identifiers))
            return ids

        # RECORD has print 1234-5678 and online 9876-5432
        assert sent("1234-5678", "9876-5432", "1234-5678") == {"pissn": "1234-5678", "eissn": "9876-5432"}
        assert sent("1234-5678", None, "1234-5678") == {"pissn": "1234-5678"}
        assert sent(None, "9876-5432", "9876-5432") == {"eissn": "9876-5432"}
        assert sent("1234-5678", "1111-2222", "1234-5678") == {"pissn": "1234-5678"}
        # DOAJ has it as the other type
        assert sent(None, "1234-5678", "1234-5678") == {"eissn": "1234-5678"}
        # SciELO doesn't mention DOAJ's ISSN at all: use the one we asked for
        assert sent("1111-2222", None, "1111-2222") == {"pissn": "1111-2222"}

    @with_es(indices=[models.Article.__type__, models.Journal.__type__],
             warm_mappings=[models.Article.__type__])
    @patch('portality.tasks.harvester_helpers.epmc.client.EuropePMC.query')
    @patch('portality.lib.httputil.requests.get')
    def test_05_article_in_two_collections_is_saved_once(self, mock_get, mock_epmc):
        app.config['HARVEST_ACCOUNTS'] = [self.publisher.id]
        app.config['HARVEST_ACCOUNT_SOURCES'] = {self.publisher.id: ["scielo"]}
        scl = dict(RECORD, code="S1234-56782026000100001", collection="scl")
        spa = dict(scl, code="S1234-56782026000500001", collection="spa", processing_date="2026-11-10")   # same DOI, different code

        # the same article listed twice in one run is only produced once
        mock_get.return_value = response([scl, spa])
        assert len(list(SciELOHarvester().iterate("1234-5678", "2026-11-01"))) == 1
        # no collection is sent unless one is configured
        assert mock_get.call_args.kwargs["params"]["collection"] is None

        # and a copy turning up in a later run does not create a second article
        for record in (scl, spa):
            mock_get.return_value = response([record])
            job = HarvesterBackgroundTask.prepare("testuser")
            BackgroundApi.execute(HarvesterBackgroundTask(job))
            wait_until(lambda: len(list(self.journal.all_articles())) > 0)
        assert len(list(self.journal.all_articles())) == 1

    @patch('portality.tasks.harvester_helpers.workflow.HarvesterWorkflow.process_account')
    def test_02_failed_account_does_not_stop_the_others(self, mock_process):
        app.config['HARVEST_ACCOUNTS'] = ["broken", "fine"]
        mock_process.side_effect = [SciELOException("down"), None]

        job = HarvesterBackgroundTask.prepare("testuser")
        BackgroundApi.execute(HarvesterBackgroundTask(job))

        assert [c.args[0] for c in mock_process.call_args_list] == ["broken", "fine"]
        assert job.status == "error"
