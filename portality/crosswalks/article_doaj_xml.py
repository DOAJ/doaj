from portality.core import app
from lxml import etree
import re
from portality.bll import exceptions
from portality.crosswalks.exceptions import CrosswalkException
from portality import models
from datetime import datetime

from portality.lib.dates import FMT_DATE_STD, FMT_DATE_YM, FMT_YEAR
from portality.ui.messages import Messages


class DOAJXWalk(object):
    """
    ~~DOAJArticleXML:Crosswalk->DOAJArticleXML:Feature~~
    """
    format_name = "doaj"
    schema_path = app.config.get("SCHEMAS", {}).get("doaj")

    def __init__(self):
        self.validation_log = ""

        # load the schema into memory for more efficient usage in repeat calls to the crosswalk
        if self.schema_path is None:
            raise exceptions.IngestException(message="Unable to validate for DOAJXWalk, as schema path is not set in config")
        try:
            # ~~->DOAJArticleXML:Schema~~
            with open(self.schema_path) as schema_file:
                schema_doc = etree.parse(schema_file)

                # for our own internal use, localise the schema
                self._localise_schema(schema_doc)

                self.schema = etree.XMLSchema(schema_doc)
        except Exception as e:
            raise exceptions.IngestException(message="There was an error attempting to load schema from " + self.schema_path, inner=e)

    def validate_file(self, file_handle):
        # first try to parse the file
        try:
            doc = etree.parse(file_handle)
        except etree.XMLSyntaxError as e:   # although the treatment is the same, pulling this out so we remember what the primary kind of exception should be
            raise CrosswalkException(message="Unable to parse XML file", inner=e)
        except UnicodeDecodeError as e:
            msg = 'Text decode failed, expected utf-8 encoded XML.'
            raise CrosswalkException(message='Unable to parse XML file', inner=e, inner_message=msg)
        except Exception as e:
            raise CrosswalkException(message="Unable to parse XML file", inner=e)

        # then pass the doc to the validator
        valid = self.validate(doc)

        if not valid:
            msg = "Validation message from schema '{x}': {y}\n".format(x=DOAJXWalk.format_name, y=self.validation_log)
            raise CrosswalkException(message="Unable to validate document with identified schema", inner_message=msg)

        return doc

    def validate(self, doc):
        valid = self.schema.validate(doc)
        if not valid:
            el = self.schema.error_log.__repr__()
            # strip the filename, as we don't want to leak the path to the UI
            rx = "[\da-f]{32}.xml:(.*)"
            match = re.search(rx, el)
            if match is not None:
                el = match.group(1)
            self.validation_log = el
        return valid

    def crosswalk_file(self, file_handle, add_journal_info=True):
        doc = self.validate_file(file_handle)
        return self.crosswalk_doc(doc, add_journal_info=add_journal_info)

    def crosswalk_doc(self, doc, add_journal_info=True):
        # go through the records in the doc and crosswalk each one individually
        articles = []
        root = doc.getroot()
        for record in root.findall("record"):
            article = self.crosswalk_article(record, add_journal_info=add_journal_info)
            articles.append(article)

        return articles

    def crosswalk_article(self, record, add_journal_info=True):
        """
        Example record:
        <record>
          <language>eng</language>
          <publisher>Co-Action Publishing</publisher>
          <journalTitle>Tellus A</journalTitle>
          <issn>0280-6495</issn>
          <eissn>1600-0870</eissn>
          <publicationDate>2014-02-05</publicationDate>
          <volume>66</volume>
          <issue>0</issue>
          <startPage>1</startPage>
          <endPage>18</endPage>
          <doi>10.3402/tellusa.v66.21390</doi>
          <publisherRecordId>21390</publisherRecordId>
          <documentType>Original</documentType>
          <title language="eng">LakeMIP Kivu...</title>
          <authors>
             <author>
                <name>WIM Thiery</name>
                <affiliationId>1</affiliationId>
                <orcid_id>https://orcid.org/0001-1234-1234</orcid_id>
            </author>
         </authors>
          <affiliationsList>
             <affiliationName affiliationId="1">
		            Department of Earth and Environmental Sciences...</affiliationName>
         </affiliationsList>

          <abstract language="eng">The African great...</abstract>
          <fullTextUrl format="pdf">http://www.tellusa.net/index.php/tellusa/article/download/21390/pdf_1</fullTextUrl>
          <keywords language="eng">
             <keyword>lake modelling</keyword>
         </keywords>
        </record>
        """
        article = models.Article()  # ~~->Article:Model~~
        bibjson = article.bibjson()

        # language
        lang = _element(record, "language")
        if lang is not None:
            bibjson.journal_language = lang

        # publisher
        pub = _element(record, "publisher")
        if pub is not None:
            bibjson.publisher = pub

        # journal title
        jt = _element(record, "journalTitle")
        if jt is not None:
            bibjson.journal_title = jt

        # p-issn
        pissn = _element(record, "issn")
        if pissn is not None:
            bibjson.add_identifier(bibjson.P_ISSN, pissn.upper())

        # e-issn
        eissn = _element(record, "eissn")
        if eissn is not None:
            bibjson.add_identifier(bibjson.E_ISSN, eissn.upper())

        if pissn is not None and eissn is not None:
            if pissn.upper() == eissn.upper():
                raise CrosswalkException(
                    message=Messages.EXCEPTION_IDENTICAL_PISSN_AND_EISSN.format(value=pissn))

        # publication date
        pd = _element(record, "publicationDate")
        if pd is not None:
            y, m = _year_month(pd)
            if y is not None:
                bibjson.year = y
            if m is not None:
                bibjson.month = m

        # volume
        vol = _element(record, "volume")
        if vol is not None:
            bibjson.volume = vol

        # issue
        iss = _element(record, "issue")
        if iss is not None:
            bibjson.number = iss

        # start page
        sp = _element(record, "startPage")
        if sp is not None:
            bibjson.start_page = sp

        # end page
        ep = _element(record, "endPage")
        if ep is not None:
            bibjson.end_page = ep

        # doi
        doi = _element(record, "doi")
        if doi is not None:
            bibjson.add_identifier(bibjson.DOI, doi)

        # eLocation ID
        elocation = _element(record, "eLocationId")
        if elocation is not None:
            bibjson.add_identifier(bibjson.ELOCATION, elocation)

        # additional identifiers (handle, ark, ...); "other" ones carry their name in the "name" attribute
        idsel = record.find("identifiers")
        if idsel is not None:
            for idel in idsel.findall("identifier"):
                value = (idel.text or "").strip()
                if value == "":
                    continue
                idtype = idel.get("type")
                if idtype == bibjson.OTHER:
                    idtype = idel.get("name") or bibjson.OTHER
                bibjson.add_other_identifier(idtype, value)

        # publisher record id
        pri = _element(record, "publisherRecordId")
        if pri is not None:
            article.set_publisher_record_id(pri)

        # document type
        dt = _element(record, "documentType")
        if dt is not None:
            # FIXME: outstanding question as to what to do with this
            pass

        # title
        title = _element(record, "title")
        if title is not None:
            bibjson.title = title

        # authors
        ## first we need to extract the affiliations
        affiliations = {}
        affel = record.find("affiliationsList")
        if affel is not None:
            for ael in affel:
                affid = ael.get("affiliationId")
                aff = ael.text
                affiliations[affid] = aff
        ## now crosswalk each author and dereference their affiliations from the table
        authorsel = record.find("authors")
        if authorsel is not None:
            # group affiliations by author name+orcid to merge duplicates
            author_map = {}
            author_order = []
            for ael in authorsel:
                name = _element(ael, "name")
                orcid = _element(ael, "orcid_id")
                key = (name, orcid)
                if key not in author_map:
                    author_map[key] = []
                    author_order.append(key)
                # collect all affiliationId references for this author
                for affid_el in ael.findall("affiliationId"):
                    if affid_el.text is not None:
                        affid = affid_el.text.strip()
                        aff = affiliations.get(affid)
                        if aff and aff not in author_map[key]:
                            author_map[key].append(aff)
            for key in author_order:
                name, orcid = key
                affs = author_map[key] if author_map[key] else None
                bibjson.add_author(name, affiliations=affs, orcid_id=orcid)

        # abstract
        abstract = _element(record, "abstract")
        if abstract is not None:
            bibjson.abstract = abstract[:30000]  # avoids Elasticsearch
            # exceptions about .exact analyser not being able to handle
            # more than 32766 UTF8 characters

        # fulltext
        ftel = record.find("fullTextUrl")
        if ftel is not None and ftel.text is not None and ftel.text != "":
            ct = ftel.get("format")
            url = ftel.text
            bibjson.add_url(url, "fulltext", ct)

        # keywords
        keyel = record.find("keywords")
        if keyel is not None:
            for kel in keyel:
                if kel.text != "":
                    bibjson.add_keyword(kel.text)

        # references
        refsel = record.find("references")
        if refsel is not None:
            for rel in refsel:
                if rel.text is not None and rel.text.strip() != "":
                    bibjson.add_reference(rel.text.strip())

        # add the journal info if requested
        if add_journal_info:
            article.add_journal_metadata()

        return article

    @staticmethod
    def _localise_schema(schema_doc):
        """ Edit the DOAJ Article schema in-memory to use local paths """
        language_list_import = schema_doc.xpath("xs:import[contains(@schemaLocation, 'iso_639-2b.xsd')]",
                                                namespaces=schema_doc.getroot().nsmap).pop()
        language_list_import.attrib['schemaLocation'] = './iso_639-2b.xsd'
        return schema_doc

###############################################################################
# some convenient utilities
###############################################################################


def _year_month(date):
    try:
        stamp = datetime.strptime(date, FMT_DATE_STD)
        return stamp.year, stamp.month
    except:
        pass
    try:
        stamp = datetime.strptime(date, FMT_DATE_YM)
        return stamp.year, stamp.month
    except:
        pass
    try:
        stamp = datetime.strptime(date, FMT_YEAR)
        return stamp.year, None
    except:
        pass
    return None, None


def _element(xml, field):
    el = xml.find(field)
    if el is not None and el.text is not None and el.text != "":
        return el.text.strip()
    return None
