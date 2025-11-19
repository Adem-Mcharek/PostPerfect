/**
 * Scraped Posts Management JavaScript
 * Handles viewing, filtering, and managing scraped LinkedIn posts
 */

class ScrapedPostsManager {
    constructor() {
        this.posts = [];
        this.filteredPosts = [];
        this.currentPage = 1;
        this.postsPerPage = 10;
        this.currentPostId = null;
        
        this.init();
    }

    init() {
        this.loadStats();
        this.loadPosts();
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Filter and sort events
        document.getElementById('authorFilter').addEventListener('change', () => this.filterAndSort());
        document.getElementById('sortBy').addEventListener('change', () => this.filterAndSort());
        document.getElementById('searchText').addEventListener('input', () => this.filterAndSort());

        // Scraping modal events
        document.getElementById('startScrapingBtn').addEventListener('click', () => this.startScraping());
        
        // Delete post event
        document.getElementById('deletePostBtn').addEventListener('click', () => this.deleteCurrentPost());
    }

    async loadStats() {
        try {
            const response = await fetch('/api/scraped-posts/stats');
            if (response.ok) {
                const stats = await response.json();
                this.updateStatsDisplay(stats);
            }
        } catch (error) {
            console.error('Error loading stats:', error);
        }
    }

    updateStatsDisplay(stats) {
        document.getElementById('totalPosts').textContent = stats.total_posts || 0;
        
        if (stats.engagement_stats) {
            document.getElementById('avgLikes').textContent = stats.engagement_stats.avg_likes || 0;
            document.getElementById('avgComments').textContent = stats.engagement_stats.avg_comments || 0;
            document.getElementById('avgShares').textContent = stats.engagement_stats.avg_shares || 0;
        }

        // Populate author filter
        if (stats.authors) {
            const authorFilter = document.getElementById('authorFilter');
            // Clear existing options except "All Authors"
            authorFilter.innerHTML = '<option value="">All Authors</option>';
            
            Object.keys(stats.authors).forEach(author => {
                const option = document.createElement('option');
                option.value = author;
                option.textContent = `${author} (${stats.authors[author]})`;
                authorFilter.appendChild(option);
            });
        }
    }

    async loadPosts() {
        try {
            this.showLoading(true);
            
            const response = await fetch('/api/scraped-posts');
            if (response.ok) {
                const data = await response.json();
                this.posts = data.posts || [];
                this.filterAndSort();
            } else {
                this.showError('Failed to load scraped posts');
            }
        } catch (error) {
            console.error('Error loading posts:', error);
            this.showError('Error loading posts');
        } finally {
            this.showLoading(false);
        }
    }

    filterAndSort() {
        const authorFilter = document.getElementById('authorFilter').value;
        const searchText = document.getElementById('searchText').value.toLowerCase();
        const sortBy = document.getElementById('sortBy').value;

        // Filter posts
        this.filteredPosts = this.posts.filter(post => {
            const matchesAuthor = !authorFilter || post.author === authorFilter;
            const matchesSearch = !searchText || post.content.toLowerCase().includes(searchText);
            return matchesAuthor && matchesSearch;
        });

        // Sort posts
        this.filteredPosts.sort((a, b) => {
            switch (sortBy) {
                case 'date_desc':
                    return new Date(b.post_date) - new Date(a.post_date);
                case 'date_asc':
                    return new Date(a.post_date) - new Date(b.post_date);
                case 'likes_desc':
                    return (b.engagement_metrics?.likes || 0) - (a.engagement_metrics?.likes || 0);
                case 'comments_desc':
                    return (b.engagement_metrics?.comments || 0) - (a.engagement_metrics?.comments || 0);
                case 'shares_desc':
                    return (b.engagement_metrics?.shares || 0) - (a.engagement_metrics?.shares || 0);
                default:
                    return new Date(b.post_date) - new Date(a.post_date);
            }
        });

        this.currentPage = 1;
        this.renderPosts();
        this.renderPagination();
    }

    renderPosts() {
        const container = document.getElementById('postsContainer');
        const startIndex = (this.currentPage - 1) * this.postsPerPage;
        const endIndex = startIndex + this.postsPerPage;
        const postsToShow = this.filteredPosts.slice(startIndex, endIndex);

        if (postsToShow.length === 0) {
            container.innerHTML = `
                <div class="text-center py-5">
                    <i class="fas fa-inbox fa-3x text-muted mb-3"></i>
                    <h4 class="text-muted">No Posts Found</h4>
                    <p class="text-muted">Try adjusting your filters or trigger new scraping.</p>
                </div>
            `;
            return;
        }

        container.innerHTML = postsToShow.map(post => this.createPostCard(post)).join('');
    }

    createPostCard(post) {
        const postDate = new Date(post.post_date).toLocaleString();
        const scrapedDate = new Date(post.processed_date).toLocaleString();
        const engagement = post.engagement_metrics || {};
        
        return `
            <div class="card mb-3">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start mb-3">
                        <div>
                            <h6 class="card-title mb-1">
                                <strong>${this.escapeHtml(post.author)}</strong>
                                ${post.source_url ? `<a href="${post.source_url}" target="_blank" class="text-decoration-none ms-2"><i class="fas fa-external-link-alt"></i></a>` : ''}
                            </h6>
                            <small class="text-muted">
                                Posted: ${postDate} | Scraped: ${scrapedDate}
                            </small>
                        </div>
                        <div class="dropdown">
                            <button class="btn btn-sm btn-outline-secondary dropdown-toggle" data-bs-toggle="dropdown">
                                Actions
                            </button>
                            <ul class="dropdown-menu">
                                <li><a class="dropdown-item" href="#" onclick="scrapedPostsManager.viewPostDetails('${post.id}')">View Details</a></li>
                                <li><a class="dropdown-item text-danger" href="#" onclick="scrapedPostsManager.deletePost('${post.id}')">Delete</a></li>
                            </ul>
                        </div>
                    </div>

                    <p class="card-text">
                        ${this.truncateText(this.escapeHtml(post.content), 300)}
                    </p>

                    <div class="row text-center">
                        <div class="col-4">
                            <small class="text-muted">
                                <i class="fas fa-heart text-danger"></i>
                                ${engagement.likes || 0} Likes
                            </small>
                        </div>
                        <div class="col-4">
                            <small class="text-muted">
                                <i class="fas fa-comment text-primary"></i>
                                ${engagement.comments || 0} Comments
                            </small>
                        </div>
                        <div class="col-4">
                            <small class="text-muted">
                                <i class="fas fa-share text-success"></i>
                                ${engagement.shares || 0} Shares
                            </small>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    renderPagination() {
        const totalPages = Math.ceil(this.filteredPosts.length / this.postsPerPage);
        const container = document.getElementById('paginationContainer');

        if (totalPages <= 1) {
            container.style.display = 'none';
            return;
        }

        container.style.display = 'block';
        const pagination = container.querySelector('.pagination');
        
        let paginationHTML = '';

        // Previous button
        paginationHTML += `
            <li class="page-item ${this.currentPage === 1 ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="scrapedPostsManager.goToPage(${this.currentPage - 1})">Previous</a>
            </li>
        `;

        // Page numbers
        for (let i = 1; i <= totalPages; i++) {
            if (i === 1 || i === totalPages || (i >= this.currentPage - 2 && i <= this.currentPage + 2)) {
                paginationHTML += `
                    <li class="page-item ${i === this.currentPage ? 'active' : ''}">
                        <a class="page-link" href="#" onclick="scrapedPostsManager.goToPage(${i})">${i}</a>
                    </li>
                `;
            } else if (i === this.currentPage - 3 || i === this.currentPage + 3) {
                paginationHTML += '<li class="page-item disabled"><span class="page-link">...</span></li>';
            }
        }

        // Next button
        paginationHTML += `
            <li class="page-item ${this.currentPage === totalPages ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="scrapedPostsManager.goToPage(${this.currentPage + 1})">Next</a>
            </li>
        `;

        pagination.innerHTML = paginationHTML;
    }

    goToPage(page) {
        const totalPages = Math.ceil(this.filteredPosts.length / this.postsPerPage);
        if (page >= 1 && page <= totalPages) {
            this.currentPage = page;
            this.renderPosts();
            this.renderPagination();
            // Scroll to top
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    }

    async startScraping() {
        const maxPosts = parseInt(document.getElementById('maxPosts').value);
        const pageUrl = document.getElementById('pageUrl').value.trim();

        if (maxPosts < 1 || maxPosts > 200) {
            this.showError('Please enter a number between 1 and 200 for max posts');
            return;
        }

        if (!pageUrl) {
            this.showError('Please enter a LinkedIn page URL to scrape');
            return;
        }

        // Basic URL validation
        if (!pageUrl.includes('linkedin.com')) {
            this.showError('Please enter a valid LinkedIn URL');
            return;
        }

        const data = { 
            max_posts: maxPosts,
            page_url: pageUrl
        };

        try {
            this.setScrapingLoading(true);

            const response = await fetch('/api/scraping/manual', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (response.ok) {
                this.showSuccess(`Scraping completed! ${result.result.posts_scraped} posts scraped.`);
                
                // Close modal and refresh data
                const modal = bootstrap.Modal.getInstance(document.getElementById('scrapingModal'));
                modal.hide();
                
                // Clear form
                document.getElementById('scrapingForm').reset();
                document.getElementById('maxPosts').value = 50;
                document.getElementById('pageUrl').value = 'https://www.linkedin.com/company/international-telecommunication-union/';
                
                // Reload data
                setTimeout(() => {
                    this.loadStats();
                    this.loadPosts();
                }, 1000);
            } else {
                this.showError(result.error || 'Scraping failed');
            }
        } catch (error) {
            console.error('Error starting scraping:', error);
            this.showError('Network error occurred during scraping');
        } finally {
            this.setScrapingLoading(false);
        }
    }

    async viewPostDetails(postId) {
        try {
            const response = await fetch(`/api/scraped-posts/${postId}`);
            if (response.ok) {
                const post = await response.json();
                this.showPostDetails(post);
            } else {
                this.showError('Failed to load post details');
            }
        } catch (error) {
            console.error('Error loading post details:', error);
            this.showError('Error loading post details');
        }
    }

    showPostDetails(post) {
        this.currentPostId = post.id;
        const postDate = new Date(post.post_date).toLocaleString();
        const scrapedDate = new Date(post.processed_date).toLocaleString();
        const engagement = post.engagement_metrics || {};

        const content = `
            <div class="mb-3">
                <h6><strong>Author:</strong></h6>
                <p>${this.escapeHtml(post.author)}</p>
            </div>

            <div class="mb-3">
                <h6><strong>Content:</strong></h6>
                <p class="border p-3 bg-light">${this.escapeHtml(post.content)}</p>
            </div>

            <div class="row mb-3">
                <div class="col-md-6">
                    <h6><strong>Posted Date:</strong></h6>
                    <p>${postDate}</p>
                </div>
                <div class="col-md-6">
                    <h6><strong>Scraped Date:</strong></h6>
                    <p>${scrapedDate}</p>
                </div>
            </div>

            <div class="mb-3">
                <h6><strong>Engagement Metrics:</strong></h6>
                <div class="row">
                    <div class="col-4 text-center">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="text-danger">${engagement.likes || 0}</h5>
                                <small>Likes</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-4 text-center">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="text-primary">${engagement.comments || 0}</h5>
                                <small>Comments</small>
                            </div>
                        </div>
                    </div>
                    <div class="col-4 text-center">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="text-success">${engagement.shares || 0}</h5>
                                <small>Shares</small>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            ${post.source_url ? `
                <div class="mb-3">
                    <h6><strong>Source URL:</strong></h6>
                    <p><a href="${post.source_url}" target="_blank">${post.source_url}</a></p>
                </div>
            ` : ''}
        `;

        document.getElementById('postDetailContent').innerHTML = content;
        const modal = new bootstrap.Modal(document.getElementById('postDetailModal'));
        modal.show();
    }

    async deletePost(postId) {
        if (!confirm('Are you sure you want to delete this post? This action cannot be undone.')) {
            return;
        }

        try {
            const response = await fetch(`/api/scraped-posts/${postId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                this.showSuccess('Post deleted successfully');
                this.loadStats();
                this.loadPosts();
            } else {
                const result = await response.json();
                this.showError(result.error || 'Failed to delete post');
            }
        } catch (error) {
            console.error('Error deleting post:', error);
            this.showError('Error deleting post');
        }
    }

    async deleteCurrentPost() {
        if (this.currentPostId) {
            await this.deletePost(this.currentPostId);
            const modal = bootstrap.Modal.getInstance(document.getElementById('postDetailModal'));
            modal.hide();
        }
    }

    setScrapingLoading(loading) {
        const btn = document.getElementById('startScrapingBtn');
        const spinner = document.getElementById('scrapingSpinner');
        
        if (loading) {
            spinner.style.display = 'inline-block';
            btn.disabled = true;
            btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Scraping...';
        } else {
            spinner.style.display = 'none';
            btn.disabled = false;
            btn.innerHTML = 'Start Scraping';
        }
    }

    showLoading(show) {
        const loadingSpinner = document.getElementById('loadingSpinner');
        const postsContainer = document.getElementById('postsContainer');
        
        if (show) {
            loadingSpinner.style.display = 'block';
            postsContainer.style.display = 'none';
        } else {
            loadingSpinner.style.display = 'none';
            postsContainer.style.display = 'block';
        }
    }

    showSuccess(message) {
        this.showToast(message, 'success');
    }

    showError(message) {
        this.showToast(message, 'error');
    }

    showToast(message, type) {
        // Create toast container if it doesn't exist
        let toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.id = 'toastContainer';
            toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            toastContainer.style.zIndex = '9999';
            document.body.appendChild(toastContainer);
        }

        // Create toast
        const toastId = 'toast_' + Date.now();
        const bgClass = type === 'success' ? 'bg-success' : 'bg-danger';
        
        const toastHTML = `
            <div id="${toastId}" class="toast ${bgClass} text-white" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;

        toastContainer.insertAdjacentHTML('beforeend', toastHTML);
        
        const toast = new bootstrap.Toast(document.getElementById(toastId));
        toast.show();

        // Remove toast element after it's hidden
        document.getElementById(toastId).addEventListener('hidden.bs.toast', function() {
            this.remove();
        });
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    truncateText(text, maxLength) {
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    }
}

// Initialize the manager when the page loads
let scrapedPostsManager;
document.addEventListener('DOMContentLoaded', function() {
    scrapedPostsManager = new ScrapedPostsManager();
});
