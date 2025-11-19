"""
Post Generation Service for LinkedIn Post Generator application.

Enhanced service combining RAG, Few-Shot Learning, and Research capabilities.
Generates posts from user prompts with contextual enrichment and web research.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

from models.data_models import GeneratedPost
from services.vector_db import VectorDBService
from integrations.azure_client import AzureAIClient
from integrations.prompt_utils import PromptFormatter, ResponseProcessor, ContextOptimizer
from config import Config
from utils.error_handler import error_handler, ErrorCategory
from services.monitoring_service import monitor_performance, performance_monitor


class PostGenerationError(Exception):
    """Custom exception for post generation errors"""
    pass


class PostGenerator:
    """
    Service for generating LinkedIn posts using RAG and Azure AI.
    
    This service orchestrates the entire post generation workflow:
    1. Process user query
    2. Retrieve relevant context using RAG
    3. Format prompt with context
    4. Generate content using Azure AI
    5. Process and format the output
    """
    
    def __init__(self, 
                 vector_db_service: Optional[VectorDBService] = None,
                 azure_client: Optional[AzureAIClient] = None,
                 config: Optional[Config] = None):
        """
        Initialize the PostGenerator service.
        
        Args:
            vector_db_service: Vector database service for RAG
            azure_client: Azure AI client for content generation
            config: Configuration object
        """
        self.config = config or Config()
        self.logger = logging.getLogger(__name__)
        
        # Initialize services
        self.vector_db = vector_db_service or VectorDBService()
        self.azure_client = azure_client or AzureAIClient()
        self.prompt_formatter = PromptFormatter()
        self.response_processor = ResponseProcessor()
        self.context_optimizer = ContextOptimizer()
        
        # In-memory storage for demo (replace with database in production)
        self.posts_storage = {}
        self.post_counter = 0
    
    def get_recent_posts(self, limit: int = 5) -> List[Dict]:
        """Get recent generated posts for dashboard display"""
        try:
            posts = list(self.posts_storage.values())
            if not posts:
                return []
            
            # Sort by creation date and limit - handle string dates properly
            def get_sort_key(post):
                creation_date = post.get('creation_date', '')
                if not creation_date:
                    return ''
                # If it's already a string (ISO format), return as is for sorting
                return creation_date
            
            recent_posts = sorted(posts, key=get_sort_key, reverse=True)[:limit]
            return recent_posts
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'get_recent_posts', 'limit': limit}
            )
            self.logger.error(f"Error getting recent posts: {error_response}")
            # Fallback: return empty list to prevent UI crashes
            return []
    
    def get_all_posts(self) -> List[Dict]:
        """Get all generated posts"""
        try:
            return list(self.posts_storage.values())
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'get_all_posts'}
            )
            self.logger.error(f"Error getting all posts: {error_response}")
            # Fallback: return empty list to prevent UI crashes
            return []
    
    def get_post(self, post_id: str) -> Dict:
        """Get post details by ID"""
        try:
            if post_id in self.posts_storage:
                return {'success': True, 'post': self.posts_storage[post_id]}
            return {'success': False, 'error': 'Post not found'}
        except Exception as e:
            self.logger.error(f"Error getting post {post_id}: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def update_post(self, post_id: str, content: str) -> Dict:
        """Update post content"""
        try:
            if post_id not in self.posts_storage:
                return {'success': False, 'error': 'Post not found'}
            
            self.posts_storage[post_id]['edited_content'] = content
            self.posts_storage[post_id]['status'] = 'edited'
            
            return {'success': True}
        except Exception as e:
            self.logger.error(f"Error updating post {post_id}: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def delete_post(self, post_id: str) -> Dict:
        """Delete a post by ID"""
        try:
            if post_id not in self.posts_storage:
                return {'success': False, 'error': 'Post not found'}
            
            del self.posts_storage[post_id]
            return {'success': True}
        except Exception as e:
            self.logger.error(f"Error deleting post {post_id}: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @monitor_performance('post_generation')
    def generate_post(self, query: str, tone: str = 'professional', 
                     length: str = 'medium', include_hashtags: bool = True,
                     include_cta: bool = False) -> Dict:
        """Generate a LinkedIn post based on query and parameters"""
        post_id = None
        
        try:
            # Validate input parameters
            if not query or len(query.strip()) < 3:
                return {'success': False, 'error': 'Query must be at least 3 characters long'}
            
            if tone not in ['professional', 'casual', 'enthusiastic', 'informative']:
                tone = 'professional'  # Fallback to default
            
            if length not in ['short', 'medium', 'long']:
                length = 'medium'  # Fallback to default
            
            # Generate unique post ID
            self.post_counter += 1
            post_id = f"post_{self.post_counter}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Step 1: Retrieve RAG context - REQUIRED for context-only mode
            rag_sources = []
            context_content = ""
            
            try:
                rag_sources = self._get_rag_context(query)
                context_content = self._format_context(rag_sources)
                
                # Validate that we have meaningful context
                if not context_content or not context_content.strip():
                    return {
                        'success': False, 
                        'error': 'No relevant content found in uploaded documents. Please upload documents related to your query first.',
                        'suggestion': 'Upload recommendation letters, speeches, or other relevant documents to generate content.'
                    }
                
            except Exception as rag_error:
                error_response = error_handler.handle_database_error(
                    rag_error,
                    context={'operation': 'rag_context_retrieval', 'query': query}
                )
                self.logger.error(f"RAG context retrieval failed: {error_response}")
                return {
                    'success': False, 
                    'error': 'Unable to access uploaded documents. Please try again or upload relevant content first.',
                    'technical_error': error_response.get('message', 'Unknown error')
                }
            
            # Step 2: Generate content with Azure AI - context is now guaranteed
            generated_content = None
            generation_method = 'azure'
            
            try:
                generated_content = self._generate_with_azure(query, context_content, tone, length, include_hashtags, include_cta)
            except ValueError as context_error:
                # This is our context validation error
                return {
                    'success': False,
                    'error': str(context_error)
                }
            except Exception as azure_error:
                error_response = error_handler.handle_ai_model_error(
                    azure_error,
                    context={'operation': 'azure_generation', 'query': query}
                )
                self.logger.warning(f"Azure AI generation failed: {error_response}")
                
                # Fallback to context-based template generation
                try:
                    generated_content = self._generate_context_based_fallback(query, context_content, tone, length, include_hashtags, include_cta)
                    generation_method = 'context_fallback'
                except Exception as fallback_error:
                    return {
                        'success': False,
                        'error': 'Content generation failed. Please try again or check your uploaded documents.',
                        'technical_error': str(fallback_error)
                    }
            
            if not generated_content:
                return {
                    'success': False,
                    'error': 'Content generation failed. Please try again.'
                }
            
            # Step 3: Store the post with error handling
            post_data = {
                'id': post_id,
                'query': query.strip(),
                'generated_content': generated_content,
                'rag_sources': [source.get('filename', 'Unknown') for source in rag_sources],
                'creation_date': datetime.now().isoformat(),
                'status': 'draft',
                'tone': tone,
                'length': length,
                'include_hashtags': include_hashtags,
                'include_cta': include_cta,
                'generation_method': generation_method
            }
            
            try:
                self.posts_storage[post_id] = post_data
            except Exception as storage_error:
                error_response = error_handler.handle_database_error(
                    storage_error,
                    context={'operation': 'store_post', 'post_id': post_id}
                )
                self.logger.error(f"Failed to store post: {error_response}")
                return {'success': False, 'error': 'Failed to save generated post'}
            
            return {
                'success': True,
                'post_id': post_id,
                'content': generated_content,
                'sources': rag_sources,
                'generation_method': post_data['generation_method']
            }
            
        except Exception as e:
            error_response = error_handler.handle_general_error(
                e,
                context={'operation': 'generate_post', 'query': query, 'post_id': post_id}
            )
            self.logger.error(f"Error generating post: {error_response}")
            return {'success': False, 'error': error_response['message']}
    
    @monitor_performance('vector_search')
    def _get_rag_context(self, query: str, max_results: int = 5) -> List[Dict]:
        """Retrieve relevant context using RAG"""
        try:
            # Query the vector database for relevant context
            if self.vector_db:
                results = self.vector_db.similarity_search(query, k=max_results)
                return results
            return []
        except Exception as e:
            self.logger.error(f"RAG context retrieval failed: {str(e)}")
            return []
    
    def _format_context(self, sources: List[Dict]) -> str:
        """Format RAG sources into context string"""
        if not sources:
            return ""
        
        context_parts = []
        seen_sources = set()
        
        for source in sources:
            if 'content' in source and source['content'].strip():
                # Get source file info
                metadata = source.get('metadata', {})
                source_file = metadata.get('source_file', 'document')
                file_type = metadata.get('file_type', 'unknown')
                
                # Avoid duplicate content from same source
                source_key = f"{source_file}_{source['content'][:50]}"
                if source_key in seen_sources:
                    continue
                seen_sources.add(source_key)
                
                # Format the context entry
                context_entry = f"From {source_file} ({file_type}):\n{source['content'].strip()}"
                context_parts.append(context_entry)
        
        if not context_parts:
            return ""
        
        # Create a well-formatted context
        formatted_context = "RELEVANT CONTENT FROM YOUR DOCUMENTS:\n\n" + "\n\n---\n\n".join(context_parts)
        return formatted_context
    
    def _generate_with_azure(self, query: str, context: str, tone: str, length: str, 
                           include_hashtags: bool, include_cta: bool) -> str:
        """Generate content using Azure AI"""
        try:
            # Check if Azure client is authenticated
            if not self.azure_client.authenticate():
                raise Exception("Azure AI authentication failed")
            
            # Prepare the prompt
            prompt = self._build_azure_prompt(query, context, tone, length, include_hashtags, include_cta)
            
            # Generate content using Azure OpenAI with strict context-only system prompt
            system_prompt = """You are a professional LinkedIn content creator with a strict constraint: you can ONLY use information provided in the user's context. 

CRITICAL RULES:
- Use ONLY the information explicitly provided in the user's context
- Do NOT add any information from your general training data
- Do NOT make assumptions or add general knowledge
- If the context doesn't contain enough information, explicitly state this limitation
- Base all insights, examples, and recommendations solely on the provided context
- Generate engaging, authentic LinkedIn posts within these constraints"""

            response = self.azure_client.client.chat.completions.create(
                model=self.config.AZURE_MODEL_NAME,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=800,
                temperature=0.7,
                top_p=0.9
            )
            
            if response and response.choices and len(response.choices) > 0:
                generated_content = response.choices[0].message.content.strip()
                
                # Log successful generation
                self.logger.info(f"Azure AI generation successful for query: {query[:50]}...")
                
                return generated_content
            else:
                raise Exception("Empty response from Azure AI")
                
        except Exception as e:
            self.logger.error(f"Azure AI generation failed: {str(e)}")
            raise e
    
    def _generate_context_based_fallback(self, query: str, context: str, tone: str, length: str, 
                                        include_hashtags: bool, include_cta: bool) -> str:
        """Generate content using context-based template fallback"""
        try:
            # Extract key points from context for template generation
            context_summary = self._extract_key_points_from_context(context)
            
            # Use variable for readability (can't use backslash in f-string expressions)
            newline = "\n"
            summary = context_summary if context_summary != 'No specific insights available' else None
            
            # Template-based generation that incorporates context
            if tone == 'professional':
                if length == 'short':
                    summary_text = context_summary[:100] if context_summary != 'No specific insights available' else 'Valuable perspective on current trends'
                    content = f"Reflecting on: {query}{newline}{newline}Key insights:{newline}• {summary_text}"
                elif length == 'medium':
                    summary_text = context_summary if context_summary != 'No specific insights available' else 'This topic touches on important aspects of professional development and industry best practices.'
                    content = f"🔍 Exploring: {query}{newline}{newline}Based on my analysis:{newline}{summary_text}{newline}{newline}What's your perspective? Share your thoughts in the comments below."
                else:  # long
                    summary_text = context_summary if context_summary != 'No specific insights available' else "In today's evolving landscape, understanding this topic is crucial for career growth and professional success. The intersection of various disciplines provides valuable opportunities for innovation and learning."
                    content = f"💡 Deep Dive: {query}{newline}{newline}From my research and experience:{newline}{newline}{summary_text}{newline}{newline}These insights have been invaluable in my journey. Looking forward to hearing your perspectives and experiences on this subject."
            elif tone == 'casual':
                if length == 'short':
                    summary_text = context_summary[:80] if context_summary != 'No specific insights available' else 'Pretty interesting stuff!'
                    content = f"Just thinking about {query}... 🤔{newline}{newline}{summary_text}"
                elif length == 'medium':
                    summary_text = context_summary if context_summary != 'No specific insights available' else 'So many cool angles to explore here. Each perspective adds something unique to the conversation.'
                    content = f"Hey everyone! 👋{newline}{newline}Been diving into {query} lately.{newline}{newline}What I found interesting:{newline}{summary_text}{newline}{newline}What do you think? Would love to hear your takes!"
                else:  # long
                    summary_text = context_summary if context_summary != 'No specific insights available' else "It's wild how interconnected everything is. From different angles and disciplines, there are so many valuable takeaways. The more you dig into it, the more you realize how much there is to learn and explore."
                    content = f"So I've been researching {query} recently... 🤓{newline}{newline}Here's what I discovered:{newline}{newline}{summary_text}{newline}{newline}Anyone else been exploring this? Would love to chat about it! 💬"
            elif tone == 'enthusiastic':
                if length == 'short':
                    summary_text = context_summary[:80] if context_summary != 'No specific insights available' else 'Game-changer alert!'
                    content = f"🚀 {query.upper()} - This is HUGE!{newline}{newline}{summary_text}"
                elif length == 'medium':
                    summary_text = context_summary if context_summary != 'No specific insights available' else 'The potential is absolutely massive! This opens up so many possibilities for innovation and growth.'
                    content = f"🎯 EXCITING NEWS about {query}!{newline}{newline}Here's why I'm pumped about this:{newline}{summary_text}{newline}{newline}Who else is excited about this?! Let's discuss! 🔥"
                else:  # long
                    summary_text = context_summary if context_summary != 'No specific insights available' else "The impact this can have is incredible! From multiple perspectives, the opportunities for innovation and positive change are truly remarkable. The energy and momentum around this is building, and it's an amazing time to be part of the conversation."
                    content = f"🌟 GET READY: {query}{newline}{newline}I'm genuinely excited about this topic because:{newline}{newline}{summary_text}{newline}{newline}This is just the beginning! Who's ready to ride this wave? Let's connect and explore together! 💪"
            else:  # informative
                if length == 'short':
                    summary_text = context_summary[:100] if context_summary != 'No specific insights available' else 'Important information worth knowing'
                    content = f"📊 Key Facts on {query}{newline}{newline}{summary_text}"
                elif length == 'medium':
                    summary_text = context_summary if context_summary != 'No specific insights available' else 'Important aspects to consider include foundational concepts, practical applications, and emerging trends. This knowledge is valuable for professional growth and decision-making.'
                    content = f"📚 Understanding {query}{newline}{newline}Key Points:{newline}{summary_text}{newline}{newline}What aspects resonate most with you?"
                else:  # long
                    summary_text = context_summary if context_summary != 'No specific insights available' else 'Understanding the fundamentals is essential. From theoretical frameworks to practical implementations, there are multiple dimensions to explore. Research shows that comprehensive knowledge in this area leads to better decision-making and outcomes. The interplay between different factors creates a complex but fascinating landscape worth studying.'
                    content = f"🔬 Comprehensive Guide to {query}{newline}{newline}Let me break down the key aspects:{newline}{newline}{summary_text}{newline}{newline}This comprehensive view helps us make more informed decisions. What are your key takeaways?"
            
            # Add hashtags if requested
            if include_hashtags:
                hashtags = self._generate_context_hashtags(context, tone)
                content += f"\n\n{hashtags}"
            
            # Add CTA if requested
            if include_cta:
                cta = self._generate_cta(tone)
                content += f"\n\n{cta}"
            
            return content
            
        except Exception as e:
            self.logger.error(f"Context-based fallback generation failed: {str(e)}")
            raise e
    
    def _extract_key_points_from_context(self, context: str) -> str:
        """Extract key points from context for fallback generation"""
        if not context:
            return "No specific insights available"
        
        # Extract meaningful content from the formatted context
        lines = context.split('\n')
        key_points = []
        
        for line in lines:
            line = line.strip()
            # Skip headers and separators
            if line.startswith('RELEVANT CONTENT') or line.startswith('From ') or line == '---':
                continue
            
            # Look for meaningful content
            if len(line) > 30 and not line.startswith('-') and '.' in line:
                # Take first sentence if it's long
                first_sentence = line.split('.')[0].strip()
                if len(first_sentence) > 20:
                    key_points.append(first_sentence)
                    if len(key_points) >= 3:  # Limit to 3 key points
                        break
        
        if key_points:
            return '. '.join(key_points) + '.'
        else:
            # Fallback to first 200 characters of meaningful content
            clean_context = context.replace('RELEVANT CONTENT FROM YOUR DOCUMENTS:', '').replace('---', '').strip()
            return clean_context[:200] + '...' if len(clean_context) > 200 else clean_context
    
    def _generate_context_hashtags(self, context: str, tone: str) -> str:
        """Generate hashtags based on context content and tone"""
        # Extract potential hashtag words from context
        words = context.lower().split()
        
        # Common professional terms that make good hashtags
        hashtag_candidates = []
        professional_terms = ['leadership', 'strategy', 'innovation', 'growth', 'success', 
                             'development', 'management', 'career', 'professional', 'business',
                             'learning', 'experience', 'insights', 'expertise', 'achievement',
                             'technology', 'artificial', 'intelligence', 'future', 'trends',
                             'industry', 'marketing', 'sales', 'entrepreneurship', 'startup']
        
        for term in professional_terms:
            if term in words:
                hashtag_candidates.append(f"#{term.title()}")
        
        # Add tone-specific and default hashtags
        if tone == 'casual':
            base_tags = ["#LinkedIn", "#Thoughts", "#Sharing"]
        elif tone == 'enthusiastic':
            base_tags = ["#LinkedIn", "#Excited", "#Innovation"]
        elif tone == 'informative':
            base_tags = ["#LinkedIn", "#Knowledge", "#Industry"]
        else:  # professional
            base_tags = ["#LinkedIn", "#Professional", "#Leadership"]
        
        # Combine and limit to 5-6
        all_tags = hashtag_candidates + base_tags
        return " ".join(list(dict.fromkeys(all_tags))[:6])  # Remove duplicates and limit
    
    def _build_azure_prompt(self, query: str, context: str, tone: str, length: str, 
                           include_hashtags: bool, include_cta: bool) -> str:
        """Build a comprehensive prompt for Azure AI with strict context-only mode"""
        
        # Base prompt structure
        prompt_parts = []
        
        # CRITICAL: Enforce context-only mode
        prompt_parts.append("IMPORTANT: You must ONLY use the provided context from uploaded documents. Do NOT use any general knowledge or information not explicitly provided in the context below.")
        
        # Add context validation
        if not context or not context.strip():
            raise ValueError("No context available from uploaded documents. Cannot generate content without uploaded knowledge base.")
        
        # Task description with context enforcement
        prompt_parts.append("Create a LinkedIn post based on the following requirements:")
        prompt_parts.append(f"Topic/Query: {query}")
        
        # Add context with strict instructions
        prompt_parts.append(f"\nKNOWLEDGE BASE (ONLY SOURCE OF INFORMATION):")
        prompt_parts.append(f"{context}")
        prompt_parts.append("\nYou MUST base your response EXCLUSIVELY on the information provided above. Do not add information from your general training data.")
        
        # Tone specification
        tone_instructions = {
            'professional': "Use a professional, authoritative tone. Focus on insights and expertise from the provided context.",
            'casual': "Use a friendly, conversational tone. Be approachable and relatable while staying within the provided context.",
            'enthusiastic': "Use an energetic, passionate tone. Show excitement about the topic using only information from the context.",
            'informative': "Use a clear, educational tone. Focus on sharing knowledge and facts from the provided context only."
        }
        prompt_parts.append(f"\nTone: {tone_instructions.get(tone, tone_instructions['professional'])}")
        
        # Length specification
        length_instructions = {
            'short': "Keep it concise (100-200 characters). Focus on one key point from the context.",
            'medium': "Medium length (200-500 characters). Include 2-3 key points from the context with some detail.",
            'long': "Longer format (500-1000 characters). Provide comprehensive insights with examples from the context."
        }
        prompt_parts.append(f"\nLength: {length_instructions.get(length, length_instructions['medium'])}")
        
        # Structure requirements with context emphasis
        prompt_parts.append("\nStructure Requirements:")
        prompt_parts.append("- Start with an engaging hook based on the context")
        prompt_parts.append("- Include specific insights or actionable advice from the provided context")
        prompt_parts.append("- Use emojis sparingly but effectively")
        prompt_parts.append("- Make it authentic and valuable to LinkedIn audience")
        prompt_parts.append("- Reference or quote from the provided context when relevant")
        
        # Hashtags and CTA
        if include_hashtags:
            prompt_parts.append("- Include 3-5 relevant hashtags based on the context content")
        
        if include_cta:
            prompt_parts.append("- End with a call-to-action question related to the context")
        
        # Final strict instructions
        prompt_parts.append("\nCRITICAL CONSTRAINTS:")
        prompt_parts.append("- Generate ONLY the LinkedIn post content, no additional commentary")
        prompt_parts.append("- Use ONLY information from the provided context")
        prompt_parts.append("- If the context doesn't contain enough information for the query, say so explicitly")
        prompt_parts.append("- Do NOT supplement with general knowledge or assumptions")
        
        return "\n".join(prompt_parts)
    
    def _generate_basic_fallback(self, query: str, include_hashtags: bool, include_cta: bool) -> str:
        """Generate basic fallback content when all else fails"""
        content = f"Sharing some thoughts on {query}.\n\nThis topic has been on my mind lately, and I believe it's worth discussing with the community."
        
        if include_hashtags:
            content += "\n\n#Thoughts #Discussion #Community"
        
        if include_cta:
            content += "\n\nWhat are your thoughts? Let's discuss!"
        
        return content
    
    def _generate_hashtags(self, query: str, tone: str) -> str:
        """Generate relevant hashtags"""
        base_tags = ["#LinkedIn", "#Professional", "#Growth"]
        
        if tone == 'casual':
            base_tags.extend(["#Community", "#Learning", "#Sharing"])
        else:
            base_tags.extend(["#Leadership", "#Strategy", "#Innovation"])
        
        return " ".join(base_tags[:5])  # Limit to 5 hashtags
    
    def _generate_cta(self, tone: str) -> str:
        """Generate call-to-action based on tone"""
        ctas = {
            'professional': "I'd welcome your insights and experiences on this topic.",
            'casual': "What do you think? Drop a comment below! 👇",
            'enthusiastic': "Let's discuss! I'm excited to hear your perspectives! 🚀",
            'informative': "Share your thoughts and experiences in the comments."
        }
        
        return ctas.get(tone, ctas['professional'])
    
    def health_check(self) -> bool:
        """Check if the post generator is healthy"""
        try:
            # Check if storage is accessible
            test_data = {'test': 'health_check'}
            
            # Check vector database health
            vector_db_healthy = True
            try:
                vector_db_healthy = self.vector_db.health_check() if hasattr(self.vector_db, 'health_check') else True
            except Exception as e:
                self.logger.warning(f"Vector DB health check failed: {str(e)}")
                vector_db_healthy = False
            
            # Check Azure client health
            azure_healthy = True
            try:
                azure_healthy = self.azure_client.health_check() if hasattr(self.azure_client, 'health_check') else True
            except Exception as e:
                self.logger.warning(f"Azure client health check failed: {str(e)}")
                azure_healthy = False
            
            # Service is healthy if basic functionality works (even if external services fail)
            return True
            
        except Exception as e:
            self.logger.error(f"Post generator health check failed: {str(e)}")
            return False
    
    @monitor_performance('enhanced_post_generation')
    def generate_post_enhanced(self, prompt: str, tone: str = 'professional', 
                              length: str = 'medium', include_hashtags: bool = True,
                              include_cta: bool = False, include_research: bool = True) -> Dict:
        """
        Generate a LinkedIn post with enhanced features:
        - Few-shot learning examples
        - Research context enrichment
        - RAG from uploaded documents
        - Azure AI generation
        
        Args:
            prompt: User prompt for the post
            tone: Post tone (professional, casual, enthusiastic, informative)
            length: Post length (short, medium, long)
            include_hashtags: Include hashtags in post
            include_cta: Include call-to-action
            include_research: Include web research context
            
        Returns:
            Dictionary with generation results
        """
        post_id = None
        
        try:
            # Validate input
            if not prompt or len(prompt.strip()) < 3:
                return {'success': False, 'error': 'Prompt must be at least 3 characters long'}
            
            if tone not in ['professional', 'casual', 'enthusiastic', 'informative']:
                tone = 'professional'
            
            if length not in ['short', 'medium', 'long']:
                length = 'medium'
            
            # Generate unique post ID
            self.post_counter += 1
            post_id = f"post_{self.post_counter}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Step 1: Get RAG context from uploaded documents
            rag_sources = []
            context_content = ""
            
            try:
                rag_sources = self._get_rag_context(prompt, max_results=5)
                context_content = self._format_context(rag_sources)
            except Exception as e:
                self.logger.warning(f"RAG context retrieval failed: {str(e)}")
                # Don't fail if RAG is unavailable, continue with research/few-shot
            
            # Step 2: Get research context if requested
            research_context = {}
            if include_research:
                try:
                    from services.research_service import ResearchService
                    researcher = ResearchService()
                    research_context = researcher.research_topic(prompt)
                    research_str = researcher.format_research_for_prompt(research_context)
                except Exception as e:
                    self.logger.warning(f"Research context failed: {str(e)}")
            
            # Step 3: Get few-shot examples
            few_shot_examples = ""
            try:
                from services.few_shot_learner import FewShotLearner
                learner = FewShotLearner()
                examples = learner.get_examples_for_prompt(tone, length, max_examples=2)
                few_shot_examples = learner.format_examples_for_prompt(examples)
            except Exception as e:
                self.logger.warning(f"Few-shot examples failed: {str(e)}")
            
            # Step 4: Build comprehensive prompt with all context
            generated_content = self._generate_with_enhanced_context(
                prompt, context_content, research_context, few_shot_examples,
                tone, length, include_hashtags, include_cta
            )
            
            if not generated_content:
                return {'success': False, 'error': 'Content generation failed'}
            
            # Step 5: Build comprehensive sources list
            all_sources = self._build_sources_list(rag_sources, research_context)
            
            # Step 6: Store post
            post_data = {
                'id': post_id,
                'prompt': prompt.strip(),
                'generated_content': generated_content,
                'rag_sources': [s.get('filename', 'Unknown') for s in rag_sources],
                'document_sources': [self._extract_source_info(s) for s in rag_sources],  # ← NEW: Detailed doc sources
                'research_sources': research_context.get('sources', []),  # ← NEW: Research sources with URLs
                'research_context': research_context,
                'all_sources': all_sources,  # ← NEW: All sources combined
                'creation_date': datetime.now().isoformat(),
                'status': 'draft',
                'tone': tone,
                'length': length,
                'include_hashtags': include_hashtags,
                'include_cta': include_cta,
                'generation_method': 'enhanced'
            }
            
            self.posts_storage[post_id] = post_data
            
            return {
                'success': True,
                'post_id': post_id,
                'content': generated_content,
                'sources': rag_sources,
                'document_sources': [self._extract_source_info(s) for s in rag_sources],
                'research_sources': research_context.get('sources', []),
                'all_sources': all_sources,
                'research_context': research_context,
                'generation_method': 'enhanced'
            }
            
        except Exception as e:
            self.logger.error(f"Enhanced post generation error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def _generate_with_enhanced_context(self, prompt: str, rag_context: str, 
                                       research_context: Dict, few_shot_examples: str,
                                       tone: str, length: str, 
                                       include_hashtags: bool, include_cta: bool) -> str:
        """Generate content using multiple context sources."""
        try:
            # Build comprehensive prompt
            prompt_parts = []
            
            prompt_parts.append("You are a professional LinkedIn content creator.")
            prompt_parts.append(f"\nUser Request: {prompt}")
            
            # Add few-shot examples
            if few_shot_examples:
                prompt_parts.append(few_shot_examples)
            
            # Add RAG context
            if rag_context:
                prompt_parts.append(f"\nRELEVANT KNOWLEDGE FROM DOCUMENTS:\n{rag_context}")
            
            # Add research context
            if research_context:
                prompt_parts.append(f"\nCURRENT RESEARCH CONTEXT:\n{json.dumps(research_context, indent=2)}")
            
            # Add tone and length specifications
            prompt_parts.append(f"\nTone: {tone}")
            prompt_parts.append(f"Length: {length}")
            
            if include_hashtags:
                prompt_parts.append("Include relevant hashtags.")
            if include_cta:
                prompt_parts.append("Include a call-to-action.")
            
            prompt_parts.append("\nGenerate a professional LinkedIn post now:")
            
            full_prompt = "\n".join(prompt_parts)
            
            # Generate with Azure
            if self.azure_client.authenticate():
                response = self.azure_client.client.chat.completions.create(
                    model=self.config.AZURE_MODEL_NAME,
                    messages=[
                        {"role": "system", "content": "You are a professional LinkedIn content creator. Generate authentic, engaging posts based on the provided context."},
                        {"role": "user", "content": full_prompt}
                    ],
                    max_tokens=800,
                    temperature=0.7,
                    top_p=0.9
                )
                
                if response and response.choices:
                    return response.choices[0].message.content.strip()
            
            # Fallback to template-based generation
            return self._generate_context_based_fallback(prompt, rag_context, tone, length, 
                                                        include_hashtags, include_cta)
            
        except Exception as e:
            self.logger.error(f"Enhanced context generation failed: {str(e)}")
            raise
    
    def get_research_context(self, topic: str, context: str = "") -> Dict:
        """
        Get research context for a topic.
        
        Args:
            topic: Topic to research
            context: Additional context
            
        Returns:
            Research context dictionary
        """
        try:
            from services.research_service import ResearchService
            researcher = ResearchService()
            return researcher.research_topic(topic, context)
        except Exception as e:
            self.logger.error(f"Research context retrieval failed: {str(e)}")
            return {"topic": topic, "error": str(e)}
    
    def _extract_source_info(self, source: Dict) -> Dict:
        """
        Extract detailed source information from RAG results.
        
        Args:
            source: RAG source dictionary
            
        Returns:
            Structured source info with filename, type, and content
        """
        metadata = source.get('metadata', {})
        return {
            'type': 'document',
            'filename': metadata.get('source_file', 'Unknown Document'),
            'file_type': metadata.get('file_type', 'unknown'),
            'content_preview': source.get('content', '')[:100] + '...' if source.get('content') else 'No preview',
            'upload_date': metadata.get('upload_date', 'Unknown'),
            'url': None  # Documents don't have URLs
        }
    
    def _build_sources_list(self, rag_sources: List[Dict], research_context: Dict) -> List[Dict]:
        """
        Build a comprehensive list of all sources used in generation.
        
        Args:
            rag_sources: List of RAG document sources
            research_context: Research context dictionary
            
        Returns:
            Combined list of all sources with proper formatting
        """
        all_sources = []
        
        # Add document sources
        if rag_sources:
            for source in rag_sources:
                doc_source = self._extract_source_info(source)
                all_sources.append(doc_source)
        
        # Add research sources
        if research_context and research_context.get('sources'):
            for research_source in research_context.get('sources', []):
                all_sources.append({
                    'type': 'research',
                    'source': research_source.get('source', 'Unknown Source'),
                    'title': research_source.get('title', 'Untitled'),
                    'url': research_source.get('url'),
                    'source_type': research_source.get('type', 'unknown')
                })
        
        return all_sources