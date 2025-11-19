/**
 * Documents page JavaScript functionality
 * Handles document viewing, searching, filtering, and deletion
 */

class DocumentsManager {
    constructor() {
        this.documents = [];
        this.filteredDocuments = [];
        this.currentDocument = null;
        
        this.initializeElements();
        this.initializeEventListeners();
        this.loadDocuments();
    }
    
    initializeElements() {
        this.documentsGrid = document.getElementById('documentsGrid');
        this.searchInput = document.getElementById('searchInput');
        this.typeFilter = document.getElementById('typeFilter');
        this.statusFilter = document.getElementById('statusFilter');
        this.loadingSpinner = document.getElementById('loadingSpinner');
        this.emptyState = document.getElementById('emptyState');
        
        // Stats elements
        this.totalDocsEl = document.getElementById('totalDocs');
        this.processedDocsEl = document.getElementById('processedDocs');
        this.recommendationsEl = document.getElementById('recommendations');
        this.speechesEl = document.getElementById('speeches');
        
        // Modal elements
        this.documentModal = new bootstrap.Modal(document.getElementById('documentModal'));
        this.deleteModal = new bootstrap.Modal(document.getElementById('deleteModal'));
    }
    
    initializeEventListeners() {
        // Search and filter
        this.searchInput.addEventListener('input', () => this.filterDocuments());
        this.typeFilter.addEventListener('change', () => this.filterDocuments());
        this.statusFilter.addEventListener('change', () => this.filterDocuments());
        
        // Modal events
        document.getElementById('deleteFromModal').addEventListener('click', () => this.showDeleteConfirmation());
        document.getElementById('confirmDelete').addEventListener('click', () => this.deleteDocument());
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.documentModal.hide();
                this.deleteModal.hide();
            }
        });
    }
    
    async loadDocuments() {
        try {
            this.showLoading();
            
            const response = await fetch('/api/files');
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            this.documents = data.files || [];
            this.filteredDocuments = [...this.documents];
            
            this.updateStats();
            this.renderDocuments();
            this.hideLoading();
            
        } catch (error) {
            console.error('Failed to load documents:', error);
            this.hideLoading();
            Utils.showAlert('Failed to load documents. Please refresh the page.', 'danger');
        }
    }
    
    updateStats() {
        const total = this.documents.length;
        const processed = this.documents.filter(doc => doc.processed).length;
        const recommendations = this.documents.filter(doc => doc.file_type === 'recommendation').length;
        const speeches = this.documents.filter(doc => doc.file_type === 'speech').length;
        
        this.totalDocsEl.textContent = total;
        this.processedDocsEl.textContent = processed;
        this.recommendationsEl.textContent = recommendations;
        this.speechesEl.textContent = speeches;
    }
    
    filterDocuments() {
        const searchTerm = this.searchInput.value.toLowerCase();
        const typeFilter = this.typeFilter.value;
        const statusFilter = this.statusFilter.value;
        
        this.filteredDocuments = this.documents.filter(doc => {
            const matchesSearch = !searchTerm || 
                doc.filename.toLowerCase().includes(searchTerm) ||
                (doc.description && doc.description.toLowerCase().includes(searchTerm));
            
            const matchesType = !typeFilter || doc.file_type === typeFilter;
            
            const matchesStatus = !statusFilter || 
                (statusFilter === 'processed' && doc.processed) ||
                (statusFilter === 'pending' && !doc.processed);
            
            return matchesSearch && matchesType && matchesStatus;
        });
        
        this.renderDocuments();
    }
    
    renderDocuments() {
        if (this.filteredDocuments.length === 0) {
            this.showEmptyState();
            return;
        }
        
        this.hideEmptyState();
        
        const documentsHtml = this.filteredDocuments.map(doc => this.createDocumentCard(doc)).join('');
        this.documentsGrid.innerHTML = documentsHtml;
        
        // Add event listeners to cards
        this.filteredDocuments.forEach(doc => {
            const card = document.getElementById(`doc-${doc.id}`);
            const deleteBtn = document.getElementById(`delete-${doc.id}`);
            
            if (card) {
                card.addEventListener('click', (e) => {
                    if (!e.target.closest('.delete-btn')) {
                        this.viewDocument(doc);
                    }
                });
            }
            
            if (deleteBtn) {
                deleteBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    this.currentDocument = doc;
                    this.showDeleteConfirmation();
                });
            }
        });
    }
    
    createDocumentCard(doc) {
        const statusBadge = doc.processed 
            ? '<span class="badge bg-success">Processed</span>'
            : '<span class="badge bg-warning">Processing</span>';
        
        const typeBadge = doc.file_type === 'recommendation' 
            ? '<span class="badge bg-info">Recommendation</span>'
            : '<span class="badge bg-primary">Speech</span>';
        
        const fileSize = this.formatFileSize(doc.file_size || 0);
        const uploadDate = this.formatDate(doc.upload_date);
        
        const description = doc.description 
            ? `<p class="card-text text-muted small">${doc.description.substring(0, 100)}${doc.description.length > 100 ? '...' : ''}</p>`
            : '';
        
        return `
            <div class="col-md-6 col-lg-4 mb-4">
                <div class="card h-100 document-card" id="doc-${doc.id}" style="cursor: pointer; transition: all 0.2s;">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <h6 class="card-title mb-0" title="${doc.filename}">
                                <i class="fas fa-file-alt me-2"></i>
                                ${doc.filename.length > 25 ? doc.filename.substring(0, 25) + '...' : doc.filename}
                            </h6>
                            <button class="btn btn-sm btn-outline-danger delete-btn" id="delete-${doc.id}" title="Delete document">
                                <i class="fas fa-times"></i>
                            </button>
                        </div>
                        
                        <div class="mb-2">
                            ${typeBadge}
                            ${statusBadge}
                        </div>
                        
                        ${description}
                        
                        <div class="mt-auto">
                            <small class="text-muted">
                                <i class="fas fa-weight-hanging me-1"></i>${fileSize}
                                <span class="ms-2">
                                    <i class="fas fa-calendar me-1"></i>${uploadDate}
                                </span>
                            </small>
                        </div>
                    </div>
                    
                    <div class="card-footer bg-transparent">
                        <div class="d-flex justify-content-between align-items-center">
                            <small class="text-muted">
                                <i class="fas fa-eye me-1"></i>Click to view
                            </small>
                            ${doc.processed ? `<small class="text-success"><i class="fas fa-database me-1"></i>${doc.vector_ids ? doc.vector_ids.length : 0} chunks</small>` : ''}
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    async viewDocument(doc) {
        try {
            this.currentDocument = doc;
            
            // Update modal header info
            document.getElementById('modalFilename').textContent = doc.filename;
            document.getElementById('modalType').textContent = doc.file_type;
            document.getElementById('modalType').className = `badge bg-${doc.file_type === 'recommendation' ? 'info' : 'primary'}`;
            document.getElementById('modalSize').textContent = this.formatFileSize(doc.file_size || 0);
            document.getElementById('modalDate').textContent = this.formatDate(doc.upload_date);
            document.getElementById('modalDescription').textContent = doc.description || 'No description provided';
            
            // Load document content
            const contentEl = document.getElementById('modalContent');
            contentEl.innerHTML = '<div class="text-center"><div class="spinner-border" role="status"></div><p class="mt-2">Loading content...</p></div>';
            
            this.documentModal.show();
            
            // Fetch document content
            const response = await fetch(`/api/files/${doc.id}/content`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                contentEl.innerHTML = `
                    <div class="document-content">
                        <pre style="white-space: pre-wrap; font-family: inherit; background: #f8f9fa; padding: 1rem; border-radius: 0.375rem; max-height: 400px; overflow-y: auto;">${data.content}</pre>
                    </div>
                `;
            } else {
                contentEl.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        Unable to load document content: ${data.error || 'Unknown error'}
                    </div>
                `;
            }
            
        } catch (error) {
            console.error('Failed to load document content:', error);
            document.getElementById('modalContent').innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-circle me-2"></i>
                    Failed to load document content. Please try again.
                </div>
            `;
        }
    }
    
    showDeleteConfirmation() {
        if (!this.currentDocument) return;
        
        document.getElementById('deleteFilename').textContent = this.currentDocument.filename;
        this.deleteModal.show();
    }
    
    async deleteDocument() {
        if (!this.currentDocument) return;
        
        try {
            const response = await fetch(`/api/files/${this.currentDocument.id}`, {
                method: 'DELETE'
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                Utils.showAlert(`Document "${this.currentDocument.filename}" deleted successfully.`, 'success');
                this.deleteModal.hide();
                this.documentModal.hide();
                
                // Reload documents
                await this.loadDocuments();
            } else {
                throw new Error(data.error || 'Delete failed');
            }
            
        } catch (error) {
            console.error('Failed to delete document:', error);
            Utils.showAlert('Failed to delete document. Please try again.', 'danger');
        }
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    }
    
    formatDate(dateString) {
        if (!dateString) return 'Unknown';
        try {
            const date = new Date(dateString);
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
        } catch {
            return dateString;
        }
    }
    
    showLoading() {
        this.loadingSpinner.classList.remove('d-none');
        this.documentsGrid.classList.add('d-none');
        this.emptyState.classList.add('d-none');
    }
    
    hideLoading() {
        this.loadingSpinner.classList.add('d-none');
        this.documentsGrid.classList.remove('d-none');
    }
    
    showEmptyState() {
        this.emptyState.classList.remove('d-none');
        this.documentsGrid.classList.add('d-none');
    }
    
    hideEmptyState() {
        this.emptyState.classList.add('d-none');
        this.documentsGrid.classList.remove('d-none');
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new DocumentsManager();
});

// Add hover effects with CSS
const style = document.createElement('style');
style.textContent = `
    .document-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.1) !important;
    }
    
    .delete-btn {
        opacity: 0.7;
        transition: opacity 0.2s;
    }
    
    .delete-btn:hover {
        opacity: 1;
    }
    
    .document-content pre {
        font-size: 0.9rem;
        line-height: 1.4;
    }
`;
document.head.appendChild(style);