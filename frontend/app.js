const API_BASE = '/api/v1';

const els = {
    status: document.getElementById('status'),
    fileInput: document.getElementById('fileInput'),
    uploadArea: document.getElementById('uploadArea'),
    uploadProgress: document.getElementById('uploadProgress'),
    progressFill: document.getElementById('progressFill'),
    progressText: document.getElementById('progressText'),
    uploadResult: document.getElementById('uploadResult'),
    queryForm: document.getElementById('queryForm'),
    queryInput: document.getElementById('queryInput'),
    querySpinner: document.getElementById('querySpinner'),
    queryResult: document.getElementById('queryResult'),
    answerText: document.getElementById('answerText'),
    sourcesList: document.getElementById('sourcesList'),
    documentsList: document.getElementById('documentsList'),
    docCount: document.getElementById('docCount'),
    statDocs: document.getElementById('statDocs'),
    statChunks: document.getElementById('statChunks'),
    statQueries: document.getElementById('statQueries')
};

async function api(endpoint, options = {}) {
    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers: {
            'Accept': 'application/json',
            ...options.headers
        }
    });
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || `HTTP ${response.status}`);
    }
    return response.json();
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function setStatus(healthy, text) {
    els.status.className = `status-indicator ${healthy ? 'healthy' : 'error'}`;
    els.status.querySelector('.text').textContent = text || (healthy ? 'Online' : 'Offline');
}

async function checkHealth() {
    try {
        const health = await api('/health');
        setStatus(health.status === 'healthy', 'Online');
        return health.status === 'healthy';
    } catch (e) {
        setStatus(false, 'Error');
        return false;
    }
}

async function uploadFile(file) {
    els.uploadProgress.hidden = false;
    els.uploadResult.hidden = true;
    els.progressFill.style.width = '30%';
    els.progressText.textContent = 'Uploading...';

    const formData = new FormData();
    formData.append('file', file);

    els.progressFill.style.width = '60%';
    els.progressText.textContent = 'Indexing...';

    const result = await api('/upload', {
        method: 'POST',
        body: formData
    });

    els.progressFill.style.width = '100%';
    els.progressText.textContent = 'Done!';

    els.uploadResult.hidden = false;
    els.uploadResult.querySelector('.success').textContent = '✅ Upload successful!';
    els.uploadResult.querySelector('.details').textContent = 
        `${result.chunks_count} chunks, ${result.filename}`;

    els.uploadProgress.hidden = true;
    resetUploadArea();
    loadDocuments();
    loadStats();
    
    setTimeout(() => els.uploadResult.hidden = true, 5000);
}

function resetUploadArea() {
    els.uploadArea.querySelector('.upload-placeholder').style.display = 'flex';
    els.uploadProgress.hidden = true;
    els.progressFill.style.width = '0%';
}

async function loadDocuments() {
    try {
        const docs = await api('/documents');
        els.docCount.textContent = `${docs.length} document${docs.length !== 1 ? 's' : ''}`;
        
        if (docs.length === 0) {
            els.documentsList.innerHTML = '<p class="empty">No documents uploaded</p>';
            return;
        }

        els.documentsList.innerHTML = docs.map(doc => `
            <div class="document-item" data-id="${doc.id}">
                <div class="document-info">
                    <div class="document-name">${doc.filename}</div>
                    <div class="document-meta">${formatDate(doc.created_at)} • ${doc.chunks_count} chunks</div>
                </div>
                <button class="delete-btn" onclick="deleteDocument('${doc.id}')" title="Delete">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="3 6 5 6 21 6"/>
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                    </svg>
                </button>
            </div>
        `).join('');
    } catch (e) {
        console.error('Error loading documents:', e);
    }
}

async function deleteDocument(id) {
    if (!confirm('Are you sure you want to delete this document?')) return;
    
    try {
        await api(`/documents/${id}`, { method: 'DELETE' });
        loadDocuments();
        loadStats();
    } catch (e) {
        alert('Error deleting document: ' + e.message);
    }
}

async function query() {
    const queryText = els.queryInput.value.trim();
    if (!queryText) return;

    const btn = els.queryForm.querySelector('button[type="submit"]');
    btn.disabled = true;
    els.querySpinner.hidden = false;
    els.queryResult.hidden = true;

    try {
        const result = await api('/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: queryText, top_k: 3 })
        });

        els.answerText.textContent = result.answer;
        
        els.sourcesList.innerHTML = result.sources.map(s => `
            <li>
                <div>${s.text}${s.score ? `<div class="score">Score: ${s.score.toFixed(4)}</div>` : ''}</div>
            </li>
        `).join('');

        els.queryResult.hidden = false;
        loadStats();
    } catch (e) {
        alert('Error: ' + e.message);
    } finally {
        btn.disabled = false;
        els.querySpinner.hidden = true;
    }
}

async function loadStats() {
    try {
        const docs = await api('/documents');
        els.statDocs.textContent = docs.length;
        
        let totalChunks = 0;
        docs.forEach(d => totalChunks += d.chunks_count || 0);
        els.statChunks.textContent = totalChunks;

        const response = await fetch('/metrics');
        const text = await response.text();
        const queriesMatch = text.match(/queries_total (\d+)/);
        els.statQueries.textContent = queriesMatch ? queriesMatch[1] : '0';
    } catch (e) {
        console.error('Error loading stats:', e);
        els.statDocs.textContent = '-';
        els.statChunks.textContent = '-';
        els.statQueries.textContent = '-';
    }
}

els.fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) uploadFile(file);
});

els.uploadArea.addEventListener('click', (e) => {
    if (e.target.tagName === 'BUTTON') return;
    els.fileInput.click();
});

els.uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    els.uploadArea.classList.add('dragover');
});

els.uploadArea.addEventListener('dragleave', () => {
    els.uploadArea.classList.remove('dragover');
});

els.uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    els.uploadArea.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
});

els.queryForm.addEventListener('submit', (e) => {
    e.preventDefault();
    query();
});

document.addEventListener('DOMContentLoaded', async () => {
    const healthy = await checkHealth();
    if (healthy) {
        loadDocuments();
        loadStats();
    }
});

setInterval(checkHealth, 30000);