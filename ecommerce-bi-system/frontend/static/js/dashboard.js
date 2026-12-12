document.addEventListener('DOMContentLoaded', function() {
    const { API_URL, WS_URL } = window.BI_CONFIG;
    let salesChart = null;
    let categoryChart = null;
    let paymentChart = null;
    let lastOrderCount = null;

    function formatBRL(val) {
        return 'R$ ' + Number(val || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    function setWsStatus(connected, text) {
        const dot = document.getElementById('ws-status-dot');
        const label = document.getElementById('ws-status-text');
        if (!dot || !label) return;
        dot.classList.remove('connected', 'offline');
        dot.classList.add(connected ? 'connected' : 'offline');
        label.innerText = text;
    }

    function updateKPIs(data) {
        const setEl = (id, text) => {
            const el = document.getElementById(id);
            if (el) el.innerText = text;
        };
        setEl('total-revenue', formatBRL(data.total_revenue));
        setEl('total-orders', Number(data.total_orders || 0).toLocaleString());
        setEl('total-customers', Number(data.total_customers || 0).toLocaleString());
        setEl('total-sellers', Number(data.total_sellers || 0).toLocaleString());
        setEl('avg-order-value', formatBRL(data.avg_order_value));
        setEl('on-time-rate', `${Number(data.on_time_delivery_rate || 0).toFixed(1)}%`);
        setEl('avg-review-score', `${Number(data.avg_review_score || 0).toFixed(2)} / 5.0`);
        setEl('repeat-rate', `${Number(data.repeat_customer_rate || 0).toFixed(1)}%`);
    }

    function fetchKPIs() {
        fetch(`${API_URL}/dashboard/summary`)
            .then(r => r.json())
            .then(data => {
                lastOrderCount = data.total_orders;
                updateKPIs(data);
            })
            .catch(err => console.error('Failed to load KPIs:', err));
    }

    function fetchSalesData() {
        Promise.all([
            fetch(`${API_URL}/sales/monthly`).then(r => r.json()),
            fetch(`${API_URL}/forecast/?periods=90`).then(r => r.json())
        ]).then(([historical, forecast]) => {
            const canvas = document.getElementById('salesChart');
            if (!canvas) return;

            const forecastedMonths = {};
            forecast.filter(f => f.is_forecast).forEach(f => {
                const month = f.ds.substring(0, 7);
                forecastedMonths[month] = (forecastedMonths[month] || 0) + f.yhat;
            });

            const labels = historical.map(h => h.month);
            const historicalData = historical.map(h => h.revenue);
            const forecastData = historical.map(() => null);

            Object.keys(forecastedMonths).sort().forEach(month => {
                const idx = labels.indexOf(month);
                if (idx === -1) {
                    labels.push(month);
                    historicalData.push(null);
                    forecastData.push(forecastedMonths[month]);
                } else {
                    forecastData[idx] = forecastedMonths[month];
                }
            });

            if (salesChart) salesChart.destroy();
            salesChart = new Chart(canvas.getContext('2d'), {
                type: 'line',
                data: {
                    labels,
                    datasets: [
                        {
                            label: 'Historical GMV',
                            data: historicalData,
                            borderColor: '#0ea5e9',
                            backgroundColor: 'rgba(14, 165, 233, 0.14)',
                            fill: true,
                            tension: 0.2
                        },
                        {
                            label: 'Prophet Forecast',
                            data: forecastData,
                            borderColor: '#ef4444',
                            borderDash: [6, 4],
                            fill: false,
                            tension: 0.2
                        }
                    ]
                },
                options: {
                    responsive: true,
                    scales: { y: { beginAtZero: true } }
                }
            });
        }).catch(err => console.error('Failed to load sales chart:', err));
    }

    function fetchCategoryData() {
        fetch(`${API_URL}/sales/category`)
            .then(r => r.json())
            .then(data => {
                const canvas = document.getElementById('categoryChart');
                if (!canvas) return;
                if (categoryChart) categoryChart.destroy();
                categoryChart = new Chart(canvas.getContext('2d'), {
                    type: 'doughnut',
                    data: {
                        labels: data.map(item => item.category),
                        datasets: [{
                            data: data.map(item => item.revenue),
                            backgroundColor: [
                                '#2563eb', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444',
                                '#8b5cf6', '#ec4899', '#14b8a6', '#f97316', '#64748b'
                            ]
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: { legend: { position: 'bottom', labels: { boxWidth: 12 } } }
                    }
                });
            }).catch(err => console.error('Failed to load categories:', err));
    }

    function fetchPaymentData() {
        fetch(`${API_URL}/sales/payments`)
            .then(r => r.json())
            .then(data => {
                const canvas = document.getElementById('paymentChart');
                if (!canvas) return;
                if (paymentChart) paymentChart.destroy();
                paymentChart = new Chart(canvas.getContext('2d'), {
                    type: 'bar',
                    data: {
                        labels: data.map(item => `${item.payment_type} (${item.avg_installments}x avg)`),
                        datasets: [{
                            label: 'Total Payment Volume (R$)',
                            data: data.map(item => item.total_value),
                            backgroundColor: ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#94a3b8']
                        }]
                    },
                    options: {
                        indexAxis: 'y',
                        responsive: true,
                        plugins: { legend: { display: false } }
                    }
                });
            }).catch(err => console.error('Failed to load payments:', err));
    }

    function refreshAllCharts() {
        fetchKPIs();
        fetchSalesData();
        fetchCategoryData();
        fetchPaymentData();
    }

    const refreshBtn = document.getElementById('refresh-dashboard-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', refreshAllCharts);
    }

    refreshAllCharts();

    function connectWebSocket() {
        const socket = new WebSocket(WS_URL);
        socket.onopen = () => setWsStatus(true, 'Live Stream Connected');
        socket.onmessage = (event) => {
            const message = JSON.parse(event.data);
            if (message.type === 'kpi_update') {
                updateKPIs(message.data);
                // Only refresh heavy charts when order count actually changes
                if (lastOrderCount !== null && message.data.total_orders !== lastOrderCount) {
                    lastOrderCount = message.data.total_orders;
                    fetchSalesData();
                    fetchCategoryData();
                    fetchPaymentData();
                }
            }
        };
        socket.onclose = () => {
            setWsStatus(false, 'Stream Reconnecting...');
            setTimeout(connectWebSocket, 5000);
        };
        socket.onerror = () => socket.close();
    }

    connectWebSocket();
});
