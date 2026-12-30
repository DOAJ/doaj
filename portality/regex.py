import re

#~~DOI:Regex~~
DOI = r"^((https?://)?((dx\.)?doi\.org/|hdl\.handle\.net/)|doi:|info:doi/|info:hdl/)?(?P<id>10\.\S+/\S+)$"
DOI_COMPILED = re.compile(DOI, re.IGNORECASE)

#~~ORCID:Regex~~
ORCID = r"^https://orcid\.org/[0-9]{4}-[0-9]{4}-[0-9]{4}-\d{3}[\dX]$"
ORCID_COMPILED = re.compile(ORCID)

#~~ISSN:Regex~~
ISSN = r'^\d{4}-\d{3}(\d|X|x){1}$'
ISSN_COMPILED = re.compile(ISSN)

#~~Date:Regex~~
BIG_END_DATE = r'^\d{4}-\d{2}-\d{2}$'
BIG_END_DATE_COMPILED = re.compile(BIG_END_DATE)

#~~URL:Regex~~
HTTP_URL = (
    r'^(?:https?)://'     # Scheme: http(s) or ftp
    r'(?:[\w\-]+\.)*[\w\-]+'    # Domain name (optional subdomains)
    r'(?:\.[a-z]{2,})'        # Top-level domain (e.g., .com, .org)
    r'(?::(0|6[0-5][0-5][0-3][0-5]|[1-5][0-9][0-9][0-9][0-9]|[1-9][0-9]{0,3}))?'   # port (0-65535) preceded with `:`
    r'(?:\/[^\/\s]*)*'        # Path (optional)
    r'(?:\?[^\/\s]*)?'        # Query string (optional)
    r'(?:#[^\/\s]*)?$'        # Fragment (optional)
)

HTTP_URL_COMPILED = re.compile(HTTP_URL, re.IGNORECASE)

#~~Handle:Regex~~
# a handle is <prefix>/<suffix>, where the prefix is dot-separated digits (e.g. 20.500.12345/abc)
HANDLE = r"^((https?://)?hdl\.handle\.net/|hdl:|info:hdl/)?(?P<id>\d+(\.\d+)*/\S+)$"
HANDLE_COMPILED = re.compile(HANDLE, re.IGNORECASE)

#~~ARK:Regex~~
# ark:/<NAAN>/<name> (the "/" after "ark:" is optional in current ARK spec), optionally behind a resolver URL
ARK = r"^(https?://[^/\s]+/)?(?P<id>ark:/?[0-9a-z]{5,}/\S+)$"
ARK_COMPILED = re.compile(ARK, re.IGNORECASE)

#~~URN:Regex~~
# urn:<NID>:<NSS> as per RFC 8141
URN = r"^urn:[a-z0-9][a-z0-9-]{0,30}[a-z0-9]:\S+$"
URN_COMPILED = re.compile(URN, re.IGNORECASE)

# formats of the additional article identifier types (keys are constants.ARTICLE_OTHER_IDENT_TYPES).
# PURLs are plain http(s) URLs. Types not listed here (dor, other) have no fixed syntax and aren't checked.
ARTICLE_IDENTIFIER_FORMATS = {
    "handle": HANDLE_COMPILED,
    "ark": ARK_COMPILED,
    "urn": URN_COMPILED,
    "purl": HTTP_URL_COMPILED,
}


def is_valid_article_identifier(idtype, value):
    """ True if value is well-formed for idtype; types without a known format are always valid """
    pattern = ARTICLE_IDENTIFIER_FORMATS.get(idtype)
    return pattern is None or pattern.match((value or "").strip()) is not None


def is_match(pattern, string, *args, **kwargs):
    match = re.match(pattern, string, *args, **kwargs)
    return match is not None


def group_match(pattern, string, name, *args, **kwargs):
    match = re.match(pattern, string, *args, **kwargs)
    if match is None:
        return None
    return match.group(name)
