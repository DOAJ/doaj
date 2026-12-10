from portality import models

class ArticleFormXWalk(object):
    """
    ~~ArticleForm:Crosswalk->Article:Form~~
    ~~->Article:Model~~
    """
    format_name = "form"

    @classmethod
    def form2obj(cls, form, add_journal_info=True):
        article = models.Article()
        bibjson = article.bibjson()

        # title
        if form.title.data is not None and form.title.data != "":
            bibjson.title = form.title.data

        # doi
        doi = form.doi.data
        if doi is not None and doi != "":
            bibjson.add_identifier(bibjson.DOI, doi)

        # authors
        if bibjson.author:
            bibjson.author = []
        for subfield in form.authors:
            if subfield.form.name.data != "":
                affiliations = []
                orcid_id = ""
                author = subfield.form.name.data
                if subfield.form.affiliations.data and subfield.form.affiliations.data != "":
                    affiliations = [a.strip() for a in subfield.form.affiliations.data.split(";") if a.strip()]
                if subfield.form.orcid_id.data != "":
                    orcid_id = subfield.form.orcid_id.data
                if author is not None and author != "":
                    existing_idx = bibjson.find_author_index(author)
                    if existing_idx >= 0 and affiliations:
                        bibjson.add_affiliations_to_author(existing_idx, affiliations)
                    else:
                        bibjson.add_author(author, affiliations=affiliations if affiliations else None, orcid_id=orcid_id)

        # abstract
        abstract = form.abstract.data
        if abstract is not None and abstract != "":
            bibjson.abstract = abstract

        # keywords
        keywords = form.keywords.data
        if keywords is not None and len(keywords) > 0:
            if isinstance(keywords, str):
                keywords = keywords.split(",")
            ks = [k.strip() for k in keywords]
            bibjson.set_keywords(ks)

        # references
        references = form.references.data
        if references is not None and len(references) > 0:
            if isinstance(references, str):
                references = references.splitlines()
            rs = [r.strip() for r in references if r is not None and r.strip() != ""]
            if len(rs) > 0:
                bibjson.set_reference(rs)

        # fulltext
        ft = form.fulltext.data
        if ft is not None and ft != "":
            bibjson.add_url(ft, "fulltext")

        # publication year/month
        py = form.publication_year.data
        pm = form.publication_month.data
        if pm is not None and pm != "":
            bibjson.month = pm
        if py is not None and py != "":
            bibjson.year = py

        # pissn
        pissn = form.pissn.data
        if pissn is not None and pissn != "":
            bibjson.add_identifier(bibjson.P_ISSN, pissn)

        # eissn
        eissn = form.eissn.data
        if eissn is not None and eissn != "":
            bibjson.add_identifier(bibjson.E_ISSN, eissn)

        # volume
        volume = form.volume.data
        if volume is not None and volume != "":
            bibjson.volume = volume

        # number
        number = form.number.data
        if number is not None and number != "":
            bibjson.number = number

        # start date
        start = form.start.data
        if start is not None and start != "":
            bibjson.start_page = start

        # end date
        end = form.end.data
        if end is not None and end != "":
            bibjson.end_page = end

        # add the journal info if requested
        if add_journal_info:
            article.add_journal_metadata()

        return article

    @classmethod
    def obj2form(cls, form, article):
        from portality.forms.article_forms import AuthorForm

        bibjson = article.bibjson()
        if bibjson.title:
            form.title.data = bibjson.title
        doi = bibjson.get_one_identifier("doi")
        if doi:
            form.doi.data = doi
        if bibjson.author:
            for i in range(len(form.authors)):
                form.authors.pop_entry()
            for a in bibjson.author:
                author = AuthorForm()
                if "name" in a:
                    author.name = a["name"]
                else:
                    author.name = ""
                if "affiliations" in a and a["affiliations"]:
                    author.affiliations = "; ".join(a["affiliations"])
                else:
                    author.affiliations = ""
                if "orcid_id" in a:
                    author.orcid_id = a["orcid_id"]
                else:
                    author.orcid_id = ""
                form.authors.append_entry(author)

        if bibjson.keywords:
            form.keywords.data = bibjson.keywords

        if bibjson.reference:
            form.references.data = "\n".join(bibjson.reference)

        url = bibjson.get_single_url("fulltext")
        if url:
            form.fulltext.data = url
        if bibjson.month:
            form.publication_month.data = bibjson.month
        if bibjson.year:
            form.publication_year.data = bibjson.year
        pissn = bibjson.get_identifiers(bibjson.P_ISSN)
        if len(pissn) > 0:
            form.pissn.data = pissn[0]
        eissn = bibjson.get_identifiers(bibjson.E_ISSN)
        if len(eissn) > 0:
            form.eissn.data = eissn[0]
        if bibjson.volume:
            form.volume.data = bibjson.volume
        if bibjson.number:
            form.number.data = bibjson.number
        if bibjson.start_page:
            form.start.data = bibjson.start_page
        if bibjson.end_page:
            form.end.data = bibjson.end_page
        if bibjson.abstract:
            form.abstract.data = bibjson.abstract

