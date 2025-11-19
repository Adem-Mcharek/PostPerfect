/**
 * Upload page JavaScript functionality
 * Handles file uploads, drag and drop, and progress tracking
 */

class UploadManager {
    constructor() {
        this.form = document.getElementById('uploadForm');
        this.fileInput = document.getElementById('fileInput');
        this.dropZone = document.getElementById('dropZone');
        this.progressContainer = document.getElementById('uploadProgress');
        this.progressBar = this.progressContainer.querySelector('.progress-bar');
        this.recentUploads = document.getElementById('recentUploads');
        
        this.allowedTypes = ['pdf', 'doc', 'docx', 'txt'];
        this.maxFileSize = 16 * 1024 * 1024; // 16MB
        
        this.initializeEventListeners();
        this.loadRecentUploads();
    }
    
    initializeEventListeners() {
        // Form submission
        this.form.addEventListener('submit', (e) => this.handleFormSubmit(e));
        
        // File input change
        this.fileInput.addEventListener('change', (e) => this.handleFileSelect(e));
        
        // Drag and drop events
        this.dropZone.addEventListener('click', () => this.fileInput.click());
        this.dropZone.addEventListener('dragover', (e) => this.handleDragOver(e));
        this.dropZone.addEventListener('dragleave', (e) => this.handleDragLeave(e));
        this.dropZone.addEventListener('drop', (e) => this.handleDrop(e));
        
        // Prevent default drag behaviors on document
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            document.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
            });
        });
    }
    
    handleFormSubmit(e) {
        e.preventDefault();
        
        const formData = new FormData(this.form);
        const file = this.fileInput.files[0];
        
        // Validate form
        const errors = this.validateForm(file, formData);
        if (errors.length > 0) {
            Utils.showAlert(errors.join('<br>'), 'danger');
            return;
        }
        
        this.uploadFile(formData);
    }
    
    handleFileSelect(e) {
        const file = e.target.files[0];
        if (file) {
            this.updateDropZoneText(file.name);
            this.validateFileDisplay(file);
        }
    }
    
    handleDragOver(e) {
        e.preventDefault();
        this.dropZone.classList.add('dragover');
    }
    
    handleDragLeave(e) {
        e.preventDefault();
        this.dropZone.classList.remove('dragover');
    }
    
    handleDrop(e) {
        e.preventDefault();
        this.dropZone.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            this.fileInput.files = files;
            this.updateDropZoneText(files[0].name);
            this.validateFileDisplay(files[0]);
        }
    }
    
    validateForm(file, formData) {
        const errors = [];
        
        // Validate file
        const fileErrors = FormValidator.validateFile(file, this.maxFileSize, this.allowedTypes);
        errors.push(...fileErrors);
        
        // Validate file type selection
        if (!formData.get('file_type')) {
            errors.push('Please select a content type');
        }
        
        return errors;
    }
    
    validateFileDisplay(file) {
        const errors = FormValidator.validateFile(file, this.maxFileSize, this.allowedTypes);
        
        if (errors.length > 0) {
            Utils.showAlert(errors.join('<br>'), 'warning');
            this.updateDropZoneText('Invalid file selected', true);
        } else {
            this.updateDropZoneText(`Selected: ${file.name}`, false);
        }
    }
    
    updateDropZoneText(text, isError = false) {
        const icon = this.dropZone.querySelector('i');
        const title = this.dropZone.querySelector('h5');
        const subtitle = this.dropZone.querySelector('p');
        
        if (isError) {
            icon.className = 'fas fa-exclamation-triangle fa-3x text-danger mb-3';
            title.textContent = 'Invalid File';
            title.className = 'text-danger';
            subtitle.textContent = text;
        } else if (text.startsWith('Selected:')) {
            icon.className = 'fas fa-check-circle fa-3x text-success mb-3';
            title.textContent = 'File Ready';
            title.className = 'text-success';
            subtitle.textContent = text;
        } else {
            icon.className = 'fas fa-cloud-upload-alt fa-3x text-muted mb-3';
            title.textContent = 'Drag and drop files here';
            title.className = 'text-muted';
            subtitle.textContent = 'or click to browse files';
        }
    }
    
    async uploadFile(formData) {
        try {
            this.showProgress();
            this.updateProgress(10, 'Preparing upload...');
            
            const xhr = new XMLHttpRequest();
            
            // Track upload progress
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable) {
                    const percentComplete = (e.loaded / e.total) * 80; // Reserve 20% for processing
                    this.updateProgress(percentComplete, 'Uploading file...');
                }
            });
            
            // Handle response
            xhr.addEventListener('load', () => {
                if (xhr.status === 200) {
                    this.updateProgress(90, 'Processing file...');
                    const response = JSON.parse(xhr.responseText);
                    this.handleUploadSuccess(response);
                } else {
                    const error = JSON.parse(xhr.responseText);
                    this.handleUploadError(error);
                }
            });
            
            xhr.addEventListener('error', () => {
                this.handleUploadError({ message: 'Upload failed due to network error' });
            });
            
            // Send request
            xhr.open('POST', '/api/upload');
            xhr.send(formData);
            
        } catch (error) {
            this.handleUploadError({ message: error.message });
        }
    }
    
    handleUploadSuccess(response) {
        this.updateProgress(100, 'Upload complete!');
        
        setTimeout(() => {
            this.hideProgress();
            Utils.showAlert('File uploaded and processed successfully!', 'success');
            this.resetForm();
            this.loadRecentUploads();
        }, 1000);
    }
    
    handleUploadError(error) {
        this.hideProgress();
        Utils.showAlert(error.message || 'Upload failed. Please try again.', 'danger');
    }
    
    showProgress() {
        this.progressContainer.classList.remove('d-none');
        document.getElementById('uploadBtn').disabled = true;
    }
    
    hideProgress() {
        this.progressContainer.classList.add('d-none');
        document.getElementById('uploadBtn').disabled = false;
        this.updateProgress(0, '');
    }
    
    updateProgress(percent, message) {
        this.progressBar.style.width = `${percent}%`;
        this.progressBar.setAttribute('aria-valuenow', percent);
        
        const messageElement = this.progressContainer.querySelector('small');
        if (messageElement) {
            messageElement.textContent = message;
        }
    }
    
    resetForm() {
        this.form.reset();
        this.updateDropZoneText();
        this.fileInput.value = '';
    }
    
    async loadRecentUploads() {
        try {
            const response = await Utils.makeRequest('/api/files/recent');
            this.displayRecentUploads(response.files || []);
        } catch (error) {
            console.error('Failed to load recent uploads:', error);
            this.displayRecentUploads([]);
        }
    }
    
    displayRecentUploads(files) {
        if (files.length === 0) {
            this.recentUploads.innerHTML = `
                <div class="text-center text-muted">
                    <i class="fas fa-inbox fa-2x mb-2"></i>
                    <p class="mb-0">No recent uploads</p>
                </div>
            `;
            return;
        }
        
        const uploadsHtml = files.map(file => `
            <div class="d-flex justify-content-between align-items-center mb-2 p-2 border rounded">
                <div>
                    <div class="fw-bold">${file.filename}</div>
                    <small class="text-muted">
                        <span class="badge bg-secondary me-1">${file.file_type}</span>
                        ${Utils.formatDate(file.upload_date)}
                    </small>
                </div>
                <span class="badge bg-${file.processed ? 'success' : 'warning'}">
                    ${file.processed ? 'Processed' : 'Processing'}
                </span>
            </div>
        `).join('');
        
        this.recentUploads.innerHTML = uploadsHtml;
    }
}

// Initialize upload manager when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new UploadManager();
});