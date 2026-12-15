from __future__ import annotations

import string
import uuid
from copy import deepcopy
from datetime import datetime, timedelta
from typing import Callable, Iterable, Union

from unidecode import unidecode

from portality.core import app
from portality.dao import DomainObject
from portality.lib import es_data_mapping, dates, coerce
from portality.lib.coerce import COERCE_MAP
from portality.lib.dates import DEFAULT_TIMESTAMP_VAL, find_earliest_date
from portality.lib.seamless import SeamlessMixin
from portality.models.account import Account
from portality.models.note import Note
from portality.models.v2 import shared_structs
from portality.models.v2.bibjson import JournalLikeBibJSON

from portality.lib.dates import FMT_DATE_STD

JOURNAL_STRUCT = {
    "objects": [
        "admin", "index"
    ],

    "structs": {
        "admin": {
            "fields": {
                "in_doaj": {"coerce": "bool"},
                "ticked": {"coerce": "bool"},
                "current_application": {"coerce": "unicode"},
                "last_full_review": {"coerce": "bigenddate"},
                "last_withdrawn": {"coerce": "utcdatetime"},
                "last_reinstated": {"coerce": "utcdatetime"},
                "last_owner_transfer": {"coerce": "utcdatetime"}
            },
            "lists": {
                "related_applications": {"contains": "object"}
            },
            "structs": {
                "related_applications": {
                    "fields": {
                        "application_id": {"coerce": "unicode"},
                        "date_accepted": {"coerce": "utcdatetime"},
                        "status": {"coerce": "unicode"}
                    }
                },
                "contact": {
                    "name": {"coerce": "unicode"},
                    "email": {"coerce": "unicode"}
                }
            }
        },
        "index": {
            "fields": {
                "publisher_ac": {"coerce": "unicode"},
                "institution_ac": {"coerce": "unicode"}
            }
        }
    }
}



class ContinuationException(Exception):
    pass


class JournalLikeObject(SeamlessMixin, DomainObject):

    # During migration from the old data model to the new data model for journal-like objects, this allows
    # the front-end to continue to work, even if the object sees data which is not in the struct.
    # This can be commented out after any migration which changes the data model
    __SEAMLESS_SILENT_PRUNE__ = app.config.get("SEAMLESS_JOURNAL_LIKE_SILENT_PRUNE", False)
    __SEAMLESS_ALLOW_OTHER_FIELDS__ = app.config.get("SEAMLESS_JOURNAL_LIKE_OTHER_FIELDS", False)

    def __init__(self, *args, **kwargs):
        super(JournalLikeObject, self).__init__(*args, **kwargs)
        self._notes = {}
        self._notes_loaded = False

    @classmethod
    def find_by_issn(cls, issns, in_doaj=None, max=10):
        if not isinstance(issns, list):
            issns = [issns]
        q = JournalQuery()
        q.find_by_issn(issns, in_doaj=in_doaj, max=max)
        result = cls.query(q=q.query)
        # create an array of objects, using cls rather than Journal, which means subclasses can use it too
        records = [cls(**r.get("_source")) for r in result.get("hits", {}).get("hits", [])]
        return records

    @classmethod
    def find_by_issn_exact(cls, issns, in_doaj=None, max=2):
        """
        Finds journal that matches given issns exactly - if no data problems should always be only 1
        """
        if not isinstance(issns, list):
            issns = [issns]
        if len(issns) > 2:
            return []
        q = JournalQuery()
        q.find_by_issn_exact(issns, in_doaj=in_doaj, max=max)
        result = cls.query(q=q.query)
        # create an array of objects, using cls rather than Journal, which means subclasses can use it too
        records = [cls(**r.get("_source")) for r in result.get("hits", {}).get("hits", [])]
        return records

    @classmethod
    def issns_by_owner(cls, owner, in_doaj=None, issn_field=None):
        q = IssnQuery(owner, in_doaj=in_doaj, issn_field=issn_field)
        res = cls.query(q=q.query())
        issns = [term.get("key") for term in res.get("aggregations", {}).get("issns", {}).get("buckets", [])]
        return issns

    @classmethod
    def get_by_owner(cls, owner):
        q = OwnerQuery(owner)
        res = cls.query(q=q.query())
        # get_by_owner() in application.py predates this, but I've made it an override because it does application stuff
        records = [cls(**r.get("_source")) for r in res.get("hits", {}).get("hits", [])]
        return records

    @classmethod
    def issns_by_query(cls, query):
        issns = []
        for j in cls.iterate(query):
            issns += j.known_issns()
        return issns

    @classmethod
    def find_by_journal_url(cls, url, in_doaj=None, max=10):
        q = JournalURLQuery(url, in_doaj, max)
        result = cls.query(q=q.query())
        # create an array of objects, using cls rather than Journal, which means subclasses can use it too
        records = [cls(**r.get("_source")) for r in result.get("hits", {}).get("hits", [])]
        return records

    @classmethod
    def recent(cls, max=10):
        q = RecentJournalsQuery(max)
        result = cls.query(q=q.query())
        # create an array of objects, using cls rather than Journal, which means subclasses can use it too
        records = [cls(**r.get("_source")) for r in result.get("hits", {}).get("hits", [])]
        return records

    ############################################
    ## base property methods

    @property
    def data(self):
        return self.__seamless__.data

    @property
    def has_apc(self):
        return self.__seamless__.get_single("bibjson.apc.has_apc")

    @property
    def id(self):
        return self.__seamless__.get_single("id")

    def set_id(self, id=None):
        if id is None:
            id = self.makeid()
        self.__seamless__.set_with_struct("id", id)

    def set_created(self, date=None):
        if date is None:
            date = dates.now_str()
        self.__seamless__.set_with_struct("created_date", date)

    @property
    def created_date(self):
        return self.__seamless__.get_single("created_date")

    @property
    def created_timestamp(self):
        return self.__seamless__.get_single("created_date", coerce=coerce.to_datestamp())

    def set_last_updated(self, date=None):
        if date is None:
            date = dates.now_str()
        self.__seamless__.set_with_struct("last_updated", date)

    @property
    def last_updated(self):
        return self.__seamless__.get_single("last_updated")

    @property
    def last_updated_timestamp(self):
        return self.__seamless__.get_single("last_updated", coerce=coerce.to_datestamp())

    def last_updated_since(self, days=0):
        return self.last_updated_timestamp > (dates.now() - timedelta(days=days))

    def set_last_manual_update(self, date=None):
        if date is None:
            date = dates.now_str()
        self.__seamless__.set_with_struct("last_manual_update", date)

    @property
    def last_manual_update(self):
        return self.__seamless__.get_single("last_manual_update")

    def last_manually_updated_since(self, days=0):
        return self.last_manual_update_timestamp > (datetime.utcnow() - timedelta(days=days))

    @property
    def last_manual_update_timestamp(self):
        return self.__seamless__.get_single("last_manual_update", coerce=coerce.to_datestamp())

    @property
    def most_urgent_flag_deadline_timestamp(self):
        fn = coerce.to_datestamp()
        return fn(self.most_urgent_flag_deadline)
        # return self.__seamless__.get_single("most_urgent_flag_deadline", coerce=coerce.to_datestamp())

    def has_been_manually_updated(self):
        lmut = self.last_manual_update_timestamp
        if lmut is None:
            return False
        return lmut > datetime.utcfromtimestamp(0)

    def set_date_applied(self, date=None):
        if date is None:
            date = dates.now_str()
        self.__seamless__.set_with_struct("admin.date_applied", date)

    @property
    def date_applied(self):
        return self.__seamless__.get_single("admin.date_applied")

    @property
    def date_applied_timestamp(self):
        return self.__seamless__.get_single("admin.date_applied", coerce=coerce.to_datestamp())

    @date_applied.setter
    def date_applied(self, val):
        self.__seamless__.set_with_struct("admin.date_applied", val)

    def has_oa_start_date(self):
        return self.__seamless__.get_single("bibjson.oa_start", default=False)

    @property
    def owner(self):
        return self.__seamless__.get_single("admin.owner")

    def set_owner(self, owner):
        self.__seamless__.set_with_struct("admin.owner", owner)

    def remove_owner(self):
        self.__seamless__.delete("admin.owner")

    @property
    def owner_account(self):
        if self.owner:
            return Account.pull(self.owner)
        return None

    @property
    def editor_group(self):
        return self.__seamless__.get_single("admin.editor_group")

    def set_editor_group(self, eg):
        self.__seamless__.set_with_struct("admin.editor_group", eg)

    def remove_editor_group(self):
        self.__seamless__.delete("admin.editor_group")

    @property
    def editor(self):
        return self.__seamless__.get_single("admin.editor")

    def set_editor(self, ed):
        self.__seamless__.set_with_struct("admin.editor", ed)

    def remove_editor(self):
        self.__seamless__.delete('admin.editor')

    @property
    def contact(self):
        return self.__seamless__.get_single("admin.contact")

    @property
    def contact_name(self):
        return self.__seamless__.get_single("admin.contact.name")

    @contact_name.setter
    def contact_name(self, name):
        self.__seamless__.set_with_struct("admin.contact.name", name)

    @property
    def contact_email(self):
        return self.__seamless__.get_single("admin.contact.email")

    @contact_email.setter
    def contact_email(self, email):
        self.__seamless__.set_with_struct("admin.contact.email", email)

    def set_contact(self, name, email):
        self.contact_name = name
        self.contact_email = email

    def remove_contact(self):
        self.__seamless__.delete("admin.contact")

    #### Notes methods

    def add_note(self, note:str, date=None, id=None, author_id=None,
                 assigned_to=None, deadline=None):
        if id == "": id = None
        if not author_id: author_id = None
        if not assigned_to: assigned_to = None
        if not deadline: deadline = None

        if not date:
            date = dates.now_str()

        note_obj = Note()
        note_obj.set_created(date)
        note_obj.note = note
        if author_id is not None:
            note_obj.author_id = author_id

        note_obj.resource_type = self.__type__
        if self.id is None:
            self.set_id(self.makeid())
        note_obj.resource_id = self.id

        match_id = None
        created_date = None
        for existing in self.notes:
            # if we've been given the id, look for a note with that ID
            if id is not None and existing.get("id") == id:
                match_id = id
                created_date = existing.get("date")
                break

        if match_id is None:
            for existing in self.notes:
                note_match = existing.get("note") == note_obj.note
                author_match = existing.get("author_id") == note_obj.author_id
                date_match = existing.get("date") == date
                if note_match and author_match and date_match:
                    match_id = existing.get("id")
                    break

        # If there is no duplicate note, just go ahead.  Otherwise we're not going
        # to set this note
        if match_id is None:
            if id is not None:
                note_obj.set_id(id)
            else:
                note_obj.set_id(self.makeid())

            self._notes[note_obj.id] = note_obj
            self.__seamless__.delete_from_list("admin.note_ids", note_obj.id)
            self.__seamless__.add_to_list_with_struct("admin.note_ids", note_obj.id)
        else:
            note_obj.set_id(match_id)
            note_obj.set_created(created_date)
            self._notes[note_obj.id] = note_obj

        if assigned_to is not None or deadline is not None:
            # this is a flag
            self.set_flag(note_obj.id, assigned_to, deadline)

        return note_obj

    def add_note_by_dict(self, note):
        return self.add_note(note=note.get("note"), date=note.get("date"),
                             id=note.get("id"), author_id=note.get("author_id"),
                             assigned_to=note.get("assigned_to"), deadline=note.get("deadline"))

    def remove_note(self, note:Union[Note, dict]):
        nid = None
        if isinstance(note, Note):
            nid = note.id
        else:
            nid = note["id"]

        self.remove_note_by_id(nid)

    def remove_note_by_id(self, note_id:str):
        """
        Remove a note by its ID.
        :param note_id: The ID of the note to remove.
        """
        self._notes[note_id] = False
        self.__seamless__.delete_from_list("admin.note_ids", note_id)

        if self.flag_note_id == note_id:
            self.delete_flag()

    def get_note_by_id(self, note_id:str):
        if not self._notes_loaded:
            self._load_notes()
        return self._note_to_legacy_dict(self._notes.get(note_id))

    def set_notes(self, notes:Union[list[Note], list[dict], Note, dict]):
        if not isinstance(notes, list):
            notes = [notes]

        # if there were any notes, we need to mark them for removal
        for nid in self._notes:
            self._notes[nid] = False

        self._notes_loaded = True
        ids = []

        for n in notes:
            assigned_to = None
            deadline = None

            if isinstance(n, dict):
                if "flag" in n:
                    assigned_to = n["flag"].get("assigned_to")
                    deadline = n["flag"].get("deadline")
                    del n["flag"]
                if "date" in n:
                    n["created_date"] = n["date"]
                    del n["date"]
                n = Note(**n)

            n.resource_type = self.__type__
            if self.id is None:
                self.set_id(self.makeid())
            n.resource_id = self.id

            if not n.id:
                n.set_id(self.makeid())

            if assigned_to is not None or deadline is not None:
                # this is a note with a flag
                self.set_flag(n.id, assigned_to, deadline)

            self._notes[n.id] = n
            ids.append(n.id)

        self.__seamless__.set_list("admin.note_ids", ids)

    def remove_notes(self):
        for n in self._notes.keys():
            self.remove_note_by_id(n)

    def _note_to_legacy_dict(self, note, flag=None):
        d = deepcopy(note.data)
        if "created_date" in d:
            d["date"] = d["created_date"]
            del d["created_date"]
        if "last_updated" in d:
            del d["last_updated"]
        if "resource_type" in d:
            del d["resource_type"]
        if "resource_id" in d:
            del d["resource_id"]
        if flag is None:
            flag = self.__seamless__.get_single("admin.flag")
        if flag is not None:
            if flag["note_id"] == note.id:
                d.update({"flag": deepcopy(flag)})
                del d["flag"]["note_id"]
        return d

    @property
    def notes(self):
        if not self._notes_loaded:
            self._load_notes()

        flag = self.__seamless__.get_single("admin.flag")
        if flag is None:
            return [self._note_to_legacy_dict(n) for n in self._notes.values() if n]

        raw = []
        for n in self._notes.values():
            if not n:
                continue
            raw.append(self._note_to_legacy_dict(n, flag))
        return raw

    @property
    def note_objects(self) -> list[Note]:
        if not self._notes_loaded:
            self._load_notes()
        return [n for n in self._notes.values() if n]

    @property
    def ordered_note_objects(self) -> list[Note]:
        notes = self.note_objects
        return self._order_note_objects(notes)

    @property
    def note_ids(self):
        return self.__seamless__.get_list("admin.note_ids")

    @property
    def notes_except_flags(self):
        return [note for note in self.notes if not note.get("flag") or not note["flag"].get("assigned_to")]

    @property
    def flags(self):
        return [note for note in self.notes if note.get("flag") and note["flag"].get("assigned_to")]

    def get_detached_notes(self):
        """
        Get a copy of all this record's notes, with their identifying information removed

        Useful for creating copies of objects, where we have copied the note content, but not the
        references/ids
        :return:
        """
        detached = []
        for n in self.notes:
            n_copy = deepcopy(n)
            if "id" in n_copy:
                del n_copy["id"]
            if "flag" in n_copy:
                del n_copy["flag"]
            detached.append(n_copy)
        return detached

    @property
    def flag_assignee(self):
        return self.__seamless__.get_single("admin.flag.assigned_to")

    @property
    def flag_note_id(self):
        return self.__seamless__.get_single("admin.flag.note_id")

    @property
    def flag_deadline(self):
        return self.__seamless__.get_single("admin.flag.deadline")

    @property
    def is_flagged(self):
        return self.__seamless__.get_single("admin.flag") is not None

    def set_flag(self, note_id, assigned_to=None, deadline=None):
        flag = {"note_id": note_id}
        if assigned_to is not None:
            flag["assigned_to"] = assigned_to
        if deadline is not None:
            flag["deadline"] = deadline
        self.__seamless__.set_with_struct("admin.flag", flag)
        is_it_there = self.__seamless__.get_single("admin.flag")
        return flag

    def resolve_flag(self, flag_id, updated_note, date, author):
        flag = self.get_note_by_id(flag_id)
        if flag:
            self.remove_note_by_id(flag_id)
            return self.add_note(updated_note, flag.get("date"), flag_id, flag.get("author_id"))
        else:
            return None

    def delete_flag_and_note(self):
        nid = self.flag_note_id
        if nid is not None:
            self.remove_note_by_id(nid)

    def delete_flag(self):
        self.__seamless__.delete("admin.flag")

    @property
    def most_urgent_flag_deadline(self):
        flag = self.__seamless__.get_single("admin.flag")
        if flag is None:
            return dates.far_in_the_future()

        deadlines = [flag.get("deadline")] if flag.get("deadline") else []

        # Find the flag with the earliest deadline
        if not len(deadlines):
            return dates.far_in_the_future()  # Dummy date for least urgent date

        earliest_flag_deadline = find_earliest_date(deadlines, dates_format=FMT_DATE_STD)

        return earliest_flag_deadline

    @property
    def ordered_notes(self):
        """Orders notes by newest first"""
        notes = self.notes
        return self._order_notes(notes)

    @property
    def ordered_notes_except_flags(self):
        notes = self.notes_except_flags
        return self._order_notes(notes)

    def _order_note_objects(self, notes:list[Note]) -> list[Note]:
        clusters = {}
        for note in notes:
            if not note.created_date:
                note.set_created(DEFAULT_TIMESTAMP_VAL)  # this really means something is broken with note date setting, which needs to be fixed
            if note.created_date not in clusters:
                clusters[note.created_date] = [note]
            else:
                clusters[note.created_date].append(note)

        ordered_keys = sorted(list(clusters.keys()), reverse=True)
        ordered = []
        for key in ordered_keys:
            clusters[key].reverse()
            ordered += clusters[key]
        return ordered

    def _order_notes(self, notes):
        clusters = {}
        for note in notes:

            if "date" not in note:
                note["date"] = DEFAULT_TIMESTAMP_VAL  # this really means something is broken with note date setting, which needs to be fixed
            if note["date"] not in clusters:
                clusters[note["date"]] = [note]
            else:
                clusters[note["date"]].append(note)

        ordered_keys = sorted(list(clusters.keys()), reverse=True)
        ordered = []
        for key in ordered_keys:
            clusters[key].reverse()
            ordered += clusters[key]
        return ordered

    def _persist_notes(self):
        for nid, n in self._notes.items():
            if n is False:
                Note.remove_by_id(nid)
            elif n is not None:
                n.save()

    def _load_notes(self):
        for n in self.note_ids:
            if n not in self._notes:
                self._notes[n] = Note.pull(n)
        self._notes_loaded = True

    #### end of notes methods

    def bibjson(self):
        bj = self.__seamless__.get_single("bibjson")
        if bj is None:
            self.__seamless__.set_single("bibjson", {})
            bj = self.__seamless__.get_single("bibjson")
        return JournalLikeBibJSON(bj)

    def set_bibjson(self, bibjson):
        bibjson = bibjson.data if isinstance(bibjson, JournalLikeBibJSON) else bibjson
        self.__seamless__.set_with_struct("bibjson", bibjson)

    def save(self, *args, **kwargs):
        res = super(JournalLikeObject, self).save(**kwargs)
        self._persist_notes()
        return res

    ######################################################
    ## DEPRECATED METHODS

    def known_issns(self):
        """
        DEPRECATED

        all issns this journal is known by

        This used to mean "all issns the journal has ever been known by", but that definition has changed since
        continuations have been separated from the single journal object model.

        Now this is just a proxy for self.bibjson().issns()
        """
        return self.bibjson().issns()

    def get_latest_contact_name(self):
        return self.contact_name

    def get_latest_contact_email(self):
        return self.contact_email

    def add_contact(self, name, email):
        self.set_contact(name, email)

    def remove_contacts(self):
        self.remove_contact()

    ######################################################
    ## internal utility methods

    def _generate_index(self):
        # the index fields we are going to generate
        titles = []
        subjects = []
        schema_subjects = []
        schema_codes = []
        schema_codes_tree = []
        classification = []
        langs = []
        country = None
        license = []
        publisher = []
        classification_paths = []
        unpunctitle = None
        asciiunpunctitle = None
        continued = "No"
        has_editor_group = "No"
        has_editor = "No"
        is_flagged = False
        flag_assignees = []
        most_urgent_flag_deadline = dates.far_in_the_future()

        # the places we're going to get those fields from
        cbib = self.bibjson()

        # get the title out of the current bibjson
        if cbib.title is not None:
            titles.append(cbib.title)
        if cbib.alternative_title:
            titles.append(cbib.alternative_title)

        # get the subjects and concatenate them with their schemes from the current bibjson
        for subs in cbib.subject:
            scheme = subs.get("scheme")
            term = subs.get("term")
            if term:
                subjects.append(term)
                schema_subjects.append(scheme + ":" + term)
                classification.append(term)
            if "code" in subs:
                schema_codes.append(scheme + ":" + subs.get("code"))

        # now expand the classification to hold all its parent terms too
        additional = []
        for c in classification:
            tp = cbib.term_path(c)
            if tp is not None:
                additional += tp
        classification += additional

        # add the keywords to the non-schema subjects (but not the classification)
        subjects += cbib.keywords

        # get the bibjson object to convert the languages to the english form
        langs = cbib.language_name()

        # get the english name of the country
        country = cbib.country_name()

        # get the type of the licenses
        for l in cbib.licences:
            license.append(l.get("type"))

        # check for any flags
        is_flagged = self.is_flagged

        # FIXME: essentially this first index entry is redundant now, as flag_assignee is
        # singular in this updated model
        flag_assignees = [self.flag_assignee]
        most_urgent_flag_deadline = self.most_urgent_flag_deadline

        # deduplicate the lists
        titles = list(set(titles))
        subjects = list(set(subjects))
        schema_subjects = list(set(schema_subjects))
        classification = list(set(classification))
        license = list(set(license))
        schema_codes = list(set(schema_codes))

        # get the full classification paths for the subjects
        classification_paths = cbib.lcc_paths()
        schema_codes_tree = cbib.lcc_codes_full_list()

        # create an unpunctitle
        if cbib.title is not None:
            throwlist = string.punctuation + '\n\t'
            unpunctitle = "".join(c for c in cbib.title if c not in throwlist).strip()
            try:
                asciiunpunctitle = unidecode(unpunctitle)
            except:
                asciiunpunctitle = unpunctitle

        # record if this journal object is a continuation
        if len(cbib.replaces) > 0 or len(cbib.is_replaced_by) > 0:
            continued = "Yes"

        if self.editor_group is not None:
            has_editor_group = "Yes"

        if self.editor is not None:
            has_editor = "Yes"

        # build the index part of the object
        index = {}

        if country is not None:
            index["country"] = country
        if unpunctitle is not None:
            index["unpunctitle"] = unpunctitle
        if asciiunpunctitle is not None:
            index["asciiunpunctitle"] = asciiunpunctitle
        if is_flagged:
            index["is_flagged"] = is_flagged
            index["flag_assignees"] = flag_assignees
            if most_urgent_flag_deadline:
                index["most_urgent_flag_deadline"] = most_urgent_flag_deadline
        index["continued"] = continued
        index["has_editor_group"] = has_editor_group
        index["has_editor"] = has_editor

        index["issn"] = cbib.issns()

        if len(titles) > 0:
            index["title"] = titles
        if len(subjects) > 0:
            index["subject"] = subjects
        if len(schema_subjects) > 0:
            index["schema_subject"] = schema_subjects
        if len(classification) > 0:
            index["classification"] = classification
        if len(langs) > 0:
            index["language"] = langs
        if len(license) > 0:
            index["license"] = license
        if len(classification_paths) > 0:
            index["classification_paths"] = classification_paths
        if len(schema_codes) > 0:
            index["schema_code"] = schema_codes
        if len(schema_codes_tree) > 0:
            index["schema_codes_tree"] = schema_codes_tree

        self.__seamless__.set_with_struct("index", index)

        # also add the admin index fields

        # index the content of the notes
        admin_index = {}

        notes = []
        note_objects = self.note_objects
        for n in note_objects:
            notes.append(n.note)

        if len(notes) > 0:
            admin_index["notes"] = notes

        self.__seamless__.set_with_struct("admin.index", admin_index)

class Journal(JournalLikeObject):
    __type__ = "journal"

    __SEAMLESS_STRUCT__ = [
        shared_structs.JOURNAL_BIBJSON,
        shared_structs.SHARED_JOURNAL_LIKE,
        JOURNAL_STRUCT
    ]

    __SEAMLESS_COERCE__ = COERCE_MAP

    def __init__(self, **kwargs):
        # FIXME: hack, to deal with ES integration layer being improperly abstracted
        if "_source" in kwargs:
            kwargs = kwargs["_source"]
        # FIXME: I have taken this out for the moment, as I'm not sure it's what we should be doing
        # if kwargs:
        #    self.add_autogenerated_fields(**kwargs)
        super(Journal, self).__init__(raw=kwargs)

    @classmethod
    def add_autogenerated_fields(cls, **kwargs):
        bib = kwargs["bibjson"]
        if "apc" in bib and bib["apc"] != '':
            bib["apc"]["has_apc"] = len(bib["apc"]["max"]) != 0
        else:
            bib["apc"] = {"has_apc": False}
        if "deposit_policy" in bib and bib["deposit_policy"] != []:
            bib["deposit_policy"]["has_policy"] = True
        else:
            ##change made in https://github.com/DOAJ/doaj/commit/e507123f423fe16fd270744055da0129e2b32005
            bib["deposit_policy"] = {"has_policy": False}
        if "other_charges" in bib and bib["other_charges"] != '':
            bib["other_charges"]["has_other_charges"] = bib["other_charges"]["url"] is not None
        else:
            bib["other_charges"] = {"has_other_charges": False}
        if "copyright" in bib and bib["copyright"]["url"] != '':
            bib["copyright"]["author_retains"] = bib["copyright"]["url"] is not None
        else:
            bib["copyright"] = {"author_retains": False}
        if "pid_scheme" in bib and bib["pid_scheme"] != '':
            bib["pid_scheme"]["has_pid_scheme"] = len(bib["pid_scheme"]["scheme"]) != 0
        else:
            bib["pid_scheme"] = {"has_pid_scheme": False}
        if "preservation" in bib and bib["preservation"] != '':
            bib["preservation"]["has_preservation"] = (len(bib["preservation"]) != 0 or
                                                       bib["national_library"] is not None)
        else:
            bib["preservation"] = {"has_preservation": True}

    #####################################################
    ## Journal-specific data access methods

    @classmethod
    def all_in_doaj(cls, page_size=5000):
        q = JournalQuery()
        return cls.iterate(q.all_in_doaj(), page_size=page_size, wrap=True, keepalive='5m')

    @classmethod
    def find_by_publisher(cls, publisher, exact=True):
        q = PublisherQuery(publisher, exact)
        result = cls.query(q=q.query())
        records = [Journal(**r.get("_source")) for r in result.get("hits", {}).get("hits", [])]
        return records

    @classmethod
    def find_by_title(cls, title):
        q = TitleQuery(title)
        result = cls.query(q=q.query())
        records = [Journal(**r.get("_source")) for r in result.get("hits", {}).get("hits", [])]
        return records

    @classmethod
    def delete_selected(cls, query, articles=False, snapshot_journals=True, snapshot_articles=True):
        if articles:
            # list the issns of all the journals
            issns = cls.issns_by_query(query)

            # issue a delete request over all the articles by those issns
            from portality.models import Article
            Article.delete_by_issns(issns, snapshot=snapshot_articles)

        # snapshot the journal record
        if snapshot_journals:
            js = cls.iterate(query, page_size=1000)
            for j in js:
                j.snapshot()

        # finally issue a delete request against the journals
        cls.delete_by_query(query)

    @classmethod
    def add_mapping_extensions(cls, default_mappings: dict):
        default_mappings_copy = deepcopy(default_mappings)
        mapping_extensions = app.config.get("DATAOBJ_TO_MAPPING_COPY_TO_EXTENSIONS")
        for key, value in mapping_extensions.items():
            if key in default_mappings_copy:
                default_mappings_copy[key] = {**default_mappings_copy[key], **value}
        return default_mappings_copy

    def all_articles(self):
        from portality.models import Article
        return Article.find_by_issns(self.known_issns())

    def article_stats(self):
        from portality.models import Article
        q = ArticleStatsQuery(self.known_issns())
        data = Article.query(q=q.query())
        hits = data.get("hits", {})
        total = hits.get("total", {}).get('value', 0)
        latest = None
        if total > 0:
            latest = hits.get("hits", [])[0].get("_source").get("created_date")
        return {
            "total": total,
            "latest": latest
        }

    def mappings(self):
        return es_data_mapping.create_mapping(self.__seamless_struct__.raw, MAPPING_OPTS)

    ############################################
    ## base property methods

    @property
    def toc_id(self):
        id_ = self.bibjson().get_preferred_issn()
        if not id_:
            id_ = self.id
        return id_

    ############################################################
    ## revision history methods

    def snapshot(self):
        from portality.models import JournalHistory

        snap = deepcopy(self.data)
        if "id" in snap:
            snap["about"] = snap["id"]
            del snap["id"]
        if "index" in snap:
            del snap["index"]
        if "last_updated" in snap:
            del snap["last_updated"]
        if "created_date" in snap:
            del snap["created_date"]

        hist = JournalHistory(**snap)
        hist.save()

    #######################################################################
    ## Conversion methods

    def make_continuation(self, type, eissn=None, pissn=None, title=None):
        # check that the type is one we know.  Must be either 'replaces' or 'is_replaced_by'
        if type not in ["replaces", "is_replaced_by"]:
            raise ContinuationException("type must be one of 'replaces' or 'is_replaced_by'")

        if eissn is None and pissn is None:
            raise ContinuationException("You must create a continuation with at least one issn")

        # take a copy of the raw data for this journal, and the issns for this journal
        raw_cont = deepcopy(self.data)
        bibjson = self.bibjson()
        issns = bibjson.issns()
        cissns = []

        # make a new instance of the journal - this will be our continuation
        del raw_cont["id"]
        del raw_cont["created_date"]
        del raw_cont["last_updated"]
        j = Journal(**raw_cont)

        # ensure that the journal is NOT in doaj.  That will be for the admin to decide
        j.set_in_doaj(False)

        # get a copy of the continuation's bibjson, then remove the existing issns
        cbj = j.bibjson()
        del cbj.eissn
        del cbj.pissn

        # also remove any existing continuation information
        del cbj.replaces
        del cbj.is_replaced_by
        del cbj.discontinued_date

        # now write the new identifiers
        if eissn is not None and eissn != "":
            cissns.append(eissn)
            cbj.eissn = eissn
        if pissn is not None and pissn != "":
            cissns.append(pissn)
            cbj.pissn = pissn

        # update the title
        if title is not None:
            cbj.title = title

        # now add the issns of the original journal in the appropriate field
        #
        # This is a bit confusing - because we're asking this of a Journal object, the relationship type we're asking
        # for relates to this journal, not to the continuation we are creating.  This means that when setting the
        # new continuations properties, we have to do the opposite to what we do to the journal's properties
        #
        # "replaces" means that the current journal replaces the new continuation
        if type == "replaces":
            bibjson.replaces = cissns
            cbj.is_replaced_by = issns

        # "is_replaced_by" means that the current journal is replaced by the new continuation
        elif type == "is_replaced_by":
            bibjson.is_replaced_by = cissns
            cbj.replaces = issns

        # save this journal
        self.save()

        # save the continuation, and return a copy to the caller
        j.save()
        return j

    ####################################################
    ## admin data methods

    def is_in_doaj(self):
        return self.__seamless__.get_single("admin.in_doaj", default=False)

    def set_in_doaj(self, value):
        self.__seamless__.set_with_struct("admin.in_doaj", value)

    def is_ticked(self):
        return self.__seamless__.get_single("admin.ticked", default=False)

    def set_ticked(self, ticked):
        self.__seamless__.set_with_struct("admin.ticked", ticked)

    @property
    def current_application(self):
        return self.__seamless__.get_single("admin.current_application")

    def set_current_application(self, application_id):
        self.__seamless__.set_with_struct("admin.current_application", application_id)

    def remove_current_application(self):
        self.__seamless__.delete("admin.current_application")

    # Related Applications Functions
    ###########

    @property
    def related_applications(self):
        return self.__seamless__.get_list("admin.related_applications")

    def add_related_application(self, application_id, date_accepted=None, status=None):
        obj = {"application_id": application_id}
        self.__seamless__.delete_from_list("admin.related_applications", matchsub=obj)
        if date_accepted is not None:
            obj["date_accepted"] = date_accepted
        if status is not None:
            obj["status"] = status
        self.__seamless__.add_to_list_with_struct("admin.related_applications", obj)

    def set_related_applications(self, related_applications_records):
        self.__seamless__.set_with_struct("admin.related_applications", related_applications_records)

    def remove_related_applications(self):
        self.__seamless__.delete("admin.related_applications")

    def remove_related_application(self, application_id):
        self.set_related_applications([r for r in self.related_applications
                                       if r.get("application_id") != application_id])

    def related_application_record(self, application_id):
        for record in self.related_applications:
            if record.get("application_id") == application_id:
                return record
        return None

    def latest_related_application_id(self):
        related = self.related_applications
        if len(related) == 0:
            return None
        if len(related) == 1:
            return related[0].get("application_id")
        sorted(related, key=lambda x: x.get("date_accepted", DEFAULT_TIMESTAMP_VAL))
        return related[0].get("application_id")

    @property
    def last_update_request(self):
        related = self.related_applications_ordered
        if related is None:
            return None
        return related[0].get("date_accepted", DEFAULT_TIMESTAMP_VAL)

    @property
    def related_applications_ordered(self):
        related = self.related_applications
        if len(related) == 0:
            return None
        sorted(related, key=lambda x: x.get("date_accepted", DEFAULT_TIMESTAMP_VAL))
        return related

    ########

    @property
    def last_full_review(self):
        return self.__seamless__.get_single("admin.last_full_review")

    @property
    def last_full_review_timestamp(self):
        return self.__seamless__.get_single("admin.last_full_review", coerce=coerce.to_datestamp())

    @last_full_review.setter
    def last_full_review(self, value):
        self.__seamless__.set_with_struct("admin.last_full_review", value)

    @property
    def last_withdrawn(self):
        return self.__seamless__.get_single("admin.last_withdrawn")

    @property
    def last_withdrawn_timestamp(self):
        return self.__seamless__.get_single("admin.last_withdrawn", coerce=coerce.to_datestamp())

    @last_withdrawn.setter
    def last_withdrawn(self, value):
        self.__seamless__.set_with_struct("admin.last_withdrawn", value)

    @property
    def last_reinstated(self):
        return self.__seamless__.get_single("admin.last_reinstated")

    @property
    def last_reinstated_timestamp(self):
        return self.__seamless__.get_single("admin.last_reinstated", coerce=coerce.to_datestamp())

    @last_reinstated.setter
    def last_reinstated(self, value):
        self.__seamless__.set_with_struct("admin.last_reinstated", value)

    @property
    def last_owner_transfer(self):
        return self.__seamless__.get_single("admin.last_owner_transfer")

    @property
    def last_owner_transfer_timestamp(self):
        return self.__seamless__.get_single("admin.last_owner_transfer", coerce=coerce.to_datestamp())

    @last_owner_transfer.setter
    def last_owner_transfer(self, value):
        self.__seamless__.set_with_struct("admin.last_owner_transfer", value)

    ########################################################################
    ## Functions for handling continuations


    def _get_continuations(self, issns,
                           get_sub_journals: Callable,
                           journal_caches: set[str] = None) -> Iterable['Journal']:
        """

        Parameters
        ----------
        issns
        get_sub_journals
        journal_caches
            contain completed journals ids, avoid infinite recursion by passing a
            set of journal objects that have already been processed
        """
        journal_caches = journal_caches or set()
        journal_caches.add(self.id)
        journals = self.q2obj(q=ContinuationQuery(issns).query())
        journals = [j for j in journals if j.id not in journal_caches]
        journal_caches.update({j.id for j in journals})

        subjournals = []
        for j in journals:
            subjournals += get_sub_journals(j, journal_caches)

        return journals + subjournals

    def get_future_continuations(self, journal_caches: set[str]=None) -> Iterable['Journal']:
        return self._get_continuations(self.bibjson().is_replaced_by,
                                       lambda j, jc: j.get_future_continuations(jc),
                                       journal_caches=journal_caches)

    def get_past_continuations(self, journal_caches: set[str]=None) -> Iterable['Journal']:
        return self._get_continuations(self.bibjson().replaces,
                                       lambda j, jc: j.get_past_continuations(jc),
                                       journal_caches=journal_caches)

    #######################################################################

    #####################################################
    ## operations we can do to the journal

    def calculate_tick(self):
        created_date = self.created_date
        last_update_request = self.last_update_request

        tick_threshold = app.config.get("TICK_THRESHOLD", '2014-03-19T00:00:00Z')
        threshold = dates.parse(tick_threshold)

        if created_date is None:  # don't worry about the last_update_request date - you can't update unless you've been created!
            # we haven't even saved the record yet.  All we need to do is check that the tick
            # threshold is in the past (which I suppose theoretically it could not be), then
            # set it
            if dates.now() >= threshold:
                self.set_ticked(True)
            else:
                self.set_ticked(False)
            return

        # otherwise, this is an existing record, and we just need to update it

        # convert the strings to datetime objects
        created = dates.parse(created_date)
        lud = None
        if last_update_request is not None:
            lud = dates.parse(last_update_request)

        if created >= threshold and self.is_in_doaj():
            self.set_ticked(True)
            return

        if lud is not None and lud >= threshold and self.is_in_doaj():
            self.set_ticked(True)
            return

        self.set_ticked(False)

    def propagate_in_doaj_status_to_articles(self):
        for article in self.all_articles():
            article.set_in_doaj(self.is_in_doaj())
            article.save()

    def prep(self, is_update=True):
        self._ensure_in_doaj()
        self.calculate_tick()
        self._generate_index()
        self._calculate_has_apc()
        self._generate_autocompletes()
        if is_update:
            self.set_last_updated()

    def save(self, snapshot=True, sync_owner=True, update_last_updated=True, **kwargs):
        self.prep(is_update=update_last_updated)
        self.verify_against_struct()
        if sync_owner:
            self._sync_owner_to_application()
        res = super(Journal, self).save(update_last_updated=update_last_updated, **kwargs)
        if snapshot:
            self.snapshot()
        return res

    ######################################################
    ## internal utility methods

    def _generate_autocompletes(self):
        bj = self.bibjson()
        publisher = bj.publisher
        institution = bj.institution

        if publisher is not None:
            self.__seamless__.set_with_struct("index.publisher_ac", publisher.lower())

        if institution is not None:
            self.__seamless__.set_with_struct("index.institution_ac", institution.lower())

    def _ensure_in_doaj(self):
        if self.__seamless__.get_single("admin.in_doaj", default=None) is None:
            self.set_in_doaj(False)

    def _sync_owner_to_application(self):
        if self.current_application is None:
            return
        from portality.models.v2.application import Application
        ca = Application.pull(self.current_application)
        if ca is not None and ca.owner != self.owner:
            ca.set_owner(self.owner)
            ca.save(sync_owner=False)

    def _calculate_has_apc(self):
        # work out of the journal has an apc
        has_apc = "No Information"
        apc_present = self.bibjson().has_apc
        if apc_present:
            has_apc = "Yes"
        elif self.is_ticked():  # Because if an item is not ticked we want to say "No Information"
            has_apc = "No"

        self.__seamless__.set_with_struct("index.has_apc", has_apc)


MAPPING_OPTS = {
    "dynamic": None,
    "coerces": Journal.add_mapping_extensions(app.config["DATAOBJ_TO_MAPPING_DEFAULTS"]),
    "exceptions": {**app.config["ADMIN_NOTES_SEARCH_MAPPING"], **app.config["JOURNAL_EXCEPTION_MAPPING"]},
    "additional_mappings": app.config["ADMIN_NOTES_INDEX_ONLY_FIELDS"]
}


########################################################
## Data Access Queries

class JournalQuery(object):
    """
    wrapper around the kinds of queries we want to do against the journal type
    """
    issn_query = {
        "track_total_hits": True,
        "query": {
            "bool": {
                "must": [
                    {
                        "terms": {"index.issn.exact": "<issn>"}
                    }
                ]
            }
        }
    }

    must_query = {
        "track_total_hits": True,
        "query": {
            "bool": {
                "must": [
                ]
            }
        }
    }

    all_doaj = {
        "track_total_hits": True,
        "query": {
            "bool": {
                "must": [
                    {"term": {"admin.in_doaj": True}}
                ]
            }
        }
    }

    _minified_fields = ["id", "bibjson.title", "last_updated"]

    def __init__(self, minified=False, sort_by_title=False):
        self.query = None
        self.minified = minified
        self.sort_by_title = sort_by_title

    def find_by_issn(self, issns, in_doaj=None, max=10):
        self.query = deepcopy(self.issn_query)
        self.query["query"]["bool"]["must"][0]["terms"]["index.issn.exact"] = issns
        if in_doaj is not None:
            self.query["query"]["bool"]["must"].append({"term": {"admin.in_doaj": in_doaj}})
        self.query["size"] = max

    def find_by_issn_exact(self, issns, in_doaj=None, max=10):
        self.query = deepcopy(self.must_query)
        for issn in issns:
            self.query["query"]["bool"]["must"].append({"term": {"index.issn.exact": issn}})
        if in_doaj is not None:
            self.query["query"]["bool"]["must"].append({"term": {"admin.in_doaj": in_doaj}})
        self.query["size"] = max

    def all_in_doaj(self):
        q = deepcopy(self.all_doaj)
        if self.minified:
            q["fields"] = self._minified_fields
        if self.sort_by_title:
            q["sort"] = [{"bibjson.title.exact": {"order": "asc"}}]
        return q


class JournalURLQuery(object):
    def __init__(self, url, in_doaj=None, max=10):
        self.url = url
        self.in_doaj = in_doaj
        self.max = max

    def query(self):
        q = {
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": [
                        {
                            "match": {"bibjson.ref.journal.exact": self.url}
                        }
                    ]
                }
            },
            "size": self.max
        }
        if self.in_doaj is not None:
            q["query"]["bool"]["must"].append({"term": {"admin.in_doaj": self.in_doaj}})
        return q


class IssnQuery(object):
    def __init__(self, owner, in_doaj=None, issn_field=None):
        self._owner = owner
        self._in_doaj = in_doaj
        self._issn_field = issn_field or 'index.issn.exact'

    def query(self):
        musts = [{"term": {"admin.owner.exact": self._owner}}]
        if self._in_doaj is not None:
            musts.append({"term": {"admin.in_doaj": self._in_doaj}})
        return {
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": musts
                }
            },
            "size": 0,
            "aggs": {
                "issns": {
                    "terms": {
                        "field": self._issn_field,
                        "size": 10000,
                        "order": {"_key": "asc"}
                    }
                }
            }
        }


class OwnerQuery(object):
    """ Query to supply all full journal sources by owner """
    base_query = {
        "track_total_hits": True,
        "query": {
            "term": {"admin.owner.exact": "<owner id here>"}
        },
        "size": 10000,
    }

    def __init__(self, owner):
        self._query = deepcopy(self.base_query)
        self._query["query"]["term"]["admin.owner.exact"] = owner

    def query(self):
        return self._query


class PublisherQuery(object):
    exact_query = {
        "track_total_hits": True,
        "query": {
            "term": {"bibjson.publisher.name.exact": "<publisher name here>"}
        },
        "size": 10000
    }

    inexact_query = {
        "track_total_hits": True,
        "query": {
            "term": {"bibjson.publisher.name": "<publisher name here>"}
        },
        "size": 10000
    }

    def __init__(self, publisher, exact=True):
        self.publisher = publisher
        self.exact = exact

    def query(self):
        q = None
        if self.exact:
            q = deepcopy(self.exact_query)
            q["query"]["term"]["bibjson.publisher.name.exact"] = self.publisher
        else:
            q = deepcopy(self.inexact_query)
            q["query"]["term"]["bibjson.publisher.name"] = self.publisher.lower()
        return q


class TitleQuery(object):
    base_query = {
        "track_total_hits": True,
        "query": {
            "term": {"index.title.exact": "<title here>"}
        },
        "size": 10000
    }

    def __init__(self, title):
        self.title = title

    def query(self):
        q = deepcopy(self.base_query)
        q["query"]["term"]["index.title.exact"] = self.title
        return q


class ContinuationQuery(object):
    def __init__(self, issns):
        self.issns = issns

    def query(self):
        return {
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": [
                        {"terms": {"index.issn.exact": self.issns}}
                    ]
                }
            },
            "size": 10000
        }


class ArticleStatsQuery(object):
    def __init__(self, issns):
        self.issns = issns

    def query(self):
        return {
            "track_total_hits": True,
            "query": {
                "bool": {
                    "must": [
                        {"terms": {"index.issn.exact": self.issns}},
                        {"term": {"admin.in_doaj": True}}
                    ]
                }
            },
            "size": 1,
            "_source": {
                "include": ["created_date"]
            },
            "sort": [{"created_date": {"order": "desc"}}]
        }


class RecentJournalsQuery(object):
    def __init__(self, max):
        self.max = max

    def query(self):
        return {
            "track_total_hits": True,
            "query": {"match_all": {}},
            "size": self.max,
            "sort": [
                {"created_date": {"order": "desc"}}
            ]
        }
