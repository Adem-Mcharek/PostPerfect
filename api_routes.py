"""
API routes for LinkedIn Post Generator
Handles REST API endpoints for file uploads, post generation, and content management
"""

from flask import Blueprint, request, jsonify, session
from werkzeug.utils import secure_filename
import logging
import traceback
from datetime import datetime

from services.content_manager import ContentManager
from services.post_generator import PostGenerator
from services.scheduler_manager import scheduler_manager
from utils.error_handler import ErrorHandler
from utils.file_validation import FileValidator

# Create API blueprint
api = Blueprint('api', __name__, url_prefix='/api')

# Initialize services
content_manager = ContentManager()
post_generator = PostGenerator()
error_handler = ErrorHandler()
file_validator = FileValidator()

logger = logging.getLogger(__name__)

@api.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload requests"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        file_type = request.form.get('file_type')
        description = request.form.get('description', '')
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file_type:
            return jsonify({'error': 'File type is required'}), 400
        
        # Validate file with type information
        validation_result = file_validator.validate_upload_file(file, file_type)
        if not validation_result['valid']:
            return jsonify({'error': validation_result['error']}), 400
        
        # Process upload
        result = content_manager.upload_file(file, file_type, description)
        
        if result.get('success'):
            return jsonify({
                'message': 'File uploaded successfully',
                'file_id': result['file_id'],
                'filename': result['filename']
            }), 200
        else:
            return jsonify({'error': result.get('error', 'Upload failed')}), 500
            
    except Exception as e:
        logger.error(f"Upload error: {str(e)}\n{traceback.format_exc()}")
        error_response = error_handler.handle_upload_error(e)
        return jsonify(error_response), 500

@api.route('/generate', methods=['POST'])
def generate_post():
    """Handle post generation requests with prompt, research, and few-shot learning"""
    try:
        data = request.get_json()
        
        if not data or 'prompt' not in data:
            return jsonify({'error': 'Prompt is required'}), 400
        
        prompt = data['prompt'].strip()
        if len(prompt) < 10:
            return jsonify({'error': 'Prompt must be at least 10 characters long'}), 400
        
        # Extract generation parameters
        tone = data.get('tone', 'professional')
        length = data.get('length', 'medium')
        include_hashtags = data.get('include_hashtags', True)
        include_cta = data.get('include_cta', False)
        include_research = data.get('include_research', True)  # New feature
        
        # Generate post with enhanced capabilities
        result = post_generator.generate_post_enhanced(
            prompt=prompt,
            tone=tone,
            length=length,
            include_hashtags=include_hashtags,
            include_cta=include_cta,
            include_research=include_research
        )
        
        if result['success']:
            return jsonify({
                'id': result['post_id'],
                'prompt': prompt,
                'generated_content': result['content'],
                'rag_sources': result.get('sources', []),
                'research_context': result.get('research_context', {}),
                'creation_date': datetime.now().isoformat(),
                'status': 'draft'
            }), 200
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logger.error(f"Generation error: {str(e)}\n{traceback.format_exc()}")
        error_response = error_handler.handle_ai_model_error(e)
        return jsonify(error_response), 500

@api.route('/posts/<post_id>/edit', methods=['PUT'])
def edit_post(post_id):
    """Handle post editing requests"""
    try:
        data = request.get_json()
        
        if not data or 'content' not in data:
            return jsonify({'error': 'Content is required'}), 400
        
        content = data['content'].strip()
        if not content:
            return jsonify({'error': 'Content cannot be empty'}), 400
        
        # Update post
        result = post_generator.update_post(post_id, content)
        
        if result['success']:
            return jsonify({
                'message': 'Post updated successfully',
                'post_id': post_id
            }), 200
        else:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        logger.error(f"Edit error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to update post'}), 500

@api.route('/posts/<post_id>', methods=['GET'])
def get_post(post_id):
    """Get post details"""
    try:
        result = post_generator.get_post(post_id)
        
        if result['success']:
            return jsonify(result['post']), 200
        else:
            return jsonify({'error': result['error']}), 404
            
    except Exception as e:
        logger.error(f"Get post error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve post'}), 500

@api.route('/posts/<post_id>', methods=['DELETE'])
def delete_post(post_id):
    """Delete a post"""
    try:
        result = post_generator.delete_post(post_id)
        
        if result['success']:
            return jsonify({'message': 'Post deleted successfully'}), 200
        else:
            return jsonify({'error': result['error']}), 404
            
    except Exception as e:
        logger.error(f"Delete post error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to delete post'}), 500

@api.route('/posts', methods=['GET'])
def list_posts():
    """List all posts with optional filtering"""
    try:
        status = request.args.get('status')
        limit = request.args.get('limit', type=int)
        
        result = post_generator.get_all_posts()
        
        # Apply status filter
        if status:
            result = [p for p in result if p.get('status') == status]
        
        # Apply limit
        if limit:
            result = result[:limit]
        
        return jsonify({'posts': result}), 200
        
    except Exception as e:
        logger.error(f"List posts error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve posts'}), 500

@api.route('/posts/recent', methods=['GET'])
def get_recent_posts():
    """Get recent posts"""
    try:
        limit = request.args.get('limit', 10, type=int)
        result = post_generator.get_recent_posts(limit)
        
        return jsonify({'posts': result}), 200
        
    except Exception as e:
        logger.error(f"Get recent posts error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve posts'}), 500

@api.route('/files/<file_id>', methods=['GET'])
def get_file(file_id):
    """Get file details"""
    try:
        result = content_manager.get_file(file_id)
        
        if result['success']:
            return jsonify(result['file']), 200
        else:
            return jsonify({'error': result['error']}), 404
            
    except Exception as e:
        logger.error(f"Get file error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve file'}), 500

@api.route('/files/<file_id>/content', methods=['GET'])
def get_file_content(file_id):
    """Get file content for preview"""
    try:
        result = content_manager.get_file_content(file_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'content': result['content'],
                'filename': result.get('filename', 'Unknown')
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 404
            
    except Exception as e:
        logger.error(f"Get file content error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve file content'
        }), 500

@api.route('/files/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """Delete a file"""
    try:
        result = content_manager.delete_file(file_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': 'File deleted successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result['error']
            }), 404
            
    except Exception as e:
        logger.error(f"Delete file error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': 'Failed to delete file'
        }), 500

@api.route('/files', methods=['GET'])
def list_files():
    """List all files with optional filtering"""
    try:
        file_type = request.args.get('file_type')
        processed_only = request.args.get('processed_only', 'false').lower() == 'true'
        
        result = content_manager.get_uploaded_files()
        
        # Apply filters
        if file_type:
            result = [f for f in result if f.get('file_type') == file_type]
        
        if processed_only:
            result = [f for f in result if f.get('processed', False)]
        
        return jsonify({'files': result}), 200
        
    except Exception as e:
        logger.error(f"List files error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve files'}), 500

@api.route('/files/recent', methods=['GET'])
def get_recent_files():
    """Get recent files"""
    try:
        limit = request.args.get('limit', 10, type=int)
        result = content_manager.get_recent_files(limit)
        
        return jsonify({'files': result}), 200
        
    except Exception as e:
        logger.error(f"Get recent files error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve files'}), 500

@api.route('/files/stats', methods=['GET'])
def get_storage_stats():
    """Get storage statistics"""
    try:
        stats = content_manager.get_storage_stats()
        return jsonify(stats), 200
        
    except Exception as e:
        logger.error(f"Get storage stats error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve storage statistics'}), 500

@api.route('/context/sources', methods=['GET'])
def get_context_sources():
    """Get available context sources"""
    try:
        result = content_manager.get_context_sources()
        
        return jsonify({'sources': result}), 200
        
    except Exception as e:
        logger.error(f"Get context sources error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve context sources'}), 500

@api.route('/context/validate', methods=['GET'])
def validate_context_availability():
    """Validate if context is available for generation"""
    try:
        context_summary = content_manager.get_context_summary()
        
        # Also check vector database directly
        vector_db_stats = post_generator.vector_db.get_collection_stats()
        vector_db_count = vector_db_stats.get('document_count', 0)
        
        response = {
            'ready_for_generation': context_summary['ready_for_generation'] and vector_db_count > 0,
            'total_sources': context_summary['total_sources'],
            'recommendations': context_summary['recommendations'],
            'speeches': context_summary['speeches'],
            'vector_db_documents': vector_db_count,
            'message': 'Ready to generate content' if (context_summary['ready_for_generation'] and vector_db_count > 0)
                      else 'Please upload documents to enable content generation',
            'sources': context_summary['sources']
        }
        
        status_code = 200 if response['ready_for_generation'] else 400
        return jsonify(response), status_code
        
    except Exception as e:
        logger.error(f"Context validation error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to validate context availability'}), 500

@api.route('/scraping/status', methods=['GET'])
def get_scraping_status():
    """Get current scraping status and statistics"""
    try:
        stats = scheduler_manager.get_scraping_stats()
        return jsonify(stats), 200
        
    except Exception as e:
        logger.error(f"Get scraping status error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve scraping status'}), 500

@api.route('/scraping/start', methods=['POST'])
def start_scraping():
    """Start scheduled scraping"""
    try:
        data = request.get_json() or {}
        interval_hours = data.get('interval_hours', 24)
        
        # Validate interval
        if not isinstance(interval_hours, int) or interval_hours < 1 or interval_hours > 168:  # Max 1 week
            return jsonify({'error': 'Interval must be between 1 and 168 hours'}), 400
        
        success = scheduler_manager.start_scheduled_scraping(interval_hours)
        
        if success:
            return jsonify({
                'message': 'Scheduled scraping started successfully',
                'interval_hours': interval_hours
            }), 200
        else:
            return jsonify({'error': 'Failed to start scheduled scraping'}), 500
            
    except Exception as e:
        logger.error(f"Start scraping error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to start scheduled scraping'}), 500

@api.route('/scraping/stop', methods=['POST'])
def stop_scraping():
    """Stop scheduled scraping"""
    try:
        success = scheduler_manager.stop_scheduled_scraping()
        
        if success:
            return jsonify({'message': 'Scheduled scraping stopped successfully'}), 200
        else:
            return jsonify({'error': 'Failed to stop scheduled scraping'}), 500
            
    except Exception as e:
        logger.error(f"Stop scraping error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to stop scheduled scraping'}), 500

@api.route('/scraping/manual', methods=['POST'])
def trigger_manual_scraping():
    """Trigger manual scraping operation with page URL"""
    try:
        data = request.get_json() or {}
        max_posts = data.get('max_posts', 50)
        page_url = data.get('page_url')
        
        # Validate max_posts
        if not isinstance(max_posts, int) or max_posts < 1 or max_posts > 200:
            return jsonify({'error': 'max_posts must be between 1 and 200'}), 400
        
        # Validate page URL
        if not page_url:
            return jsonify({'error': 'page_url is required'}), 400
        
        if not isinstance(page_url, str) or 'linkedin.com' not in page_url:
            return jsonify({'error': 'page_url must be a valid LinkedIn URL'}), 400
        
        logger.info(f"Manual scraping for URL: {page_url}")
        
        result = scheduler_manager.trigger_manual_scraping(max_posts, page_url)
        
        if result['success']:
            return jsonify({
                'message': 'Manual scraping completed successfully',
                'result': result
            }), 200
        else:
            return jsonify({
                'error': 'Manual scraping failed',
                'details': result.get('error', 'Unknown error')
            }), 500
            
    except Exception as e:
        logger.error(f"Manual scraping error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to trigger manual scraping'}), 500

@api.route('/scraped-posts', methods=['GET'])
def get_scraped_posts():
    """Get all scraped posts with optional filtering"""
    try:
        limit = request.args.get('limit', type=int)
        
        # Get scraped posts from scheduler manager
        scraped_posts = scheduler_manager.get_scraped_posts(limit)
        
        # Convert to dict format for JSON response
        posts_data = []
        for post in scraped_posts:
            post_dict = post.to_dict()
            posts_data.append(post_dict)
        
        return jsonify({
            'posts': posts_data,
            'count': len(posts_data)
        }), 200
        
    except Exception as e:
        logger.error(f"Get scraped posts error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve scraped posts'}), 500

@api.route('/scraped-posts/<post_id>', methods=['GET'])
def get_scraped_post(post_id):
    """Get a specific scraped post by ID"""
    try:
        scraped_post = scheduler_manager.get_scraped_post_by_id(post_id)
        
        if scraped_post:
            return jsonify(scraped_post.to_dict()), 200
        else:
            return jsonify({'error': 'Scraped post not found'}), 404
            
    except Exception as e:
        logger.error(f"Get scraped post error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve scraped post'}), 500

@api.route('/scraped-posts/<post_id>', methods=['DELETE'])
def delete_scraped_post(post_id):
    """Delete a scraped post"""
    try:
        success = scheduler_manager.delete_scraped_post(post_id)
        
        if success:
            return jsonify({'message': 'Scraped post deleted successfully'}), 200
        else:
            return jsonify({'error': 'Failed to delete scraped post or post not found'}), 404
            
    except Exception as e:
        logger.error(f"Delete scraped post error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to delete scraped post'}), 500

@api.route('/scraped-posts/stats', methods=['GET'])
def get_scraped_posts_stats():
    """Get statistics about scraped posts"""
    try:
        # Get all scraped posts
        all_posts = scheduler_manager.get_scraped_posts()
        
        # Calculate basic statistics
        total_posts = len(all_posts)
        
        if total_posts == 0:
            return jsonify({
                'total_posts': 0,
                'latest_scraping': None,
                'authors': {},
                'engagement_stats': {}
            }), 200
        
        # Get latest scraping date
        latest_post = max(all_posts, key=lambda p: p.processed_date)
        latest_scraping = latest_post.processed_date.isoformat()
        
        # Count posts by author
        authors = {}
        total_likes = 0
        total_comments = 0
        total_shares = 0
        
        for post in all_posts:
            # Count authors
            author = post.author
            authors[author] = authors.get(author, 0) + 1
            
            # Sum engagement metrics
            engagement = post.engagement_metrics
            total_likes += engagement.get('likes', 0)
            total_comments += engagement.get('comments', 0)
            total_shares += engagement.get('shares', 0)
        
        # Calculate average engagement
        avg_likes = total_likes / total_posts if total_posts > 0 else 0
        avg_comments = total_comments / total_posts if total_posts > 0 else 0
        avg_shares = total_shares / total_posts if total_posts > 0 else 0
        
        return jsonify({
            'total_posts': total_posts,
            'latest_scraping': latest_scraping,
            'authors': dict(sorted(authors.items(), key=lambda x: x[1], reverse=True)[:10]),  # Top 10 authors
            'engagement_stats': {
                'total_likes': total_likes,
                'total_comments': total_comments,
                'total_shares': total_shares,
                'avg_likes': round(avg_likes, 2),
                'avg_comments': round(avg_comments, 2),
                'avg_shares': round(avg_shares, 2)
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Get scraped posts stats error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to retrieve scraped posts statistics'}), 500

@api.route('/research', methods=['POST'])
def research_topic():
    """Research a topic to get contextual information for post generation"""
    try:
        data = request.get_json()
        
        if not data or 'topic' not in data:
            return jsonify({'error': 'Topic is required'}), 400
        
        topic = data['topic'].strip()
        context = data.get('context', '')
        
        # Get research context
        research_result = post_generator.get_research_context(topic, context)
        
        return jsonify({
            'success': True,
            'topic': topic,
            'research': research_result
        }), 200
            
    except Exception as e:
        logger.error(f"Research error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'error': 'Research failed', 'details': str(e)}), 500

@api.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check service health
        vector_db_healthy = False
        try:
            vector_db_healthy = post_generator.vector_db.health_check()
        except Exception as e:
            logger.warning(f"Vector DB health check failed: {str(e)}")
        
        azure_ai_healthy = False
        try:
            azure_ai_healthy = post_generator.azure_client.authenticate()
        except Exception as e:
            logger.warning(f"Azure AI health check failed: {str(e)}")
        
        services = {
            'content_manager': content_manager.health_check(),
            'post_generator': post_generator.health_check(),
            'scheduled_scraping': scheduler_manager.is_scraping_active(),
            'vector_db': vector_db_healthy,
            'azure_ai': azure_ai_healthy
        }
        
        # Overall status is healthy if core services are working
        core_services_healthy = all([
            services['content_manager'],
            services['post_generator'],
            services['vector_db']
        ])
        
        health_status = {
            'status': 'healthy' if core_services_healthy else 'degraded',
            'timestamp': datetime.now().isoformat(),
            'services': services
        }
        
        return jsonify(health_status), 200
        
    except Exception as e:
        logger.error(f"Health check error: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

# Error handlers for API blueprint
@api.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Bad request'}), 400

@api.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@api.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500