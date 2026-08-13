from __future__ import annotations

"""Audit trail for tracking pipeline operations.

Provides ``AuditEntry``, ``AuditTrail``, and convenience functions
to record and query history of data-processing actions.
"""

import json
import time
from typing import Any


class AuditEntry:
    """A single audit event recording a pipeline action."""

    def __init__(self, action: str, details: dict[str, Any], table_name: str = ""):
        self.timestamp = time.time()
        self.action = action
        self.details = details
        self.table_name = table_name

    def to_dict(self) -> dict[str, Any]:
        """Serialize this entry to a dictionary.

        Returns:
            Dictionary with keys ``timestamp``, ``action``, ``details``,
            and ``table_name``.
        """
        return {
            "timestamp": self.timestamp,
            "action": self.action,
            "details": self.details,
            "table_name": self.table_name,
        }


class AuditTrail:
    """In-memory collection of audit entries with query and export support."""

    def __init__(self):
        self._entries: list[AuditEntry] = []

    def record(self, action: str, details: dict[str, Any] | None = None, table_name: str = "") -> None:
        """Append a new audit entry.

        Args:
            action: Short name for the action performed.
            details: Optional structured data associated with the action.
            table_name: Optional name of the table involved.
        """
        self._entries.append(AuditEntry(action, details or {}, table_name))

    def entries(self, limit: int | None = None) -> list[AuditEntry]:
        """Return recent entries, optionally limited to the last ``limit``.

        Args:
            limit: Maximum number of entries to return (newest first).

        Returns:
            List of ``AuditEntry`` objects.
        """
        if limit:
            return self._entries[-limit:]
        return list(self._entries)

    def filter(self, action: str | None = None, table_name: str | None = None) -> list[AuditEntry]:
        """Return entries matching the given criteria.

        Args:
            action: If set, only entries with this action are returned.
            table_name: If set, only entries for this table are returned.

        Returns:
            Filtered list of ``AuditEntry`` objects.
        """
        results = self._entries
        if action:
            results = [e for e in results if e.action == action]
        if table_name:
            results = [e for e in results if e.table_name == table_name]
        return results

    def summary(self) -> dict[str, int]:
        """Return a count of entries grouped by action name.

        Returns:
            Dictionary mapping action names to counts.
        """
        counts: dict[str, int] = {}
        for e in self._entries:
            counts[e.action] = counts.get(e.action, 0) + 1
        return counts

    def clear(self) -> None:
        """Remove all entries from the audit trail."""
        self._entries.clear()

    def export_json(self) -> str:
        """Serialize all entries to a JSON string.

        Returns:
            Pretty-printed JSON string of the full audit trail.
        """
        return json.dumps([e.to_dict() for e in self._entries], indent=2, default=str)


_global_audit = AuditTrail()


def get_audit() -> AuditTrail:
    """Return the module-level singleton ``AuditTrail`` instance.

    Returns:
        The global ``AuditTrail``.
    """
    return _global_audit


def record(action: str, details: dict[str, Any] | None = None, table_name: str = "") -> None:
    """Convenience function to record an action on the global audit trail.

    Args:
        action: Short name for the action performed.
        details: Optional structured data associated with the action.
        table_name: Optional name of the table involved.
    """
    _global_audit.record(action, details, table_name)
