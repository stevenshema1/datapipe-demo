from pipeline.audit import AuditTrail, get_audit, record


def test_audit_record():
    audit = AuditTrail()
    audit.record("test_action", {"key": "val"}, "test_table")
    entries = audit.entries()
    assert len(entries) == 1
    assert entries[0].action == "test_action"
    assert entries[0].table_name == "test_table"


def test_audit_filter_action():
    audit = AuditTrail()
    audit.record("create")
    audit.record("delete")
    audit.record("create")
    filtered = audit.filter(action="create")
    assert len(filtered) == 2


def test_audit_filter_table():
    audit = AuditTrail()
    audit.record("load", table_name="customers")
    audit.record("load", table_name="orders")
    filtered = audit.filter(table_name="customers")
    assert len(filtered) == 1


def test_audit_summary():
    audit = AuditTrail()
    audit.record("create")
    audit.record("create")
    audit.record("delete")
    summary = audit.summary()
    assert summary["create"] == 2
    assert summary["delete"] == 1


def test_audit_clear():
    audit = AuditTrail()
    audit.record("x")
    audit.clear()
    assert len(audit.entries()) == 0


def test_audit_export_json():
    audit = AuditTrail()
    audit.record("test", {"n": 1})
    js = audit.export_json()
    assert "test" in js
    assert "n" in js


def test_global_audit():
    record("global_test", table_name="t")
    entries = get_audit().filter(action="global_test")
    assert len(entries) == 1
