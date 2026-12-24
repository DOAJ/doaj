# Issue 2959

2026-12-17

The dry run was released on 2026-12-10 and its results reviewed in https://github.com/DOAJ/doajPM/issues/4523.
The migration runs with the multiple affiliations release (8.8.0), with the site in read-only mode.

The migration moves article author affiliations from the old format (a single `affiliation` string per
author, with an author repeated once per affiliation) to the new format (one author entry with an
`affiliations` list). For each article it:

1. Converts any `affiliation` (string) field to an `affiliations` (list) field.
2. Merges same-name author entries into one, combining their affiliations, but only where every entry with
   that name has a non-blank name and an old-style `affiliation` with a non-empty value, all of those
   affiliations are different, and the entries are next to each other in the author list. Other same-name
   authors (no affiliations, repeated affiliations, new-format `affiliations`, blank names, entries spread
   through the list) are left as separate entries, since they are more likely to be different people or
   bad data. For example, on large collaboration papers, "J. Wang" can appear far apart in the list at
   different institutions, as different people.

## Dry Run

Scan all articles and report what the migration would do, without making any changes:

    python -u portality/migrate/2959_multiple_affiliations/dry_run.py [--details FILE] [--authors] [--verbose]

It only reads `id` and `bibjson.author` from the index. Locally it scanned ~19,000 articles a second, so
expect around 15-30 minutes for production's ~17M articles.

The summary is written to stdout, with progress every 100,000 articles: how many articles would be
converted and merged, and for each reason a same-name author group would be left unmerged, how many
groups, author entries and articles, with a sample article ID.

The details file (default `2959_dry_run_details.jsonl`, one JSON object per line) lists every article
where same-name authors would be merged or left unmerged, with the groups and reasons, including articles
the migration would otherwise not change. Filter it by reason with, for example:

    grep '"no affiliations"' 2959_dry_run_details.jsonl

* `--authors` adds the old and new author lists to each line. That makes the file ~20 times larger
  (~1.7 GB on production), so you may prefer to look up the sample articles instead.
* `--verbose` also lists articles that would only have their `affiliation` field converted. On production
  that is ~10M lines, so only use it with a sample index.

## Execution

Put the site in read-only mode and stop anything that writes articles (harvester, ingest and other
scheduled tasks), so nothing is written to the old index after the copy has started.

The new index is about the same size as the old one (~216 GB with 1 replica in production). The second
step updates every article in place, which leaves deleted documents in the new index until it is merged,
so allow extra space above that on each node.

1. Create the new article index with the new mapping, copy the articles into it, and move the
   `doaj-article` alias to it:

       python portality/scripts/es_reindex.py portality/migrate/2959_multiple_affiliations/es_reindex.json

2. Migrate the articles in the new index (through the alias):

       python -u portality/upgrade.py -u portality/migrate/2959_multiple_affiliations/migrate.json

   The old and new author details are logged for each updated article.

   That runs in one process over every article. To go faster, run the three split configs instead, each
   in its own terminal at the same time:

       python -u portality/upgrade.py -u portality/migrate/2959_multiple_affiliations/migrate_part1.json
       python -u portality/upgrade.py -u portality/migrate/2959_multiple_affiliations/migrate_part2.json
       python -u portality/upgrade.py -u portality/migrate/2959_multiple_affiliations/migrate_part3.json

   Each takes the articles whose ID starts with its own characters (`0-4`, `5-a`, `b-f`), and only those
   that still have an old-style `affiliation`, so articles with nothing to convert keep their
   `last_updated`. If a run stops early, run it again: articles already converted drop out of its query.

3. Check that the new index has the same number of articles as the old one, and that no article still has
   the old field: a search for `exists: bibjson.author.affiliation.exact` should return none. That search
   misses authors with `"affiliation": null`, so also run the dry run over everything: it should report
   nothing to convert or merge.

The old index (`doaj-article-20261112_search_alternative_title`) is not changed. To roll back, move the
alias back to it. Delete it once the migration has been confirmed.
