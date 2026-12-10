# Issue 2959

2026-12-10

Dry run only, ahead of the multiple affiliations release. The migration itself (and the model changes it
depends on) is not part of this release.

The migration will move article author affiliations from the old format (a single `affiliation` string per
author, with an author repeated once per affiliation) to the new format (one author entry with an
`affiliations` list). For each article it will:

1. Convert any `affiliation` (string) field to an `affiliations` (list) field.
2. Merge same-name author entries into one, combining their affiliations, but only where every entry with
   that name has a non-blank name and an old-style `affiliation` with a non-empty value, and all of those
   affiliations are different. Other same-name authors (no affiliations, repeated affiliations, new-format
   `affiliations`, blank names) are left as separate entries, since they are more likely to be different
   people or bad data.

## Dry Run

Scan all articles and report how many would be updated, with the old and new author/affiliation details
for each affected article, without making any changes:

    python -u portality/migrate/2959_multiple_affiliations/dry_run.py
