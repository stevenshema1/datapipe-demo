import io

from pipeline.ingest.xml_reader import read_xml, read_xml_flat
from pipeline.core.datatable import DataTable


SIMPLE_XML = """<?xml version="1.0"?>
<data>
  <row><name>Alice</name><age>30</age></row>
  <row><name>Bob</name><age>25</age></row>
</data>"""


ATTR_XML = """<?xml version="1.0"?>
<data>
  <item name="Alice" age="30"/>
  <item name="Bob" age="25"/>
</data>"""


NESTED_XML = """<?xml version="1.0"?>
<data>
  <record><name>Alice</name><scores><math>90</math><eng>85</eng></scores></record>
  <record><name>Bob</name><scores><math>80</math><eng>75</eng></scores></record>
</data>"""


def test_read_xml_basic():
    dt = read_xml(io.StringIO(SIMPLE_XML), row_tag="row")
    assert dt.nrows == 2
    assert "name" in dt.columns
    assert "age" in dt.columns
    assert dt.get_column("name") == ["Alice", "Bob"]


def test_read_xml_attributes():
    dt = read_xml_flat(io.StringIO(ATTR_XML))
    assert dt.nrows == 2
    assert dt.get_column("name") == ["Alice", "Bob"]


def test_read_xml_empty():
    dt = read_xml(io.StringIO("<data></data>"), row_tag="row")
    assert dt.nrows == 0


def test_read_xml_nested():
    dt = read_xml(io.StringIO(NESTED_XML), row_tag="record")
    assert dt.nrows == 2
    assert "name" in dt.columns
    assert dt.get_column("name") == ["Alice", "Bob"]


def test_read_xml_flat_text():
    xml = """<?xml version="1.0"?><items><item>apple</item><item>banana</item></items>"""
    dt = read_xml_flat(io.StringIO(xml))
    assert dt.nrows == 2
