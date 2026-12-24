---
layout: sidenav
title: XML
section: Docs
toc: true
sticky_sidenav: true
featuremap: ~~XML:Fragment~~

---

Article metadata is provided to DOAJ by publishers on the understanding that the data will then be available for free, to be distributed to any third party who wants it.

We do not check metadata quality as we ingest it — this is the publisher's responsibility — so any errors (for example, typos in author names, URLs, or DOI) will not be corrected. Users of our metadata may contact us to ask for metadata to be  corrected.

## Uploading an XML file

+ First convert your article metadata into an accepted XML format: DOAJ or Crossref.
  + We accept DOAJ Native XML, Crossref 4.4.2 XML, or Crossref 5.3.1 XML
  + It must be structured correctly.
  + Its format must follow a set of rules laid out in the [DOAJ XML schema file](http://doaj.org/static/doaj/doajArticles.xsd), or the rules laid out in [Crossref’s schema file](https://www.crossref.org/documentation/schema-library/xsd-schema-quick-reference/).
+ If you are creating DOAJ XML manually, try [formatting](https://jsonformatter.org/xml-formatter) and [validating](https://www.xmlvalidation.com/) the file before you upload it to us.
+ If you are exporting XML from an OJS plugin, you can [upload the file](/publisher/uploadfile) immediately.

## List of DOAJ XML elements

Here is a table of each element in the DOAJ XML file. It shows you whether or not the element is required by the DOAJ schema. Providing as much information in the metadata as possible ensures a more complete record in our database and allows the record to be distributed more easily to other services.

| Element            | Requirement                                                                 |
|--------------------|-----------------------------------------------------------------------------|
| Language, ISO code | Optional, max 1                                                             |
| Publisher          | Optional, max 1                                                             |
| **Journal title**  | Required, only 1                                                            |
| ISSN               | Optional, max. 1 <br>Either the ISSN or the EISSN must be present, or both. (The number of ISSNs sent in the article metadata must match what is stored in the DOAJ record for the journal.)  |
| EISSN              | Optional, max. 1  <br>Either the ISSN or the EISSN must be present, or both. (The number of ISSNs sent in the article metadata must match what is stored in the DOAJ record for the journal.) |
| **Publication date** | Required, only 1                                                          |
| Volume number      | Optional, max. 1                                                            |
| Issue number       | Optional, max. 1                                                            |
| Start page         | Optional, max. 1                                                            |
| End page           | Optional, max. 1                                                            |
| eLocation ID       | Optional, max. 1                                                            |
| DOI                | Optional, max. 1                                                            |
| Identifiers        | Optional, 1 or more `identifier` elements. Each has a `type` of `handle`, `ark`, `urn`, `dor`, `purl` or `other`; for `other`, give the identifier's name in a `name` attribute. Handles, ARKs, URNs and PURLs must be correctly formatted (e.g. `20.500.12345/678`, `ark:/12345/abc`, `urn:nbn:de:1234-5678`, a full `https://` URL for a PURL) or the article will be rejected. |
| Document type      | Optional, max. 1                                                            |
| **Title**          | Required, 1 or more                                                         |
| Authors            | Optional                                                                    |
| ORCID iD           | Optional, max. 1                                                            |
| Affiliations       | Optional                                                            |
| Abstracts          | Optional                                                                    |
| **Full-text URL**  | Required, only 1                                                            |
| Keywords           | Optional                                                                    |

There are [European Union restrictions](https://ec.europa.eu/info/law/law-topic/data-protection/reform/what-personal-data_en) on distribution of personal data, such as email addresses. DOAJ doesn’t need or display author email addresses so please don’t send them to us in the XML.

## Example DOAJ XML File

The example file below contains only one record.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<records>
  <record>
    <language>eng</language>
    <publisher>Popular Chemistry</publisher>
    <journalTitle>Botanical Magazine</journalTitle>
    <issn>17497221</issn>
    <eissn>17497234</eissn>
    <publicationDate>2002-09-30</publicationDate>
    <volume>98</volume>
    <issue>2</issue>
    <startPage>1234</startPage>
    <endPage>1235</endPage>
    <eLocationId>e1234</eLocationId>
    <doi>1234567</doi>
    <identifiers>
      <identifier type="handle">20.500.12345/678</identifier>
      <identifier type="other" name="local-id">BM-98-2-1234</identifier>
    </identifiers>
    <publisherRecordId>12345</publisherRecordId>
    <documentType>article</documentType>
    <title language="eng">Roses and Lilies</title>
    <authors>
      <author>
        <name>Nathalia Cardoso de Azevedo</name>
        <affiliationId>1</affiliationId>
        <orcid_id>https://orcid.org/0000-0002-7868-417X</orcid_id>
      </author>
      <author>
        <name>Sergio Fernando Tavares</name>
        <affiliationId>2</affiliationId>
        <orcid_id>https://orcid.org/0000-0001-6492-7911</orcid_id>
      </author>
    </authors>
    <affiliationsList>
      <affiliationName affiliationId="1">University of A</affiliationName>
      <affiliationName affiliationId="2">University of B</affiliationName>
    </affiliationsList>
    <abstract language="eng">The catalytic formation of ammonia from hydrogen and atmospheric nitrogen under conditions of high temperature and high pressure.</abstract>
    <fullTextUrl format="pdf">https://www.science.org/articles/HaberBosch.pdf</fullTextUrl>
    <keywords language="eng">
      <keyword>garden</keyword>
      <keyword>rose</keyword>
    </keywords>
  </record>
  <record>...</record>
  ...
</records>
```

| Element             | Comment                                                                                                                                                                                                               |
|---------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `record`            | Represents a single record.                                                                                                                                                                                           |
| `language`          | The language tag content must conform to the ISO 639-2b standard. [Find the correct language code](https://en.wikipedia.org/wiki/List_of_ISO_639-2_codes).                                                            |
| `issn`  <br>`eissn` |                                                                                                                                                                                                                       |
| `title language=""` | If the title occurs in more than one language, then you may include those in your XML. However, we can only display one language. The title tag’s language attribute must be set according to the ISO 639-2b standard.|
| `name`              | The author name should be formatted First Name, Middle Name, Last Name                                                                                                                                                |
| `affiliationId`     | The `affiliationId` numbers denote the affiliations in the `affiliationsList` further down. Multiple affiliations per author are supported — an author can have multiple `affiliationId` elements to reference different affiliations. |


---

## The doajArticles.xsd schema file

The [doajArticles.xsd](http://doaj.org/static/doaj/doajArticles.xsd) file specifies what may or may not be uploaded to the index.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<xs:schema 
           version = "1.4"
           xmlns:xs="http://www.w3.org/2001/XMLSchema" 
           xmlns:iso_639-2b="http://doaj.org/schemas/iso_639-2b/1.1">
  
  <xs:import namespace="http://doaj.org/schemas/iso_639-2b/1.1" 
             schemaLocation="http://doaj.org/static/doaj/iso_639-2b.xsd">
    <xs:annotation>
      <xs:documentation>
        This schema determines allowable xml file formats
        for upload into the DOAJ database.
        The schema uses imported codes for the representation
        of names of languages devised by the International
        Organization for Standardization (ISO) 639-2/B
        (bibliographic codes). Please note that when two
        codes separated by a dash occurs in the iso 639-2
        table then only the first code is used, the
        bibliographic one. The terminology code that comes
        second is omitted.
      </xs:documentation>
    </xs:annotation>
  </xs:import>
  <xs:element name="records">
    <xs:complexType>
      <xs:sequence>
        <xs:element name="record" type="recordType" maxOccurs="unbounded" />
      </xs:sequence>
    </xs:complexType>
  </xs:element>
  <xs:complexType name="recordType">
    <xs:sequence>
      <xs:element name="language" type="iso_639-2b:LanguageCodeType" minOccurs="0" />
      <xs:element name="publisher" type="xs:string" />
      <xs:element name="journalTitle" type="xs:string" />
      <xs:element name="issn" minOccurs="0">
        <xs:simpleType>
          <xs:restriction base="xs:string">
            <xs:pattern value="[d0-9]{4}-{0,1}[0-9]{3}[0-9xX]{1}" />
          </xs:restriction>
        </xs:simpleType>
      </xs:element>
      <xs:element name="eissn" minOccurs="0">
        <xs:simpleType>
          <xs:restriction base="xs:string">
            <xs:pattern value="[0-9]{4}-{0,1}[0-9]{3}[0-9xX]{1}" />
          </xs:restriction>
        </xs:simpleType>
      </xs:element>
      <xs:element name="publicationDate">
        <xs:simpleType>
          <xs:restriction base="xs:string">
            <xs:pattern value="[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?" />
          </xs:restriction>
        </xs:simpleType>
      </xs:element>
      <xs:element name="volume" type="xs:string" minOccurs="0" />
      <xs:element name="issue" type="xs:string" minOccurs="0" />
      <xs:element name="startPage" type="xs:string" minOccurs="0" />
      <xs:element name="endPage" type="xs:string" minOccurs="0" />
      <xs:element name="eLocationId" type="xs:string" minOccurs="0" />
      <xs:element name="doi" type="xs:string" minOccurs="0" />
      <xs:element name="identifiers" minOccurs="0" maxOccurs="1">
        <xs:complexType>
          <xs:sequence>
            <xs:element name="identifier" minOccurs="1" maxOccurs="unbounded">
              <xs:complexType>
                <xs:simpleContent>
                  <xs:extension base="xs:string">
                    <xs:attribute name="type" use="required">
                      <xs:simpleType>
                        <xs:restriction base="xs:string">
                          <xs:enumeration value="handle" />
                          <xs:enumeration value="ark" />
                          <xs:enumeration value="urn" />
                          <xs:enumeration value="dor" />
                          <xs:enumeration value="purl" />
                          <xs:enumeration value="other" />
                        </xs:restriction>
                      </xs:simpleType>
                    </xs:attribute>
                    <xs:attribute name="name" type="xs:string" use="optional" />
                  </xs:extension>
                </xs:simpleContent>
              </xs:complexType>
            </xs:element>
          </xs:sequence>
        </xs:complexType>
      </xs:element>
      <xs:element name="publisherRecordId" type="xs:string" minOccurs="0" />
      <xs:element name="documentType" type="xs:string" minOccurs="0" />
      <xs:element name="title" minOccurs="1" maxOccurs="unbounded">
        <xs:complexType>
          <xs:simpleContent>
            <xs:extension base="xs:string">
              <xs:attribute name="language" type="iso_639-2b:LanguageCodeType" />
            </xs:extension>
          </xs:simpleContent>
        </xs:complexType>
      </xs:element>
      <xs:element name="authors" minOccurs="0" maxOccurs="1">
        <xs:complexType>
          <xs:sequence>
            <xs:element name="author" minOccurs="0" maxOccurs="unbounded">
              <xs:complexType>
                <xs:sequence>
                  <xs:element name="name" type="xs:string" />
                  <xs:element name="email" type="xs:string" minOccurs="0" />
                  <xs:element name="affiliationId" minOccurs="0" maxOccurs="unbounded" />
                </xs:sequence>
              </xs:complexType>
            </xs:element>
          </xs:sequence>
        </xs:complexType>
      </xs:element>
      <xs:element name="affiliationsList" minOccurs="0" maxOccurs="1">
        <xs:complexType>
          <xs:sequence>
            <xs:element name="affiliationName" minOccurs="0" maxOccurs="unbounded">
              <xs:complexType>
                <xs:simpleContent>
                  <xs:extension base="xs:string">
                    <xs:attribute name="affiliationId" type="xs:string" use="required" />
                  </xs:extension>
                </xs:simpleContent>
              </xs:complexType>
            </xs:element>
          </xs:sequence>
        </xs:complexType>
      </xs:element>
      <xs:element name="abstract" minOccurs="0" maxOccurs="unbounded">
        <xs:complexType>
          <xs:simpleContent>
            <xs:extension base="xs:string">
              <xs:attribute name="language" type="iso_639-2b:LanguageCodeType" />
            </xs:extension>
          </xs:simpleContent>
        </xs:complexType>
      </xs:element>
      <xs:element name="fullTextUrl">
        <xs:complexType>
          <xs:simpleContent>
            <xs:extension base="xs:anyURI">
              <xs:attribute name="format" />
            </xs:extension>
          </xs:simpleContent>
        </xs:complexType>
      </xs:element>
      <xs:element name="keywords" minOccurs="0" maxOccurs="unbounded">
        <xs:complexType>
          <xs:sequence>
            <xs:element name="keyword" type="xs:string" minOccurs="0" maxOccurs="unbounded" />
          </xs:sequence>
          <xs:attribute name="language" type="iso_639-2b:LanguageCodeType" use="optional" />
        </xs:complexType>
      </xs:element>
    </xs:sequence>
  </xs:complexType>
</xs:schema>
```
