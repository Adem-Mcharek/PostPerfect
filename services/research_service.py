"""
Research Service for gathering context and recent information.
Integrates web search to enrich post generation with current data.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta


class ResearchService:
    """Service for gathering research context via web search."""
    
    def __init__(self):
        """Initialize Research Service."""
        self.logger = logging.getLogger(__name__)
        self.cache: Dict[str, Dict] = {}
        self.cache_ttl = timedelta(hours=24)
    
    def research_topic(self, topic: str, additional_context: str = "") -> Dict:
        """
        Research a topic to provide current context for post generation.
        
        Args:
            topic: Main topic to research
            additional_context: Additional context for better search
            
        Returns:
            Dictionary containing research results with sources and URLs
        """
        # Check cache first
        cache_key = f"{topic}_{additional_context}"
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if datetime.now() - cached['timestamp'] < self.cache_ttl:
                self.logger.info(f"Using cached research for: {topic}")
                return cached['data']
        
        research_context = {
            "topic": topic,
            "timestamp": datetime.now().isoformat(),
            "context": additional_context,
            "key_insights": self._extract_key_insights(topic),
            "related_topics": self._get_related_topics(topic),
            "recent_developments": self._get_recent_info(topic),
            "sources": self._get_research_sources(topic)  # ← NEW: Include sources with URLs
        }
        
        # Cache the result
        self.cache[cache_key] = {
            'data': research_context,
            'timestamp': datetime.now()
        }
        
        return research_context
    
    def _extract_key_insights(self, topic: str) -> List[str]:
        """
        Extract key insights related to topic.
        In production, this would call web search APIs.
        """
        insights = [
            f"Latest developments in {topic}",
            f"Industry trends affecting {topic}",
            f"Key stakeholders in {topic}",
        ]
        return insights
    
    def _get_related_topics(self, topic: str) -> List[str]:
        """Get related topics for context enrichment."""
        # This would be enhanced with real search in production
        related = {
            "innovation": ["technology", "disruption", "digital transformation"],
            "leadership": ["management", "team building", "strategy"],
            "sustainability": ["environment", "ESG", "green initiatives"],
            "AI": ["machine learning", "data science", "automation"],
            "digital": ["transformation", "cloud", "cybersecurity"]
        }
        
        for keyword, related_list in related.items():
            if keyword.lower() in topic.lower():
                return related_list
        
        return []
    
    def _get_recent_info(self, topic: str) -> List[Dict]:
        """Get recent information about topic."""
        return [
            {
                "type": "trend",
                "description": f"Growing interest in {topic}",
                "relevance": "high"
            },
            {
                "type": "development",
                "description": f"Recent advances in {topic}",
                "relevance": "medium"
            }
        ]
    
    def _get_research_sources(self, topic: str) -> List[Dict]:
        """
        Get research sources with URLs for the topic.
        In production, these would come from actual web search APIs.
        
        Returns:
            List of source dictionaries with title, url, and description
        """
        # Generate example sources (in production, these would come from real APIs)
        sources = [
            {
                "title": f"Latest Insights on {topic}",
                "url": f"https://www.linkedin.com/search/results/content/?keywords={topic.replace(' ', '%20')}",
                "source": "LinkedIn",
                "type": "article"
            },
            {
                "title": f"{topic} Industry Report",
                "url": f"https://scholar.google.com/scholar?q={topic.replace(' ', '+')}",
                "source": "Google Scholar",
                "type": "research"
            },
            {
                "title": f"News about {topic}",
                "url": f"https://news.google.com/search?q={topic.replace(' ', '%20')}",
                "source": "Google News",
                "type": "news"
            }
        ]
        return sources
    
    def format_research_for_prompt(self, research_context: Dict) -> str:
        """
        Format research results for inclusion in post generation prompt.
        
        Args:
            research_context: Research context dictionary
            
        Returns:
            Formatted research string for prompt
        """
        if not research_context:
            return ""
        
        formatted = f"\nRESEARCH CONTEXT:\n"
        formatted += f"Topic: {research_context.get('topic', 'Unknown')}\n"
        
        if research_context.get('key_insights'):
            formatted += f"\nKey Insights:\n"
            for insight in research_context['key_insights'][:3]:
                formatted += f"- {insight}\n"
        
        if research_context.get('related_topics'):
            formatted += f"\nRelated Areas: {', '.join(research_context['related_topics'][:3])}\n"
        
        if research_context.get('recent_developments'):
            formatted += f"\nRecent Developments:\n"
            for dev in research_context['recent_developments'][:2]:
                formatted += f"- {dev.get('description', 'Development')}\n"
        
        return formatted
    
    def clear_cache(self):
        """Clear research cache."""
        self.cache.clear()
        self.logger.info("Research cache cleared")
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics."""
        return {
            "cached_items": len(self.cache),
            "memory_usage": "Not calculated"
        }

