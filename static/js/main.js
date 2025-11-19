/**
 * Main JavaScript file for LinkedIn Post Generator
 * Handles common functionality across all pages
 */

// Global utilities and common functions
class Utils {
    static showLoading() {
        document.getElementById('loadingOverlay').classList.remove('d-none');
    }
    
    static hideLoading() {
        document.getElementById('loadingOverlay').classList.add('d-none');
    }
    
    static showAlert(message, type = 'info') {
        const alertContainer = document.querySelector('.container.mt-3');
        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        alertContainer.appendChild(alert);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, 5000);
    }
    
    static copyToClipboard(text) {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(() => {
                this.showAlert('Content copied to clipboard!', 'success');
            }).catch(() => {
                this.fallbackCopyToClipboard(text);
            });
        } else {
            this.fallbackCopyToClipboard(text);
        }
    }
    
    static fallbackCopyToClipboard(text) {
        const textArea = document.createElement('textarea');
        textArea.value = text;
        textArea.style.position = 'fixed';
        textArea.style.left = '-999999px';
        textArea.style.top = '-999999px';
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        
        try {
            document.execCommand('copy');
            this.showAlert('Content copied to clipboard!', 'success');
        } catch (err) {
            this.showAlert('Failed to copy content. Please copy manually.', 'warning');
        }
        
        document.body.removeChild(textArea);
    }
    
    static formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }
    
    static formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    static debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
    
    static async makeRequest(url, options = {}) {
        try {
            const response = await fetch(url, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('Request failed:', error);
            throw error;
        }
    }
}

// Session management
class SessionManager {
    static checkSession() {
        // Check if session is still valid
        const sessionStart = sessionStorage.getItem('sessionStart');
        if (sessionStart) {
            const now = new Date().getTime();
            const sessionTime = parseInt(sessionStart);
            const twoHours = 2 * 60 * 60 * 1000; // 2 hours in milliseconds
            
            if (now - sessionTime > twoHours) {
                this.expireSession();
            }
        } else {
            sessionStorage.setItem('sessionStart', new Date().getTime().toString());
        }
    }
    
    static expireSession() {
        sessionStorage.clear();
        Utils.showAlert('Your session has expired. Please refresh the page.', 'warning');
    }
    
    static refreshSession() {
        sessionStorage.setItem('sessionStart', new Date().getTime().toString());
    }
}

// Form validation utilities
class FormValidator {
    static validateFile(file, maxSize = 16 * 1024 * 1024, allowedTypes = []) {
        const errors = [];
        
        if (!file) {
            errors.push('Please select a file');
            return errors;
        }
        
        if (file.size > maxSize) {
            errors.push(`File size must be less than ${Utils.formatFileSize(maxSize)}`);
        }
        
        if (allowedTypes.length > 0) {
            const fileExtension = file.name.split('.').pop().toLowerCase();
            if (!allowedTypes.includes(fileExtension)) {
                errors.push(`File type must be one of: ${allowedTypes.join(', ')}`);
            }
        }
        
        return errors;
    }
    
    static validateText(text, minLength = 1, maxLength = 5000) {
        const errors = [];
        
        if (!text || text.trim().length < minLength) {
            errors.push(`Text must be at least ${minLength} characters long`);
        }
        
        if (text && text.length > maxLength) {
            errors.push(`Text must be less than ${maxLength} characters long`);
        }
        
        return errors;
    }
}

// Initialize common functionality when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize session management
    SessionManager.checkSession();
    
    // Refresh session on user activity
    ['click', 'keypress', 'scroll', 'mousemove'].forEach(event => {
        document.addEventListener(event, Utils.debounce(() => {
            SessionManager.refreshSession();
        }, 30000)); // Refresh every 30 seconds of activity
    });
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Add smooth scrolling to anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add fade-in animation to cards
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.classList.add('fade-in');
    });
    
    // Handle navbar active state
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
    
    // Add loading state to forms
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                const originalText = submitBtn.innerHTML;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
                submitBtn.disabled = true;
                
                // Re-enable button after 30 seconds as fallback
                setTimeout(() => {
                    submitBtn.innerHTML = originalText;
                    submitBtn.disabled = false;
                }, 30000);
            }
        });
    });
    
    // Handle copy buttons
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('copy-post-btn') || e.target.closest('.copy-post-btn')) {
            const btn = e.target.classList.contains('copy-post-btn') ? e.target : e.target.closest('.copy-post-btn');
            const content = btn.getAttribute('data-post-content');
            if (content) {
                Utils.copyToClipboard(content);
            }
        }
    });
    
    // Handle delete confirmations
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('delete-post-btn') || e.target.closest('.delete-post-btn') ||
            e.target.classList.contains('delete-file-btn') || e.target.closest('.delete-file-btn')) {
            
            const confirmed = confirm('Are you sure you want to delete this item? This action cannot be undone.');
            if (!confirmed) {
                e.preventDefault();
                e.stopPropagation();
            }
        }
    });
    
    // Auto-hide alerts after 5 seconds
    setTimeout(() => {
        const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(alert => {
            if (alert.parentNode) {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }
        });
    }, 5000);
});

// Scraping management functionality
class ScrapingManager {
    static async getStatus() {
        try {
            const response = await Utils.makeRequest('/api/scraping/status');
            return response;
        } catch (error) {
            console.error('Failed to get scraping status:', error);
            throw error;
        }
    }
    
    static async startScheduled(intervalHours = 24) {
        try {
            const response = await Utils.makeRequest('/api/scraping/start', {
                method: 'POST',
                body: JSON.stringify({ interval_hours: intervalHours })
            });
            return response;
        } catch (error) {
            console.error('Failed to start scheduled scraping:', error);
            throw error;
        }
    }
    
    static async stopScheduled() {
        try {
            const response = await Utils.makeRequest('/api/scraping/stop', {
                method: 'POST'
            });
            return response;
        } catch (error) {
            console.error('Failed to stop scheduled scraping:', error);
            throw error;
        }
    }
    
    static async triggerManual(maxPosts = 50) {
        try {
            const response = await Utils.makeRequest('/api/scraping/manual', {
                method: 'POST',
                body: JSON.stringify({ max_posts: maxPosts })
            });
            return response;
        } catch (error) {
            console.error('Failed to trigger manual scraping:', error);
            throw error;
        }
    }
    
    static updateStatusDisplay(status) {
        const statusElement = document.getElementById('scrapingStatus');
        const lastRunElement = document.getElementById('lastScrapingRun');
        const statsElement = document.getElementById('scrapingStats');
        
        if (statusElement) {
            statusElement.innerHTML = status.active ? 
                '<span class="badge bg-success">Active</span>' : 
                '<span class="badge bg-secondary">Inactive</span>';
        }
        
        if (lastRunElement && status.last_run) {
            lastRunElement.textContent = Utils.formatDate(status.last_run);
        }
        
        if (statsElement) {
            statsElement.innerHTML = `
                <small class="text-muted">
                    Total runs: ${status.total_runs || 0} | 
                    Success rate: ${status.total_runs > 0 ? Math.round((status.successful_runs || 0) / status.total_runs * 100) : 0}% |
                    Posts scraped: ${status.total_posts_scraped || 0}
                </small>
            `;
        }
    }
    
    static async refreshStatus() {
        try {
            const status = await this.getStatus();
            this.updateStatusDisplay(status);
            return status;
        } catch (error) {
            Utils.showAlert('Failed to refresh scraping status', 'warning');
        }
    }
}

// Initialize scraping management if elements exist
document.addEventListener('DOMContentLoaded', function() {
    // Auto-refresh scraping status every 30 seconds if status elements exist
    if (document.getElementById('scrapingStatus')) {
        ScrapingManager.refreshStatus();
        setInterval(() => {
            ScrapingManager.refreshStatus();
        }, 30000);
    }
    
    // Handle scraping control buttons
    const startScrapingBtn = document.getElementById('startScrapingBtn');
    const stopScrapingBtn = document.getElementById('stopScrapingBtn');
    const manualScrapingBtn = document.getElementById('manualScrapingBtn');
    
    if (startScrapingBtn) {
        startScrapingBtn.addEventListener('click', async function() {
            const intervalHours = document.getElementById('scrapingInterval')?.value || 24;
            try {
                Utils.showLoading();
                await ScrapingManager.startScheduled(parseInt(intervalHours));
                Utils.showAlert('Scheduled scraping started successfully', 'success');
                ScrapingManager.refreshStatus();
            } catch (error) {
                Utils.showAlert('Failed to start scheduled scraping', 'danger');
            } finally {
                Utils.hideLoading();
            }
        });
    }
    
    if (stopScrapingBtn) {
        stopScrapingBtn.addEventListener('click', async function() {
            try {
                Utils.showLoading();
                await ScrapingManager.stopScheduled();
                Utils.showAlert('Scheduled scraping stopped successfully', 'success');
                ScrapingManager.refreshStatus();
            } catch (error) {
                Utils.showAlert('Failed to stop scheduled scraping', 'danger');
            } finally {
                Utils.hideLoading();
            }
        });
    }
    
    if (manualScrapingBtn) {
        manualScrapingBtn.addEventListener('click', async function() {
            const maxPosts = document.getElementById('maxPosts')?.value || 50;
            try {
                Utils.showLoading();
                const result = await ScrapingManager.triggerManual(parseInt(maxPosts));
                if (result.result && result.result.success) {
                    Utils.showAlert(`Manual scraping completed: ${result.result.posts_scraped} posts scraped, ${result.result.posts_processed} processed`, 'success');
                } else {
                    Utils.showAlert('Manual scraping completed with errors', 'warning');
                }
                ScrapingManager.refreshStatus();
            } catch (error) {
                Utils.showAlert('Failed to trigger manual scraping', 'danger');
            } finally {
                Utils.hideLoading();
            }
        });
    }
});

// Export utilities for use in other scripts
window.Utils = Utils;
window.SessionManager = SessionManager;
window.FormValidator = FormValidator;
window.ScrapingManager = ScrapingManager;