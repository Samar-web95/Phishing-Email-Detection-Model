// Global state variables
let importanceChartInstance = null;
let currentDatasetPage = 1;
const datasetPageLimit = 10;
let datasetSearchQuery = '';
let datasetLabelFilter = 'all';

// DOM Elements
const elements = {
    // Stats cards
    statAccuracy: document.getElementById('stat-accuracy'),
    statPrecision: document.getElementById('stat-precision'),
    statRecall: document.getElementById('stat-recall'),
    statDatasetSize: document.getElementById('stat-dataset-size'),
    
    // Sandbox Scanner
    scannerForm: document.getElementById('scanner-form'),
    senderInput: document.getElementById('email-sender'),
    subjectInput: document.getElementById('email-subject'),
    bodyInput: document.getElementById('email-body'),
    scanLoader: document.getElementById('scan-loader'),
    scanResult: document.getElementById('scan-result'),
    badgeClassification: document.getElementById('badge-classification'),
    probabilityValue: document.getElementById('probability-value'),
    probabilityBar: document.getElementById('probability-bar'),
    heuristicsList: document.getElementById('heuristics-list'),
    
    // Confusion Matrix
    matrixTn: document.getElementById('matrix-tn'),
    matrixTnPct: document.getElementById('matrix-tn-pct'),
    matrixFp: document.getElementById('matrix-fp'),
    matrixFpPct: document.getElementById('matrix-fp-pct'),
    matrixFn: document.getElementById('matrix-fn'),
    matrixFnPct: document.getElementById('matrix-fn-pct'),
    matrixTp: document.getElementById('matrix-tp'),
    matrixTpPct: document.getElementById('matrix-tp-pct'),
    
    // Dataset Explorer
    btnToggleAddSample: document.getElementById('btn-toggle-add-sample'),
    addSamplePanel: document.getElementById('add-sample-panel'),
    addSampleForm: document.getElementById('add-sample-form'),
    btnCancelAdd: document.getElementById('btn-cancel-add'),
    datasetSearch: document.getElementById('dataset-search'),
    filterLabel: document.getElementById('filter-label'),
    datasetTbody: document.getElementById('dataset-tbody'),
    paginationStart: document.getElementById('pagination-start'),
    paginationEnd: document.getElementById('pagination-end'),
    paginationTotal: document.getElementById('pagination-total'),
    btnPrevPage: document.getElementById('btn-prev-page'),
    btnNextPage: document.getElementById('btn-next-page'),
    currentPageSpan: document.getElementById('current-page'),
    
    // General Actions & Toast / Loader
    btnRetrain: document.getElementById('btn-retrain'),
    loadingOverlay: document.getElementById('loading-overlay'),
    toast: document.getElementById('toast'),
    toastMessage: document.getElementById('toast-message')
};

// Initialize app on load
document.addEventListener('DOMContentLoaded', () => {
    loadModelStats();
    loadDataset();
    setupEventListeners();
});

// Toast notification helper
function showToast(message, isError = false) {
    elements.toastMessage.textContent = message;
    elements.toast.className = 'toast';
    if (isError) {
        elements.toast.style.borderLeftColor = 'var(--color-danger)';
    } else {
        elements.toast.style.borderLeftColor = 'var(--color-primary)';
    }
    
    elements.toast.classList.remove('hidden');
    setTimeout(() => {
        elements.toast.classList.add('hidden');
    }, 4000);
}

// Set up all event listeners
function setupEventListeners() {
    // Email Sandbox form submission
    elements.scannerForm.addEventListener('submit', (e) => {
        e.preventDefault();
        classifyEmail();
    });
    
    // Toggle Inject Sample Form
    elements.btnToggleAddSample.addEventListener('click', () => {
        elements.addSamplePanel.classList.toggle('hidden');
    });
    
    elements.btnCancelAdd.addEventListener('click', () => {
        elements.addSamplePanel.classList.add('hidden');
        elements.addSampleForm.reset();
    });
    
    // Inject New Sample form submission
    elements.addSampleForm.addEventListener('submit', (e) => {
        e.preventDefault();
        injectSample();
    });
    
    // Re-train Model
    elements.btnRetrain.addEventListener('click', () => {
        retrainModel();
    });
    
    // Dataset Search with debounce
    let searchTimeout;
    elements.datasetSearch.addEventListener('input', (e) => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            datasetSearchQuery = e.target.value;
            currentDatasetPage = 1;
            loadDataset();
        }, 300);
    });
    
    // Dataset Label Filter
    elements.filterLabel.addEventListener('change', (e) => {
        datasetLabelFilter = e.target.value;
        currentDatasetPage = 1;
        loadDataset();
    });
    
    // Pagination Controls
    elements.btnPrevPage.addEventListener('click', () => {
        if (currentDatasetPage > 1) {
            currentDatasetPage--;
            loadDataset();
        }
    });
    
    elements.btnNextPage.addEventListener('click', () => {
        currentDatasetPage++;
        loadDataset();
    });
}

// 1. Fetch Model Metrics & Visualizations
function loadModelStats() {
    fetch('/api/stats')
        .then(res => {
            if (!res.ok) throw new Error("Failed to load metrics");
            return res.json();
        })
        .then(data => {
            updateMetricsUI(data);
        })
        .catch(err => {
            console.error(err);
            showToast("Failed to fetch model statistics.", true);
        });
}

function updateMetricsUI(data) {
    // Set Stat Cards
    elements.statAccuracy.textContent = (data.accuracy * 100).toFixed(2) + '%';
    elements.statPrecision.textContent = (data.precision * 100).toFixed(2) + '%';
    elements.statRecall.textContent = (data.recall * 100).toFixed(2) + '%';
    elements.statDatasetSize.textContent = data.dataset_size.toLocaleString();
    
    // Set Confusion Matrix
    // cm = [[TN, FP], [FN, TP]]
    const tn = data.confusion_matrix[0][0];
    const fp = data.confusion_matrix[0][1];
    const fn = data.confusion_matrix[1][0];
    const tp = data.confusion_matrix[1][1];
    
    const total = tn + fp + fn + tp;
    
    elements.matrixTn.textContent = tn;
    elements.matrixTnPct.textContent = ((tn / total) * 100).toFixed(1) + '%';
    
    elements.matrixFp.textContent = fp;
    elements.matrixFpPct.textContent = ((fp / total) * 100).toFixed(1) + '%';
    
    elements.matrixFn.textContent = fn;
    elements.matrixFnPct.textContent = ((fn / total) * 100).toFixed(1) + '%';
    
    elements.matrixTp.textContent = tp;
    elements.matrixTpPct.textContent = ((tp / total) * 100).toFixed(1) + '%';
    
    // Draw Feature Importance Chart
    renderFeatureImportanceChart(data.top_features);
}

function renderFeatureImportanceChart(features) {
    const ctx = document.getElementById('importanceChart').getContext('2d');
    
    const labels = features.map(f => {
        // Clean up labels for nicer display (e.g. remove heuristic/word prefixes)
        return f.feature.replace('heuristic: ', '📊 ').replace('word: ', '📝 ');
    });
    const values = features.map(f => f.importance);
    
    if (importanceChartInstance) {
        importanceChartInstance.destroy();
    }
    
    importanceChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Relative Weight',
                data: values,
                backgroundColor: values.map((_, i) => {
                    // Gradient of weights
                    const opacity = 1 - (i * 0.05);
                    return `rgba(99, 102, 241, ${Math.max(opacity, 0.3)})`;
                }),
                borderColor: 'rgba(99, 102, 241, 1)',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: '#1e293b',
                    titleFont: { family: 'Outfit' },
                    bodyFont: { family: 'Outfit' },
                    callbacks: {
                        label: function(context) {
                            return ' Weight: ' + context.raw.toFixed(4);
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#94a3b8',
                        font: { family: 'Outfit', size: 10 }
                    }
                },
                y: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        color: '#f8fafc',
                        font: { family: 'Outfit', size: 11 }
                    }
                }
            }
        }
    });
}

// 2. Classify Email in Sandbox
function classifyEmail() {
    const sender = elements.senderInput.value;
    const subject = elements.subjectInput.value;
    const body = elements.bodyInput.value;
    
    // Visual states
    elements.scanLoader.classList.remove('hidden');
    elements.scanResult.classList.add('hidden');
    
    fetch('/api/classify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sender, subject, body })
    })
    .then(res => {
        if (!res.ok) throw new Error("Inference error");
        return res.json();
    })
    .then(data => {
        elements.scanLoader.classList.add('hidden');
        displayClassificationResult(data);
    })
    .catch(err => {
        console.error(err);
        elements.scanLoader.classList.add('hidden');
        showToast("Inference processing failed. Verify server connection.", true);
    });
}

function displayClassificationResult(data) {
    const isPhishing = data.prediction === 'Phishing';
    
    // Set badge text & styling
    elements.badgeClassification.textContent = data.prediction;
    if (isPhishing) {
        elements.badgeClassification.className = 'badge badge-phishing';
        elements.probabilityBar.className = 'progress-fill fill-danger';
    } else {
        elements.badgeClassification.className = 'badge badge-safe';
        elements.probabilityBar.className = 'progress-fill fill-safe';
    }
    
    // Set probability progress and text
    const probaPercent = (data.probability * 100).toFixed(1) + '%';
    elements.probabilityValue.textContent = probaPercent;
    elements.probabilityBar.style.width = probaPercent;
    
    // Set heuristic alerts
    elements.heuristicsList.innerHTML = '';
    
    data.reasons.forEach(reason => {
        const li = document.createElement('li');
        li.className = `reason-item item-${reason.type}`;
        
        let iconHtml = '<i class="fa-solid fa-circle-info"></i>';
        if (reason.type === 'danger') {
            iconHtml = '<i class="fa-solid fa-circle-xmark"></i>';
        } else if (reason.type === 'warning') {
            iconHtml = '<i class="fa-solid fa-triangle-exclamation"></i>';
        } else if (reason.type === 'success') {
            iconHtml = '<i class="fa-solid fa-circle-check"></i>';
        }
        
        li.innerHTML = `${iconHtml} <span>${reason.message}</span>`;
        elements.heuristicsList.appendChild(li);
    });
    
    elements.scanResult.classList.remove('hidden');
    
    // Smooth scroll down to result if page is small
    elements.scanResult.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// 3. Dataset Explorer Fetch & Load
function loadDataset() {
    const url = `/api/dataset?page=${currentDatasetPage}&limit=${datasetPageLimit}&search=${encodeURIComponent(datasetSearchQuery)}&label=${datasetLabelFilter}`;
    
    fetch(url)
        .then(res => res.json())
        .then(data => {
            populateDatasetTable(data);
        })
        .catch(err => {
            console.error(err);
            showToast("Failed to fetch training dataset rows.", true);
        });
}

function populateDatasetTable(data) {
    elements.datasetTbody.innerHTML = '';
    
    if (data.emails.length === 0) {
        elements.datasetTbody.innerHTML = `<tr><td colspan="4" style="text-align: center; color: var(--text-secondary); padding: 2rem;">No matching samples found in dataset.</td></tr>`;
        elements.paginationStart.textContent = 0;
        elements.paginationEnd.textContent = 0;
        elements.paginationTotal.textContent = 0;
        elements.btnPrevPage.disabled = true;
        elements.btnNextPage.disabled = true;
        return;
    }
    
    data.emails.forEach(email => {
        const tr = document.createElement('tr');
        
        const labelClass = email.label === 1 ? 'table-badge-phishing' : 'table-badge-safe';
        const labelText = email.label === 1 ? 'Phishing' : 'Safe';
        
        // Escape content safely to prevent HTML injection in table
        const safeSender = escapeHtml(email.sender);
        const safeSubject = escapeHtml(email.subject);
        const safeBody = escapeHtml(email.body);
        
        tr.innerHTML = `
            <td title="${email.sender}">${safeSender}</td>
            <td title="${email.subject}">${safeSubject}</td>
            <td title="${email.body}">${safeBody}</td>
            <td style="text-align: center;">
                <span class="table-badge ${labelClass}">${labelText}</span>
            </td>
        `;
        elements.datasetTbody.appendChild(tr);
    });
    
    // Set pagination labels
    const start = (data.page - 1) * data.limit + 1;
    const end = Math.min(start + data.emails.length - 1, data.total);
    
    elements.paginationStart.textContent = start;
    elements.paginationEnd.textContent = end;
    elements.paginationTotal.textContent = data.total;
    elements.currentPageSpan.textContent = data.page;
    
    // Enable/disable page buttons
    elements.btnPrevPage.disabled = data.page === 1;
    elements.btnNextPage.disabled = end >= data.total;
}

// Helper to escape HTML characters
function escapeHtml(str) {
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// 4. Inject Labeled Sample to Dataset
function injectSample() {
    const sender = document.getElementById('new-sender').value;
    const subject = document.getElementById('new-subject').value;
    const body = document.getElementById('new-body').value;
    const label = parseInt(document.getElementById('new-label').value);
    
    fetch('/api/dataset', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ sender, subject, body, label })
    })
    .then(res => {
        if (!res.ok) throw new Error("Dataset append failed");
        return res.json();
    })
    .then(data => {
        elements.addSampleForm.reset();
        elements.addSamplePanel.classList.add('hidden');
        showToast("Sample injected successfully! Re-train to apply to classifier.");
        // Refresh dataset and stats UI
        loadDataset();
        loadModelStats();
    })
    .catch(err => {
        console.error(err);
        showToast("Failed to inject new training sample.", true);
    });
}

// 5. Retrain Model Pipeline
function retrainModel() {
    elements.loadingOverlay.classList.remove('hidden');
    
    fetch('/api/train', {
        method: 'POST'
    })
    .then(res => {
        if (!res.ok) throw new Error("Retraining failure");
        return res.json();
    })
    .then(data => {
        elements.loadingOverlay.classList.add('hidden');
        if (data.success) {
            showToast("Machine learning pipeline retrained successfully!");
            // Update the dashboard charts and dataset page
            updateMetricsUI(data.metrics);
            currentDatasetPage = 1;
            loadDataset();
        } else {
            showToast("Retraining error: " + data.error, true);
        }
    })
    .catch(err => {
        console.error(err);
        elements.loadingOverlay.classList.add('hidden');
        showToast("Model retraining failed. Please check logs.", true);
    });
}
