"""
Prompt formatting and response processing utilities for Azure AI integration
"""
import re
from typing import List, Dict, Optional
from datetime import datetime


class PromptFormatter:
    """Utility class for formatting prompts for LinkedIn post generation"""
    
    @staticmethod
    def format_linkedin_post_prompt(query: str, context: str = "", 
                                  style: str = "professional") -> str:
        """
        Format a prompt for LinkedIn post generation with context-only constraint
        
        Args:
            query: User's request or topic
            context: RAG context from uploaded files (REQUIRED)
            style: Writing style (professional, casual, thought-leadership)
            
        Returns:
            Formatted prompt string
        """
        if not context or not context.strip():
            raise ValueError("Context is required for content generation. Please upload relevant documents first.")
        
        context_section = f"""KNOWLEDGE BASE (ONLY SOURCE OF INFORMATION):
{context}

CRITICAL CONSTRAINT: You MUST use ONLY the information provided above. Do not add any information from your general training data or make assumptions beyond what is explicitly stated in the context.
"""
        
        base_prompt = f"""Create a LinkedIn post based on the following request: {query}

Style: {style}

Requirements:
- Keep it engaging and professional
- Use 2-4 relevant hashtags based on the context content
- Include a call-to-action when appropriate
- Length: 100-300 words
- Use line breaks for readability
- Base ALL content on the provided context only
- If the context doesn't contain sufficient information for the request, state this explicitly

IMPORTANT: Generate content using ONLY the information from the knowledge base above.
"""
        
        return context_section + base_prompt
    
    @staticmethod
    def format_rag_context(context_chunks: List[Dict]) -> str:
        """
        Format RAG context chunks into a coherent context string
        
        Args:
            context_chunks: List of context dictionaries with 'content' and 'metadata'
            
        Returns:
            Formatted context string
        """
        if not context_chunks:
            return ""
        
        formatted_chunks = []
        
        for i, chunk in enumerate(context_chunks, 1):
            content = chunk.get('content', '').strip()
            metadata = chunk.get('metadata', {})
            
            if not content:
                continue
            
            # Add source information if available
            source_info = ""
            if 'source' in metadata:
                source_info = f" (Source: {metadata['source']})"
            elif 'filename' in metadata:
                source_info = f" (File: {metadata['filename']})"
            
            formatted_chunks.append(f"{i}. {content}{source_info}")
        
        return "\n\n".join(formatted_chunks)
    
    @staticmethod
    def format_system_prompt(role: str = "linkedin_expert") -> str:
        """
        Format system prompt based on role
        
        Args:
            role: The role for the AI (linkedin_expert, content_creator, etc.)
            
        Returns:
            System prompt string
        """
        prompts = {
            "linkedin_expert": """You are a LinkedIn content expert who creates engaging, professional posts with a strict constraint: you can ONLY use information provided in the user's context.

CRITICAL RULES:
- Use ONLY the information explicitly provided in the user's context
- Do NOT add any information from your general training data
- Do NOT make assumptions or add general knowledge
- If the context doesn't contain enough information, explicitly state this limitation
- Generate engaging, authentic LinkedIn posts within these constraints""",
            
            "content_creator": """You are a skilled content creator specializing in professional social media with a strict constraint: you can ONLY use information provided in the user's context.

CRITICAL RULES:
- Use ONLY the information explicitly provided in the user's context
- Do NOT add any information from your general training data
- Transform the provided context into engaging, accessible content
- If the context is insufficient, state this explicitly""",
            
            "thought_leader": """You are a thought leader who creates insightful, forward-thinking content. 
You provide valuable perspectives on industry trends and professional development."""
        }
        
        return prompts.get(role, prompts["linkedin_expert"])


class ResponseProcessor:
    """Utility class for processing and formatting AI responses"""
    
    @staticmethod
    def clean_linkedin_post(raw_content: str) -> str:
        """
        Clean and format raw AI output into a proper LinkedIn post
        
        Args:
            raw_content: Raw content from AI model
            
        Returns:
            Cleaned and formatted LinkedIn post
        """
        if not raw_content:
            return ""
        
        # Remove common AI response prefixes
        prefixes_to_remove = [
            "Here's a LinkedIn post:",
            "Here is a LinkedIn post:",
            "LinkedIn post:",
            "Post:",
            "Here's the post:",
            "Here is the post:"
        ]
        
        cleaned = raw_content.strip()
        for prefix in prefixes_to_remove:
            if cleaned.lower().startswith(prefix.lower()):
                cleaned = cleaned[len(prefix):].strip()
                # Remove any remaining colons and whitespace
                if cleaned.startswith(':'):
                    cleaned = cleaned[1:].strip()
                break
        
        # Clean up formatting
        lines = [line.strip() for line in cleaned.split('\n')]
        
        # Remove empty lines at the beginning and end
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        
        # Ensure proper spacing between paragraphs
        formatted_lines = []
        prev_line_empty = False
        
        for line in lines:
            if not line:  # Empty line
                if not prev_line_empty and formatted_lines:
                    formatted_lines.append("")
                prev_line_empty = True
            else:
                formatted_lines.append(line)
                prev_line_empty = False
        
        return '\n\n'.join([line for line in '\n'.join(formatted_lines).split('\n\n') if line.strip()])
    
    @staticmethod
    def extract_hashtags(content: str) -> List[str]:
        """
        Extract hashtags from content
        
        Args:
            content: Text content to extract hashtags from
            
        Returns:
            List of hashtags (without # symbol)
        """
        hashtag_pattern = r'#(\w+)'
        hashtags = re.findall(hashtag_pattern, content)
        return list(set(hashtags))  # Remove duplicates
    
    @staticmethod
    def validate_linkedin_post(content: str) -> Dict[str, any]:
        """
        Validate LinkedIn post content and provide feedback
        
        Args:
            content: LinkedIn post content to validate
            
        Returns:
            Dictionary with validation results and suggestions
        """
        validation_result = {
            'is_valid': True,
            'warnings': [],
            'suggestions': [],
            'stats': {}
        }
        
        # Check length
        word_count = len(content.split())
        char_count = len(content)
        
        validation_result['stats'] = {
            'word_count': word_count,
            'character_count': char_count,
            'hashtag_count': len(ResponseProcessor.extract_hashtags(content))
        }
        
        # Length validation
        if word_count < 50:
            validation_result['warnings'].append("Post might be too short for good engagement")
        elif word_count > 400:
            validation_result['warnings'].append("Post might be too long - consider breaking into multiple posts")
        
        # Hashtag validation
        hashtags = ResponseProcessor.extract_hashtags(content)
        if len(hashtags) == 0:
            validation_result['suggestions'].append("Consider adding 2-4 relevant hashtags")
        elif len(hashtags) > 5:
            validation_result['warnings'].append("Too many hashtags might reduce reach")
        
        # Check for call-to-action
        cta_indicators = [
            'what do you think', 'share your thoughts', 'let me know',
            'comment below', 'thoughts?', 'agree?', 'disagree?',
            'what\'s your experience', 'have you tried', 'check out'
        ]
        
        has_cta = any(indicator in content.lower() for indicator in cta_indicators)
        if not has_cta:
            validation_result['suggestions'].append("Consider adding a call-to-action to encourage engagement")
        
        # Check for professional tone
        unprofessional_words = ['awesome', 'super cool', 'amazing', 'incredible']
        found_unprofessional = [word for word in unprofessional_words if word in content.lower()]
        if found_unprofessional:
            validation_result['suggestions'].append(
                f"Consider more professional alternatives to: {', '.join(found_unprofessional)}"
            )
        
        return validation_result
    
    @staticmethod
    def format_post_with_metadata(content: str, metadata: Optional[Dict] = None) -> Dict:
        """
        Format post with additional metadata for storage/display
        
        Args:
            content: The LinkedIn post content
            metadata: Additional metadata about the post
            
        Returns:
            Dictionary with formatted post and metadata
        """
        if metadata is None:
            metadata = {}
        
        validation = ResponseProcessor.validate_linkedin_post(content)
        
        return {
            'content': ResponseProcessor.clean_linkedin_post(content),
            'hashtags': ResponseProcessor.extract_hashtags(content),
            'word_count': validation['stats']['word_count'],
            'character_count': validation['stats']['character_count'],
            'created_at': datetime.now().isoformat(),
            'validation': validation,
            'metadata': metadata
        }


class ContextOptimizer:
    """Utility class for optimizing RAG context for better AI responses"""
    
    @staticmethod
    def rank_context_chunks(query: str, context_chunks: List[Dict], 
                          max_chunks: int = 5) -> List[Dict]:
        """
        Rank and filter context chunks based on relevance to query
        
        Args:
            query: User's query
            context_chunks: List of context chunks with content and metadata
            max_chunks: Maximum number of chunks to return
            
        Returns:
            Ranked list of most relevant context chunks
        """
        if not context_chunks:
            return []
        
        query_words = set(query.lower().split())
        
        # Score each chunk based on word overlap and other factors
        scored_chunks = []
        
        for chunk in context_chunks:
            content = chunk.get('content', '').lower()
            content_words = set(content.split())
            
            # Calculate relevance score
            word_overlap = len(query_words.intersection(content_words))
            content_length = len(content.split())
            
            # Normalize score
            relevance_score = word_overlap / max(len(query_words), 1)
            
            # Bonus for recent content
            metadata = chunk.get('metadata', {})
            recency_bonus = 0
            if 'date' in metadata:
                # Add logic for recency bonus if needed
                pass
            
            # Bonus for specific content types
            type_bonus = 0
            if metadata.get('type') == 'speech':
                type_bonus = 0.1
            elif metadata.get('type') == 'recommendation':
                type_bonus = 0.05
            
            total_score = relevance_score + recency_bonus + type_bonus
            
            scored_chunks.append({
                'chunk': chunk,
                'score': total_score,
                'word_overlap': word_overlap,
                'content_length': content_length
            })
        
        # Sort by score and return top chunks
        scored_chunks.sort(key=lambda x: x['score'], reverse=True)
        
        return [item['chunk'] for item in scored_chunks[:max_chunks]]
    
    @staticmethod
    def optimize_context_length(context: str, max_tokens: int = 2000) -> str:
        """
        Optimize context length to fit within token limits
        
        Args:
            context: Context string to optimize
            max_tokens: Maximum number of tokens (approximate)
            
        Returns:
            Optimized context string
        """
        # Rough approximation: 1 token ≈ 4 characters
        max_chars = max_tokens * 4
        
        if len(context) <= max_chars:
            return context
        
        # Try to cut at sentence boundaries
        sentences = context.split('. ')
        optimized = ""
        
        for sentence in sentences:
            if len(optimized + sentence + '. ') <= max_chars:
                optimized += sentence + '. '
            else:
                break
        
        # If we couldn't fit any complete sentences, truncate
        if not optimized:
            optimized = context[:max_chars] + "..."
        
        return optimized.strip()
    
    @staticmethod
    def merge_similar_contexts(context_chunks: List[Dict], 
                             similarity_threshold: float = 0.8) -> List[Dict]:
        """
        Merge similar context chunks to avoid redundancy
        
        Args:
            context_chunks: List of context chunks
            similarity_threshold: Threshold for considering chunks similar
            
        Returns:
            List of merged context chunks
        """
        if len(context_chunks) <= 1:
            return context_chunks
        
        merged_chunks = []
        used_indices = set()
        
        for i, chunk1 in enumerate(context_chunks):
            if i in used_indices:
                continue
            
            content1 = chunk1.get('content', '').lower()
            words1 = set(content1.split())
            
            similar_chunks = [chunk1]
            used_indices.add(i)
            
            for j, chunk2 in enumerate(context_chunks[i+1:], i+1):
                if j in used_indices:
                    continue
                
                content2 = chunk2.get('content', '').lower()
                words2 = set(content2.split())
                
                # Calculate similarity
                intersection = len(words1.intersection(words2))
                union = len(words1.union(words2))
                similarity = intersection / union if union > 0 else 0
                
                if similarity >= similarity_threshold:
                    similar_chunks.append(chunk2)
                    used_indices.add(j)
            
            # Merge similar chunks
            if len(similar_chunks) > 1:
                merged_content = " ".join([chunk.get('content', '') for chunk in similar_chunks])
                merged_metadata = similar_chunks[0].get('metadata', {}).copy()
                merged_metadata['merged_from'] = len(similar_chunks)
                
                merged_chunks.append({
                    'content': merged_content,
                    'metadata': merged_metadata
                })
            else:
                merged_chunks.append(chunk1)
        
        return merged_chunks