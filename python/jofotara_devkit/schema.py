"""Optional XSD verification against trusted, user-supplied local schemas."""
from pathlib import Path
import re
from .validator import MAX_BYTES

def validate_xsd(xml: str | bytes, schema: str | Path) -> dict:
    """No remote schema loading. Pass the trusted local XSD entry point.
    This validates schema constraints, not ISTD acceptance or tax rules.
    """
    try:
        from lxml import etree
    except ImportError as exc:
        raise RuntimeError("Install the optional xsd extra (lxml).") from exc
    data=xml.encode("utf-8") if isinstance(xml,str) else xml
    data.decode("utf-8")
    if len(data)>MAX_BYTES or b"\0" in data or re.search(br"<!\s*(DOCTYPE|ENTITY)",data,re.I):
        raise ValueError("Unsafe XML.")
    schema=Path(schema).resolve(strict=True)
    if not schema.is_file() or schema.suffix.lower()!=".xsd":
        raise ValueError("Expected a trusted local .xsd file.")
    # Imports may resolve relative local files in the trusted schema distribution.
    parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False)
    try:
        model=etree.XMLSchema(etree.parse(str(schema),parser))
        document=etree.fromstring(data,parser)
        valid=model.validate(document)
        # Avoid echoing potentially sensitive invoice text from libxml errors.
        return {"valid":valid,"official":False,"issues":[{"line":x.line,"type":x.type_name} for x in model.error_log]}
    except (etree.XMLSyntaxError,etree.XMLSchemaParseError, OSError) as exc:
        raise ValueError("XML or local XSD could not be parsed.") from exc
