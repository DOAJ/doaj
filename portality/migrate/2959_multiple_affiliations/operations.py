import logging
from copy import deepcopy

from portality.models import Article

logger = logging.getLogger(__name__)

# Reasons a group of same-name authors is left unmerged
SKIP_BLANK_NAME = "blank or missing name"
SKIP_NEW_FORMAT = "new-format or mixed-format entries"
SKIP_NO_AFFILIATIONS = "no affiliations"
SKIP_SOME_MISSING = "affiliation missing from some entries"
SKIP_REPEATED = "same affiliation repeated"
SKIP_NOT_CONSECUTIVE = "entries not consecutive"
SKIP_REASONS = [SKIP_BLANK_NAME, SKIP_NEW_FORMAT, SKIP_NO_AFFILIATIONS, SKIP_SOME_MISSING, SKIP_REPEATED,
                SKIP_NOT_CONSECUTIVE]


def classify_same_name_groups(authors):
    """
    Group authors by name and decide which groups of 2 or more are safe to merge.

    Only the pattern produced by the old format (one author entry per affiliation) is merged: every
    entry with that name must have a non-blank name, an old-style "affiliation" with a non-empty value
    and no "affiliations" list, all of their affiliations must differ, and the entries must be next to
    each other in the author list (the old format listed one author's entries together). Anything else
    is more likely to be different people or bad data, so is left as-is. For example, on large
    collaboration papers the same initials-style name can appear far apart at different institutions.

    Returns a tuple of (mergeable, skipped) where:
    - mergeable: dict of name -> number of entries, for the groups that will be merged
    - skipped: dict of name -> (number of entries, reason), for the groups left unmerged
    """
    entries_by_name = {}
    positions_by_name = {}
    for i, author in enumerate(authors):
        entries_by_name.setdefault(author.get("name"), []).append(author)
        positions_by_name.setdefault(author.get("name"), []).append(i)

    mergeable = {}
    skipped = {}
    for name, entries in entries_by_name.items():
        if len(entries) < 2:
            continue
        if not name or not name.strip():
            skipped[name] = (len(entries), SKIP_BLANK_NAME)
            continue
        if any("affiliations" in a for a in entries):
            skipped[name] = (len(entries), SKIP_NEW_FORMAT)
            continue
        affs = [a["affiliation"].strip() if isinstance(a.get("affiliation"), str) else "" for a in entries]
        present = [aff for aff in affs if aff]
        if not present:
            skipped[name] = (len(entries), SKIP_NO_AFFILIATIONS)
        elif len(present) < len(affs):
            skipped[name] = (len(entries), SKIP_SOME_MISSING)
        elif len(set(present)) < len(present):
            skipped[name] = (len(entries), SKIP_REPEATED)
        elif positions_by_name[name][-1] - positions_by_name[name][0] != len(entries) - 1:
            skipped[name] = (len(entries), SKIP_NOT_CONSECUTIVE)
        else:
            mergeable[name] = len(entries)
    return mergeable, skipped


def _transform_authors(authors):
    """
    Transform a list of authors from old affiliation format to new affiliations format.

    Returns a tuple of (merged_authors, had_old_format, had_duplicates) where:
    - merged_authors: the transformed list of authors
    - had_old_format: True if any author had old-style 'affiliation' string
    - had_duplicates: True if any duplicate authors were merged
    """
    had_old_format = False
    had_duplicates = False

    # Before converting, note which names are safe to merge (see classify_same_name_groups)
    mergeable_names, _ = classify_same_name_groups(authors)

    # First pass: convert old "affiliation" string to "affiliations" list
    for author in authors:
        if "affiliation" in author:
            had_old_format = True
            affiliation = author.pop("affiliation")
            if affiliation:
                existing = author.get("affiliations", [])
                if affiliation not in existing:
                    existing.append(affiliation)
                author["affiliations"] = existing

    # Second pass: merge duplicate authors by name, only for the names identified above
    merged = []
    seen = {}  # name -> index in merged list

    for author in authors:
        name = author.get("name", "")
        if name in mergeable_names and name in seen:
            had_duplicates = True
            # Merge affiliations into existing author entry
            idx = seen[name]
            existing_affiliations = merged[idx].get("affiliations", [])
            for aff in author.get("affiliations", []):
                if aff not in existing_affiliations:
                    existing_affiliations.append(aff)
            if existing_affiliations:
                merged[idx]["affiliations"] = existing_affiliations

            # Preserve orcid_id if the existing entry doesn't have one
            if "orcid_id" not in merged[idx] and "orcid_id" in author:
                merged[idx]["orcid_id"] = author["orcid_id"]
        else:
            seen[name] = len(merged)
            merged.append(author)

    return merged, had_old_format, had_duplicates


def assess_authors(authors):
    """
    Work out what the migration would do to a list of authors, without modifying it.

    Returns a dict with:
    - merged: the authors as the migration would write them
    - had_old_format, had_duplicates: as returned by _transform_authors
    - merged_groups: dict of name -> number of entries merged into one
    - skipped_groups: dict of name -> (number of entries, reason) for same-name groups left unmerged
    """
    mergeable, skipped = classify_same_name_groups(authors)
    merged, had_old_format, had_duplicates = _transform_authors(deepcopy(authors))
    return {
        "merged": merged,
        "had_old_format": had_old_format,
        "had_duplicates": had_duplicates,
        "merged_groups": mergeable,
        "skipped_groups": skipped,
    }


def change_labels(had_old_format, had_duplicates):
    labels = []
    if had_old_format:
        labels.append("Old Format")
    if had_duplicates:
        labels.append("Duplicate author")
    return labels


def _display_name(name):
    if name is None:
        return "(no name)"
    if not name.strip():
        return "(blank name {0!r})".format(name)
    return name


def _log_author_changes(article_id, old_authors, new_authors, had_old_format, had_duplicates,
                        skipped_groups=None):
    """Log the changes, and any same-name groups that were left unmerged."""
    labels = change_labels(had_old_format, had_duplicates)
    if labels:
        logger.info("Article %s updated %s", article_id, " + ".join(labels))
    else:
        logger.info("Article %s not updated", article_id)
    logger.info("  Old authors (%d):", len(old_authors))

    for a in old_authors:
        aff = a.get("affiliation", "")
        affs = a.get("affiliations", [])
        aff_display = aff if aff else ("; ".join(affs) if affs else "none")
        aff_name = "affiliation" if aff else "affiliations"
        logger.info("    - %s | %s: %s", _display_name(a.get("name")), aff_name, aff_display)
    if labels:
        logger.info("  New authors (%d):", len(new_authors))
        for a in new_authors:
            affs = a.get("affiliations", [])
            aff_display = "; ".join(affs) if affs else "none"
            logger.info("    - %s | affiliations: %s", _display_name(a.get("name")), aff_display)
    for name, (count, reason) in (skipped_groups or {}).items():
        logger.info("  Left unmerged: %s x%d (%s)", _display_name(name), count, reason)


def migrate_affiliations(source: dict, dryrun=False):
    """
    Migrate article authors from old affiliation format to new affiliations format.

    Old format: each author has a single "affiliation" string, and an author with multiple
    affiliations appears as duplicate entries with different affiliation values.

    New format: each author appears once with an "affiliations" list containing all their
    affiliations.

    This function:
    1. Converts any "affiliation" (string) to "affiliations" (list)
    2. Merges duplicate authors (by name) into a single entry with combined affiliations, where
       classify_same_name_groups considers it safe
    """
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    bj = source.get("bibjson", {})
    old_authors = bj.get("author", [])

    if not old_authors:
        return Article(**source)

    article_id = source.get("id", "unknown")
    old_authors_snapshot = deepcopy(old_authors)

    merged, had_old_format, had_duplicates = _transform_authors(old_authors)

    if had_old_format or had_duplicates:
        _log_author_changes(article_id, old_authors_snapshot, merged, had_old_format, had_duplicates)

    if dryrun:
        return merged, had_old_format, had_duplicates

    bj["author"] = merged

    return Article(**source)
