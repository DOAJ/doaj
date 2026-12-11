# CRDC to LCC Migration

1. Enter Read-Only Mode
2. Deploy the new code
3. Run the migration

```
python3 portality/upgrade.py -u portality/migrate/4218_crdc/migrate.json
```

This will convert all existing subjects to their CRDC equivalent.

4. Manually drop the old LCC index type

e.g.

```
curl -XDELETE https://localhost:9200/doaj-lcc-xxxxxx
```

where `xxxxxx` is the specific index name under the alias `doaj-lcc`
