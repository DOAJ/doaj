# DOAJ Classification System

DOAJ relies on the CRDC specification for its classification system (see https://www.statcan.gc.ca/en/subjects/standard/crdc/2020v2).

## Maintenance

If any of the following changes, you need to rebuild all the classification items and re-deploy:

* The CRDC specification itself 
* The DOAJ-specific extensions to the CRDC tree
* The LCC legacy codes not yet migrated

A copy of the latest version of these should be put in `cms/classification/base`, with files structured as per the structure documentation below

You should then regenerate the compiled output by running `cms/classification/compile.sh` from the repository root. This will generate the compiled JSON in `cms/classification/compiled` and update the Python constants module in `portality/models/classification_data.py`. You should then commit these changes and deploy the new code.

## Directory and file structures

### `classification` directory structure

- `base/`: Source CSV files used to build the hierarchy.
  - `CRDC-CCRD-2020-FOR-DDR-StructureV2-eng.csv`: Core CRDC classification tree.
  - `DOAJ_CRDC_Extension.csv`: DOAJ-specific extensions to the CRDC tree.
  - `LCC_Legacy_Codes.csv`: Legacy LCC mappings/codes used during migration/compatibility work.
  - Additional supporting files (for example `lcc2crdc.csv`) and licensing notes.
- `compiled/`: Generated JSON output for the application.
  - `crdc.json`: Compiled CRDC hierarchy consumed by DOAJ.
  - `jstree.json`, `index_by_code.json`: Additional generated lookup/tree artefacts.
- `portality/models/classification_data.py`: Generated Python constants module consumed at runtime.
- `compile.sh`: Helper script that runs the compiler with the standard DOAJ input files.
- `README.md`: This documentation.

### General classification CSV structure

A general classification CSV should provide the following columns:

- `Level`: What level of the classification tree this appears at.
- `Hierarchical structure`: One of `Division` (top level), `Group` (second level), `Class` (third level), or `Subclass (Field)` (bottom level).
- `Code`: The code for this entry.
- `Parent`: The `Division`, `Group`, or `Class` in CRDC that is this entry’s parent. If you are introducing a new branch, include all parents up to where that branch joins an existing CRDC entry.
- `Class title`: The display name for this classification (what editors see in the tree).
- `Class definition`: Optional descriptive text to explain the classification (not used by the importer).

## Compiling the classification output

From the repository root:

```bash
bash cms/classification/compile.sh
```

This runs:

```bash
python portality/scripts/crdc_to_hierarchy.py \
  cms/classification/base/CRDC-CCRD-2020-FOR-DDR-StructureV2-eng.csv \
  cms/classification/base/DOAJ_CRDC_Extension.csv \
  cms/classification/base/LCC_Legacy_Codes.csv \
  -o cms/classification/compiled/crdc.json
```

and then

```bash
python portality/scripts/crdc_indexing.py \
  cms/classification/compiled/crdc.json \
  -o cms/classification/compiled/
  --python-module portality/models/classification_data.py
```

To compile with different/additional source files, call the Python script directly and pass one or more CSV files followed by `-o <output-file>`.
