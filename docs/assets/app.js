document.addEventListener('DOMContentLoaded', () => {
    const params = new URLSearchParams(window.location.search);
    const initialApi = params.get('api') || localStorage.getItem('olist_live_api') || '';

    const apiInput = document.getElementById('oci-api-input');
    const connectBtn = document.getElementById('connect-api-btn');
    const resetBtn = document.getElementById('reset-snapshot-btn');
    const modeDot = document.getElementById('mode-dot');
    const modeText = document.getElementById('mode-text');

    let liveApiBase = '';
    let snapshotData = null;
    let charts = {};
    let leafletMap = null;
    let leafletLayer = null;
    let ws = null;

    const brl = (v) => 'R$ ' + Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

    function setMode(kind, text) {
        modeDot.className = 'dot ' + kind;
        modeText.innerText = text;
    }

    function destroyChart(id) {
        if (charts[id]) {
            charts[id].destroy();
            delete charts[id];
        }
    }

    function renderKPIs(k) {
        document.getElementById('kpi-revenue').innerText = brl(k.total_revenue);
        document.getElementById('kpi-orders').innerText = Number(k.total_orders || 0).toLocaleString();
        document.getElementById('kpi-customers').innerText = Number(k.total_customers || 0).toLocaleString();
        document.getElementById('kpi-repeat').innerText = `${Number(k.repeat_customer_rate || 0).toFixed(2)}%`;
        document.getElementById('kpi-aov').innerText = brl(k.avg_order_value);
        document.getElementById('kpi-sellers').innerText = Number(k.total_sellers || 0).toLocaleString();
        document.getElementById('kpi-ontime').innerText = `${Number(k.on_time_delivery_rate || 0).toFixed(2)}%`;
        document.getElementById('kpi-rating').innerText = `${Number(k.avg_review_score || 0).toFixed(2)} / 5.0`;
    }

    function renderOverview(monthly, forecast90, categories, payments) {
        const forecastMonths = {};
        forecast90.filter(f => f.is_forecast).forEach(f => {
            const m = f.ds.substring(0, 7);
            forecastMonths[m] = (forecastMonths[m] || 0) + f.yhat;
        });

        const labels = monthly.map(h => h.month);
        const hist = monthly.map(h => h.revenue);
        const pred = monthly.map(() => null);
        Object.keys(forecastMonths).sort().forEach(m => {
            const idx = labels.indexOf(m);
            if (idx === -1) {
                labels.push(m);
                hist.push(null);
                pred.push(forecastMonths[m]);
            } else {
                pred[idx] = forecastMonths[m];
            }
        });

        destroyChart('overviewSalesChart');
        charts.overviewSalesChart = new Chart(document.getElementById('overviewSalesChart'), {
            type: 'line',
            data: {
                labels,
                datasets: [
                    { label: 'Historical GMV', data: hist, borderColor: '#0ea5e9', backgroundColor: 'rgba(14,165,233,0.15)', fill: true, tension: 0.2 },
                    { label: 'Prophet Forecast', data: pred, borderColor: '#ef4444', borderDash: [6, 4], fill: false, tension: 0.2 }
                ]
            },
            options: { responsive: true, scales: { y: { beginAtZero: true } } }
        });

        destroyChart('overviewCategoryChart');
        charts.overviewCategoryChart = new Chart(document.getElementById('overviewCategoryChart'), {
            type: 'doughnut',
            data: {
                labels: categories.map(c => c.category),
                datasets: [{
                    data: categories.map(c => c.revenue),
                    backgroundColor: ['#2563eb', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#64748b']
                }]
            },
            options: { responsive: true, plugins: { legend: { position: 'bottom', labels: { boxWidth: 11 } } } }
        });

        destroyChart('overviewPaymentChart');
        charts.overviewPaymentChart = new Chart(document.getElementById('overviewPaymentChart'), {
            type: 'bar',
            data: {
                labels: payments.map(p => `${p.payment_type} (${p.avg_installments}x avg)`),
                datasets: [{ label: 'Volume (R$)', data: payments.map(p => p.total_value), backgroundColor: ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#94a3b8'] }]
            },
            options: { indexAxis: 'y', responsive: true, plugins: { legend: { display: false } } }
        });
    }

    function renderOperations(sla, geo, sellers) {
        destroyChart('slaImpactChart');
        charts.slaImpactChart = new Chart(document.getElementById('slaImpactChart'), {
            type: 'bar',
            data: {
                labels: sla.map(s => s.bucket),
                datasets: [{ label: 'Avg Review Score', data: sla.map(s => s.avg_review_score), backgroundColor: ['#10b981', '#0ea5e9', '#f59e0b', '#ef4444'] }]
            },
            options: { responsive: true, scales: { y: { beginAtZero: true, max: 5 } } }
        });

        if (sla.length >= 2) {
            const first = sla[0], last = sla[sla.length - 1];
            document.getElementById('sla-callout').innerHTML =
                `<strong>Operational Insight:</strong> ${first.bucket} orders average <strong>${first.avg_review_score}&#9733;</strong> (${first.share_pct}%), while ${last.bucket} drops to <strong>${last.avg_review_score}&#9733;</strong>.`;
        }

        const topGeo = geo.slice(0, 12);
        destroyChart('statePerfChart');
        charts.statePerfChart = new Chart(document.getElementById('statePerfChart'), {
            type: 'bar',
            data: {
                labels: topGeo.map(g => `${g.state} (${g.avg_delivery_days || '--'}d)`),
                datasets: [
                    { label: 'GMV (R$)', data: topGeo.map(g => g.revenue), backgroundColor: '#2563eb', yAxisID: 'y' },
                    { label: 'Late %', data: topGeo.map(g => g.late_rate), type: 'line', borderColor: '#ef4444', yAxisID: 'y1' }
                ]
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, position: 'left' },
                    y1: { beginAtZero: true, max: 40, position: 'right', grid: { drawOnChartArea: false } }
                }
            }
        });

        document.getElementById('sellers-tbody').innerHTML = sellers.map(s => `
            <tr>
                <td><code>${s.seller_id.slice(0, 10)}...</code></td>
                <td>${s.seller_city}, ${s.seller_state}</td>
                <td>${s.orders.toLocaleString()}</td>
                <td>${brl(s.gmv)}</td>
                <td>${s.freight_ratio}%</td>
                <td><span class="badge ${s.on_time_rate >= 90 ? 'bg-success' : 'bg-warning text-dark'}">${s.on_time_rate}%</span></td>
                <td>${s.avg_review_score !== null ? s.avg_review_score + ' &#9733;' : '--'}</td>
            </tr>
        `).join('');
    }

    function renderGeo(geo) {
        document.getElementById('geo-tbody').innerHTML = geo.map(g => `
            <tr>
                <td><strong>${g.state}</strong> <small class="text-muted">${g.state_name}</small></td>
                <td>${g.orders.toLocaleString()}</td>
                <td>${brl(g.revenue)}</td>
                <td>${g.avg_delivery_days || '--'}d</td>
                <td><span class="badge ${g.late_rate > 12 ? 'bg-danger' : 'bg-success'}">${g.late_rate}%</span></td>
            </tr>
        `).join('');

        if (typeof L === 'undefined') return;
        if (!leafletMap) {
            leafletMap = L.map('brazil-map').setView([-14.235, -51.925], 4);
            L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
                attribution: '&copy; OpenStreetMap &copy; CARTO'
            }).addTo(leafletMap);
            leafletLayer = L.layerGroup().addTo(leafletMap);
        }
        leafletLayer.clearLayers();
        const maxRev = Math.max(...geo.map(g => g.revenue), 1);
        geo.forEach(g => {
            const radius = 6 + (Math.sqrt(g.revenue / maxRev) * 26);
            L.circleMarker([g.lat, g.lng], {
                radius,
                color: '#1d4ed8',
                fillColor: g.late_rate > 12 ? '#ef4444' : '#0ea5e9',
                fillOpacity: 0.65,
                weight: 1.5
            }).bindPopup(
                `<strong>${g.state_name} (${g.state})</strong><br>GMV: ${brl(g.revenue)}<br>Orders: ${g.orders.toLocaleString()}<br>Avg Delivery: ${g.avg_delivery_days}d<br>Late Rate: ${g.late_rate}%`
            ).addTo(leafletLayer);
        });
    }

    function renderRFM(seg) {
        const summary = seg.summary || [];
        const customers = seg.customers || [];
        document.getElementById('rfm-summary-row').innerHTML = summary.map(s => `
            <div class="col-6 col-lg-3">
                <div class="kpi-card">
                    <div class="kpi-label">${s.segment}</div>
                    <div class="kpi-value">${s.customer_count.toLocaleString()}</div>
                    <div class="kpi-sub">${s.share_pct}% &middot; Avg ${brl(s.avg_monetary)}</div>
                </div>
            </div>
        `).join('');

        destroyChart('rfmPieChart');
        charts.rfmPieChart = new Chart(document.getElementById('rfmPieChart'), {
            type: 'doughnut',
            data: {
                labels: summary.map(s => s.segment),
                datasets: [{ data: summary.map(s => s.customer_count), backgroundColor: ['#10b981', '#2563eb', '#0ea5e9', '#f59e0b', '#8b5cf6'] }]
            },
            options: { responsive: true }
        });

        document.getElementById('rfm-tbody').innerHTML = customers.map(c => `
            <tr>
                <td><code>${c.customer_id.slice(0, 12)}...</code></td>
                <td>${c.recency}</td>
                <td>${c.frequency}</td>
                <td>${brl(c.monetary)}</td>
                <td><span class="badge bg-primary">${c.segment}</span></td>
            </tr>
        `).join('');
    }

    function renderForecast(data) {
        destroyChart('prophetChart');
        charts.prophetChart = new Chart(document.getElementById('prophetChart'), {
            type: 'line',
            data: {
                labels: data.map(d => d.ds),
                datasets: [
                    { label: 'Actual Daily GMV', data: data.map(d => d.actual), borderColor: '#0ea5e9', tension: 0.2, spanGaps: false },
                    { label: 'Prophet Forecast', data: data.map(d => d.yhat), borderColor: '#ef4444', borderDash: [5, 4], tension: 0.2 },
                    { label: 'Upper Bound', data: data.map(d => d.yhat_upper), borderColor: 'rgba(239,68,68,0.2)', backgroundColor: 'rgba(239,68,68,0.08)', fill: '+1', pointRadius: 0 },
                    { label: 'Lower Bound', data: data.map(d => d.yhat_lower), borderColor: 'rgba(239,68,68,0.2)', fill: false, pointRadius: 0 }
                ]
            },
            options: { responsive: true, scales: { y: { beginAtZero: true } } }
        });
    }

    async function loadSnapshotMode() {
        liveApiBase = '';
        localStorage.removeItem('olist_live_api');
        if (ws) { ws.close(); ws = null; }
        setMode('snapshot', 'Snapshot Mode (99,441 Orders)');
        const res = await fetch('data/olist_snapshot.json');
        snapshotData = await res.json();
        renderKPIs(snapshotData.kpis);
        renderOverview(snapshotData.monthly_sales, snapshotData.forecast_90, snapshotData.categories, snapshotData.payments);
        renderOperations(snapshotData.delivery_sla, snapshotData.geo, snapshotData.sellers);
        renderGeo(snapshotData.geo);
        renderRFM(snapshotData.segmentation);
        renderForecast(snapshotData.forecast_30);
    }

    async function loadLiveApiMode(rawUrl) {
        const cleanBase = rawUrl.replace(/\/+$/, '');
        liveApiBase = cleanBase;
        localStorage.setItem('olist_live_api', cleanBase);
        apiInput.value = cleanBase;
        setMode('snapshot', 'Connecting to OCI API...');

        try {
            const [kpis, monthly, cats, pays, sla, geo, sellers, seg, f30, f90] = await Promise.all([
                fetch(`${cleanBase}/api/dashboard/summary`).then(r => r.json()),
                fetch(`${cleanBase}/api/sales/monthly`).then(r => r.json()),
                fetch(`${cleanBase}/api/sales/category`).then(r => r.json()),
                fetch(`${cleanBase}/api/sales/payments`).then(r => r.json()),
                fetch(`${cleanBase}/api/operations/delivery-sla`).then(r => r.json()),
                fetch(`${cleanBase}/api/operations/geo`).then(r => r.json()),
                fetch(`${cleanBase}/api/operations/sellers?limit=15`).then(r => r.json()),
                fetch(`${cleanBase}/api/customers/segmentation?clusters=4&limit=100`).then(r => r.json()),
                fetch(`${cleanBase}/api/forecast/?periods=30`).then(r => r.json()),
                fetch(`${cleanBase}/api/forecast/?periods=90`).then(r => r.json()),
            ]);
            renderKPIs(kpis);
            renderOverview(monthly, f90, cats, pays);
            renderOperations(sla, geo, sellers);
            renderGeo(geo);
            renderRFM(seg);
            renderForecast(f30);
            setMode('live', 'Live Oracle Cloud API');

            const wsUrl = cleanBase.replace('https://', 'wss://').replace('http://', 'ws://') + '/api/ws';
            if (ws) ws.close();
            ws = new WebSocket(wsUrl);
            ws.onmessage = (ev) => {
                const msg = JSON.parse(ev.data);
                if (msg.type === 'kpi_update') renderKPIs(msg.data);
            };
        } catch (err) {
            console.error(err);
            setMode('error', 'OCI Unreachable — Fallback Snapshot');
            await loadSnapshotMode();
        }
    }

    document.getElementById('forecast-days-select').addEventListener('change', async (e) => {
        const days = e.target.value;
        if (liveApiBase) {
            const data = await fetch(`${liveApiBase}/api/forecast/?periods=${days}`).then(r => r.json());
            renderForecast(data);
        } else if (snapshotData) {
            renderForecast(days === '90' ? snapshotData.forecast_90 : snapshotData.forecast_30);
        }
    });

    document.getElementById('geo-tab-btn').addEventListener('shown.bs.tab', () => {
        if (leafletMap) setTimeout(() => leafletMap.invalidateSize(), 150);
    });

    connectBtn.addEventListener('click', () => {
        if (apiInput.value.trim()) loadLiveApiMode(apiInput.value.trim());
    });
    resetBtn.addEventListener('click', loadSnapshotMode);

    document.getElementById('sample-csv-btn').addEventListener('click', () => {
        const csv = [
            'order_id,customer_id,product_id,seller_id,price,payment_value,customer_state,product_category_name_english,payment_type,order_purchase_timestamp',
            'demo_ord_9001,demo_cust_01,demo_prod_01,demo_seller_01,249.90,264.90,SP,electronics,credit_card,2018-09-01 14:22:00'
        ].join('\n');
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
        a.download = 'olist_sample_orders.csv';
        a.click();
    });

    document.getElementById('showcaseUploadForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const statusEl = document.getElementById('showcase-upload-status');
        if (!liveApiBase) {
            statusEl.innerHTML = '<div class="alert alert-warning">Connect your Oracle Cloud API URL in the top bar first to ingest live CSV records.</div>';
            return;
        }
        const file = document.getElementById('showcaseCsvFile').files[0];
        if (!file) return;
        const fd = new FormData();
        fd.append('file', file);
        const res = await fetch(`${liveApiBase}/api/sales/upload`, { method: 'POST', body: fd });
        const payload = await res.json();
        statusEl.innerHTML = res.ok
            ? `<div class="alert alert-success">Processed ${payload.total} records (Success: ${payload.success}, Failed: ${payload.failed}).</div>`
            : `<div class="alert alert-danger">${payload.detail || 'Upload failed'}</div>`;
    });

    if (initialApi) {
        loadLiveApiMode(initialApi);
    } else {
        loadSnapshotMode();
    }
});
