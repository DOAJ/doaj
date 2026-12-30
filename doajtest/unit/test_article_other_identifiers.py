from lxml import etree
from werkzeug.datastructures import MultiDict

from doajtest.fixtures import AccountFixtureFactory, ArticleFixtureFactory
from doajtest.helpers import DoajTestCase
from portality import models
from portality.crosswalks.article_crossref_xml import CrossrefXWalk442, CrossrefXWalk531
from portality.crosswalks.article_form import ArticleFormXWalk
from portality.forms.article_forms import ArticleForm, ArticleFormFactory, OtherIdentifierForm

CROSSREF_531_NS = "http://www.crossref.org/schema/5.3.1"


def _publisher_item_record(ns, items_xml):
    xml = '<journal_article xmlns="{ns}"><publisher_item>{items}</publisher_item></journal_article>'
    return etree.fromstring(xml.format(ns=ns, items=items_xml))


def _form_data(rows, **extra):
    data = MultiDict({"title": "An article", "fulltext": "https://example.com/a"})
    for i, (id_types, typ, val) in enumerate(rows):
        data["other_identifiers-{}-id_types".format(i)] = id_types
        data["other_identifiers-{}-type".format(i)] = typ
        data["other_identifiers-{}-id".format(i)] = val
    data.update(extra)
    return data


class TestBibjsonOtherIdentifiers(DoajTestCase):

    def test_add_other_identifier_keeps_existing_of_same_type(self):
        bj = models.Article().bibjson()
        bj.add_identifier(bj.DOI, "10.1234/abc")
        bj.add_other_identifier("handle", "123/one")
        bj.add_other_identifier("handle", "123/two")
        bj.add_other_identifier("handle", "123/two")  # exact duplicate ignored

        assert bj.get_identifiers("handle") == ["123/one", "123/two"]
        assert len([i for i in bj.get_identifiers() if i["type"] == "handle"]) == 2
        assert bj.get_one_identifier(bj.DOI) == "10.1234/abc"

    def test_elocation_property(self):
        bj = models.Article().bibjson()
        assert bj.elocation is None
        bj.elocation = "e123"
        assert bj.elocation == "e123"

    def test_unknown_type_stored_as_other(self):
        bj = models.Article().bibjson()
        bj.add_other_identifier("My-Scheme", "abc")
        bj.add_other_identifier("other", "def")
        bj.add_other_identifier("", "ghi")
        assert bj.other_identifiers == [{"type": "other", "other_name": "my-scheme", "id": "abc"},
                                        {"type": "other", "id": "def"},
                                        {"type": "other", "id": "ghi"}]
        # the identifier struct must accept everything the model can now hold
        models.Article(**{"bibjson": bj.data})

    def test_other_identifiers_excludes_named(self):
        bj = models.Article().bibjson()
        bj.add_identifier(bj.DOI, "10.1234/abc")
        bj.add_identifier(bj.E_ISSN, "1234-5678")
        bj.add_identifier(bj.ELOCATION, "e1")
        bj.add_other_identifier("ark", "ark:/12345/x")
        assert bj.other_identifiers == [{"type": "ark", "id": "ark:/12345/x"}]


class TestCrossrefExtractIdentifiers(DoajTestCase):

    def _extract(self, xwalk_class, ns, items_xml, doi=None):
        bj = models.Article().bibjson()
        if doi:
            bj.add_identifier(bj.DOI, doi)
        xwalk_class().extract_identifiers(_publisher_item_record(ns, items_xml), None, bj)
        return bj

    def test_item_number_and_identifier(self):
        bj = self._extract(CrossrefXWalk531, CROSSREF_531_NS,
                           '<item_number item_number_type="article_number">ABC-123</item_number>'
                           '<identifier id_type="handle">123/AbC</identifier>'
                           '<identifier id_type="handle">123/def</identifier>')
        assert {"type": "other", "other_name": "article_number", "id": "ABC-123"} in bj.other_identifiers
        # case is preserved and both handles are kept
        assert bj.get_identifiers("handle") == ["123/AbC", "123/def"]

    def test_elocation_types(self):
        for typ in ["eLocator", "e-location", "ELOCATION"]:
            bj = self._extract(CrossrefXWalk531, CROSSREF_531_NS,
                               '<item_number item_number_type="{}">e123</item_number>'.format(typ))
            assert bj.get_one_identifier(bj.ELOCATION) == "e123", typ

    def test_untyped_and_empty(self):
        bj = self._extract(CrossrefXWalk531, CROSSREF_531_NS,
                           '<item_number>42</item_number><identifier id_type="ark"> </identifier>')
        assert bj.get_identifiers("other") == ["42"]
        assert bj.get_identifiers("ark") == []

    def test_does_not_overwrite_doi(self):
        bj = self._extract(CrossrefXWalk531, CROSSREF_531_NS,
                           '<identifier id_type="doi">10.9999/other</identifier>', doi="10.1234/main")
        assert bj.get_identifiers(bj.DOI) == ["10.1234/main"]

    def test_442(self):
        bj = self._extract(CrossrefXWalk442, "http://www.crossref.org/schema/4.4.2",
                           '<identifier id_type="pii">S0000</identifier>')
        assert bj.other_identifiers == [{"type": "other", "other_name": "pii", "id": "S0000"}]


class TestArticleFormOtherIdentifiers(DoajTestCase):

    def test_choices_exclude_doi(self):
        values = [c[0] for c in OtherIdentifierForm.choices]
        assert "doi" not in values
        assert "handle" in values and "other" in values

    def test_form2obj(self):
        with self.app_test.test_request_context():
            form = ArticleForm(formdata=_form_data([
                ("handle", "handle", "123/one"),
                ("handle", "", "123/two"),          # no JS: dropdown only, type field empty
                ("other", "My-Scheme", "xyz"),       # free-text type
                ("doi", "doi", "10.9/should-not"),   # reserved: must not overwrite the DOI field
                ("", "", ""),                        # blank row ignored
            ], doi="10.1234/main"))
            article = ArticleFormXWalk.form2obj(form, add_journal_info=False)

        bj = article.bibjson()
        assert bj.get_identifiers("handle") == ["123/one", "123/two"]
        assert {"type": "other", "other_name": "my-scheme", "id": "xyz"} in bj.other_identifiers
        assert len(bj.other_identifiers) == 3
        assert bj.get_identifiers(bj.DOI) == ["10.1234/main"]

    def test_obj2form_round_trip(self):
        article = models.Article(**ArticleFixtureFactory.make_article_source())
        bj = article.bibjson()
        bj.add_other_identifier("handle", "123/one")
        bj.add_other_identifier("handle", "123/two")
        bj.add_other_identifier("my-scheme", "xyz")

        with self.app_test.test_request_context():
            form = ArticleForm()
            ArticleFormXWalk.obj2form(form, article)
            rows = [(e.form.id_types.data, e.form.type.data, e.form.id.data) for e in form.other_identifiers]
            assert rows == [("handle", "handle", "123/one"),
                            ("handle", "handle", "123/two"),
                            ("other", "my-scheme", "xyz")]

            # re-submitting the rendered form keeps the identifiers
            resubmitted = ArticleForm(formdata=_form_data(rows))
            bj2 = ArticleFormXWalk.form2obj(resubmitted, add_journal_info=False).bibjson()
            assert bj2.other_identifiers == bj.other_identifiers


class TestMetadataFormValidateOtherIdentifiers(DoajTestCase):

    def _context(self, rows, **extra):
        user = models.Account(**AccountFixtureFactory.make_publisher_source())
        return ArticleFormFactory.get_from_context(role="publisher", user=user, form_data=_form_data(rows, **extra))

    def test_valid_rows(self):
        with self.app_test.test_request_context():
            fc = self._context([("handle", "", "123/one"), ("other", "my-scheme", "x"), ("", "", "")])
            assert fc._validate_other_identifiers() is True

    def test_invalid_rows(self):
        for rows in [[("handle", "", "")],        # type but no value
                     [("", "", "123/one")],        # value but no type
                     [("other", "", "123/one")],   # other selected, type left blank
                     [("other", "eissn", "1234-5678")],
                     [("other", "e-location", "e1")]]:
            with self.app_test.test_request_context():
                fc = self._context(rows)
                assert fc._validate_other_identifiers() is False, rows
                assert fc.validate() is False, rows
                assert fc.other_identifier_error is True, rows

    def test_remove_identifier_without_js(self):
        rows = [("handle", "handle", "123/one"), ("ark", "ark", "ark:/1/x")]
        with self.app_test.test_request_context():
            fc = self._context(rows)
            fc._check_for_other_identifier_errors(remove_other_identifiers="0")
            assert [e.form.id.data for e in fc.form.other_identifiers] == ["ark:/1/x"]


class TestApiOutgoingOtherIdentifiers(DoajTestCase):

    def test_outgoing_article_hides_new_identifier_types(self):
        from portality.api.current.data_objects.article import OutgoingArticleDO
        article = models.Article(**ArticleFixtureFactory.make_article_source())
        article.bibjson().add_other_identifier("handle", "123/one")
        article.bibjson().add_other_identifier("my-scheme", "xyz")

        out = OutgoingArticleDO.from_model(article).data
        types = {i["type"] for i in out["bibjson"]["identifier"]}
        assert types <= {"doi", "pissn", "eissn"}
        assert "doi" in types


class TestIdentifierFormats(DoajTestCase):

    def test_valid_and_invalid_formats(self):
        from portality import regex
        valid = [("handle", "20.500.12345/678"), ("handle", "https://hdl.handle.net/1234/abc"), ("handle", "hdl:1234/x"),
                 ("ark", "ark:/12345/abc"), ("ark", "ark:12345/abc"), ("ark", "https://n2t.net/ark:/12345/x9"),
                 ("urn", "urn:nbn:de:1234-5678"), ("urn", "URN:ISBN:0451450523"),
                 ("purl", "https://purl.org/example/thing"),
                 ("dor", "anything goes"), ("other", "anything goes")]
        invalid = [("handle", "abc/123"), ("handle", "12345"), ("ark", "ark:/12/x"), ("ark", "12345/abc"),
                   ("urn", "urn:x"), ("urn", "nbn:de:1234"), ("purl", "purl.org/example"), ("purl", "ftp://x.org/a")]
        for idtype, value in valid:
            assert regex.is_valid_article_identifier(idtype, value), (idtype, value)
        for idtype, value in invalid:
            assert not regex.is_valid_article_identifier(idtype, value), (idtype, value)

    def test_service_rejects_malformed_identifier(self):
        from portality.bll import DOAJ
        from portality.bll.exceptions import ArticleNotAcceptable
        svc = DOAJ.articleService()

        bj = models.Article().bibjson()
        bj.add_other_identifier("handle", "20.500.12345/678")
        bj.add_other_identifier("my-scheme", "whatever")
        svc._validate_other_identifiers(bj)  # no exception

        bj.add_other_identifier("ark", "not-an-ark")
        with self.assertRaises(ArticleNotAcceptable) as cm:
            svc._validate_other_identifiers(bj)
        assert "ARK" in cm.exception.message and "not-an-ark" in cm.exception.message

    def test_form_row_format_error(self):
        user = models.Account(**AccountFixtureFactory.make_publisher_source())
        with self.app_test.test_request_context():
            fc = ArticleFormFactory.get_from_context(role="publisher", user=user,
                                                     form_data=_form_data([("handle", "", "not-a-handle"),
                                                                           ("dor", "", "free text is fine")]))
            assert fc.validate() is False
            assert "id" in fc.form.other_identifiers[0].errors
            assert not fc.form.other_identifiers[1].errors


class TestDoajXmlIdentifiers(DoajTestCase):

    RECORD = """<?xml version="1.0" encoding="UTF-8"?>
<records><record>
  <journalTitle>Botanical Magazine</journalTitle>
  <eissn>1749-7234</eissn>
  <publicationDate>2002-09-30</publicationDate>
  <endPage>1235</endPage>
  {elocation}
  <doi>10.1234/abc</doi>
  {identifiers}
  <title>Roses and Lilies</title>
  <fullTextUrl>https://example.com/roses</fullTextUrl>
</record></records>"""

    def _crosswalk(self, elocation="", identifiers=""):
        import io
        from portality.crosswalks.article_doaj_xml import DOAJXWalk
        xml = self.RECORD.format(elocation=elocation, identifiers=identifiers).encode("utf-8")
        return DOAJXWalk().crosswalk_file(io.BytesIO(xml), add_journal_info=False)

    def test_without_new_elements_still_valid(self):
        articles = self._crosswalk()
        assert articles[0].bibjson().other_identifiers == []

    def test_identifiers_and_elocation(self):
        articles = self._crosswalk(
            elocation="<eLocationId>e1234</eLocationId>",
            identifiers='<identifiers>'
                        '<identifier type="handle">20.500.12345/678</identifier>'
                        '<identifier type="handle">20.500.12345/999</identifier>'
                        '<identifier type="other" name="Local-ID">BM-1</identifier>'
                        '<identifier type="other">unnamed</identifier>'
                        '</identifiers>')
        bj = articles[0].bibjson()
        assert bj.elocation == "e1234"
        assert bj.get_one_identifier(bj.DOI) == "10.1234/abc"
        assert bj.other_identifiers == [{"type": "handle", "id": "20.500.12345/678"},
                                        {"type": "handle", "id": "20.500.12345/999"},
                                        {"type": "other", "other_name": "local-id", "id": "BM-1"},
                                        {"type": "other", "id": "unnamed"}]

    def test_schema_rejects_unknown_type(self):
        from portality.crosswalks.exceptions import CrosswalkException
        with self.assertRaises(CrosswalkException):
            self._crosswalk(identifiers='<identifiers><identifier type="doi">10.1/x</identifier></identifiers>')


class TestIdentifierDisplayAndExports(DoajTestCase):

    def test_label_and_url(self):
        bj = models.Article().bibjson()
        cases = [
            ({"type": "handle", "id": "20.500.12345/678"}, "Handle", "https://hdl.handle.net/20.500.12345/678"),
            ({"type": "handle", "id": "https://hdl.handle.net/1234/x"}, "Handle", "https://hdl.handle.net/1234/x"),
            ({"type": "ark", "id": "ark:/12345/abc"}, "ARK", "https://n2t.net/ark:/12345/abc"),
            ({"type": "urn", "id": "urn:nbn:de:1234-5678"}, "URN", None),
            ({"type": "purl", "id": "https://purl.org/x"}, "PURL", "https://purl.org/x"),
            ({"type": "dor", "id": "20.1001.1.1234"}, "DOR", None),
            ({"type": "other", "other_name": "local-id", "id": "BM-1"}, "local-id", None),
            ({"type": "other", "id": "javascript:alert(1)"}, "Other identifier", None),
        ]
        for ident, label, url in cases:
            assert bj.other_identifier_label(ident) == label, ident
            assert bj.other_identifier_url(ident) == url, ident

    def test_oai_dc_excludes_elocation(self):
        from portality.crosswalks.oaipmh import OAI_DC_Article
        article = models.Article(**ArticleFixtureFactory.make_article_source(in_doaj=True))
        article.bibjson().add_identifier(article.bibjson().ELOCATION, "e999")
        article.bibjson().add_other_identifier("handle", "20.500.12345/678")
        with self.app_test.test_request_context():
            metadata = OAI_DC_Article().crosswalk(article)
        ids = [el.text for el in metadata.iter("{http://purl.org/dc/elements/1.1/}identifier")]
        assert "20.500.12345/678" in ids
        assert "e999" not in ids

    def test_api_update_keeps_identifiers_api_cannot_see(self):
        from portality.api.current.crud.articles import ArticlesCrudApi
        old = models.Article(**ArticleFixtureFactory.make_article_source())
        obj = old.bibjson()
        obj.add_identifier(obj.ELOCATION, "e1")
        obj.add_other_identifier("handle", "20.500.12345/678")
        obj.add_other_identifier("local-id", "BM-1")

        new = models.Article(**ArticleFixtureFactory.make_article_source())
        ArticlesCrudApi._carry_over_identifiers(old, new)
        nbj = new.bibjson()
        assert nbj.elocation == "e1"
        assert nbj.other_identifiers == obj.other_identifiers
        assert nbj.get_identifiers(nbj.DOI) == obj.get_identifiers(obj.DOI)


class TestMetadataFormKeepsInputOnAuthorError(DoajTestCase):

    def _rows(self):
        return [("handle", "", "20.500.12345/form-1"), ("ark", "", "ark:/12345/form"),
                ("other", "Local ID", "LOCAL-FORM-1")]

    def test_publisher_form_keeps_identifiers_when_author_missing(self):
        from doajtest import helpers
        from doajtest.fixtures import JournalFixtureFactory

        acc = models.Account(**AccountFixtureFactory.make_publisher_source())
        acc.set_password("password123")
        acc.save(blocking=True)
        journal = models.Journal(**JournalFixtureFactory.make_journal_source(in_doaj=True))
        journal.set_owner(acc.id)
        eissn = journal.bibjson().eissn
        journal.save(blocking=True)

        data = _form_data(self._rows(), eissn=eissn, elocation="e42")
        data["authors-0-name"] = ""
        with self.app_test.test_client() as t_client:
            helpers.login(t_client, acc.id, "password123")
            resp = t_client.post("/publisher/metadata", data=data)
            assert resp.status_code == 200
            html = resp.get_data(as_text=True)

        assert "Please provide at least one author" in html
        # the submitted values are re-rendered in the form's inputs, not replaced by a blank form
        # (check the inputs themselves: the debug toolbar, if enabled, echoes the request data elsewhere on the page)
        from lxml import html as lxml_html
        doc = lxml_html.fromstring(html)
        inputs = {i.get("name"): i.get("value") for i in doc.iter("input")}
        selected = {s.get("name"): s.xpath("string(option[@selected]/@value)") for s in doc.iter("select")}
        expected = {"title": "An article", "fulltext": "https://example.com/a", "elocation": "e42",
                    "other_identifiers-0-id": "20.500.12345/form-1", "other_identifiers-1-id": "ark:/12345/form",
                    "other_identifiers-2-type": "Local ID", "other_identifiers-2-id": "LOCAL-FORM-1"}
        for name, value in expected.items():
            assert inputs.get(name) == value, (name, inputs.get(name))
        assert selected["other_identifiers-0-id_types"] == "handle"
        assert selected["other_identifiers-2-id_types"] == "other"
        assert selected["eissn"] == eissn
        models.Article.refresh()
        assert models.Article.count_by_issns([eissn]) == 0
