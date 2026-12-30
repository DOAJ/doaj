from flask import url_for

from doajtest.testdrive.factory import TestDrive
from doajtest.fixtures.article import ArticleFixtureFactory
from portality import constants
from portality import models
from portality.core import app
from portality.models.article import ArticleQuery

# The ISSNs used by the "identifiers.xml" test resources for DOAJ, Crossref 4.4.2 and Crossref 5.3.1 XML
# (and by most of the other XML upload test resources)
PISSN = "1111-1111"
EISSN = "2222-2222"

# one of each supported identifier type, plus a named "other" one (see constants.ALLOWED_ARTICLE_MODEL_IDENT_TYPES)
IDENTIFIERS = [
    ("handle", "20.500.12345/testdrive-1"),
    ("handle", "20.500.12345/testdrive-2"),
    ("ark", "ark:/12345/testdrive"),
    ("urn", "urn:nbn:de:1234-testdrive"),
    ("dor", "20.1001.1.12345678.2024.1.1.1.1"),
    ("purl", "https://purl.org/doaj/testdrive"),
    ("local id", "LOCAL-TESTDRIVE-1"),
]
ELOCATION = "e1001"


class ArticleIdentifiers(TestDrive):
    # ~~ArticleIdentifiers:TestDrive -> ArticleIdentifiers:Feature~~

    def setup(self) -> dict:
        # The XML test resources have fixed ISSNs, so make sure nothing else in the index holds them,
        # otherwise the uploads will not be attributed to the testdrive publisher
        self.eliminate_existing([PISSN, EISSN])

        publisher, ppw = self.publisher_account()
        admin, apw = self.admin_account()

        journal = self.journal_with_issns(publisher)

        # pre-seeded articles, so display/edit/OAI-PMH/API can be tested without first entering or uploading anything.
        # DOIs and fulltext URLs differ from the XML test resources, so uploading those still creates new articles
        with_ids = self.article(journal, f"Testdrive Identifiers {self.run_seed}",
                                "10.1234/td-ids-" + self.run_seed, identifiers=IDENTIFIERS, elocation=ELOCATION)
        no_ids = self.article(journal, f"Testdrive No Identifiers {self.run_seed}",
                              "10.1234/td-noids-" + self.run_seed)

        base_url = app.config.get("BASE_URL")
        return {
            "publisher": {
                "username": publisher.id,
                "password": ppw,
                "api_key": publisher.api_key
            },
            "admin": {
                "username": admin.id,
                "password": apw
            },
            "journal": {
                "id": journal.id,
                "pissn": PISSN,
                "eissn": EISSN,
                "toc": base_url + url_for("doaj.toc", identifier=EISSN)
            },
            "publisher_area": {
                "metadata_form": base_url + url_for("publisher.metadata"),
                "upload_xml": base_url + url_for("publisher.upload_file")
            },
            "article_with_identifiers": self._article_links(base_url, with_ids, full=True),
            "article_without_identifiers": self._article_links(base_url, no_ids),
            "non_renderable": {
                "accounts": [publisher.id, admin.id],
                "journals": [journal.id],
                "articles": [with_ids.id, no_ids.id]
            }
        }

    def teardown(self, params) -> dict:
        for acc_id in params["non_renderable"]["accounts"]:
            models.Account.remove_by_id(acc_id)
        for jid in params["non_renderable"]["journals"]:
            models.Journal.remove_by_id(jid)
        for aid in params["non_renderable"]["articles"]:
            models.Article.remove_by_id(aid)
        # make the removals visible before deleting by query, otherwise ES reports version conflicts
        models.Article.refresh()
        # also remove any articles created during testing, via the XML upload or the metadata form
        self.delete_articles_by_issns([PISSN, EISSN])
        return self.SUCCESS

    @staticmethod
    def _article_links(base_url, article, full=False):
        links = {
            "id": article.id,
            "title": article.bibjson().title,
            "public_page": base_url + url_for("doaj.article_page", identifier=article.id),
            "admin_edit": base_url + url_for("admin.article_page", article_id=article.id),
        }
        if full:
            oai_identifier = "oai:doaj.org/article:" + article.id
            links["api"] = base_url + url_for("api.retrieve_article", article_id=article.id)
            links["oai_dc"] = base_url + url_for("oaipmh.oaipmh", specified="article", verb="GetRecord",
                                                 metadataPrefix="oai_dc", identifier=oai_identifier)
        return links

    @classmethod
    def eliminate_existing(cls, issns):
        for issn in issns:
            for j in models.Journal.find_by_issn(issn):
                j.delete()
        cls.delete_articles_by_issns(issns)

    @staticmethod
    def delete_articles_by_issns(issns):
        # Tombstoning needs the article's owning journal, which by now has been removed (or never existed, for
        # leftovers from an earlier run), so delete without tombstones; they are of no use for testdrive data anyway
        q = ArticleQuery(issns=issns)
        models.Article.delete_selected(query=q.query(), snapshot=False, tombstone=False)

    def admin_account(self):
        un = self.create_random_str()
        pw = self.create_random_str()
        acc = models.Account.make_account(un + "@example.com", un, "Admin " + un, [constants.ROLE_ADMIN])
        acc.set_password(pw)
        acc.save()
        return acc, pw

    def journal_with_issns(self, owner):
        journal = self.journals_in_doaj(owner, n=1, save=False)[0]
        journal.bibjson().pissn = PISSN
        journal.bibjson().eissn = EISSN
        journal.save(blocking=True)
        return journal

    def article(self, journal, title, doi, identifiers=None, elocation=None):
        source = ArticleFixtureFactory.make_article_source(eissn=EISSN, pissn=PISSN, with_id=False, in_doaj=True,
                                                           doi=doi,
                                                           fulltext="https://example.com/testdrive/" + doi)
        a = models.Article(**source)
        a.set_id(a.makeid())
        bj = a.bibjson()
        bj.title = title
        for idtype, value in identifiers or []:
            bj.add_other_identifier(idtype, value)
        if elocation is not None:
            bj.elocation = elocation
        a.save()
        return a
