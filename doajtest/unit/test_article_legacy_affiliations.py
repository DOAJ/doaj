"""
Until the 2959 migration has run, articles may still hold a single legacy "affiliation" per author.
These check that such records load and are presented with "affiliations" everywhere.
Written by Claude.
"""

from doajtest.helpers import DoajTestCase
from portality import models
from portality.api.current.data_objects.article import OutgoingArticleDO
from portality.crosswalks.oaipmh import OAI_DOAJ_Article
from portality.models.article import authors_with_legacy_affiliations


def _legacy_article():
    return models.Article(**{
        "id": "legacy1",
        "admin": {"in_doaj": True},
        "bibjson": {
            "title": "Legacy",
            "journal": {"title": "J"},
            "identifier": [{"type": "eissn", "id": "1234-5678"}],
            "author": [
                {"name": "Old", "affiliation": "Uni A"},
                {"name": "New", "affiliations": ["Uni B", "Uni C"]},
                {"name": "None"},
            ]
        }
    })


class TestArticleLegacyAffiliations(DoajTestCase):

    def test_01_helper(self):
        authors = [
            {"name": "Old", "affiliation": "Uni A"},
            {"name": "Both", "affiliation": "Uni B", "affiliations": ["Uni B", "Uni C"]},
            {"name": "Empty", "affiliation": ""},
            {"name": "None"},
        ]
        original = [dict(a) for a in authors]
        assert authors_with_legacy_affiliations(authors) == [
            {"name": "Old", "affiliations": ["Uni A"]},
            {"name": "Both", "affiliations": ["Uni B", "Uni C"]},
            {"name": "Empty"},
            {"name": "None"},
        ]
        assert authors == original
        assert authors_with_legacy_affiliations(None) == []

    def test_02_model_accepts_legacy(self):
        a = _legacy_article()
        assert a.bibjson().author[0] == {"name": "Old", "affiliation": "Uni A"}

    def test_03_api_outgoing(self):
        a = _legacy_article()
        out = OutgoingArticleDO.from_model(a).data["bibjson"]["author"]
        assert out == [
            {"name": "Old", "affiliations": ["Uni A"]},
            {"name": "New", "affiliations": ["Uni B", "Uni C"]},
            {"name": "None"},
        ]
        # the stored record is unchanged
        assert a.bibjson().author[0] == {"name": "Old", "affiliation": "Uni A"}

    def test_04_oai_doaj(self):
        xml = OAI_DOAJ_Article().crosswalk(_legacy_article())
        ns = {"d": "http://doaj.org/features/oai_doaj/1.0/"}
        names = {e.get("affiliationId"): e.text for e in xml.findall(".//d:affiliationName", ns)}
        assert sorted(names.values()) == ["Uni A", "Uni B", "Uni C"]
        authors = xml.findall(".//d:author", ns)
        ids = [[i.text for i in au.findall("d:affiliationId", ns)] for au in authors]
        assert [[names[i] for i in a] for a in ids] == [["Uni A"], ["Uni B", "Uni C"], []]
