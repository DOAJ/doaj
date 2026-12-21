from portality import models
from portality.lib import paths
import os, csv

MAPPING_FILE = paths.rel2abs(__file__, "lcc2crdc.csv")

MAPPING = {}
with open(MAPPING_FILE, "r") as f:
    reader = csv.reader(f)
    for row in reader:
        if len(row) < 2:
            continue
        lcc_code = row[0].strip()
        crdc_code = row[1].strip()
        MAPPING[lcc_code] = crdc_code

CRDC_LOOKUP = models.classification.INDEX_BY_CODE

def lcc_to_crdc(journal:models.JournalLikeObject):
    bj = journal.bibjson()
    subjects = bj.subjects()
    new_subjects = []
    for sub in subjects:
        code = sub.get("code")
        if code is None:
            new_subjects.append(sub)
            continue
        if sub.get("scheme") != "LCC":
            new_subjects.append(sub)
            continue
        if code not in MAPPING:
            print(f"Journal {journal.id} has LCC code '{code}' with no CRDC mapping")
            new_subjects.append(sub)
            continue

        # If the mapping is blank, use the legacy LCC code as the CRDC lookup code.
        crdc_code = (MAPPING[code] or "").strip() or code
        crdc_term = CRDC_LOOKUP.get(crdc_code)

        if crdc_term is None:
            print(f"Journal {journal.id} has LCC code '{code}' mapped to CRDC code '{crdc_code}' which has no term value")
            continue

        new_subjects.append({
            "scheme": "CRDC",
            "code": crdc_code,
            "term": crdc_term
        })

    bj.subject = new_subjects
    return journal