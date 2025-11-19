/**
 * Generate page JavaScript functionality
 * Handles post generation, editing, and context management
 */

class GenerateManager {
    constructor() {
        this.form = document.getElementById('generateForm');
        this.queryInput = document.getElementById('query');
        this.generatedPostCard = document.getElementById('generatedPostCard');
        this.postContent = document.getElementById('postContent');
        this.postEditor = document.getElementById('postEditor');
        this.editablePost = document.getElementById('editablePost');
        this.contextSources = document.getElementById('contextSources');
        this.recentGenerations = document.getElementById('recentGenerations');
        
        this.currentPost = null;
        this.isEditing = false;
        
        this.initializeEventListeners();
        this.loadContextSources();
        this.loadRecentGenerations();
    }
    
    initializeEventListeners() {
        // Form submission
        this.form.addEventListener('submit', (e) => this.handleFormSubmit(e));
        
        // Post editing buttons
        document.getElementById('editPostBtn').addEventListener('click', () => this.startEditing());
        document.getElementById('saveEditBtn').addEventListener('click', () => this.saveEdit());
        document.getElementById('cancelEditBtn').addEventListener('click', () => this.cancelEdit());
        document.getElementById('copyPostBtn').addEventListener('click', () => this.copyPost());
        
        // Query input auto-resize
        this.queryInput.addEventListener('input', () => this.autoResizeTextarea(this.queryInput));
        
        // Character counter for query
        this.queryInput.addEventListener('input', () => this.updateCharacterCount());
    }
    
    async handleFormSubmit(e) {
        e.preventDefault();
        
        const formData = new FormData(this.form);
        const query = formData.get('query').trim();
        
        // Validate form
        const errors = this.validateForm(query);
        if (errors.length > 0) {
            Utils.showAlert(errors.join('<br>'), 'danger');
            return;
        }
        
        // Show loading immediately to prevent button lag
        Utils.showLoading();
        
        try {
            // Check context availability before generation
            const contextValid = await this.validateContextAvailability();
            if (!contextValid) {
                Utils.hideLoading();
                return; // Error message already shown in validateContextAvailability
            }
            
            await this.generatePost(formData);
        } catch (error) {
            Utils.hideLoading();
            Utils.showAlert('An error occurred during generation. Please try again.', 'danger');
            console.error('Generation error:', error);
        }
    }
    
    validateForm(query) {
        const errors = [];
        
        const queryErrors = FormValidator.validateText(query, 10, 1000);
        if (queryErrors.length > 0) {
            errors.push('Query must be between 10 and 1000 characters');
        }
        
        return errors;
    }
    
    async validateContextAvailability() {
        try {
            // Use a faster endpoint or cache the result
            const response = await fetch('/api/context/validate', {
                method: 'GET',
                headers: {
                    'Cache-Control': 'max-age=30' // Cache for 30 seconds
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            
            if (!data.ready_for_generation) {
                const message = `
                    <div class="alert alert-warning">
                        <strong><i class="fas fa-exclamation-triangle"></i> No Knowledge Base Available</strong><br>
                        ${data.message}<br><br>
                        <strong>Available sources:</strong> ${data.total_sources}<br>
                        <strong>Recommendations:</strong> ${data.recommendations}<br>
                        <strong>Speeches:</strong> ${data.speeches}<br><br>
                        <a href="/upload" class="btn btn-primary btn-sm">
                            <i class="fas fa-upload"></i> Upload Documents
                        </a>
                    </div>
                `;
                Utils.showAlert(message, 'warning');
                return false;
            }
            
            return true;
        } catch (error) {
            console.error('Context validation error:', error);
            Utils.showAlert('Unable to validate knowledge base. Please try again.', 'danger');
            return false;
        }
    }
    
    async generatePost(formData) {
        try {
            // Loading is already shown in handleFormSubmit
            
            const requestData = {
                query: formData.get('query'),
                tone: formData.get('tone'),
                length: formData.get('length'),
                include_hashtags: formData.has('include_hashtags'),
                include_cta: formData.has('include_cta')
            };
            
            const response = await Utils.makeRequest('/api/generate', {
                method: 'POST',
                body: JSON.stringify(requestData)
            });
            
            this.displayGeneratedPost(response);
            this.loadRecentGenerations();
            
        } catch (error) {
            Utils.showAlert(error.message || 'Failed to generate post. Please try again.', 'danger');
        } finally {
            Utils.hideLoading();
        }
    }
    
    displayGeneratedPost(response) {
        this.currentPost = response;
        
        // Show the generated post card
        this.generatedPostCard.classList.remove('d-none');
        this.generatedPostCard.scrollIntoView({ behavior: 'smooth' });
        
        // Display the post content
        this.postContent.textContent = response.generated_content;
        
        // Update source count
        document.getElementById('sourceCount').textContent = response.rag_sources ? response.rag_sources.length : 0;
        
        // Reset editing state
        this.isEditing = false;
        this.postEditor.classList.add('d-none');
        this.postContent.parentElement.classList.remove('d-none');
        
        // Add animation
        this.generatedPostCard.classList.add('fade-in');
    }
    
    startEditing() {
        this.isEditing = true;
        this.editablePost.value = this.postContent.textContent;
        
        this.postContent.parentElement.classList.add('d-none');
        this.postEditor.classList.remove('d-none');
        
        this.editablePost.focus();
        this.autoResizeTextarea(this.editablePost);
    }
    
    async saveEdit() {
        const editedContent = this.editablePost.value.trim();
        
        if (!editedContent) {
            Utils.showAlert('Post content cannot be empty', 'warning');
            return;
        }
        
        try {
            const response = await Utils.makeRequest(`/api/posts/${this.currentPost.id}/edit`, {
                method: 'PUT',
                body: JSON.stringify({ content: editedContent })
            });
            
            // Update the display
            this.postContent.textContent = editedContent;
            this.currentPost.edited_content = editedContent;
            
            // Exit editing mode
            this.cancelEdit();
            
            Utils.showAlert('Post updated successfully!', 'success');
            this.loadRecentGenerations();
            
        } catch (error) {
            Utils.showAlert(error.message || 'Failed to save changes', 'danger');
        }
    }
    
    cancelEdit() {
        this.isEditing = false;
        this.postEditor.classList.add('d-none');
        this.postContent.parentElement.classList.remove('d-none');
    }
    
    copyPost() {
        const content = this.isEditing ? this.editablePost.value : this.postContent.textContent;
        Utils.copyToClipboard(content);
    }
    
    autoResizeTextarea(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = textarea.scrollHeight + 'px';
    }
    
    updateCharacterCount() {
        const query = this.queryInput.value;
        const count = query.length;
        const maxCount = 1000;
        
        // Create or update character counter
        let counter = document.getElementById('queryCharCount');
        if (!counter) {
            counter = document.createElement('small');
            counter.id = 'queryCharCount';
            counter.className = 'text-muted';
            this.queryInput.parentElement.appendChild(counter);
        }
        
        counter.textContent = `${count}/${maxCount} characters`;
        counter.className = count > maxCount ? 'text-danger' : 'text-muted';
    }
    
    async loadContextSources() {
        try {
            const response = await Utils.makeRequest('/api/context/sources');
            this.displayContextSources(response.sources || []);
        } catch (error) {
            console.error('Failed to load context sources:', error);
            this.displayContextSources([]);
        }
    }
    
    displayContextSources(sources) {
        if (sources.length === 0) {
            this.contextSources.innerHTML = `
                <div class="text-center text-muted">
                    <i class="fas fa-exclamation-triangle fa-2x mb-2 text-warning"></i>
                    <p class="mb-0"><strong>Context-Only Mode Active</strong></p>
                    <p class="mb-2">No knowledge base available</p>
                    <small>Upload recommendation letters, speeches, or other documents to generate content</small>
                    <div class="mt-2">
                        <a href="/upload" class="btn btn-primary btn-sm">
                            <i class="fas fa-upload me-1"></i>Upload Documents
                        </a>
                    </div>
                </div>
            `;
            return;
        }
        
        const sourcesHtml = `
            <div class="mb-3">
                <h6 class="text-success">
                    <i class="fas fa-shield-alt me-1"></i>
                    Context-Only Mode: ${sources.length} source(s) available
                </h6>
                <small class="text-muted">Content will be generated using only your uploaded documents</small>
            </div>
            ${sources.map(source => `
                <div class="d-flex justify-content-between align-items-center mb-2 p-2 border rounded">
                    <div>
                        <div class="fw-bold">${source.filename || source.title}</div>
                        <small class="text-muted">
                            <span class="badge bg-info me-1">${source.type}</span>
                            ${source.chunk_count || 1} chunk(s)
                        </small>
                    </div>
                    <i class="fas fa-file-alt text-primary"></i>
                </div>
            `).join('')}
        `;
        
        this.contextSources.innerHTML = sourcesHtml;
    }
    
    async loadRecentGenerations() {
        try {
            const response = await Utils.makeRequest('/api/posts/recent');
            this.displayRecentGenerations(response.posts || []);
        } catch (error) {
            console.error('Failed to load recent generations:', error);
            this.displayRecentGenerations([]);
        }
    }
    
    displayRecentGenerations(posts) {
        if (posts.length === 0) {
            this.recentGenerations.innerHTML = `
                <div class="text-center text-muted">
                    <i class="fas fa-inbox fa-2x mb-2"></i>
                    <p class="mb-0">No recent generations</p>
                </div>
            `;
            return;
        }
        
        const postsHtml = posts.map(post => `
            <div class="border rounded p-2 mb-2 recent-post" data-post-id="${post.id}">
                <div class="fw-bold">${post.query.substring(0, 50)}${post.query.length > 50 ? '...' : ''}</div>
                <small class="text-muted">
                    ${Utils.formatDate(post.creation_date)}
                    <span class="badge bg-${post.status === 'draft' ? 'primary' : 'success'} ms-1">
                        ${post.status}
                    </span>
                </small>
                <div class="mt-1">
                    <button class="btn btn-outline-primary btn-sm me-1 load-post-btn" 
                            data-post-id="${post.id}">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-outline-success btn-sm copy-recent-btn" 
                            data-content="${(post.edited_content || post.generated_content).replace(/"/g, '&quot;')}">
                        <i class="fas fa-copy"></i>
                    </button>
                </div>
            </div>
        `).join('');
        
        this.recentGenerations.innerHTML = postsHtml;
        
        // Add event listeners for recent post buttons
        this.recentGenerations.addEventListener('click', (e) => {
            if (e.target.closest('.load-post-btn')) {
                const postId = e.target.closest('.load-post-btn').dataset.postId;
                this.loadPost(postId);
            } else if (e.target.closest('.copy-recent-btn')) {
                const content = e.target.closest('.copy-recent-btn').dataset.content;
                Utils.copyToClipboard(content.replace(/&quot;/g, '"'));
            }
        });
    }
    
    async loadPost(postId) {
        try {
            const response = await Utils.makeRequest(`/api/posts/${postId}`);
            this.displayGeneratedPost(response);
        } catch (error) {
            Utils.showAlert('Failed to load post', 'danger');
        }
    }
}

// Initialize generate manager when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new GenerateManager();
});