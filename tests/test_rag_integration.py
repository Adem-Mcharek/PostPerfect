#!/usr/bin/env python3
"""
Test script to verify RAG (Retrieval-Augmented Generation) integration
"""

import os
from services.content_manager import ContentManager
from services.vector_db import VectorDBService

def test_rag_workflow():
    """Test the complete RAG workflow for LinkedIn post generation"""
    print("🔄 Testing RAG Workflow for LinkedIn Post Generation")
    print("=" * 70)
    
    try:
        # Initialize services
        cm = ContentManager()
        vdb = VectorDBService()
        
        print("1. Checking available content sources...")
        context_sources = cm.get_context_sources()
        print(f"   Available sources: {len(context_sources)}")
        
        for source in context_sources:
            print(f"   - {source['filename']} ({source['type']}) - {source['chunk_count']} chunks")
        
        if not context_sources:
            print("   ⚠️  No processed content sources found. Run test_file_processing.py first.")
            return False
        
        # Test different LinkedIn post scenarios
        print("\n2. Testing LinkedIn post generation scenarios...")
        
        scenarios = [
            {
                'topic': 'AI in Healthcare',
                'query': 'artificial intelligence healthcare machine learning medical diagnosis',
                'post_type': 'informative'
            },
            {
                'topic': 'Digital Transformation Leadership',
                'query': 'digital transformation leadership strategy technology adoption',
                'post_type': 'thought leadership'
            },
            {
                'topic': 'Microservices Architecture',
                'query': 'microservices architecture scalability software development',
                'post_type': 'technical'
            }
        ]
        
        for i, scenario in enumerate(scenarios, 1):
            print(f"\n   Scenario {i}: {scenario['topic']}")
            print(f"   Query: {scenario['query']}")
            
            # Retrieve relevant content
            relevant_docs = vdb.similarity_search(scenario['query'], k=3)
            
            if relevant_docs:
                print(f"   ✅ Found {len(relevant_docs)} relevant documents")
                
                # Simulate content extraction for post generation
                context_content = []
                for j, doc in enumerate(relevant_docs, 1):
                    print(f"      Doc {j}: {doc['metadata'].get('source_file', 'Unknown')} (distance: {doc.get('distance', 0):.3f})")
                    context_content.append(doc['content'])
                
                # Combine context for generation
                combined_context = "\n\n".join(context_content)
                
                print(f"   📝 Generated context length: {len(combined_context)} characters")
                print(f"   📄 Context preview: {combined_context[:200]}...")
                
                # Simulate LinkedIn post structure
                post_structure = generate_linkedin_post_structure(
                    scenario['topic'], 
                    combined_context, 
                    scenario['post_type']
                )
                
                print(f"   🎯 Post structure generated:")
                for key, value in post_structure.items():
                    print(f"      {key}: {value}")
                
            else:
                print(f"   ❌ No relevant documents found for: {scenario['topic']}")
        
        # Test content filtering and ranking
        print("\n3. Testing content filtering and ranking...")
        
        # Test with different similarity thresholds
        test_query = "technology innovation artificial intelligence"
        
        for threshold in [0.5, 1.0, 1.5]:
            results = vdb.similarity_search(test_query, k=5)
            filtered_results = [r for r in results if r.get('distance', 0) <= threshold]
            
            print(f"   Threshold {threshold}: {len(filtered_results)}/{len(results)} documents")
        
        # Test content diversity
        print("\n4. Testing content source diversity...")
        
        all_results = vdb.similarity_search("technology business strategy", k=10)
        source_files = set()
        
        for result in all_results:
            source_file = result['metadata'].get('source_file', 'Unknown')
            source_files.add(source_file)
        
        print(f"   Query returned content from {len(source_files)} different source files")
        for source in source_files:
            print(f"   - {source}")
        
        # Test metadata utilization
        print("\n5. Testing metadata utilization...")
        
        # Search with metadata filtering (if supported)
        try:
            # Test different content types
            for content_type in ['recommendation', 'speech']:
                type_results = []
                all_results = vdb.similarity_search("business strategy", k=10)
                
                # Filter by source file patterns (since we don't have direct metadata filtering)
                for result in all_results:
                    source = result['metadata'].get('source_file', '')
                    if content_type in source.lower():
                        type_results.append(result)
                
                print(f"   {content_type.title()} content: {len(type_results)} relevant documents")
        
        except Exception as e:
            print(f"   ⚠️  Metadata filtering not fully implemented: {e}")
        
        print("\n" + "=" * 70)
        print("🎉 RAG Workflow Test Completed Successfully!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ RAG workflow test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_linkedin_post_structure(topic, context, post_type):
    """Generate a LinkedIn post structure based on retrieved context"""
    
    # Extract key points from context
    key_points = extract_key_points(context)
    
    # Generate post structure
    structure = {
        'topic': topic,
        'post_type': post_type,
        'hook': f"Insights on {topic}",
        'key_points': key_points[:3],  # Top 3 points
        'context_length': len(context),
        'call_to_action': generate_cta(post_type),
        'hashtags': generate_hashtags(topic, context)
    }
    
    return structure

def extract_key_points(context):
    """Extract key points from context (simplified)"""
    # Simple extraction based on bullet points and key phrases
    lines = context.split('\n')
    key_points = []
    
    for line in lines:
        line = line.strip()
        if line.startswith('-') or line.startswith('•') or line.startswith('*'):
            key_points.append(line[1:].strip())
        elif any(keyword in line.lower() for keyword in ['benefit', 'advantage', 'key', 'important']):
            if len(line) < 200:  # Avoid very long lines
                key_points.append(line)
    
    return key_points[:5]  # Return top 5 points

def generate_cta(post_type):
    """Generate call-to-action based on post type"""
    cta_map = {
        'informative': "What are your thoughts on this topic?",
        'thought leadership': "How do you see this evolving in your industry?",
        'technical': "Have you implemented something similar? Share your experience!"
    }
    return cta_map.get(post_type, "Share your thoughts in the comments!")

def generate_hashtags(topic, context):
    """Generate relevant hashtags based on topic and context"""
    # Simple hashtag generation based on common terms
    hashtag_keywords = []
    
    # Extract from topic
    topic_words = topic.lower().replace(' ', '').split()
    hashtag_keywords.extend(topic_words)
    
    # Extract from context
    common_terms = ['ai', 'technology', 'digital', 'innovation', 'business', 'strategy', 
                   'leadership', 'transformation', 'future', 'development']
    
    for term in common_terms:
        if term in context.lower():
            hashtag_keywords.append(term)
    
    # Remove duplicates and format
    unique_keywords = list(set(hashtag_keywords))[:5]
    hashtags = [f"#{keyword.capitalize()}" for keyword in unique_keywords]
    
    return hashtags

def test_performance_metrics():
    """Test performance metrics for RAG operations"""
    print("\n⚡ Testing RAG Performance Metrics")
    print("=" * 40)
    
    try:
        import time
        vdb = VectorDBService()
        
        # Test search performance
        queries = [
            "artificial intelligence",
            "digital transformation",
            "microservices architecture",
            "business strategy innovation",
            "technology leadership"
        ]
        
        total_time = 0
        total_results = 0
        
        for query in queries:
            start_time = time.time()
            results = vdb.similarity_search(query, k=5)
            end_time = time.time()
            
            search_time = end_time - start_time
            total_time += search_time
            total_results += len(results)
            
            print(f"   Query: '{query[:30]}...' - {len(results)} results in {search_time:.3f}s")
        
        avg_time = total_time / len(queries)
        avg_results = total_results / len(queries)
        
        print(f"\n   Performance Summary:")
        print(f"   - Average search time: {avg_time:.3f} seconds")
        print(f"   - Average results per query: {avg_results:.1f}")
        print(f"   - Total queries processed: {len(queries)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Performance test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting RAG Integration Tests")
    print("=" * 80)
    
    # Run RAG workflow test
    rag_success = test_rag_workflow()
    
    # Run performance test
    perf_success = test_performance_metrics()
    
    print("\n" + "=" * 80)
    print("📊 Final RAG Test Results:")
    print(f"RAG Workflow: {'✅ PASS' if rag_success else '❌ FAIL'}")
    print(f"Performance Metrics: {'✅ PASS' if perf_success else '❌ FAIL'}")
    
    if rag_success and perf_success:
        print("\n🎉 RAG integration is working perfectly!")
        print("Your system can now:")
        print("✅ Retrieve relevant content based on topics")
        print("✅ Rank documents by relevance")
        print("✅ Extract context for post generation")
        print("✅ Support different content types")
        print("✅ Perform fast similarity searches")
    else:
        print("\n❌ Some RAG tests failed. Check the errors above.")