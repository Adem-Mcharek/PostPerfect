"""
Unit tests for prompt formatting and response processing utilities
"""
import pytest
from datetime import datetime
from integrations.prompt_utils import (
    PromptFormatter, 
    ResponseProcessor, 
    ContextOptimizer
)


class TestPromptFormatter:
    """Test prompt formatting utilities"""
    
    def test_format_linkedin_post_prompt_basic(self):
        """Test basic LinkedIn post prompt formatting"""
        query = "Write about AI trends"
        result = PromptFormatter.format_linkedin_post_prompt(query)
        
        assert query in result
        assert "professional" in result
        assert "hashtags" in result
        assert "100-300 words" in result
    
    def test_format_linkedin_post_prompt_with_context(self):
        """Test LinkedIn post prompt formatting with context"""
        query = "Write about AI trends"
        context = "Recent AI breakthrough in healthcare"
        
        result = PromptFormatter.format_linkedin_post_prompt(query, context)
        
        assert query in result
        assert context in result
        assert "Context from your uploaded files" in result
        assert "incorporate relevant information" in result
    
    def test_format_linkedin_post_prompt_different_styles(self):
        """Test LinkedIn post prompt with different styles"""
        query = "Write about leadership"
        
        styles = ["professional", "casual", "thought-leadership"]
        
        for style in styles:
            result = PromptFormatter.format_linkedin_post_prompt(query, style=style)
            assert f"Style: {style}" in result
    
    def test_format_rag_context_empty(self):
        """Test RAG context formatting with empty input"""
        result = PromptFormatter.format_rag_context([])
        assert result == ""
    
    def test_format_rag_context_basic(self):
        """Test basic RAG context formatting"""
        context_chunks = [
            {"content": "First piece of content", "metadata": {}},
            {"content": "Second piece of content", "metadata": {"source": "file1.txt"}}
        ]
        
        result = PromptFormatter.format_rag_context(context_chunks)
        
        assert "1. First piece of content" in result
        assert "2. Second piece of content (Source: file1.txt)" in result
    
    def test_format_rag_context_with_filename(self):
        """Test RAG context formatting with filename metadata"""
        context_chunks = [
            {"content": "Content from file", "metadata": {"filename": "document.pdf"}}
        ]
        
        result = PromptFormatter.format_rag_context(context_chunks)
        
        assert "1. Content from file (File: document.pdf)" in result
    
    def test_format_rag_context_skip_empty(self):
        """Test RAG context formatting skips empty content"""
        context_chunks = [
            {"content": "Valid content", "metadata": {}},
            {"content": "", "metadata": {}},
            {"content": "   ", "metadata": {}},
            {"content": "Another valid content", "metadata": {}}
        ]
        
        result = PromptFormatter.format_rag_context(context_chunks)
        
        assert "1. Valid content" in result
        assert "2. Another valid content" in result
        assert result.count("\n\n") == 1  # Only two valid chunks
    
    def test_format_system_prompt_default(self):
        """Test system prompt formatting with default role"""
        result = PromptFormatter.format_system_prompt()
        
        assert "LinkedIn content expert" in result
        assert "professional" in result
        assert "engaging" in result
    
    def test_format_system_prompt_different_roles(self):
        """Test system prompt formatting with different roles"""
        roles = {
            "linkedin_expert": "LinkedIn content expert",
            "content_creator": "skilled content creator",
            "thought_leader": "thought leader"
        }
        
        for role, expected_text in roles.items():
            result = PromptFormatter.format_system_prompt(role)
            assert expected_text in result
    
    def test_format_system_prompt_unknown_role(self):
        """Test system prompt formatting with unknown role defaults to linkedin_expert"""
        result = PromptFormatter.format_system_prompt("unknown_role")
        
        assert "LinkedIn content expert" in result


class TestResponseProcessor:
    """Test response processing utilities"""
    
    def test_clean_linkedin_post_basic(self):
        """Test basic LinkedIn post cleaning"""
        raw_content = "Here's a LinkedIn post:\n\nThis is the actual content."
        
        result = ResponseProcessor.clean_linkedin_post(raw_content)
        
        assert result == "This is the actual content."
        assert "Here's a LinkedIn post:" not in result
    
    def test_clean_linkedin_post_multiple_prefixes(self):
        """Test cleaning with different prefixes"""
        prefixes = [
            "Here's a LinkedIn post:",
            "Here is a LinkedIn post:",
            "LinkedIn post:",
            "Post:",
            "Here's the post:",
            "Here is the post:"
        ]
        
        for prefix in prefixes:
            raw_content = f"{prefix}\n\nActual content here."
            result = ResponseProcessor.clean_linkedin_post(raw_content)
            assert result == "Actual content here."
            assert prefix not in result
    
    def test_clean_linkedin_post_formatting(self):
        """Test LinkedIn post formatting cleanup"""
        raw_content = """
        
        This is paragraph one.
        
        
        This is paragraph two.
        
        
        """
        
        result = ResponseProcessor.clean_linkedin_post(raw_content)
        
        assert result == "This is paragraph one.\n\nThis is paragraph two."
    
    def test_clean_linkedin_post_empty(self):
        """Test cleaning empty content"""
        assert ResponseProcessor.clean_linkedin_post("") == ""
        assert ResponseProcessor.clean_linkedin_post("   ") == ""
        assert ResponseProcessor.clean_linkedin_post(None) == ""
    
    def test_extract_hashtags_basic(self):
        """Test basic hashtag extraction"""
        content = "This is a post about #AI and #Technology #Innovation"
        
        hashtags = ResponseProcessor.extract_hashtags(content)
        
        assert set(hashtags) == {"AI", "Technology", "Innovation"}
    
    def test_extract_hashtags_duplicates(self):
        """Test hashtag extraction removes duplicates"""
        content = "Post about #AI and #Technology and #AI again"
        
        hashtags = ResponseProcessor.extract_hashtags(content)
        
        assert set(hashtags) == {"AI", "Technology"}
        assert len(hashtags) == 2
    
    def test_extract_hashtags_none(self):
        """Test hashtag extraction with no hashtags"""
        content = "This post has no hashtags"
        
        hashtags = ResponseProcessor.extract_hashtags(content)
        
        assert hashtags == []
    
    def test_validate_linkedin_post_good_post(self):
        """Test validation of a good LinkedIn post"""
        content = """This is a well-structured LinkedIn post about professional development. 
        It has good length and includes relevant hashtags.
        
        What are your thoughts on continuous learning? #ProfessionalDevelopment #Learning"""
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        assert result['is_valid'] is True
        assert result['stats']['word_count'] > 20
        assert result['stats']['hashtag_count'] == 2
        assert len(result['warnings']) == 0
    
    def test_validate_linkedin_post_too_short(self):
        """Test validation of too short post"""
        content = "Short post #AI"
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        assert "too short" in result['warnings'][0]
    
    def test_validate_linkedin_post_too_long(self):
        """Test validation of too long post"""
        content = " ".join(["word"] * 450) + " #AI"
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        assert any("too long" in warning for warning in result['warnings'])
    
    def test_validate_linkedin_post_no_hashtags(self):
        """Test validation suggests hashtags when missing"""
        content = "This is a good length post about professional topics but has no hashtags."
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        assert any("hashtags" in suggestion for suggestion in result['suggestions'])
    
    def test_validate_linkedin_post_too_many_hashtags(self):
        """Test validation warns about too many hashtags"""
        content = "Post with many hashtags #AI #Tech #Innovation #Future #Growth #Success #Business"
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        assert any("many hashtags" in warning for warning in result['warnings'])
    
    def test_validate_linkedin_post_no_cta(self):
        """Test validation suggests call-to-action"""
        content = "This is a post about AI trends in business. It's informative but doesn't ask for engagement. #AI #Business"
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        assert any("call-to-action" in suggestion for suggestion in result['suggestions'])
    
    def test_validate_linkedin_post_has_cta(self):
        """Test validation recognizes call-to-action"""
        content = "This is a post about AI trends. What do you think about these developments? #AI #Technology"
        
        result = ResponseProcessor.validate_linkedin_post(content)
        
        # Should not suggest adding CTA
        cta_suggestions = [s for s in result['suggestions'] if "call-to-action" in s]
        assert len(cta_suggestions) == 0
    
    def test_format_post_with_metadata_basic(self):
        """Test formatting post with metadata"""
        content = "Test post content #AI #Technology"
        metadata = {"source": "test", "author": "user"}
        
        result = ResponseProcessor.format_post_with_metadata(content, metadata)
        
        assert result['content'] == content
        assert result['hashtags'] == ["AI", "Technology"]
        assert result['word_count'] == 3
        assert 'created_at' in result
        assert result['metadata'] == metadata
        assert 'validation' in result
    
    def test_format_post_with_metadata_no_metadata(self):
        """Test formatting post without metadata"""
        content = "Test post content"
        
        result = ResponseProcessor.format_post_with_metadata(content)
        
        assert result['content'] == content
        assert result['metadata'] == {}
        assert 'validation' in result


class TestContextOptimizer:
    """Test context optimization utilities"""
    
    def test_rank_context_chunks_empty(self):
        """Test ranking with empty context chunks"""
        result = ContextOptimizer.rank_context_chunks("test query", [])
        assert result == []
    
    def test_rank_context_chunks_basic(self):
        """Test basic context chunk ranking"""
        query = "AI machine learning"
        context_chunks = [
            {"content": "This is about artificial intelligence and machine learning", "metadata": {}},
            {"content": "This is about cooking recipes", "metadata": {}},
            {"content": "Machine learning algorithms are powerful AI tools", "metadata": {}}
        ]
        
        result = ContextOptimizer.rank_context_chunks(query, context_chunks, max_chunks=2)
        
        assert len(result) == 2
        # First result should be most relevant (contains both AI and machine learning)
        assert "artificial intelligence and machine learning" in result[0]['content']
    
    def test_rank_context_chunks_with_bonuses(self):
        """Test context ranking with type bonuses"""
        query = "leadership"
        context_chunks = [
            {"content": "leadership skills", "metadata": {"type": "recommendation"}},
            {"content": "leadership principles", "metadata": {"type": "speech"}},
            {"content": "leadership basics", "metadata": {}}
        ]
        
        result = ContextOptimizer.rank_context_chunks(query, context_chunks)
        
        # Speech should rank higher due to bonus
        assert result[0]['metadata'].get('type') == 'speech'
    
    def test_rank_context_chunks_max_limit(self):
        """Test context ranking respects max_chunks limit"""
        query = "test"
        context_chunks = [
            {"content": f"test content {i}", "metadata": {}} for i in range(10)
        ]
        
        result = ContextOptimizer.rank_context_chunks(query, context_chunks, max_chunks=3)
        
        assert len(result) == 3
    
    def test_optimize_context_length_within_limit(self):
        """Test context optimization when within limit"""
        context = "Short context that fits within limits"
        
        result = ContextOptimizer.optimize_context_length(context, max_tokens=100)
        
        assert result == context
    
    def test_optimize_context_length_exceeds_limit(self):
        """Test context optimization when exceeding limit"""
        # Create long context
        sentences = [f"This is sentence number {i}." for i in range(100)]
        context = " ".join(sentences)
        
        result = ContextOptimizer.optimize_context_length(context, max_tokens=50)
        
        assert len(result) < len(context)
        assert result.endswith('.')  # Should end at sentence boundary
    
    def test_optimize_context_length_no_sentences(self):
        """Test context optimization with no sentence boundaries"""
        context = "a" * 1000  # Long string without sentence boundaries
        
        result = ContextOptimizer.optimize_context_length(context, max_tokens=50)
        
        assert len(result) <= 50 * 4 + 3  # max_chars + "..."
        assert result.endswith("...")
    
    def test_merge_similar_contexts_no_similarity(self):
        """Test merging contexts with no similarity"""
        context_chunks = [
            {"content": "artificial intelligence machine learning", "metadata": {}},
            {"content": "cooking recipes food preparation", "metadata": {}},
            {"content": "sports football basketball", "metadata": {}}
        ]
        
        result = ContextOptimizer.merge_similar_contexts(context_chunks)
        
        assert len(result) == 3  # No merging should occur
    
    def test_merge_similar_contexts_high_similarity(self):
        """Test merging contexts with high similarity"""
        context_chunks = [
            {"content": "machine learning artificial intelligence", "metadata": {"source": "file1"}},
            {"content": "artificial intelligence machine learning algorithms", "metadata": {"source": "file2"}},
            {"content": "cooking recipes", "metadata": {"source": "file3"}}
        ]
        
        result = ContextOptimizer.merge_similar_contexts(context_chunks, similarity_threshold=0.5)
        
        assert len(result) == 2  # First two should be merged
        # Check that merged content contains both original contents
        merged_chunk = next(chunk for chunk in result if 'merged_from' in chunk['metadata'])
        assert "machine learning" in merged_chunk['content']
        assert "artificial intelligence" in merged_chunk['content']
        assert merged_chunk['metadata']['merged_from'] == 2
    
    def test_merge_similar_contexts_single_chunk(self):
        """Test merging with single context chunk"""
        context_chunks = [
            {"content": "single chunk content", "metadata": {}}
        ]
        
        result = ContextOptimizer.merge_similar_contexts(context_chunks)
        
        assert len(result) == 1
        assert result[0] == context_chunks[0]
    
    def test_merge_similar_contexts_empty(self):
        """Test merging with empty context chunks"""
        result = ContextOptimizer.merge_similar_contexts([])
        assert result == []