/**
 * History page JavaScript functionality
 * Handles filtering, searching, and managing posts and files
 */

class HistoryManager {
    constructor() {
        this.postsContainer = document.getElementById('postsContainer');
        this.filesContainer = document.getElementById('filesContainer');
        
        // Search and filter elements
        this.postSearch = document.getElementById('postSearch');
        this.postStatusFilter = document.getElementById('postStatusFilter');
        this.postSortBy = document.getElementById('postSortBy');
        
        this.fileSearch = document.getElementById('fileSearch');
        this.fileTypeFilter = document.getElementById('fileTypeFilter');
        this.fileSortBy = document.getElementById('fileSortBy');
        
        // Modal elements
        this.postViewModal = new bootstrap.Modal(document.getElementById('postViewModal'));
        this.fileViewModal = new bootstrap.Modal(document.getElementById('fileViewModal'));
        
        this.allPosts = [];
        this.allFiles = [];
        
        this.initializeEventListeners();
        this.loadInitialData();
    }
    
    initializeEventListeners() {
        // Search and filter events
        this.postSearch.addEventListener('input', Utils.debounce(() => this.filterPosts(), 300));
        this.postStatusFilter.addEventListener('change', () => this.filterPosts());
        this.postSortBy.addEventListener('change', () => this.filterPosts());
        
        this.fileSearch.addEventListener('input', Utils.debounce(() => this.filterFiles(), 300));
        this.fileTypeFilter.addEventListener('change', () => this.filterFiles());
        this.fileSortBy.addEventListener('change', () => this.filterFiles());
        
        // Post action buttons
        this.postsContainer.addEventListener('click', (e) => this.handlePostAction(e));
        
        // File action buttons
        this.filesContainer.addEventListener('click', (e) => this.handleFileAction(e));
        
        // Modal copy button
        document.getElementById('modalCopyBtn').addEventListener('click', () => this.copyModalContent());
    }
    
    loadInitialData() {
        // Get initial data from the page (server-rendered)
        this.allPosts = this.extractPostsFromDOM();
        this.allFiles = this.extractFilesFromDOM();
    }
    
    extractPostsFromDOM() {
        const postElements = document.querySelectorAll('.post-item');
        return Array.from(postElements).map(element => ({
            id: element.querySelector('.view-post-btn').dataset.postId,
            query: element.dataset.query,
            status: element.dataset.status,
            element: element
        }));
    }
    
    extractFilesFromDOM() {
        const fileElements = document.querySelectorAll('.file-item');
        return Array.from(fileElements).map(element => ({
            id: element.querySelector('.view-file-btn').dataset.fileId,
            name: element.dataset.name,
            type: element.dataset.type,
            element: element
        }));
    }
    
    filterPosts() {
        const searchTerm = this.postSearch.value.toLowerCase();
        const statusFilter = this.postStatusFilter.value;
        const sortBy = this.postSortBy.value;
        
        let filteredPosts = this.allPosts.filter(post => {
            const matchesSearch = !searchTerm || post.query.includes(searchTerm);
            const matchesStatus = !statusFilter || post.status === statusFilter;
            return matchesSearch && matchesStatus;
        });
        
        // Sort posts
        filteredPosts = this.sortPosts(filteredPosts, sortBy);
        
        // Show/hide posts
        this.allPosts.forEach(post => {
            const shouldShow = filteredPosts.includes(post);
            post.element.style.display = shouldShow ? 'block' : 'none';
        });
        
        // Reorder posts in DOM
        filteredPosts.forEach((post, index) => {
            post.element.style.order = index;
        });
        
        // Show no results message if needed
        this.showNoResultsMessage(filteredPosts.length === 0, 'posts');
    }
    
    filterFiles() {
        const searchTerm = this.fileSearch.value.toLowerCase();
        const typeFilter = this.fileTypeFilter.value;
        const sortBy = this.fileSortBy.value;
        
        let filteredFiles = this.allFiles.filter(file => {
            const matchesSearch = !searchTerm || file.name.includes(searchTerm);
            const matchesType = !typeFilter || file.type === typeFilter;
            return matchesSearch && matchesType;
        });
        
        // Sort files
        filteredFiles = this.sortFiles(filteredFiles, sortBy);
        
        // Show/hide files
        this.allFiles.forEach(file => {
            const shouldShow = filteredFiles.includes(file);
            file.element.style.display = shouldShow ? 'block' : 'none';
        });
        
        // Reorder files in DOM
        filteredFiles.forEach((file, index) => {
            file.element.style.order = index;
        });
        
        // Show no results message if needed
        this.showNoResultsMessage(filteredFiles.length === 0, 'files');
    }
    
    sortPosts(posts, sortBy) {
        return posts.sort((a, b) => {
            switch (sortBy) {
                case 'date_asc':
                    return new Date(a.element.querySelector('small').textContent.split(' ')[1]) - 
                           new Date(b.element.querySelector('small').textContent.split(' ')[1]);
                case 'date_desc':
                    return new Date(b.element.querySelector('small').textContent.split(' ')[1]) - 
                           new Date(a.element.querySelector('small').textContent.split(' ')[1]);
                case 'query_asc':
                    return a.query.localeCompare(b.query);
                default:
                    return 0;
            }
        });
    }
    
    sortFiles(files, sortBy) {
        return files.sort((a, b) => {
            switch (sortBy) {
                case 'date_asc':
                case 'date_desc':
                    const dateA = new Date(a.element.querySelector('.text-muted').textContent.match(/\d{4}-\d{2}-\d{2} \d{2}:\d{2}/)[0]);
                    const dateB = new Date(b.element.querySelector('.text-muted').textContent.match(/\d{4}-\d{2}-\d{2} \d{2}:\d{2}/)[0]);
                    return sortBy === 'date_asc' ? dateA - dateB : dateB - dateA;
                case 'name_asc':
                    return a.name.localeCompare(b.name);
                case 'size_desc':
                    const sizeA = parseFloat(a.element.querySelector('.fa-weight-hanging').parentElement.textContent.match(/[\d.]+/)[0]);
                    const sizeB = parseFloat(b.element.querySelector('.fa-weight-hanging').parentElement.textContent.match(/[\d.]+/)[0]);
                    return sizeB - sizeA;
                default:
                    return 0;
            }
        });
    }
    
    showNoResultsMessage(show, type) {
        const container = type === 'posts' ? this.postsContainer : this.filesContainer;
        let noResultsMsg = container.querySelector('.no-results-message');
        
        if (show && !noResultsMsg) {
            noResultsMsg = document.createElement('div');
            noResultsMsg.className = 'no-results-message text-center py-5';
            noResultsMsg.innerHTML = `
                <i class="fas fa-search fa-3x text-muted mb-3"></i>
                <h5 class="text-muted">No ${type} found</h5>
                <p class="text-muted">Try adjusting your search or filter criteria</p>
            `;
            container.appendChild(noResultsMsg);
        } else if (!show && noResultsMsg) {
            noResultsMsg.remove();
        }
    }
    
    async handlePostAction(e) {
        const target = e.target.closest('button');
        if (!target) return;
        
        const postId = target.dataset.postId;
        
        if (target.classList.contains('view-post-btn')) {
            await this.viewPost(postId);
        } else if (target.classList.contains('copy-post-btn')) {
            const content = target.dataset.postContent;
            Utils.copyToClipboard(content);
        } else if (target.classList.contains('delete-post-btn')) {
            if (confirm('Are you sure you want to delete this post?')) {
                await this.deletePost(postId);
            }
        }
    }
    
    async handleFileAction(e) {
        const target = e.target.closest('button');
        if (!target) return;
        
        const fileId = target.dataset.fileId;
        
        if (target.classList.contains('view-file-btn')) {
            await this.viewFile(fileId);
        } else if (target.classList.contains('delete-file-btn')) {
            if (confirm('Are you sure you want to delete this file?')) {
                await this.deleteFile(fileId);
            }
        }
    }
    
    async viewPost(postId) {
        try {
            const response = await Utils.makeRequest(`/api/posts/${postId}`);
            
            document.getElementById('modalPostContent').innerHTML = `
                <div class="border rounded p-3 bg-light">
                    <pre class="mb-0" style="white-space: pre-wrap; font-family: inherit;">${response.edited_content || response.generated_content}</pre>
                </div>
            `;
            
            document.getElementById('modalPostMeta').innerHTML = `
                <strong>Query:</strong> ${response.query}<br>
                <strong>Created:</strong> ${Utils.formatDate(response.creation_date)}<br>
                <strong>Status:</strong> <span class="badge bg-${response.status === 'draft' ? 'primary' : 'success'}">${response.status}</span><br>
                ${response.rag_sources ? `<strong>Sources:</strong> ${response.rag_sources.length} document(s)` : ''}
            `;
            
            // Store content for copying
            this.modalContent = response.edited_content || response.generated_content;
            
            this.postViewModal.show();
            
        } catch (error) {
            Utils.showAlert('Failed to load post details', 'danger');
        }
    }
    
    async viewFile(fileId) {
        try {
            // Show loading state
            document.getElementById('modalFileContent').innerHTML = `
                <div class="text-center py-4">
                    <div class="spinner-border" role="status"></div>
                    <div class="mt-2">Loading file details...</div>
                </div>
            `;
            
            this.fileViewModal.show();
            
            // Fetch file metadata and content in parallel
            const [fileResponse, contentResponse] = await Promise.all([
                Utils.makeRequest(`/api/files/${fileId}`),
                Utils.makeRequest(`/api/files/${fileId}/content`)
            ]);
            
            // Build the modal content with file info and content
            let modalContent = `
                <div class="row">
                    <div class="col-md-6">
                        <h6><i class="fas fa-info-circle me-2"></i>File Information</h6>
                        <table class="table table-sm">
                            <tr><td><strong>Filename:</strong></td><td>${fileResponse.filename}</td></tr>
                            <tr><td><strong>Type:</strong></td><td><span class="badge bg-secondary">${fileResponse.file_type}</span></td></tr>
                            <tr><td><strong>Size:</strong></td><td>${Utils.formatFileSize(fileResponse.file_size)}</td></tr>
                            <tr><td><strong>Uploaded:</strong></td><td>${Utils.formatDate(fileResponse.upload_date)}</td></tr>
                            <tr><td><strong>Status:</strong></td><td><span class="badge bg-${fileResponse.processed ? 'success' : 'warning'}">${fileResponse.processed ? 'Processed' : 'Processing'}</span></td></tr>
                        </table>
                    </div>
                    <div class="col-md-6">
                        <h6><i class="fas fa-cogs me-2"></i>Processing Details</h6>
                        <table class="table table-sm">
                            <tr><td><strong>Vector IDs:</strong></td><td>${fileResponse.vector_ids ? fileResponse.vector_ids.length : 0}</td></tr>
                            <tr><td><strong>Chunks:</strong></td><td>${fileResponse.vector_ids ? fileResponse.vector_ids.length : 'N/A'}</td></tr>
                            ${fileResponse.file_hash ? `<tr><td><strong>File Hash:</strong></td><td><code class="small">${fileResponse.file_hash.substring(0, 16)}...</code></td></tr>` : ''}
                        </table>
                    </div>
                </div>
            `;
            
            // Add description if available
            if (fileResponse.description) {
                modalContent += `
                    <div class="mt-3">
                        <h6><i class="fas fa-comment me-2"></i>Description</h6>
                        <p class="text-muted">${fileResponse.description}</p>
                    </div>
                `;
            }
            
            // Add file content if available
            if (contentResponse.success && contentResponse.content) {
                modalContent += `
                    <div class="mt-4">
                        <div class="d-flex justify-content-between align-items-center mb-2">
                            <h6><i class="fas fa-file-alt me-2"></i>File Content</h6>
                            <button class="btn btn-sm btn-outline-primary" onclick="window.historyManager.copyFileContent('${fileId}')">
                                <i class="fas fa-copy me-1"></i>Copy Content
                            </button>
                        </div>
                        <div class="border rounded p-3 bg-light" style="max-height: 400px; overflow-y: auto;">
                            <pre class="mb-0" style="white-space: pre-wrap; font-family: 'Consolas', 'Monaco', monospace; font-size: 0.9em; line-height: 1.4;">${this.escapeHtml(contentResponse.content)}</pre>
                        </div>
                        <small class="text-muted mt-2 d-block">
                            <i class="fas fa-info-circle me-1"></i>
                            Showing content from: ${contentResponse.filename}
                            ${contentResponse.content.length > 5000 ? ' (truncated for display)' : ''}
                        </small>
                    </div>
                `;
                
                // Store content for copying
                this.modalFileContent = contentResponse.content;
            } else if (contentResponse.error) {
                modalContent += `
                    <div class="mt-4">
                        <h6><i class="fas fa-exclamation-triangle me-2 text-warning"></i>File Content</h6>
                        <div class="alert alert-warning">
                            <i class="fas fa-exclamation-triangle me-2"></i>
                            Unable to load file content: ${contentResponse.error}
                        </div>
                    </div>
                `;
            } else {
                modalContent += `
                    <div class="mt-4">
                        <h6><i class="fas fa-file-alt me-2"></i>File Content</h6>
                        <div class="alert alert-info">
                            <i class="fas fa-info-circle me-2"></i>
                            File content is not available for preview.
                        </div>
                    </div>
                `;
            }
            
            document.getElementById('modalFileContent').innerHTML = modalContent;
            
        } catch (error) {
            document.getElementById('modalFileContent').innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    Failed to load file details: ${error.message || 'Unknown error'}
                </div>
            `;
        }
    }
    
    escapeHtml(unsafe) {
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
    
    copyFileContent(fileId) {
        if (this.modalFileContent) {
            Utils.copyToClipboard(this.modalFileContent);
            Utils.showAlert('File content copied to clipboard', 'success');
        }
    }
    
    async deletePost(postId) {
        try {
            await Utils.makeRequest(`/api/posts/${postId}`, { method: 'DELETE' });
            
            // Remove from DOM
            const postElement = document.querySelector(`[data-post-id="${postId}"]`).closest('.post-item');
            postElement.remove();
            
            // Update internal arrays
            this.allPosts = this.allPosts.filter(post => post.id !== postId);
            
            Utils.showAlert('Post deleted successfully', 'success');
            
        } catch (error) {
            Utils.showAlert('Failed to delete post', 'danger');
        }
    }
    
    async deleteFile(fileId) {
        try {
            await Utils.makeRequest(`/api/files/${fileId}`, { method: 'DELETE' });
            
            // Remove from DOM
            const fileElement = document.querySelector(`[data-file-id="${fileId}"]`).closest('.file-item');
            fileElement.remove();
            
            // Update internal arrays
            this.allFiles = this.allFiles.filter(file => file.id !== fileId);
            
            Utils.showAlert('File deleted successfully', 'success');
            
        } catch (error) {
            Utils.showAlert('Failed to delete file', 'danger');
        }
    }
    
    copyModalContent() {
        if (this.modalContent) {
            Utils.copyToClipboard(this.modalContent);
        }
    }
}

// Initialize history manager when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.historyManager = new HistoryManager();
});