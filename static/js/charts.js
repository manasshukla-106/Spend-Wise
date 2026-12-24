// Initialize Charts
document.addEventListener('DOMContentLoaded', async () => {
    
    // Fetch Chart Data
    const response = await fetch('/api/chart-data');
    const data = await response.json();

    // 1. Trend Chart (Dashboard)
    const trendCtx = document.getElementById('trendChart');
    if (trendCtx) {
        new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: data.trends.labels,
                datasets: [
                    { label: 'Income', data: data.trends.income, borderColor: '#10b981', backgroundColor: '#10b981', tension: 0.4 },
                    { label: 'Expenses', data: data.trends.expense, borderColor: '#f43f5e', backgroundColor: '#f43f5e', tension: 0.4 }
                ]
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
        });
    }

    // 2. Category Chart (Dashboard)
    const catCtx = document.getElementById('categoryChart');
    if (catCtx) {
        new Chart(catCtx, {
            type: 'doughnut',
            data: {
                labels: data.categories.labels,
                datasets: [{
                    data: data.categories.values,
                    backgroundColor: data.categories.colors,
                    borderWidth: 0
                }]
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, fontSize: 10 } } } }
        });
    }

    // 3. Budget vs Actual Chart (Budget Page)
    const budgetCtx = document.getElementById('budgetVsActualChart');
    if (budgetCtx) {
        const bRes = await fetch('/api/budget-data');
        const bData = await bRes.json();
        
        new Chart(budgetCtx, {
            type: 'bar',
            data: {
                labels: bData.labels,
                datasets: [
                    { label: 'Budget Limit', data: bData.budgets, backgroundColor: '#cbd5e1' },
                    { label: 'Actual Spent', data: bData.spent, backgroundColor: '#3b82f6' }
                ]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    }
});
