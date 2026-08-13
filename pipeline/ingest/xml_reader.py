"""XML file reading utilities.

Provides functions to parse XML data into DataTable objects,
supporting both row-based and flat attribute-based extraction.
"""

from __future__ import annotations

import io
import xml.etree.ElementTree as ET
from typing import Any

from pipeline.core.datatable import DataTable


def read_xml(
    filepath_or_buffer: str | io.TextIOBase,
    row_tag: str = "row",
    encoding: str = "utf-8",
) -> DataTable:
    """Read an XML file or text stream into a DataTable.

    Iterates over all elements matching *row_tag* and extracts their
    child elements as columns. Sub-element attributes are flattened
    with the naming convention ``{tag}_{attr}``.

    Args:
        filepath_or_buffer: Path to an XML file or a text-mode IO stream.
        row_tag: Tag name identifying each row element.
        encoding: File encoding when reading from a path.

    Returns:
        A DataTable with one row per matching XML element.
    """
    if isinstance(filepath_or_buffer, str):
        with open(filepath_or_buffer, "r", encoding=encoding) as f:
            raw = f.read()
    else:
        raw = filepath_or_buffer.read()

    root = ET.fromstring(raw)
    all_keys: list[str] = []
    records: list[dict[str, Any]] = []

    for child in root.iter(row_tag):
        record: dict[str, Any] = {}
        for sub in child:
            key = sub.tag
            text = sub.text.strip() if sub.text else ""
            if sub.attrib:
                for ak, av in sub.attrib.items():
                    record[f"{key}_{ak}"] = av.strip() if av else ""
            record[key] = text
        for k in record:
            if k not in all_keys:
                all_keys.append(k)
        records.append(record)

    if not records:
        return DataTable()

    result: dict[str, list[Any]] = {k: [] for k in all_keys}
    for rec in records:
        for k in all_keys:
            result[k].append(rec.get(k))

    return DataTable(data=result)


def read_xml_flat(filepath_or_buffer: str | io.TextIOBase, encoding: str = "utf-8") -> DataTable:
    """Read an XML file into a flat DataTable using element attributes.

    First attempts to build the table from the attributes of direct
    children of the root. Falls back to extracting child element text
    and attributes from each direct child.

    Args:
        filepath_or_buffer: Path to an XML file or a text-mode IO stream.
        encoding: File encoding when reading from a path.

    Returns:
        A DataTable with one row per direct child element of the root.
    """
    if isinstance(filepath_or_buffer, str):
        with open(filepath_or_buffer, "r", encoding=encoding) as f:
            raw = f.read()
    else:
        raw = filepath_or_buffer.read()

    root = ET.fromstring(raw)
    records: list[dict[str, Any]] = [child.attrib for child in root if child.attrib]
    if records:
        return DataTable.from_dicts(records)

    records = []
    for child in root:
        rec: dict[str, Any] = {}
        text = child.text.strip() if child.text else ""
        if child.attrib:
            rec.update(child.attrib)
        if text:
            rec["_text"] = text
        for sub in child:
            rec[sub.tag] = sub.text.strip() if sub.text else ""
        records.append(rec)

    return DataTable.from_dicts(records)
