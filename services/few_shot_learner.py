"""
Few-Shot Learning module for post generation.
Learns from example posts to improve generated content quality and consistency.
"""

import json
import logging
from typing import List, Dict, Optional
from pathlib import Path


class FewShotLearner:
    """Manages few-shot examples for post generation guidance."""
    
    def __init__(self, examples_file: Optional[str] = None):
        """
        Initialize Few-Shot Learner.
        
        Args:
            examples_file: Path to JSON file containing example posts
        """
        self.logger = logging.getLogger(__name__)
        self.examples: List[Dict] = []
        self.categories: Dict[str, List[Dict]] = {}
        
        if examples_file and Path(examples_file).exists():
            self.load_examples(examples_file)
        else:
            self._init_default_examples()
    
    def _init_default_examples(self):
        """Initialize with default professional LinkedIn post examples."""
        self.examples = [
            {
                "id": "example_1",
                "title": "Industry insight post",
                "content": "Excited to share insights on the latest developments in our industry. After working with teams across the globe, I've learned that collaboration is key to innovation. Whether it's adapting to new technologies or navigating market changes, success comes from staying curious and learning together. What insights have you gained recently?",
                "style": "reflective",
                "length": "medium",
                "tone": "professional"
            },
            {
                "id": "example_2",
                "title": "Thought leadership",
                "content": "The future of our field is being shaped by those willing to embrace change. From my experience in leading cross-functional teams, I've seen that the most successful organizations prioritize continuous learning and adaptation. Today's challenges are tomorrow's opportunities. I'm grateful for the teams and partners who push us to think differently every day.",
                "style": "leadership",
                "length": "medium",
                "tone": "professional"
            },
            {
                "id": "example_3",
                "title": "Achievement celebration",
                "content": "Honored to celebrate this milestone with an incredible team. This achievement reflects the dedication, collaboration, and innovation we bring to everything we do. I'm grateful to work with professionals who are committed to excellence and making a real impact. Looking forward to the next chapter of growth and opportunity.",
                "style": "celebratory",
                "length": "short",
                "tone": "professional"
            }
        ]
        self._categorize_examples()
    
    def load_examples(self, file_path: str):
        """Load examples from JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.examples = data if isinstance(data, list) else data.get('examples', [])
            self._categorize_examples()
            self.logger.info(f"Loaded {len(self.examples)} few-shot examples from {file_path}")
        except Exception as e:
            self.logger.error(f"Failed to load examples: {e}")
            self._init_default_examples()
    
    def _categorize_examples(self):
        """Categorize examples by style and length."""
        self.categories = {}
        for example in self.examples:
            style = example.get('style', 'default')
            length = example.get('length', 'medium')
            
            if style not in self.categories:
                self.categories[style] = []
            self.categories[style].append(example)
    
    def get_examples_for_prompt(self, 
                               style: str = 'professional',
                               length: str = 'medium',
                               max_examples: int = 2) -> List[Dict]:
        """
        Get relevant examples for prompt construction.
        
        Args:
            style: Writing style (professional, casual, enthusiastic, etc.)
            length: Post length (short, medium, long)
            max_examples: Maximum number of examples to return
            
        Returns:
            List of relevant examples
        """
        relevant = []
        
        # First try to find by style
        if style in self.categories:
            relevant = [ex for ex in self.categories[style] 
                       if ex.get('length') == length]
        
        # If not enough, broaden search
        if len(relevant) < max_examples:
            for cat_examples in self.categories.values():
                for ex in cat_examples:
                    if ex.get('length') == length and ex not in relevant:
                        relevant.append(ex)
                        if len(relevant) >= max_examples:
                            break
                if len(relevant) >= max_examples:
                    break
        
        # Final fallback
        if len(relevant) < max_examples:
            relevant.extend(self.examples[:max_examples - len(relevant)])
        
        return relevant[:max_examples]
    
    def format_examples_for_prompt(self, examples: List[Dict]) -> str:
        """
        Format examples into a string for inclusion in prompts.
        
        Args:
            examples: List of example posts
            
        Returns:
            Formatted string with examples
        """
        if not examples:
            return ""
        
        formatted = "\n\nEXAMPLE POSTS (Study the style and structure):\n"
        for i, ex in enumerate(examples, 1):
            formatted += f"\nExample {i}:\n"
            formatted += f"{ex.get('content', '')}\n"
            formatted += f"[Style: {ex.get('style', 'professional')}, Length: {ex.get('length', 'medium')}]\n"
        
        return formatted
    
    def add_example(self, post_content: str, metadata: Dict = None):
        """
        Add a new example to the collection.
        
        Args:
            post_content: The post text
            metadata: Optional metadata (style, length, tone, etc.)
        """
        example = {
            "id": f"learned_{len(self.examples) + 1}",
            "content": post_content,
            **(metadata or {})
        }
        self.examples.append(example)
        self._categorize_examples()
        self.logger.info(f"Added new example: {example['id']}")

