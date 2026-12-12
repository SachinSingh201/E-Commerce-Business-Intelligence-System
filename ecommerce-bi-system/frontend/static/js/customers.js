document.addEventListener('DOMContentLoaded', function() {
    const { API_URL } = window.BI_CONFIG;
    const clusterSelect = document.getElementById('cluster-select');
    let segmentChart = null;

    function getBadgeColor(segment) {
        if (segment.includes('Champion')) return 'success';
        if (segment.includes('Loyal Customers')) return 'primary';
        if (segment.includes('Potential')) return 'info text-dark';
        return 'warning text-dark';
    }

    function loadSegmentation(clusters) {
        fetch(`${API_URL}/customers/segmentation?clusters=${clusters}&limit=100`)
            .then(r => r.json())
            .then(payload => {
                const summary = payload.summary || [];
                const customers = payload.customers || [];

                const cardsEl = document.getElementById('segment-summary-cards');
                cardsEl.innerHTML = summary.map(s => `
                    <div class="col-6 col-lg-3">
                        <div class="kpi-card">
                            <div class="kpi-label">${s.segment}</div>
                            <div class="kpi-value">${s.customer_count.toLocaleString()}</div>
                            <div class="kpi-sub">${s.share_pct}% share &middot; Avg R$ ${s.avg_monetary.toFixed(0)}</div>
                        </div>
                    </div>
                `).join('');

                const ctx = document.getElementById('segmentChart').getContext('2d');
                if (segmentChart) segmentChart.destroy();
                segmentChart = new Chart(ctx, {
                    type: 'doughnut',
                    data: {
                        labels: summary.map(s => s.segment),
                        datasets: [{
                            data: summary.map(s => s.customer_count),
                            backgroundColor: ['#10b981', '#2563eb', '#0ea5e9', '#f59e0b', '#8b5cf6']
                        }]
                    },
                    options: { responsive: true }
                });

                const tableBody = document.getElementById('customer-table-body');
                tableBody.innerHTML = customers.map(c => `
                    <tr>
                        <td><code>${c.customer_id.slice(0, 12)}...</code></td>
                        <td>${c.recency}</td>
                        <td>${c.frequency}</td>
                        <td>R$ ${c.monetary.toFixed(2)}</td>
                        <td><span class="badge bg-${getBadgeColor(c.segment)}">${c.segment}</span></td>
                    </tr>
                `).join('');
            });
    }

    fetch(`${API_URL}/customers/latest?limit=100`)
        .then(r => r.json())
        .then(data => {
            const tableBody = document.getElementById('latest-customers-body');
            tableBody.innerHTML = data.map(c => `
                <tr>
                    <td><code>${c.customer_id.slice(0, 12)}...</code></td>
                    <td>${c.city}, ${c.state}</td>
                    <td>${c.order_time}</td>
                    <td>R$ ${c.monetary.toFixed(2)}</td>
                </tr>
            `).join('');
        });

    if (clusterSelect) {
        clusterSelect.addEventListener('change', () => loadSegmentation(clusterSelect.value));
        loadSegmentation(clusterSelect.value);
    }
});
