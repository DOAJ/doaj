## Changelog

**Note, issue refs on the doajPM (project management) board aren't public.**

### 8.8.0
Permit multiple affiliations in article metadata, and migrate existing articles to the new format (API v4.1.0)
https://github.com/DOAJ/doajPM/issues/2959
https://github.com/DOAJ/doajPM/issues/4523

### 8.7.11
Static pages update

Dry-run investigation for deferred release 'Permit multiple affiliations in article metadata'
https://github.com/DOAJ/doajPM/issues/2959

Error text when applying journal has same homepage as one indexed already
https://github.com/DOAJ/doajPM/issues/4365

Prefer HTTPS links on application form
https://github.com/DOAJ/doajPM/issues/4370

### 8.7.10
Static pages update
Timestamps in huey error logs
Enable upload of references in article metadata
https://github.com/DOAJ/doajPM/issues/3985

### 8.7.9
Static pages update
Fix for menu hover
https://github.com/DOAJ/doajPM/issues/4355

Font zooming improvements
https://github.com/DOAJ/doajPM/issues/4147

### 8.7.8
Static pages update
Add edit button for logged-in publishers to submit update-request from ToC page
https://github.com/DOAJ/doajPM/issues/4158

OpenURL exception handling and logic improvements
https://github.com/DOAJ/doajPM/issues/4124

### 8.7.7
Static pages release
Reindex Alt title to fix public search
https://github.com/DOAJ/doajPM/issues/4288

Bugfix for flags feature
https://github.com/DOAJ/doajPM/issues/4476

### 8.7.6
Python 3.12 upgrade
https://github.com/DOAJ/doajPM/issues/4050

Fixes for 'skip to main content' on homepage
https://github.com/DOAJ/doajPM/issues/4441

### 8.7.5

Static pages release
Improvements to scheduled task to reduce conflicts
Pre-assessment checklist for journals from certain countries
https://github.com/DOAJ/doajPM/issues/4421

### 8.7.4

Static pages release
Fix bug where default roles weren't being assigned to new accounts
https://github.com/DOAJ/doajPM/issues/4439

### 8.7.3

Disallow terminology 'blind' peer review via form validation (anonymous should be selected)
https://github.com/DOAJ/doajPM/issues/4232

### 8.7.2

Refactor and improve the search interface code structure
https://github.com/DOAJ/doajPM/issues/4185

### 8.7.1

Enable user attributes as well as roles (additional field on model).
https://github.com/DOAJ/doajPM/issues/4317

Fixes for tests and anonymous export script.

### 8.7.0

Separate the notes from Journal and Application models into their own index.
https://github.com/DOAJ/doajPM/issues/4316

### 8.6.13

Prompt for withdrawing a continued journal when an application is rejected.
https://github.com/DOAJ/doajPM/issues/4145

### 8.6.12

Flask v3 upgrade - some password migration required to support later Werkzeug.
https://github.com/DOAJ/doajPM/issues/4181

### 8.6.11

Adds a 'Last Full Review' checkbox to the admin update request form.
https://github.com/DOAJ/doajPM/issues/4287

Required fields assignee and deadline for flagged journals, notifications on flags.
https://github.com/DOAJ/doajPM/issues/4202
https://github.com/DOAJ/doajPM/issues/4203

Fix for API article validation errors failing to reach the user due to translation

### 8.6.10

Static pages release and upgrade some dependencies, move advisory board page path.

### 8.6.9

Bugfixes to login form and change ES error code 400 to 500

https://github.com/DOAJ/doajPM/issues/4120
https://github.com/DOAJ/doajPM/issues/4394
https://github.com/DOAJ/doajPM/issues/4395
https://github.com/DOAJ/doajPM/issues/4396

### 8.6.8

Nginx routing update

### 8.6.7

Bugfixes for passwordless login

### 8.6.6

Passwordless login method

https://github.com/DOAJ/doajPM/issues/3942

### 8.6.5

Rearrange editorial form

https://github.com/DOAJ/doajPM/issues/4102

### 8.6.4

Show complete date in Admin background jobs search interface

### 8.6.3

Fix for JournalCSV - initialise internationalisation in background job processor.

### 8.6.2

Fix for the logout button found on admin forms not working.

https://github.com/DOAJ/doajPM/issues/4350

### 8.6.1

Update to static pages & translation fixes

### 8.6.0

French translation of application form, introducing numerous internationalisation features.

https://github.com/DOAJ/doajPM/issues/3916

### 8.5.6 - 2026-03-31

Fix for quick search (via menu bar) selector scope

https://github.com/DOAJ/doajPM/issues/4330

### 8.5.5 - 2026-03-26

Allow uploads when articles match one in_doaj journal even if there are duplicates not in_doaj.

https://github.com/DOAJ/doajPM/issues/1891

### 8.5.4 - VERSION SKIPPED

I bumped from .3 to .5 by mistake >_<

### 8.5.3 - 2026-03-19

Premium metadata services: 
Phase-in of 2-tier data currency as served in Public Data Dump, OAI-PMH, and Journal CSV features

https://github.com/DOAJ/doajPM/issues/4008

### 8.5.2 - 2026-01-15

Add created and last updated dates to individual account pages.

https://github.com/DOAJ/doajPM/issues/4072

### 8.5.1 - 2026-01-15

Add additional date fields to Journals and Applications:

Scope | Field | Data Model
-- | -- | --
Journal | Last Fully Reviewed | admin.last_full_review
Journal | Date Applied | admin.date_applied
Journal | Last Withdrawn Date | admin.last_withdrawn
Journal | Last Reinstated Date | admin.last_reinstated
Journal | Last Owner Transfer | admin.last_owner_transfer
Application | Date Rejected | admin.date_rejected

https://github.com/DOAJ/doajPM/issues/4080
