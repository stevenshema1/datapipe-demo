(function() {
  'use strict';

  function toast(message, type) {
    type = type || 'info';
    var container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    var el = document.createElement('div');
    el.className = 'toast toast-' + type;
    var icons = { success: '\u2713', error: '\u2717', warning: '\u26a0', info: '\u2139' };
    el.innerHTML = '<span>' + (icons[type] || '') + '</span><span>' + message +
      '</span><button class="toast-close" onclick="this.parentElement.remove()">\u00d7</button>';
    container.appendChild(el);
    setTimeout(function() { if (el.parentElement) el.remove(); }, 4000);
  }

  function showModal(html) {
    var overlay = document.getElementById('modal-overlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'modal-overlay';
      overlay.className = 'modal-overlay';
      overlay.addEventListener('click', function(e) {
        if (e.target === overlay) closeModal();
      });
      document.body.appendChild(overlay);
    }
    overlay.innerHTML = '<div class="modal">' + html + '</div>';
    overlay.classList.add('open');
  }

  function closeModal() {
    var el = document.getElementById('modal-overlay');
    if (el) el.classList.remove('open');
  }

  function makeTableSortable(table) {
    var thead = table.querySelector('thead');
    if (!thead) return;
    var headers = thead.querySelectorAll('th');
    headers.forEach(function(th, colIdx) {
      th.style.cursor = 'pointer';
      var span = document.createElement('span');
      span.className = 'sort-icon';
      span.textContent = ' \u2195';
      th.appendChild(span);
      th.addEventListener('click', function() {
        var tbody = table.querySelector('tbody');
        if (!tbody) return;
        var rows = Array.from(tbody.querySelectorAll('tr'));
        var isAsc = th.classList.contains('sorted-asc');
        headers.forEach(function(h) { h.classList.remove('sorted', 'sorted-asc', 'sorted-desc'); });
        th.classList.add('sorted', isAsc ? 'sorted-desc' : 'sorted-asc');
        rows.sort(function(a, b) {
          var va = (a.cells[colIdx] ? a.cells[colIdx].textContent.trim() : '');
          var vb = (b.cells[colIdx] ? b.cells[colIdx].textContent.trim() : '');
          var na = parseFloat(va), nb = parseFloat(vb);
          if (!isNaN(na) && !isNaN(nb)) return isAsc ? nb - na : na - nb;
          return isAsc ? vb.localeCompare(va) : va.localeCompare(vb);
        });
        rows.forEach(function(r) { tbody.appendChild(r); });
      });
    });
  }

  function initFileUpload() {
    var zone = document.getElementById('upload-zone');
    var input = document.getElementById('file-input');
    if (!zone || !input) return;
    zone.addEventListener('click', function() { input.click(); });
    zone.addEventListener('dragover', function(e) { e.preventDefault(); zone.classList.add('dragover'); });
    zone.addEventListener('dragleave', function() { zone.classList.remove('dragover'); });
    zone.addEventListener('drop', function(e) {
      e.preventDefault(); zone.classList.remove('dragover');
      if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
    });
    input.addEventListener('change', function() {
      if (input.files.length) uploadFile(input.files[0]);
    });
  }

  function uploadFile(file) {
    var formData = new FormData();
    formData.append('file', file);
    toast('Uploading ' + file.name + '...', 'info');
    fetch('/api/upload', { method: 'POST', body: formData })
      .then(function(r) { return r.json(); })
      .then(function(d) {
        if (d.error) { toast(d.error, 'error'); return; }
        toast('Uploaded "' + d.table + '" (' + d.nrows + ' rows, ' + d.columns + ' cols)', 'success');
        setTimeout(function() { window.location.reload(); }, 800);
      })
      .catch(function() { toast('Upload failed', 'error'); });
  }

  function initPipelineForm() {
    var form = document.getElementById('pipeline-form');
    if (!form) return;
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      var data = {};
      new FormData(form).forEach(function(v, k) {
        if (v) {
          if (k === 'columns') { data[k] = v.split(',').map(function(s) { return s.trim(); }); }
          else { data[k] = v; }
        }
      });
      toast('Starting pipeline...', 'info');
      fetch('/api/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ config: data })
      })
      .then(function(r) { return r.json(); })
      .then(function(d) {
        if (d.error) { toast(d.error, 'error'); return; }
        toast('Pipeline complete: ' + d.result_table + ' (' + d.nrows + ' rows)', 'success');
        setTimeout(function() { window.location.reload(); }, 800);
      })
      .catch(function() { toast('Pipeline run failed', 'error'); });
    });
  }

  function initCreateTableForm() {
    var form = document.getElementById('create-table-form');
    if (!form) return;
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      var name = document.getElementById('table-name');
      var colsInput = document.getElementById('table-columns');
      if (!name || !colsInput) return;
      var columns = {};
      colsInput.value.split('\n').forEach(function(line) {
        line = line.trim();
        if (!line) return;
        var parts = line.split(':');
        var colName = parts[0].trim();
        var raw = parts[1] ? parts[1].trim() : '';
        columns[colName] = raw ? raw.split(',').map(function(s) { return s.trim(); }) : [];
      });
      fetch('/api/tables', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name.value, columns: columns })
      })
      .then(function(r) { return r.json(); })
      .then(function(d) {
        if (d.error) { toast(d.error, 'error'); return; }
        toast('Created table "' + d.created + '" (' + d.nrows + ' rows)', 'success');
        setTimeout(function() { window.location.reload(); }, 800);
      })
      .catch(function() { toast('Failed to create table', 'error'); });
    });
  }

  function initJobPolling() {
    var container = document.getElementById('jobs-container');
    if (!container) return;
    function poll() {
      fetch('/api/jobs')
        .then(function(r) { return r.json(); })
        .then(function(d) {
          if (!d.jobs) return;
          var html = '';
          d.jobs.slice(0, 20).forEach(function(j) {
            var cls = 'badge-info';
            if (j.status === 'completed') cls = 'badge-success';
            else if (j.status === 'failed') cls = 'badge-danger';
            else if (j.status === 'running') cls = 'badge-warning';
            var elapsed = j.completed_at && j.started_at ? (j.completed_at - j.started_at).toFixed(1) : '-';
            html += '<div class="card" style="margin-bottom:8px;padding:12px 16px;display:flex;align-items:center;gap:12px;">' +
              '<span class="badge ' + cls + '">' + j.status + '</span>' +
              '<span style="flex:1;font-weight:500;">' + j.name + '</span>' +
              '<span style="color:var(--text-secondary);font-size:12px;">' + elapsed + 's</span>' +
              '<span style="color:var(--text-secondary);font-size:12px;">' + (j.message || '') + '</span></div>';
          });
          container.innerHTML = html || '<p style="color:var(--text-secondary);">No jobs yet.</p>';
        });
    }
    poll();
    setInterval(poll, 3000);
  }

  function initCharts() {
    var canvases = document.querySelectorAll('canvas.chart-canvas');
    canvases.forEach(function(canvas) {
      var data;
      try { data = JSON.parse(canvas.getAttribute('data-series') || '[]'); } catch(e) { return; }
      if (!data.length) return;
      var ctx = canvas.getContext('2d');
      var w = canvas.width, h = canvas.height;
      var pad = { top: 20, right: 20, bottom: 40, left: 50 };
      var chartW = w - pad.left - pad.right;
      var chartH = h - pad.top - pad.bottom;
      var values = data.map(function(d) { return d.value; });
      var labels = data.map(function(d) { return d.label; });
      var maxVal = Math.max.apply(null, values) || 1;
      var barW = Math.min(40, chartW / values.length * 0.7);
      var gap = chartW / values.length;

      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = '#64748b';
      ctx.font = '11px Inter, sans-serif';
      ctx.textAlign = 'right';
      var yTicks = 5;
      for (var i = 0; i <= yTicks; i++) {
        var yVal = (maxVal / yTicks) * i;
        var y = pad.top + chartH - (chartH / yTicks) * i;
        ctx.fillText(Math.round(yVal).toString(), pad.left - 6, y + 4);
        ctx.strokeStyle = '#f1f5f9';
        ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
      }
      values.forEach(function(v, i) {
        var x = pad.left + gap * i + (gap - barW) / 2;
        var barH = (v / maxVal) * chartH;
        var y = pad.top + chartH - barH;
        var gradient = ctx.createLinearGradient(x, y, x, pad.top + chartH);
        gradient.addColorStop(0, '#3b82f6');
        gradient.addColorStop(1, '#93c5fd');
        ctx.fillStyle = gradient;
        ctx.beginPath(); ctx.roundRect(x, y, barW, barH, [3, 3, 0, 0]); ctx.fill();
        ctx.fillStyle = '#1e293b';
        ctx.font = '11px Inter, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(labels[i], x + barW / 2, pad.top + chartH + 16);
        ctx.fillStyle = '#64748b';
        ctx.font = '10px Inter, sans-serif';
        ctx.fillText(v.toString(), x + barW / 2, y - 4);
      });
    });
  }

  function initConfirmDeletes() {
    document.querySelectorAll('[data-confirm]').forEach(function(el) {
      el.addEventListener('click', function(e) {
        var msg = el.getAttribute('data-confirm') || 'Are you sure?';
        if (!confirm(msg)) e.preventDefault();
      });
    });
  }

  document.addEventListener('DOMContentLoaded', function() {
    initFileUpload();
    initPipelineForm();
    initCreateTableForm();
    initJobPolling();
    initCharts();
    initConfirmDeletes();
    document.querySelectorAll('table').forEach(makeTableSortable);
    document.querySelectorAll('.refresh-btn').forEach(function(btn) {
      btn.addEventListener('click', function() { window.location.reload(); });
    });
  });

  window.showModal = showModal;
  window.closeModal = closeModal;
  window.toast = toast;
})();
