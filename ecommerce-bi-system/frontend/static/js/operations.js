document.addEventListener('DOMContentLoaded', function() {
    const { API_URL } = window.BI_CONFIG;

    fetch(`${API_URL}/operations/delivery-sla`)
        .then(r => r.json())
        .then(data => {
            const ctx = document.getElementById('slaChart').getContext('2d');
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.map(d => d.bucket),
                    datasets: [{
                        label: 'Avg Review Score (out of 5)',
                        data: data.map(d => d.avg_review_score),
                        backgroundColor: ['#10b981', '#0ea5e9', '#f59e0b', '#ef4444']
                    }]
                },
                options: {
                    responsive: true,
                    scales: { y: { beginAtZero: true, max: 5 } }
                }
            });

            if (data.length >= 2) {
                const early = data[0];
                const late = data[data.length - 1];
                document.getElementById('sla-insight').innerHTML =
                    `<strong>Business Insight:</strong> ${early.bucket} orders average <strong>${early.avg_review_score}&#9733;</strong> (${early.share_pct}% of deliveries), whereas ${late.bucket} orders drop to <strong>${late.avg_review_score}&#9733;</strong>.`;
            }
        });

    fetch(`${API_URL}/operations/geo`)
        .then(r => r.json())
        .then(data => {
            const top = data.slice(0, 12);
            const ctx = document.getElementById('geoChart').getContext('2d');
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: top.map(d => `${d.state} (${d.avg_delivery_days || '--'}d)`),
                    datasets: [
                        {
                            label: 'Revenue (R$)',
                            data: top.map(d => d.revenue),
                            backgroundColor: '#2563eb',
                            yAxisID: 'y'
                        },
                        {
                            label: 'Late Delivery %',
                            data: top.map(d => d.late_rate),
                            type: 'line',
                            borderColor: '#ef4444',
                            yAxisID: 'y1'
                        }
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
        });

    fetch(`${API_URL}/operations/sellers?limit=15`)
        .then(r => r.json())
        .then(data => {
            const tbody = document.getElementById('sellers-table-body');
            tbody.innerHTML = data.map(s => `
                <tr>
                    <td><code>${s.seller_id.slice(0, 10)}...</code></td>
                    <td>${s.seller_city}, ${s.seller_state}</td>
                    <td>${s.orders.toLocaleString()}</td>
                    <td>R$ ${s.gmv.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                    <td>${s.freight_ratio}%</td>
                    <td><span class="badge ${s.on_time_rate >= 90 ? 'bg-success' : 'bg-warning text-dark'}">${s.on_time_rate}%</span></td>
                    <td>${s.avg_review_score !== null ? s.avg_review_score + ' &#9733;' : '--'}</td>
                </tr>
            `).join('');
        });
});
