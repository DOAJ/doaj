"""
Dry-run script for the 2959 multiple affiliations migration.

Scans all articles and reports what the migration would do, without making any changes.

The summary (written to stdout) gives:
- how many articles would have their old 'affiliation' field converted
- how many articles would have same-name authors merged
- for each reason a same-name author group would be left unmerged: how many groups, author entries
  and articles, with a sample article ID

The details file (JSON Lines, one article per line) lists every article where same-name authors would
be merged or left unmerged, with the groups and reasons. Use --authors to include the old and new author
lists, and --verbose to also list articles that would only have 'affiliation' converted. Both make the
file much larger: on production (~14M articles) --verbose lists ~10M articles.

Usage:
    python -u portality/migrate/2959_multiple_affiliations/dry_run.py [--details FILE] [--authors] [--verbose]
"""
import argparse
import json
import logging
import sys
import time
from copy import deepcopy

from portality.app import app
from portality.models import Article
from operations import assess_authors, change_labels, _display_name, SKIP_REASONS

logger = logging.getLogger("2959_dry_run")

PROGRESS_EVERY = 100000


def _detail_record(article_id, authors, result, include_authors):
    record = {
        "id": article_id,
        "labels": change_labels(result["had_old_format"], result["had_duplicates"]),
        "merged": [{"name": name, "entries": n} for name, n in result["merged_groups"].items()],
        "unmerged": [{"name": _display_name(name), "entries": n, "reason": reason}
                     for name, (n, reason) in result["skipped_groups"].items()],
    }
    if include_authors:
        record["old_authors"] = authors
        record["new_authors"] = result["merged"]
    return record


def dry_run(details_path, include_authors=False, verbose=False):
    query = {"query": {"match_all": {}}, "_source": ["id", "bibjson.author"]}
    total_articles = Article.count(query={"query": {"match_all": {}}})
    logger.info("Total articles to scan: %d", total_articles)
    logger.info("Writing details to %s", details_path)
    logger.info("=" * 80)

    scanned_count = 0
    no_authors_count = 0
    updated_count = 0
    old_format_count = 0
    merged_articles_count = 0
    merged_groups_count = 0
    removed_entries_count = 0
    skipped_articles_count = 0
    skipped_only_count = 0  # articles with unmerged groups that the migration would otherwise not change
    details_count = 0

    # reason -> {"groups": n, "articles": n, "entries": n, "sample": (article_id, name)}
    skipped_by_reason = {r: {"groups": 0, "articles": 0, "entries": 0, "sample": None} for r in SKIP_REASONS}

    start = time.time()
    with open(details_path, "w", encoding="utf-8") as details:
        for source in Article.iterate(q=query, keepalive="5m", page_size=1000, wrap=False):
            scanned_count += 1
            article_id = source.get("id", "unknown")
            authors = source.get("bibjson", {}).get("author", [])

            if not authors:
                no_authors_count += 1
            else:
                result = assess_authors(authors)
                changed = result["had_old_format"] or result["had_duplicates"]
                skipped = result["skipped_groups"]

                if changed:
                    updated_count += 1
                if result["had_old_format"]:
                    old_format_count += 1
                if result["had_duplicates"]:
                    merged_articles_count += 1
                    merged_groups_count += len(result["merged_groups"])
                    removed_entries_count += sum(n - 1 for n in result["merged_groups"].values())

                if skipped:
                    skipped_articles_count += 1
                    if not changed:
                        skipped_only_count += 1
                    reasons_in_article = set()
                    for name, (count, reason) in skipped.items():
                        stats = skipped_by_reason[reason]
                        stats["groups"] += 1
                        stats["entries"] += count
                        if stats["sample"] is None:
                            stats["sample"] = (article_id, name)
                        reasons_in_article.add(reason)
                    for reason in reasons_in_article:
                        skipped_by_reason[reason]["articles"] += 1

                if result["had_duplicates"] or skipped or (verbose and changed):
                    record = _detail_record(article_id, deepcopy(authors), result, include_authors)
                    details.write(json.dumps(record, ensure_ascii=False) + "\n")
                    details_count += 1

            if scanned_count % PROGRESS_EVERY == 0:
                elapsed = time.time() - start
                rate = scanned_count / elapsed if elapsed else 0
                remaining = (total_articles - scanned_count) / rate if rate else 0
                logger.info("... scanned %d / %d articles (%.0f/s, ~%.0f min left), %d would be updated so far ...",
                            scanned_count, total_articles, rate, remaining / 60, updated_count)

    skipped_groups_total = sum(s["groups"] for s in skipped_by_reason.values())
    elapsed = time.time() - start

    logger.info("=" * 80)
    logger.info("Dry run complete in %.1f min.", elapsed / 60)
    logger.info("  Total articles scanned:                  %d", scanned_count)
    logger.info("  Articles with no authors:                %d", no_authors_count)
    logger.info("  Articles that would be updated:          %d", updated_count)
    logger.info("    - With old 'affiliation' field:        %d", old_format_count)
    logger.info("    - With same-name authors merged:       %d", merged_articles_count)
    logger.info("        (%d groups merged, %d author entries removed)", merged_groups_count, removed_entries_count)
    logger.info("  Articles unchanged:                      %d", scanned_count - updated_count)
    logger.info("")
    logger.info("  Same-name author groups left unmerged:   %d, in %d articles", skipped_groups_total, skipped_articles_count)
    logger.info("    (%d of those articles would otherwise not be changed by the migration)", skipped_only_count)
    for reason in SKIP_REASONS:
        stats = skipped_by_reason[reason]
        if stats["groups"] == 0:
            logger.info("    - %s: none", reason)
            continue
        sample_id, sample_name = stats["sample"]
        logger.info("    - %s: %d groups (%d author entries) in %d articles; e.g. article %s, %s",
                    reason, stats["groups"], stats["entries"], stats["articles"], sample_id, _display_name(sample_name))
    logger.info("")
    logger.info("  %d articles listed in %s%s", details_count, details_path,
                "" if verbose else " (articles only having 'affiliation' converted are not listed; use --verbose)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dry run of the 2959 multiple affiliations migration")
    parser.add_argument("-d", "--details", default="2959_dry_run_details.jsonl",
                        help="file to write per-article details to, as JSON Lines (default: %(default)s)")
    parser.add_argument("-a", "--authors", action="store_true",
                        help="include the old and new author lists in the details file")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="also list articles that would only have their 'affiliation' field converted")
    args = parser.parse_args()

    # force: replace any handlers already set up on the root logger, which otherwise make this a no-op
    # and lose the summary (as happened on production)
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout, force=True)
    # don't log every scroll request
    for noisy in ("elasticsearch", "opensearch", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    with app.app_context():
        dry_run(args.details, include_authors=args.authors, verbose=args.verbose)
