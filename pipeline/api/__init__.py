"""Lightweight HTTP API and web dashboard for the pipeline system.

Provides an HTTP server with REST endpoints for table management,
SQL queries, job submission, and an HTML dashboard for data
exploration.
"""

from __future__ import annotations

import json
import os
import mimetypes
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from pipeline.core.datatable import DataTable
from pipeline.report.chart_renderer import render_html_chart
from pipeline.report.console_renderer import render_console
from pipeline.report.html_renderer import render_html

_STATIC_ROOT = os.path.join(os.path.dirname(__file__), "static")
_JOBS = None


def _get_jobs():
    global _JOBS
    if _JOBS is None:
        from pipeline.jobs import PipelineJobQueue
        _JOBS = PipelineJobQueue(max_workers=2)
    return _JOBS


class PipelineAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler exposing the pipeline API and dashboard.

    Extends BaseHTTPRequestHandler with REST endpoints for tables,
    jobs, queries, health checks, and static file serving.
    """

    tables: dict[str, DataTable] = {}

    def _serve_static(self, path: str) -> None:
        prefix = "/static/"
        if path.startswith(prefix):
            rel = path[len(prefix):]
        else:
            rel = path.lstrip("/")
        filepath = os.path.normpath(os.path.join(_STATIC_ROOT, rel))
        if not filepath.startswith(_STATIC_ROOT) or not os.path.isfile(filepath):
            self._json_response({"error": "File not found"}, status=404)
            return
        ctype, _ = mimetypes.guess_type(filepath)
        body = open(filepath, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = self.path.rstrip("/").split("?")[0]

        if parsed == "/api/health":
            return self._json_response({"status": "ok", "tables": len(self.tables), "version": "1.0.0"})

        if parsed == "/api/tables":
            return self._json_response({"tables": list(self.tables.keys())})

        if parsed == "/api/jobs":
            jobs = _get_jobs().list_jobs()
            out = []
            for j in jobs:
                out.append({
                    "id": j.id, "name": j.name, "status": j.status.value,
                    "created_at": j.created_at, "started_at": j.started_at,
                    "completed_at": j.completed_at, "progress": j.progress,
                    "message": j.message, "error": j.error,
                })
            return self._json_response({"jobs": out})

        if parsed.startswith("/api/tables/"):
            name = parsed.split("/api/tables/")[1]
            if name in self.tables:
                table = self.tables[name]
                rows = list(table.iter_rows())
                return self._json_response({
                    "table": name, "columns": table.columns, "rows": rows, "nrows": table.nrows
                })
            return self._json_response({"error": f"Table '{name}' not found"}, status=404)

        if parsed == "/api/summary":
            summaries = {}
            for name, table in self.tables.items():
                summaries[name] = {"columns": table.columns, "nrows": table.nrows}
            return self._json_response({"tables": summaries})

        if parsed == "/dashboard":
            return self._html_response(self._render_dashboard())

        if parsed.startswith("/dashboard/"):
            name = parsed.split("/dashboard/")[1]
            if name in self.tables:
                return self._html_response(self._render_table_view(name))
            return self._html_response("<h1>Table not found</h1>", status=404)

        if parsed.startswith("/static/"):
            return self._serve_static(parsed)

        if parsed == "/api/chart":
            qs = self._parse_query()
            col = qs.get("column", "")
            table_name = qs.get("table", "")
            if table_name in self.tables and col in self.tables[table_name].columns:
                html_chart = render_html_chart(self.tables[table_name], col, col, title=col)
                return self._html_response(html_chart)
            return self._json_response({"error": "Invalid table or column"}, status=400)

        self._json_response({"error": "Not found", "path": parsed}, status=404)

    def do_POST(self) -> None:
        ctype = self.headers.get("Content-Type", "")

        if "/api/upload" in self.path and "multipart/form-data" in ctype:
            return self._handle_upload()

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return self._json_response({"error": "Invalid JSON"}, status=400)

        if self.path == "/api/tables":
            name = payload.get("name", f"table_{len(self.tables)}")
            columns = payload.get("columns", {})
            dt = DataTable.from_columns(columns)
            self.tables[name] = dt
            return self._json_response({"created": name, "nrows": dt.nrows, "columns": dt.columns})

        if self.path.startswith("/api/tables/") and self.path.endswith("/query"):
            name = self.path.split("/api/tables/")[1].split("/query")[0]
            if name in self.tables:
                from pipeline.sql import query_dataframe
                sql = payload.get("sql", "SELECT * FROM _data")
                try:
                    result = query_dataframe(self.tables[name], sql)
                except Exception as e:
                    return self._json_response({"error": str(e)}, status=400)
                rows = list(result.iter_rows())
                return self._json_response({"result": rows, "columns": result.columns, "nrows": result.nrows})
            return self._json_response({"error": f"Table '{name}' not found"}, status=404)

        if self.path == "/api/run":
            config = payload.get("config", {})
            from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config
            cfg = PipelineConfig(**{k: v for k, v in config.items() if k in PipelineConfig.__dataclass_fields__})
            try:
                result = run_pipeline_from_config(cfg)
                name = config.get("output", "result")
                self.tables[name] = result
                return self._json_response({"ran": True, "result_table": name, "nrows": result.nrows, "columns": result.columns})
            except Exception as e:
                return self._json_response({"error": str(e)}, status=500)

        if self.path == "/api/jobs":
            job_name = payload.get("name", "run_pipeline")
            meta = payload.get("metadata", {})
            job = _get_jobs().enqueue(job_name, **meta)
            return self._json_response({"job_id": job.id, "status": job.status.value})

        self._json_response({"error": "Not found"}, status=404)

    def do_DELETE(self) -> None:
        if self.path.startswith("/api/tables/"):
            name = self.path.split("/api/tables/")[1]
            if name in self.tables:
                del self.tables[name]
                return self._json_response({"deleted": name})
            return self._json_response({"error": f"Table '{name}' not found"}, status=404)
        self._json_response({"error": "Not found"}, status=404)

    def _handle_upload(self) -> None:
        content_type = self.headers.get("Content-Type", "")
        boundary = ""
        for part in content_type.split(";"):
            part = part.strip()
            if part.startswith("boundary="):
                boundary = part[len("boundary="):]
                break
        if not boundary:
            return self._json_response({"error": "Missing boundary"}, status=400)

        cl = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(cl)
        boundary_bytes = boundary.encode("utf-8") if isinstance(boundary, str) else boundary

        filename = "upload"
        content: bytes | None = None

        parts = raw_body.split(b"--" + boundary_bytes)
        for part in parts:
            if b"Content-Disposition" not in part:
                continue
            if b'name="file"' not in part:
                continue
            header_end = part.find(b"\r\n\r\n")
            if header_end == -1:
                continue
            header_section = part[:header_end].decode("utf-8", errors="replace")
            for line in header_section.split("\r\n"):
                if "filename=" in line:
                    fn_start = line.find('filename="')
                    if fn_start >= 0:
                        fn_start += len('filename="')
                        fn_end = line.find('"', fn_start)
                        if fn_end >= 0:
                            filename = line[fn_start:fn_end]
            content = part[header_end + 4:]
            if content.endswith(b"\r\n"):
                content = content[:-2]
            if content.endswith(b"--"):
                content = content[:-2]
            break

        if content is None:
            return self._json_response({"error": "No file found in upload"}, status=400)

        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            return self._json_response({"error": "Unsupported encoding"}, status=400)

        name = os.path.splitext(os.path.basename(filename))[0]
        if filename.endswith(".json"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    dt = DataTable.from_dicts(parsed)
                elif isinstance(parsed, dict):
                    dt = DataTable.from_columns(parsed)
                else:
                    return self._json_response({"error": "Invalid JSON structure"}, status=400)
            except json.JSONDecodeError:
                return self._json_response({"error": "Invalid JSON"}, status=400)
        else:
            from pipeline.ingest.csv_reader import read_csv
            try:
                dt = read_csv(text, delimiter=",")
            except Exception as e:
                return self._json_response({"error": f"CSV parse error: {e}"}, status=400)

        suffix = name
        n = 1
        while suffix in self.tables:
            suffix = f"{name}_{n}"
            n += 1
        self.tables[suffix] = dt
        return self._json_response({"table": suffix, "nrows": dt.nrows, "columns": len(dt.columns), "cols": dt.columns})

    def _parse_query(self) -> dict[str, str]:
        if "?" not in self.path:
            return {}
        qs = self.path.split("?")[1]
        params: dict[str, str] = {}
        for part in qs.split("&"):
            if "=" in part:
                k, v = part.split("=", 1)
                params[k] = v
        return params

    def _json_response(self, data: Any, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def _html_response(self, html: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _render_dashboard(self) -> str:
        n_tables = len(self.tables)
        n_rows = sum(t.nrows for t in self.tables.values())
        n_cols = sum(len(t.columns) for t in self.tables.values())
        jobs = _get_jobs().list_jobs()
        n_jobs = len(jobs)
        n_failed = sum(1 for j in jobs if j.status.value == "failed")
        n_running = sum(1 for j in jobs if j.status.value == "running")

        table_cards = "".join(
            f'<div class="card"><h3>{_h(name)}</h3><p>{table.nrows} rows, {len(table.columns)} columns</p>'
            f'<p style="font-size:12px;color:var(--text-secondary);">{", ".join(table.columns[:6])}</p>'
            f'<a href="/dashboard/{name}" class="btn btn-sm btn-outline" style="margin-top:8px;">View</a></div>'
            for name, table in self.tables.items()
        ) or '<div class="card"><p style="color:var(--text-secondary);text-align:center;">No tables loaded.</p></div>'

        job_rows = "".join(
            self._job_row(j) for j in jobs[:10]
        ) or '<p style="color:var(--text-secondary);">No jobs yet. Run a pipeline to see job history.</p>'

        return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Pipeline Dashboard</title>
<link rel="stylesheet" href="/static/css/dashboard.css"></head>
<body>
<div class="sidebar">
  <div class="sidebar-header">
    <h1>DataPipe</h1>
    <p>Pipeline Dashboard</p>
  </div>
  <nav class="sidebar-nav">
    <a href="/dashboard" class="active"><span class="icon">&#9632;</span><span>Dashboard</span></a>
    <a href="/api/tables"><span class="icon">&#9776;</span><span>Tables API</span></a>
    <a href="/api/health"><span class="icon">&#9829;</span><span>Health</span></a>
  </nav>
  <div class="sidebar-footer">
    <span id="status">Connected | {n_tables} tables</span>
  </div>
</div>
<div class="main">
  <div class="page-header">
    <h2>Dashboard</h2>
    <p>{n_tables} tables &middot; {n_rows} total rows &middot; {n_cols} total columns</p>
  </div>

  <div class="card-grid">
    <div class="card stat-card"><div class="stat-value">{n_tables}</div><div class="stat-label">Tables</div></div>
    <div class="card stat-card"><div class="stat-value">{n_rows}</div><div class="stat-label">Total Rows</div></div>
    <div class="card stat-card"><div class="stat-value">{n_cols}</div><div class="stat-label">Total Columns</div></div>
    <div class="card stat-card"><div class="stat-value">{n_jobs}</div><div class="stat-label">Jobs <span style="color:var(--danger);">{'(' + str(n_failed) + ' failed)' if n_failed else ''}</span></div></div>
  </div>

  <div class="card-grid">
    <div class="card">
      <h3>Upload Data</h3>
      <div class="upload-zone" id="upload-zone">
        <div class="upload-icon">&#128196;</div>
        <p><strong>Click to select</strong> or drag &amp; drop</p>
        <p class="upload-hint">CSV or JSON files supported</p>
      </div>
      <input type="file" id="file-input" accept=".csv,.json" style="display:none;">
    </div>

    <div class="card">
      <h3>Run Pipeline</h3>
      <form id="pipeline-form">
        <div class="form-group">
          <label>Input file</label>
          <input type="text" name="input" placeholder="sample_data.csv">
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>Drop nulls (columns)</label>
            <input type="text" name="drop_nulls" placeholder="age, salary">
          </div>
          <div class="form-group">
            <label>Fill nulls value</label>
            <input type="text" name="fill_nulls" placeholder="0">
          </div>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>Group by</label>
            <input type="text" name="group_by" placeholder="city">
          </div>
          <div class="form-group">
            <label>Aggregate</label>
            <input type="text" name="agg" placeholder="sum(salary)">
          </div>
        </div>
        <div class="form-group">
          <label>Output name</label>
          <input type="text" name="output" placeholder="result">
        </div>
        <button type="submit" class="btn btn-primary">Run Pipeline</button>
      </form>
    </div>
  </div>

  <div class="card" style="margin-bottom:24px;">
    <h3>Tables</h3>
    <div class="card-grid" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr));">
      {table_cards}
    </div>
  </div>

  <div class="card">
    <h3>Recent Jobs</h3>
    <div id="jobs-container">{job_rows}</div>
  </div>
</div>
<script src="/static/js/dashboard.js"></script>
</body></html>"""

    def _job_row(self, job) -> str:
        cls = "badge-info"
        if job.status.value == "completed":
            cls = "badge-success"
        elif job.status.value == "failed":
            cls = "badge-danger"
        elif job.status.value == "running":
            cls = "badge-warning"
        elapsed = (job.completed_at - job.started_at) if job.started_at and job.completed_at else None
        elapsed_s = f"{elapsed:.1f}s" if elapsed else "-"
        error_info = f'<span style="color:var(--danger);font-size:12px;">{_h(job.error or "")}</span>' if job.error else ""
        return (
            f'<div class="card" style="margin-bottom:6px;padding:10px 14px;display:flex;align-items:center;gap:10px;">'
            f'<span class="badge {cls}">{job.status.value}</span>'
            f'<span style="flex:1;font-weight:500;font-size:13px;">{_h(job.name)}</span>'
            f'<span style="color:var(--text-secondary);font-size:12px;">{elapsed_s}</span>'
            f'{error_info}'
            f'</div>'
        )

    def _render_table_view(self, name: str) -> str:
        table = self.tables[name]
        from pipeline.profiling.stats import profile_dataset
        try:
            profile = profile_dataset(table)
        except Exception:
            profile = DataTable()
        html = render_html(table, title=name)

        profile_rows = list(profile.iter_rows())
        profile_html = ""
        if profile_rows:
            profile_html = '<h3 style="margin:16px 0 8px;">Profile</h3><div class="table-container"><table><thead><tr>'
            for c in profile.columns:
                profile_html += f"<th>{_h(c)}</th>"
            profile_html += "</tr></thead><tbody>"
            for row in profile_rows:
                profile_html += "<tr>"
                for c in profile.columns:
                    val = row.get(c)
                    if val:
                        profile_html += f"<td>{_h(str(val))}</td>"
                    else:
                        profile_html += '<td><span class="null-value">NULL</span></td>'
                profile_html += "</tr>"
            profile_html += "</tbody></table></div>"

        chart_html = ""
        for col in table.columns:
            vals = [v for v in table.get_column(col) if v is not None]
            if vals and all(isinstance(v, (int, float)) for v in vals):
                labels = list(range(1, min(len(vals), 20) + 1))
                series_data = json.dumps([{"label": str(labels[i]), "value": vals[i]} for i in range(min(len(vals), 20))])
                chart_html += f'<h3 style="margin:16px 0 8px;">{_h(col)}</h3>'
                chart_html += f'<canvas class="chart-canvas" width="400" height="200" data-series=\'{series_data}\'></canvas>'

        data_rows = "".join(
            "<tr>" + "".join(
                f"<td>{_h(str(row[c])) if row[c] is not None else '<span class=\"null-value\">NULL</span>'}</td>"
                for c in table.columns
            ) + "</tr>"
            for row in table.iter_rows()
        )
        header_html = "".join(f"<th>{_h(c)}</th>" for c in table.columns)

        return f"""<!DOCTYPE html><html lang="en">
<head><meta charset="utf-8"><title>{_h(name)} - Pipeline</title>
<link rel="stylesheet" href="/static/css/dashboard.css"></head>
<body>
<div class="sidebar">
  <div class="sidebar-header">
    <h1>DataPipe</h1>
    <p>{_h(name)}</p>
  </div>
  <nav class="sidebar-nav">
    <a href="/dashboard"><span class="icon">&#9664;</span><span>Back to Dashboard</span></a>
  </nav>
</div>
<div class="main">
  <div class="page-header">
    <h2>{_h(name)}</h2>
    <p>{table.nrows} rows &middot; {len(table.columns)} columns</p>
  </div>

  <div class="card" style="margin-bottom:16px;">
    <h3>Columns</h3>
    <div style="display:flex;flex-wrap:wrap;gap:6px;">
      {''.join(f'<span class="badge badge-info">{_h(c)}</span>' for c in table.columns)}
    </div>
  </div>

  {profile_html}

  {('<h3>Charts</h3><div style="display:flex;flex-wrap:wrap;gap:16px;margin-bottom:16px;">' + chart_html + '</div>') if chart_html else ''}

  <h3>Data</h3>
  <div class="table-container">
    <table>
      <thead><tr>{header_html}</tr></thead>
      <tbody>{data_rows}</tbody>
    </table>
  </div>
</div>
<script src="/static/js/dashboard.js"></script>
</body></html>"""

    def log_message(self, format: str, *args: Any) -> None:
        pass


def _h(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def serve(host: str = "0.0.0.0", port: int = 8080) -> None:
    """Start the pipeline HTTP API server.

    Args:
        host: Bind address (default: all interfaces).
        port: Listen port (default: 8080).
    """
    server = HTTPServer((host, port), PipelineAPIHandler)
    print(f"Pipeline dashboard: http://{host}:{port}/dashboard")
    print(f"Health: http://{host}:{port}/api/health")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down...")
        server.server_close()
