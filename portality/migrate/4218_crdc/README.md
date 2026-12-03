# CRDC to LCC Migration

1. Enter Read-Only Mode
2. Deploy the new code
3. Run the migration

```
python3 portality/upgrade.py -u portality/migrate/4218_crdc/migrate.json
```

4. Drop the old LCC index type


