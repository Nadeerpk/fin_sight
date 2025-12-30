// API Base URL
const API_BASE = '/api';

// Global state
let currentUser = null;
let categories = [];
let ocrData = null;
let trendChart = null;
let breakdownChart = null;
let suggestedCategoryId = null;

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    setDefaultDate();
});

// Set default date to today
function setDefaultDate() {
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('expense-date').value = today;
}

// Authentication
async function checkAuth() {
    try {
        const response = await fetch(`${API_BASE}/auth/check`);
        const data = await response.json();
        
        if (data.authenticated) {
            currentUser = data.user;
            document.getElementById('user-email').textContent = currentUser.email;
            showApp();
        } else {
            showAuth();
        }
    } catch (error) {
        console.error('Auth check failed:', error);
        showAuth();
    }
}

function showAuth() {
    document.getElementById('auth-section').style.display = 'block';
    document.getElementById('app-section').style.display = 'none';
}

function showApp() {
    document.getElementById('auth-section').style.display = 'none';
    document.getElementById('app-section').style.display = 'block';
    loadCategories();
    loadDashboard();
    loadExpenses();
    
    // Set default budget year to current year
    const now = new Date();
    document.getElementById('budget-year').value = now.getFullYear();
    document.getElementById('budget-month').value = now.getMonth() + 1;
}

function showAuthTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById('login-form').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('register-form').style.display = tab === 'register' ? 'block' : 'none';
    event.target?.classList.add('active');
}

async function handleLogin(event) {
    event.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    const errorDiv = document.getElementById('auth-error');
    
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            showApp();
            errorDiv.classList.remove('show');
        } else {
            errorDiv.textContent = data.error || 'Login failed';
            errorDiv.classList.add('show');
        }
    } catch (error) {
        errorDiv.textContent = 'Network error. Please try again.';
        errorDiv.classList.add('show');
    }
}

async function handleRegister(event) {
    event.preventDefault();
    const email = document.getElementById('register-email').value;
    const password = document.getElementById('register-password').value;
    const errorDiv = document.getElementById('register-error');
    
    try {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            showApp();
            errorDiv.classList.remove('show');
        } else {
            errorDiv.textContent = data.error || 'Registration failed';
            errorDiv.classList.add('show');
        }
    } catch (error) {
        errorDiv.textContent = 'Network error. Please try again.';
        errorDiv.classList.add('show');
    }
}

async function logout() {
    try {
        await fetch(`${API_BASE}/auth/logout`, { method: 'POST' });
        currentUser = null;
        showAuth();
    } catch (error) {
        console.error('Logout failed:', error);
    }
}

// Navigation
function showSection(sectionName) {
    document.querySelectorAll('.content-section').forEach(section => {
        section.style.display = 'none';
    });
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
    });
    
    document.getElementById(sectionName).style.display = 'block';
    if (event && event.target) {
        event.target.classList.add('active');
    }
    
    // Load section-specific data
    if (sectionName === 'budgets') {
        loadBudgets();
        populateBudgetCategorySelect();
    } else if (sectionName === 'analytics') {
        loadTrends();
    } else if (sectionName === 'dashboard') {
        loadDashboard();
    }
}

function populateBudgetCategorySelect() {
    const select = document.getElementById('budget-category');
    select.innerHTML = '<option value="">Select Category</option>';
    categories.forEach(cat => {
        const option = new Option(`${cat.icon} ${cat.name}`, cat.id);
        select.appendChild(option);
    });
}

// Categories
async function loadCategories() {
    try {
        const response = await fetch(`${API_BASE}/expenses/categories`);
        const data = await response.json();
        categories = data.categories;
        
        // Populate category selects
        const expenseCategory = document.getElementById('expense-category');
        const filterCategory = document.getElementById('filter-category');
        
        expenseCategory.innerHTML = '<option value="">Select Category</option>';
        filterCategory.innerHTML = '<option value="">All Categories</option>';
        
        categories.forEach(cat => {
            const option1 = new Option(`${cat.icon} ${cat.name}`, cat.id);
            const option2 = new Option(`${cat.icon} ${cat.name}`, cat.id);
            expenseCategory.appendChild(option1);
            filterCategory.appendChild(option2);
        });
    } catch (error) {
        console.error('Failed to load categories:', error);
    }
}

// Expenses
async function loadExpenses() {
    try {
        const categoryId = document.getElementById('filter-category').value;
        const startDate = document.getElementById('filter-start-date').value;
        const endDate = document.getElementById('filter-end-date').value;
        
        let url = `${API_BASE}/expenses/?`;
        if (categoryId) url += `category_id=${categoryId}&`;
        if (startDate) url += `start_date=${startDate}&`;
        if (endDate) url += `end_date=${endDate}&`;
        
        const response = await fetch(url);
        const data = await response.json();
        
        displayExpenses(data.expenses);
    } catch (error) {
        console.error('Failed to load expenses:', error);
    }
}

function displayExpenses(expenses) {
    const list = document.getElementById('expenses-list');
    
    if (expenses.length === 0) {
        list.innerHTML = '<p>No expenses found.</p>';
        return;
    }
    
    list.innerHTML = expenses.map(expense => {
        const category = categories.find(c => c.id === expense.category_id);
        return `
            <div class="expense-item">
                <div class="expense-info">
                    <h4>${expense.merchant || 'No merchant'}</h4>
                    <p>${category ? category.icon + ' ' + category.name : ''} • ${expense.date}</p>
                    ${expense.description ? `<p>${expense.description}</p>` : ''}
                </div>
                <div class="expense-amount">$${expense.amount.toFixed(2)}</div>
                <div class="expense-actions">
                    <button onclick="editExpense(${expense.id})" class="btn btn-secondary btn-sm">Edit</button>
                    <button onclick="deleteExpense(${expense.id})" class="btn btn-danger btn-sm">Delete</button>
                </div>
            </div>
        `;
    }).join('');
}

function clearFilters() {
    document.getElementById('filter-category').value = '';
    document.getElementById('filter-start-date').value = '';
    document.getElementById('filter-end-date').value = '';
    loadExpenses();
}

async function handleAddExpense(event) {
    event.preventDefault();
    
    const expenseData = {
        amount: parseFloat(document.getElementById('expense-amount').value),
        category_id: parseInt(document.getElementById('expense-category').value),
        date: document.getElementById('expense-date').value,
        merchant: document.getElementById('expense-merchant').value,
        description: document.getElementById('expense-description').value
    };
    
    try {
        const response = await fetch(`${API_BASE}/expenses/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(expenseData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // Reset form
            document.getElementById('expense-form').reset();
            setDefaultDate();
            
            // Reload expenses and dashboard
            loadExpenses();
            loadDashboard();
            
            // Show success message
            showMessage('Expense added successfully!', 'success');
        } else {
            showMessage(data.error || 'Failed to add expense', 'error');
        }
    } catch (error) {
        showMessage('Network error. Please try again.', 'error');
    }
}

async function deleteExpense(id) {
    if (!confirm('Are you sure you want to delete this expense?')) return;
    
    try {
        const response = await fetch(`${API_BASE}/expenses/${id}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadExpenses();
            loadDashboard();
            showMessage('Expense deleted successfully!', 'success');
        } else {
            showMessage('Failed to delete expense', 'error');
        }
    } catch (error) {
        showMessage('Network error. Please try again.', 'error');
    }
}

// Dashboard
async function loadDashboard() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/stats`);
        const data = await response.json();
        
        document.getElementById('total-spending').textContent = `$${data.total_spending.toFixed(2)}`;
        document.getElementById('this-month').textContent = `$${data.this_month_total.toFixed(2)}`;
        document.getElementById('expense-count').textContent = data.expense_count;
        
        // Display category breakdown
        const chartDiv = document.getElementById('category-chart');
        if (data.by_category && data.by_category.length > 0) {
            chartDiv.innerHTML = data.by_category.map(cat => `
                <div class="category-item">
                    <div class="category-name">
                        <span>${cat.icon}</span>
                        <span>${cat.category}</span>
                    </div>
                    <div class="category-amount">$${cat.total.toFixed(2)}</div>
                </div>
            `).join('');
        } else {
            chartDiv.innerHTML = '<p>No spending data available.</p>';
        }
        
        // Load insights
        loadInsights();
        
        // Load trend chart
        loadTrendChart();
    } catch (error) {
        console.error('Failed to load dashboard:', error);
    }
}

// Insights
async function loadInsights() {
    try {
        const response = await fetch(`${API_BASE}/analytics/insights`);
        const data = await response.json();
        
        const insightsDiv = document.getElementById('insights-list');
        if (data.insights && data.insights.length > 0) {
            insightsDiv.innerHTML = data.insights.map(insight => {
                const className = insight.type.includes('increase') || insight.type === 'budget_exceeded' 
                    ? 'insight-item insight-warning' 
                    : 'insight-item insight-info';
                return `<div class="${className}">${insight.message}</div>`;
            }).join('');
        } else {
            insightsDiv.innerHTML = '<p>No insights available yet.</p>';
        }
    } catch (error) {
        console.error('Failed to load insights:', error);
    }
}

// Trend Chart
async function loadTrendChart() {
    try {
        const response = await fetch(`${API_BASE}/analytics/trends?period=monthly&months=6`);
        const data = await response.json();
        
        const ctx = document.getElementById('trend-chart');
        if (!ctx) return;
        
        if (trendChart) {
            trendChart.destroy();
        }
        
        trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.trends.map(t => t.period),
                datasets: [{
                    label: 'Spending',
                    data: data.trends.map(t => t.amount),
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return '$' + value.toFixed(0);
                            }
                        }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Failed to load trend chart:', error);
    }
}

// Receipt Upload
async function handleReceiptUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        document.getElementById('preview-image').src = e.target.result;
        document.getElementById('receipt-preview').style.display = 'block';
    };
    reader.readAsDataURL(file);
    
    // Process receipt
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_BASE}/receipts/process`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            ocrData = data.ocr_data;
            displayOcrResults(data.ocr_data);
        } else {
            showMessage(data.error || 'Failed to process receipt', 'error');
        }
    } catch (error) {
        showMessage('Network error. Please try again.', 'error');
    }
}

function displayOcrResults(data) {
    const resultsDiv = document.getElementById('ocr-results');
    
    if (data.error) {
        resultsDiv.innerHTML = `<div class="error-message show">OCR Error: ${data.error}</div>`;
        return;
    }
    
    resultsDiv.innerHTML = `
        <div class="ocr-results">
            <h3>Extracted Data</h3>
            <div class="ocr-field">
                <label>Merchant</label>
                <input type="text" id="ocr-merchant" value="${data.merchant || ''}">
            </div>
            <div class="ocr-field">
                <label>Amount</label>
                <input type="number" step="0.01" id="ocr-amount" value="${data.total_amount || ''}">
            </div>
            <div class="ocr-field">
                <label>Date</label>
                <input type="date" id="ocr-date" value="${data.date || ''}">
            </div>
        </div>
    `;
}

function useOcrData() {
    if (!ocrData) return;
    
    // Fill expense form with OCR data
    if (ocrData.merchant) {
        document.getElementById('expense-merchant').value = ocrData.merchant;
    }
    if (ocrData.total_amount) {
        document.getElementById('expense-amount').value = ocrData.total_amount;
    }
    if (ocrData.date) {
        document.getElementById('expense-date').value = ocrData.date;
    }
    
    // Switch to add expense section
    showSection('add-expense');
    document.querySelectorAll('.nav-link').forEach(link => link.classList.remove('active'));
    document.querySelectorAll('.nav-link')[2].classList.add('active');
}

function clearReceipt() {
    document.getElementById('receipt-file').value = '';
    document.getElementById('receipt-preview').style.display = 'none';
    document.getElementById('ocr-results').innerHTML = '';
    ocrData = null;
}

// ML Category Prediction
async function predictCategory() {
    const merchant = document.getElementById('expense-merchant').value.trim();
    const description = document.getElementById('expense-description').value.trim();
    
    if (!merchant && !description) {
        document.getElementById('category-suggestion').style.display = 'none';
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/expenses/predict-category`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ merchant, description })
        });
        
        const data = await response.json();
        
        if (data.predicted_category_id) {
            const category = categories.find(c => c.id === data.predicted_category_id);
            if (category) {
                suggestedCategoryId = data.predicted_category_id;
                const suggestionDiv = document.getElementById('category-suggestion');
                document.getElementById('suggestion-text').textContent = 
                    `Suggested: ${category.icon} ${category.name} (${(data.confidence * 100).toFixed(0)}% confidence)`;
                suggestionDiv.style.display = 'block';
            }
        } else {
            document.getElementById('category-suggestion').style.display = 'none';
        }
    } catch (error) {
        console.error('Category prediction failed:', error);
    }
}

function useSuggestedCategory() {
    if (suggestedCategoryId) {
        document.getElementById('expense-category').value = suggestedCategoryId;
        document.getElementById('category-suggestion').style.display = 'none';
    }
}

// Budgets
async function loadBudgets() {
    const month = parseInt(document.getElementById('budget-month').value);
    const year = parseInt(document.getElementById('budget-year').value);
    
    try {
        const response = await fetch(`${API_BASE}/budgets/?month=${month}&year=${year}`);
        const data = await response.json();
        
        displayBudgets(data.budgets);
    } catch (error) {
        console.error('Failed to load budgets:', error);
    }
}

function displayBudgets(budgets) {
    const listDiv = document.getElementById('budgets-list');
    
    if (budgets.length === 0) {
        listDiv.innerHTML = '<p>No budgets set for this month.</p>';
        return;
    }
    
    listDiv.innerHTML = budgets.map(budget => {
        const percentage = budget.percentage_used || 0;
        const isOver = percentage >= 100;
        const isWarning = percentage >= 80;
        const barColor = isOver ? '#dc3545' : isWarning ? '#ffc107' : '#28a745';
        
        return `
            <div class="budget-item">
                <div class="budget-header">
                    <h4>${budget.category_name}</h4>
                    <button onclick="deleteBudget(${budget.id})" class="btn btn-danger btn-sm">Delete</button>
                </div>
                <div class="budget-progress">
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: ${Math.min(percentage, 100)}%; background: ${barColor}"></div>
                    </div>
                    <div class="budget-amounts">
                        <span>$${budget.spending.toFixed(2)} / $${budget.amount.toFixed(2)}</span>
                        <span class="budget-percentage">${percentage.toFixed(0)}%</span>
                    </div>
                    <div class="budget-remaining">
                        ${budget.remaining >= 0 
                            ? `Remaining: $${budget.remaining.toFixed(2)}` 
                            : `Over budget: $${Math.abs(budget.remaining).toFixed(2)}`}
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function handleAddBudget(event) {
    event.preventDefault();
    
    const categoryId = parseInt(document.getElementById('budget-category').value);
    const amount = parseFloat(document.getElementById('budget-amount').value);
    const month = parseInt(document.getElementById('budget-month').value);
    const year = parseInt(document.getElementById('budget-year').value);
    
    try {
        const response = await fetch(`${API_BASE}/budgets/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ category_id: categoryId, amount, month, year })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            document.getElementById('budget-amount').value = '';
            loadBudgets();
            showMessage('Budget saved successfully!', 'success');
        } else {
            showMessage(data.error || 'Failed to save budget', 'error');
        }
    } catch (error) {
        showMessage('Network error. Please try again.', 'error');
    }
}

async function deleteBudget(id) {
    if (!confirm('Are you sure you want to delete this budget?')) return;
    
    try {
        const response = await fetch(`${API_BASE}/budgets/${id}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadBudgets();
            showMessage('Budget deleted successfully!', 'success');
        } else {
            showMessage('Failed to delete budget', 'error');
        }
    } catch (error) {
        showMessage('Network error. Please try again.', 'error');
    }
}

// Analytics
function showAnalyticsTab(tab) {
    document.querySelectorAll('.analytics-tab-content').forEach(content => {
        content.style.display = 'none';
    });
    document.querySelectorAll('.analytics-tabs .tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    document.getElementById(`${tab}-tab`).style.display = 'block';
    event.target.classList.add('active');
    
    if (tab === 'trends') {
        loadTrends();
    } else if (tab === 'breakdown') {
        loadBreakdown();
    } else if (tab === 'recurring') {
        loadRecurring();
    }
}

async function loadTrends() {
    const period = document.getElementById('trend-period').value;
    const months = parseInt(document.getElementById('trend-months').value);
    
    try {
        const response = await fetch(`${API_BASE}/analytics/trends?period=${period}&months=${months}`);
        const data = await response.json();
        
        const ctx = document.getElementById('trends-chart');
        if (!ctx) return;
        
        if (trendChart) {
            trendChart.destroy();
        }
        
        trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.trends.map(t => t.period),
                datasets: [{
                    label: 'Spending',
                    data: data.trends.map(t => t.amount),
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return '$' + value.toFixed(0);
                            }
                        }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Failed to load trends:', error);
    }
}

async function loadBreakdown() {
    try {
        const response = await fetch(`${API_BASE}/analytics/category-breakdown`);
        const data = await response.json();
        
        const ctx = document.getElementById('breakdown-chart');
        if (!ctx) return;
        
        if (breakdownChart) {
            breakdownChart.destroy();
        }
        
        const colors = [
            '#667eea', '#764ba2', '#f093fb', '#4facfe',
            '#43e97b', '#fa709a', '#fee140', '#30cfd0'
        ];
        
        breakdownChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.breakdown.map(b => `${b.icon} ${b.category}`),
                datasets: [{
                    data: data.breakdown.map(b => b.amount),
                    backgroundColor: colors.slice(0, data.breakdown.length)
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'right'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = '$' + context.parsed.toFixed(2);
                                const percentage = data.breakdown[context.dataIndex].percentage.toFixed(1) + '%';
                                return `${label}: ${value} (${percentage})`;
                            }
                        }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Failed to load breakdown:', error);
    }
}

async function loadRecurring() {
    try {
        const response = await fetch(`${API_BASE}/analytics/recurring`);
        const data = await response.json();
        
        const listDiv = document.getElementById('recurring-list');
        
        if (data.recurring_expenses && data.recurring_expenses.length > 0) {
            listDiv.innerHTML = data.recurring_expenses.map(exp => {
                const category = categories.find(c => c.id === exp.category_id);
                return `
                    <div class="recurring-item">
                        <div class="recurring-info">
                            <h4>${exp.merchant}</h4>
                            <p>${category ? category.icon + ' ' + category.name : ''} • ${exp.frequency} • Last: ${exp.last_date}</p>
                        </div>
                        <div class="recurring-amount">$${exp.average_amount.toFixed(2)}</div>
                        <div class="recurring-count">${exp.count} occurrences</div>
                    </div>
                `;
            }).join('');
        } else {
            listDiv.innerHTML = '<p>No recurring expenses detected yet.</p>';
        }
    } catch (error) {
        console.error('Failed to load recurring expenses:', error);
    }
}

// Utility functions
function showMessage(message, type) {
    // Create temporary message element
    const msgDiv = document.createElement('div');
    msgDiv.className = type === 'success' ? 'success-message show' : 'error-message show';
    msgDiv.textContent = message;
    
    document.body.appendChild(msgDiv);
    
    setTimeout(() => {
        msgDiv.remove();
    }, 3000);
}

