# Issue 2959

2026-12-10

Dry run only, ahead of the multiple affiliations release. The migration itself (and the model changes it
depends on) is not part of this release.

The migration will move article author affiliations from the old format (a single `affiliation` string per
author, with an author repeated once per affiliation) to the new format (one author entry with an
`affiliations` list). For each article it will:

1. Convert any `affiliation` (string) field to an `affiliations` (list) field.
2. Merge same-name author entries into one, combining their affiliations, but only where every entry with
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
expect around 15-30 minutes for production's ~14M articles.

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
