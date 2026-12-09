# Account management
GLOBAL_LOGIN = "public/account/login.html"
LOGIN_TO_APPLY = "public/account/login_to_apply.html"
LOGIN_VERIFY_CODE = "public/account/login_by_code.html"
FORGOT_PASSWORD = "public/account/forgot.html"
REGISTER = "public/account/register.html"
CREATE_USER = "management/admin/account/create.html"
RESET_PASSWORD = "public/account/reset.html"
USER_LIST = "management/admin/account/users.html"
ADMIN_EDIT_USER = "management/admin/account/edit.html"
EDITOR_EDIT_USER = "management/editor/account/edit.html"
PUBLIC_EDIT_USER = "public/account/edit.html"

# Public pages
PUBLIC_INDEX = "public/index.html"
PUBLIC_ARTICLE = "public/article.html"
PUBLIC_ARTICLE_SEARCH = "public/articles_search.html"
PUBLIC_JOURNAL_SEARCH = "public/journals_search.html"
PUBLIC_READ_ONLY_MODE = "public/readonly_mode.html"
PUBLIC_TOC_MAIN = "public/toc_main.html"
PUBLIC_TOC_ARTICLES = "public/toc_articles.html"
OPENURL_404 = "public/openurl/404.html"
OPENURL_HELP = "public/openurl/help.html"

# Static content
STATIC_PAGE = "public/layouts/static-page.html"
STATIC_PAGE_LAYOUT = "public/layouts/_static-page_{layout}.html"

# Error pages
ERROR_PAGE = "public/error_page.html"
ERROR_400 = "public/400.html"
ERROR_401 = "public/401.html"
ERROR_500 = "public/500.html"

# API
API_V3_DOCS = "public/api/v3/api_docs.html"
API_V4_DOCS = "public/api/v4/api_docs.html"

# Admin area
ADMIN_STATUS = "management/admin/status.html"
ADMIN_SITE_SEARCH = "management/admin/admin_site_search.html"
APPLICATION_LOCKED = "management/admin/application_locked.html"
APPLICATIONS_SEARCH = "management/admin/applications.html"
ADMIN_ARTICLE_FORM = "management/admin/article_metadata.html"
ADMIN_REPORTS_SEARCH = "management/admin/reports_search.html"
ADMIN_ALERTS_SEARCH = "management/admin/alerts_search.html"
ADMIN_AUTOASSIGN_SEARCH = "management/admin/autoassign_search.html"
ADMIN_RIS_SEARCH = "management/admin/ris_search.html"
BACKGROUND_JOBS_SEARCH = "management/admin/background_jobs_search.html"
CONTINUATION = "management/admin/continuation.html"
EDITOR_GROUP = "management/admin/editor_group.html"
EDITOR_GROUP_SEARCH = "management/admin/editor_group_search.html"
GLOBAL_NOTIFICATIONS_SEARCH = "management/admin/global_notifications_search.html"
ADMIN_JOURNALS_SEARCH = "management/admin/journals_search.html"
JOURNAL_LOCKED = "management/admin/journal_locked.html"
UPDATE_REQUESTS_SEARCH = "management/admin/update_requests.html"
DASHBOARD = "management/admin/dashboard.html"
NOTIFICATIONS = "management/admin/notifications.html"
ADMIN_UNLOCKED = "management/admin/unlocked.html"
ADMIN_JOURNAL_CSV_SEARCH = "management/admin/journal_csv_search.html"
ADMIN_PDD_SEARCH = "management/admin/pdd_search.html"
ADMIN_SYSTEM_OBJECTS_SEARCH = "management/admin/system_objects/_search.html"

ADMIN_WORKFLOW_OVERVIEW = "management/admin/workflow.html"
ADMIN_WORKFLOW_OVERVIEW_ENTRY = "management/admin/_workflow/includes/workflow_entry.html"

# Application Form
MANED_APPLICATION_FORM = "management/admin/maned_application.html"
MANED_JOURNAL_FORM = "management/admin/maned_journal.html"
EDITOR_APPLICATION_FORM = "management/editor/editor_application.html"
EDITOR_JOURNAL_FORM = "management/editor/editor_journal.html"
ASSED_APPLICATION_FORM = "management/editor/assed_application.html"
ASSED_JOURNAL_FORM = "management/editor/assed_journal.html"
PUBLIC_APPLICATION_FORM = "public/public_application.html"
PUBLISHER_UPDATE_REQUEST_FORM = "public/publisher/publisher_update_request.html"
PUBLISHER_READ_ONLY_APPLICATION = "public/publisher/readonly_application.html"
MANED_READ_ONLY_JOURNAL = "management/admin/readonly_journal.html"
EDITOR_READ_ONLY_JOURNAL = "management/editor/readonly_journal.html"
MANED_JOURNAL_BULK_EDIT = "management/admin/_application-form/layouts/maned_journal_bulk_edit.html"


# Workflow entry pages
WORKFLOW_SEARCH = "management/admin/workflow_search.html"
WORKFLOW_ITEM_OVERVIEW = "management/admin/workflow_item_overview.html"

# Generic Workflow components
WORKFLOW_CLAIM_WIDGET = "management/admin/_workflow/includes/claim.html"
WORKFLOW_GENERIC_ASSIGN_WIDGET = "management/admin/_workflow/includes/assign.html"
WORKFLOW_GENERIC_UNASSIGN_WIDGET = "management/admin/_workflow/includes/unassign.html"
WORKFLOW_UNCLAIM_WIDGET = "management/admin/_workflow/includes/unclaim.html"
WORKFLOW_MINIMAL_REVIEW_WIDGET = "management/admin/_workflow/includes/minimal_review.html"
WORKFLOW_FAIL_WIDGET = "management/admin/_workflow/includes/fail.html"
WORKFLOW_EDIT_WIDGET = "management/admin/_workflow/includes/edit.html"
WORKFLOW_TRIAGED_WIDGET = "management/admin/_workflow/includes/triaged.html"

# Triage workflow components
WORKFLOW_TRIAGE_PAGE = "management/admin/triage.html"
WORKFLOW_TRIAGE_FORM = "management/admin/_workflow/includes/_triage_form.html"
WORKFLOW_TRIAGE_READ_ONLY = "management/admin/_workflow/includes/_triage_overview.html"
WORKFLOW_TRIAGE_FIELD_COMPLIANCE = "management/admin/_workflow/includes/triage_field.html"
WORKFLOW_BUTTONS = "management/admin/_workflow/includes/_triage_buttons.html"
WORKFLOW_TRIAGE_COMPOUND = "management/admin/_workflow/includes/_triage_radio_compound.html"
WORKFLOW_TRIAGE_COMPOUND_BASE = "management/admin/_workflow/includes/_triage_compound_base.html"
WORKFLOW_TRIAGE_REVIEW = "management/admin/_workflow/includes/_triage_review.html"
WORKFLOW_SIMPLE_COMPOUND = "management/admin/_workflow/includes/_simple_compound.html"
WORKFLOW_OPTIONS_AS_BUTTONS_COMPOUND = "management/admin/_workflow/includes/_options_as_buttons_compound.html"
WORKFLOW_TRIAGE_CLAIM_WIDGET = "management/admin/_workflow/includes/_triage_claim.html"

# Triage workflow read-only components
WORKFLOW_TRIAGE_RO_FORM = "management/admin/_workflow/includes/_ro_triage_form.html"
WORKFLOW_READ_ONLY_APPLICATION = "management/admin/_application-form/_workflow_read_only.html"

WORKFLOW_CONTROL_RADIO = "management/admin/_workflow/includes/_radio.html"
WORKFLOW_CONTROL_CHECKBOX = "management/admin/_workflow/includes/_checkbox.html"
WORKFLOW_TRIAGE_CONTROL_CHECKBOX = "management/admin/_workflow/includes/_triage_checkbox.html"
WORKFLOW_TRIAGE_CHECKBOX_QUESTION = "management/admin/_workflow/includes/_triage_checkbox_compound.html"
WORKFLOW_TRIAGE_CONTROL_RADIO = "management/admin/_workflow/includes/_triage_radio.html"
WORKFLOW_RADIO_AS_BUTTONS = "management/admin/_workflow/includes/_radio_as_buttons.html"
WORKFLOW_TRIAGE_EXCEPTIONS_LIST = "management/admin/_workflow/includes/_triage_exceptions_list.html"
WORKFLOW_TRIAGE_DUMMY = "management/admin/_workflow/includes/dummy.html"

WORKFLOW_GENERIC_FIELDSET = "management/admin/_workflow/includes/_generic_fieldset.html"
WORKFLOW_TRIAGE_FIELDSET = "management/admin/_workflow/includes/_triage_fieldset.html"
WORKFLOW_GENERIC_COMPOUND = "management/admin/_workflow/includes/_generic_compound.html"
WORKFLOW_GENERIC_ELEMENT_LIST = "management/admin/_workflow/includes/_generic_elementlist.html"
WORKFLOW_GENERIC_FIELD = "management/admin/_workflow/includes/_generic_field.html"
WORKFLOW_GENERIC_CONTROL = "management/admin/_workflow/includes/_generic_control.html"

WORKFLOW_OVERVIEW_NOTES_FORM = "management/admin/_workflow/includes/_overview_notes_form.html"
WORKFLOW_OVERVIEW_NOTE_COMPOUND = "management/admin/_workflow/includes/_overview_note_compound.html"
WORKFLOW_OVERVIEW_NOTE_TEMPLATE_COMPOUND = "management/admin/_workflow/includes/_overview_note_template.html"

# Read only versions
WORKFLOW_RO_GENERIC_FIELDSET = "management/admin/_workflow/includes/_ro_generic_fieldset.html"
WORKFLOW_RO_GENERIC_COMPOUND = "management/admin/_workflow/includes/_ro_generic_compound.html"
WORKFLOW_RO_INLINE_COMPOUND = "management/admin/_workflow/includes/_ro_inline_compound.html"
WORKFLOW_RO_COMPLIANCE_COMPOUND = "management/admin/_workflow/includes/_ro_compliance_compound.html"
WORKFLOW_RO_GENERIC_FIELD = "management/admin/_workflow/includes/_ro_generic_field.html"
WORKFLOW_RO_NOTE = "management/admin/_workflow/includes/_ro_note.html"
WORKFLOW_RO_LIST_ENTRY_FIELD = "management/admin/_workflow/includes/_ro_list_entry_field.html"
WORKFLOW_RO_JUST_CONTROL_FIELD = "management/admin/_workflow/includes/_ro_just_control_field.html"
WORKFLOW_RO_COMPLIANCE_FIELD = "management/admin/_workflow/includes/_ro_compliance_field.html"
WORKFLOW_RO_RADIO_CONTROL = "management/admin/_workflow/includes/_ro_radio_control.html"
WORKFLOW_RO_GENERIC_CONTROL = "management/admin/_workflow/includes/_ro_generic_control.html"
WORKFLOW_RO_NOTES_TEXT = "management/admin/_workflow/includes/_ro_overview_notes_text.html"

# Reusable application form components
AF_ENTRY_GOUP = "_application-form/includes/_entry_group.html"
AF_ENTRY_GROUP_HORIZONTAL = "_application-form/includes/_entry_group_horizontal.html"
AF_FIELD = "_application-form/includes/_field.html"
AF_GROUP = "_application-form/includes/_group.html"
AF_LIST = "_application-form/includes/_list.html"
FLAG_ENTRY_GROUP = "_application-form/includes/_flag_entry.html"

# Publisher area
PUBLISHER_DRAFTS = "public/publisher/drafts.html"
PUBLISHER_APPLICATION_ALREADY_SUBMITTED = "public/publisher/application_already_submitted.html"
PUBLISHER_APPLICATION_DELETED = "public/publisher/application_deleted.html"
PUBLISHER_XML_HELP = "public/publisher/xml_help.html"
PUBLISHER_CSV_UPLOAD = "public/publisher/journal_csv.html"
PUBLISHER_JOURNAL_SEARCH = "public/publisher/journals.html"
PUBLISHER_LOCKED = "public/publisher/locked.html"
PUBLISHER_ARTICLE_METADATA = "public/publisher/article_metadata.html"
PUBLISHER_PRESERVATION = "public/publisher/preservation.html"
PUBLISHER_PRESERVATION_READONLY = "public/publisher/readonly_preservation.html"
PUBLISHER_UPDATE_REQUESTS = "public/publisher/update_requests.html"
PUBLISHER_XML_UPLOAD = "public/publisher/xml_upload.html"

# Editor Area
EDITOR_APPLICATION_LOCKED = "management/editor/application_locked.html"
EDITOR_YOUR_APPLICATIONS_SEARCH = "management/editor/your_applications.html"
EDITOR_DASHBOARD = "management/editor/dashboard.html"
EDITOR_GROUP_APPLICATIONS_SEARCH = "management/editor/group_applications.html"
EDITOR_UNLOCKED = "management/editor/unlocked.html"

# Utilities
SITE_NOTE = "includes/_site_note.html"

# Email templates
EMAIL_ACCOUNT_CREATED = "email/account_created.jinja2"
EMAIL_PASSWORD_RESET = "email/account_password_reset.jinja2"
EMAIL_NOTIFICATION = "email/notification_email.jinja2"
EMAIL_SCRIPT_TAG_DETECTED = "email/script_tag_detected.jinja2"
EMAIL_EDITOR_APPLICATION_COMPLETED = "email/editor_application_completed.jinja2"
EMAIL_WF_ADMIN_AGE = "email/workflow_reminder_fragments/admin_age_frag.jinja2"
EMAIL_WF_ADMIN_READY = "email/workflow_reminder_fragments/admin_ready_frag.jinja2"
EMAIL_WF_ASSED_AGE = "email/workflow_reminder_fragments/assoc_ed_age_frag.jinja2"
EMAIL_WF_EDITOR_AGE = "email/workflow_reminder_fragments/editor_age_frag.jinja2"
EMAIL_WF_EDITOR_GROUPCOUNT = "email/workflow_reminder_fragments/editor_groupcount_frag.jinja2"
EMAIL_LOGIN_LINK = "email/login_code.jinja2"
EMAIL_LOGIN_LINK_PLAINTEXT = "email/login_code.txt.jinja2"
