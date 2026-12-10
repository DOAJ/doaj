import importlib

from doajtest.helpers import DoajTestCase

# module name starts with a digit, so it can't be imported with a plain import statement
operations = importlib.import_module("portality.migrate.2959_multiple_affiliations.operations")


class TestMigrate2959MultipleAffiliations(DoajTestCase):

    def test_01_old_format_duplicates_merged(self):
        authors = [
            {"name": "Ana", "affiliation": "Uni A", "orcid_id": "https://orcid.org/0000-0001-1234-1234"},
            {"name": "Ben", "affiliation": "Uni C"},
            {"name": "Ana", "affiliation": "Uni B"},
            {"name": "Cat", "affiliation": ""},
        ]
        merged, old_format, dupes = operations._transform_authors(authors)
        assert old_format is True
        assert dupes is True
        assert merged == [
            {"name": "Ana", "affiliations": ["Uni A", "Uni B"], "orcid_id": "https://orcid.org/0000-0001-1234-1234"},
            {"name": "Ben", "affiliations": ["Uni C"]},
            {"name": "Cat"},
        ]

    def test_02_orcid_taken_from_later_duplicate(self):
        authors = [{"name": "Ana", "affiliation": "Uni A"},
                   {"name": "Ana", "affiliation": "Uni B", "orcid_id": "https://orcid.org/0000-0001-1234-1234"}]
        merged, _, _ = operations._transform_authors(authors)
        assert merged == [{"name": "Ana", "affiliations": ["Uni A", "Uni B"],
                           "orcid_id": "https://orcid.org/0000-0001-1234-1234"}]

    def test_03_new_format_untouched(self):
        authors = [{"name": "Ana", "affiliations": ["Uni A", "Uni B"]}, {"name": "Ben"}]
        merged, old_format, dupes = operations._transform_authors([dict(a) for a in authors])
        assert (old_format, dupes) == (False, False)
        assert merged == authors

    def test_04_dry_run_reports_without_model(self):
        source = {"id": "abc", "bibjson": {"title": "T", "author": [
            {"name": "Ana", "affiliation": "Uni A"}, {"name": "Ana", "affiliation": "Uni B"}]}}
        merged, old_format, dupes = operations.migrate_affiliations(source, dryrun=True)
        assert (old_format, dupes) == (True, True)
        assert merged == [{"name": "Ana", "affiliations": ["Uni A", "Uni B"]}]

    def test_05_no_affiliations_not_merged(self):
        authors = [{"name": "Wang L"}, {"name": "Wang L"}]
        merged, old_format, dupes = operations._transform_authors([dict(a) for a in authors])
        assert (old_format, dupes) == (False, False)
        assert merged == authors

    def test_06_new_format_duplicates_not_merged(self):
        authors = [{"name": "Ana", "affiliations": ["Uni A"]}, {"name": "Ana", "affiliations": ["Uni B"]}]
        merged, old_format, dupes = operations._transform_authors([dict(a) for a in authors])
        assert (old_format, dupes) == (False, False)
        assert merged == authors

    def test_07_repeated_affiliation_not_merged(self):
        authors = [{"name": "Ana", "affiliation": "Uni A"}, {"name": "Ana", "affiliation": "Uni A"}]
        merged, old_format, dupes = operations._transform_authors(authors)
        assert (old_format, dupes) == (True, False)
        assert merged == [{"name": "Ana", "affiliations": ["Uni A"]}, {"name": "Ana", "affiliations": ["Uni A"]}]

    def test_08_missing_affiliation_in_group_not_merged(self):
        authors = [{"name": "Ana", "affiliation": "Uni A"}, {"name": "Ana", "affiliation": ""}, {"name": "Ana"}]
        merged, old_format, dupes = operations._transform_authors(authors)
        assert (old_format, dupes) == (True, False)
        assert merged == [{"name": "Ana", "affiliations": ["Uni A"]}, {"name": "Ana"}, {"name": "Ana"}]

    def test_09_mixed_format_group_not_merged(self):
        authors = [{"name": "Ana", "affiliation": "Uni A"}, {"name": "Ana", "affiliations": ["Uni B"]}]
        merged, old_format, dupes = operations._transform_authors(authors)
        assert (old_format, dupes) == (True, False)
        assert merged == [{"name": "Ana", "affiliations": ["Uni A"]}, {"name": "Ana", "affiliations": ["Uni B"]}]

    def test_10_blank_or_missing_names_not_merged(self):
        authors = [{"affiliation": "Uni A"}, {"affiliation": "Uni B"},
                   {"name": "", "affiliation": "Uni C"}, {"name": "", "affiliation": "Uni D"},
                   {"name": " ", "affiliation": "Uni E"}, {"name": " ", "affiliation": "Uni F"}]
        merged, old_format, dupes = operations._transform_authors(authors)
        assert (old_format, dupes) == (True, False)
        assert len(merged) == 6
