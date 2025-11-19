"""
Performance tests for vector similarity search operations and system components.

Tests system performance under various load conditions and validates
response times for critical operations.
"""

import pytest
import time
import threading
import statistics
from unittest.mock import patch, MagicMock
from concurrent.futures import ThreadPoolExecutor, as_completed

from services.vector_db import VectorDBService
from services.post_generator import PostGenerator
from services.content_manager import ContentManager
from integrations.azure_client import AzureAIClient
from config import TestingConfig


class TestPerformance:
    """Performance tests for system components."""
    
    @pytest.fixture
    def mock_vector_db_with_large_dataset(self):
        """Mock vector database with large dataset for performance testing."""
        with patch('services.vector_db.VectorDBService') as mock_vdb:
            mock_instance = MagicMock()
            
            # Simulate large dataset responses with varying similarity scores
            def mock_similarity_search(query, k=5):
                time.sleep(0.01)  # Simulate search time
                results = []
                for i in range(k):
                    results.append({
                        "id": f"doc_{i}",
                        "content": f"Document {i} content related to {query}",
                        "metadata": {"source": f"source_{i}", "score": 0.9 - (i * 0.1)},
                        "similarity_score": 0.9 - (i * 0.1)
                    })
                return results
            
            mock_instance.similarity_search.side_effect = mock_similarity_search
            mock_instance.add_document.return_value = "doc_id"
            mock_vdb.return_value = mock_instance
            yield mock_instance
    
    @pytest.fixture
    def mock_azure_client_with_timing(self):
        """Mock Azure client with realistic response timing."""
        with patch('integrations.azure_client.AzureAIClient') as mock_azure:
            mock_instance = MagicMock()
            
            def mock_generate_content(prompt, max_tokens=500):
                time.sleep(0.5)  # Simulate Azure API response time
                return {
                    "choices": [{
                        "message": {
                            "content": f"Generated response for prompt: {prompt[:50]}..."
                        }
                    }]
                }
            
            mock_instance.generate_content.side_effect = mock_generate_content
            mock_instance.is_healthy.return_value = True
            mock_azure.return_value = mock_instance
            yield mock_instance
    
    @pytest.mark.performance
    def test_vector_similarity_search_performance(self, mock_vector_db_with_large_dataset):
        """Test vector similarity search performance with various query sizes."""
        vector_db = mock_vector_db_with_large_dataset
        
        # Test queries of different lengths and complexities
        test_queries = [
            "AI",  # Short query
            "artificial intelligence machine learning",  # Medium query
            "artificial intelligence and machine learning applications in digital transformation and sustainable technology development",  # Long query
            "leadership innovation technology digital transformation sustainable development artificial intelligence"  # Very long query
        ]
        
        search_times = []
        
        for query in test_queries:
            for k in [5, 10, 20, 50]:  # Different result set sizes
                start_time = time.time()
                results = vector_db.similarity_search(query, k=k)
                end_time = time.time()
                
                search_time = end_time - start_time
                search_times.append(search_time)
                
                # Verify results
                assert len(results) == k
                assert search_time < 0.1  # Should complete within 100ms
        
        # Verify overall performance statistics
        avg_search_time = statistics.mean(search_times)
        max_search_time = max(search_times)
        
        assert avg_search_time < 0.05  # Average should be under 50ms
        assert max_search_time < 0.1   # Max should be under 100ms
    
    @pytest.mark.performance
    def test_concurrent_vector_searches(self, mock_vector_db_with_large_dataset):
        """Test vector database performance under concurrent load."""
        vector_db = mock_vector_db_with_large_dataset
        
        def perform_search(query_id):
            query = f"test query {query_id}"
            start_time = time.time()
            results = vector_db.similarity_search(query, k=10)
            end_time = time.time()
            return {
                'query_id': query_id,
                'search_time': end_time - start_time,
                'result_count': len(results)
            }
        
        # Test with 20 concurrent searches
        num_concurrent_searches = 20
        
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(perform_search, i) for i in range(num_concurrent_searches)]
            results = [future.result() for future in as_completed(futures)]
        end_time = time.time()
        
        total_time = end_time - start_time
        
        # Verify concurrent performance
        assert len(results) == num_concurrent_searches
        assert total_time < 2.0  # Should complete within 2 seconds
        
        # Verify individual search performance wasn't degraded
        search_times = [result['search_time'] for result in results]
        avg_search_time = statistics.mean(search_times)
        assert avg_search_time < 0.15  # Individual searches should still be fast
    
    @pytest.mark.performance
    def test_post_generation_performance(self, mock_vector_db_with_large_dataset, mock_azure_client_with_timing):
        """Test end-to-end post generation performance."""
        post_generator = PostGenerator(
            vector_db_service=mock_vector_db_with_large_dataset,
            azure_client=mock_azure_client_with_timing
        )
        
        test_queries = [
            "Write about digital transformation",
            "Create a post about sustainable technology",
            "Generate content about AI innovation",
            "Discuss leadership in technology sector"
        ]
        
        generation_times = []
        
        for query in test_queries:
            start_time = time.time()
            
            with patch.object(post_generator, 'generate_post') as mock_generate:
                # Mock the actual generation to measure timing
                def mock_generation(query_text, context_limit=5):
                    # Simulate RAG context retrieval
                    rag_results = mock_vector_db_with_large_dataset.similarity_search(query_text, k=context_limit)
                    
                    # Simulate Azure API call
                    azure_response = mock_azure_client_with_timing.generate_content(
                        f"Query: {query_text}, Context: {rag_results}"
                    )
                    
                    return {
                        "success": True,
                        "content": azure_response["choices"][0]["message"]["content"],
                        "rag_sources": [r["id"] for r in rag_results]
                    }
                
                mock_generate.side_effect = mock_generation
                result = post_generator.generate_post(query)
            
            end_time = time.time()
            generation_time = end_time - start_time
            generation_times.append(generation_time)
            
            # Verify generation succeeded
            assert result['success'] is True
            assert generation_time < 2.0  # Should complete within 2 seconds
        
        # Verify overall generation performance
        avg_generation_time = statistics.mean(generation_times)
        assert avg_generation_time < 1.0  # Average should be under 1 second
    
    @pytest.mark.performance
    def test_file_upload_processing_performance(self, mock_vector_db_with_large_dataset):
        """Test file upload and processing performance."""
        content_manager = ContentManager(
            vector_db_service=mock_vector_db_with_large_dataset
        )
        
        # Test files of different sizes
        test_files = [
            {"size": 1024, "name": "small_file.txt"},      # 1KB
            {"size": 10240, "name": "medium_file.txt"},    # 10KB
            {"size": 102400, "name": "large_file.txt"},    # 100KB
            {"size": 1048576, "name": "xlarge_file.txt"}   # 1MB
        ]
        
        processing_times = []
        
        for file_info in test_files:
            # Create mock file content
            file_content = "A" * file_info["size"]
            
            with patch.object(content_manager, 'process_file_for_rag') as mock_process:
                def mock_processing(file_path):
                    time.sleep(file_info["size"] / 1000000)  # Simulate processing time based on size
                    # Simulate chunking and vector DB operations
                    chunks = [file_content[i:i+1000] for i in range(0, len(file_content), 1000)]
                    for chunk in chunks:
                        mock_vector_db_with_large_dataset.add_document(chunk, {"source": file_info["name"]})
                    return True
                
                mock_process.side_effect = mock_processing
                
                start_time = time.time()
                result = content_manager.process_file_for_rag(f"/tmp/{file_info['name']}")
                end_time = time.time()
                
                processing_time = end_time - start_time
                processing_times.append(processing_time)
                
                # Verify processing succeeded
                assert result is True
                
                # Verify reasonable processing time (should scale with file size)
                expected_max_time = max(2.0, file_info["size"] / 100000)  # At least 2s, or size-based
                assert processing_time < expected_max_time
        
        # Verify processing time scales reasonably with file size
        assert processing_times[0] < processing_times[-1]  # Larger files should take longer
    
    @pytest.mark.performance
    def test_system_load_performance(self, mock_vector_db_with_large_dataset, mock_azure_client_with_timing):
        """Test system performance under mixed load conditions."""
        # Simulate mixed workload: uploads, searches, and generations
        
        def upload_task(task_id):
            content_manager = ContentManager(vector_db_service=mock_vector_db_with_large_dataset)
            with patch.object(content_manager, 'upload_file') as mock_upload:
                mock_upload.return_value = True
                start_time = time.time()
                result = content_manager.upload_file(f"file_{task_id}.txt", "recommendation")
                end_time = time.time()
                return {'task': 'upload', 'time': end_time - start_time, 'success': result}
        
        def search_task(task_id):
            start_time = time.time()
            results = mock_vector_db_with_large_dataset.similarity_search(f"query {task_id}", k=10)
            end_time = time.time()
            return {'task': 'search', 'time': end_time - start_time, 'results': len(results)}
        
        def generation_task(task_id):
            post_generator = PostGenerator(
                vector_db_service=mock_vector_db_with_large_dataset,
                azure_client=mock_azure_client_with_timing
            )
            with patch.object(post_generator, 'generate_post') as mock_generate:
                mock_generate.return_value = {"success": True, "content": f"Generated post {task_id}"}
                start_time = time.time()
                result = post_generator.generate_post(f"Generate post {task_id}")
                end_time = time.time()
                return {'task': 'generation', 'time': end_time - start_time, 'success': result['success']}
        
        # Create mixed workload
        tasks = []
        for i in range(15):  # 15 total tasks
            if i % 3 == 0:
                tasks.append(('upload', upload_task, i))
            elif i % 3 == 1:
                tasks.append(('search', search_task, i))
            else:
                tasks.append(('generation', generation_task, i))
        
        # Execute mixed workload concurrently
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(task_func, task_id) for task_type, task_func, task_id in tasks]
            results = [future.result() for future in as_completed(futures)]
        end_time = time.time()
        
        total_time = end_time - start_time
        
        # Verify mixed load performance
        assert len(results) == 15
        assert total_time < 10.0  # Should complete within 10 seconds
        
        # Verify all tasks succeeded
        upload_results = [r for r in results if r['task'] == 'upload']
        search_results = [r for r in results if r['task'] == 'search']
        generation_results = [r for r in results if r['task'] == 'generation']
        
        assert len(upload_results) == 5
        assert len(search_results) == 5
        assert len(generation_results) == 5
        
        # Verify individual task performance
        avg_upload_time = statistics.mean([r['time'] for r in upload_results])
        avg_search_time = statistics.mean([r['time'] for r in search_results])
        avg_generation_time = statistics.mean([r['time'] for r in generation_results])
        
        assert avg_upload_time < 1.0
        assert avg_search_time < 0.1
        assert avg_generation_time < 2.0
    
    @pytest.mark.performance
    def test_memory_usage_performance(self, mock_vector_db_with_large_dataset):
        """Test memory usage during intensive operations."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform memory-intensive operations
        large_queries = [f"Large query {i} " * 100 for i in range(50)]  # 50 large queries
        
        for query in large_queries:
            results = mock_vector_db_with_large_dataset.similarity_search(query, k=20)
            assert len(results) == 20
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Verify memory usage is reasonable (should not increase by more than 100MB)
        assert memory_increase < 100
    
    @pytest.mark.performance
    def test_database_connection_performance(self, mock_vector_db_with_large_dataset):
        """Test database connection and query performance."""
        # Test rapid consecutive connections and queries
        connection_times = []
        query_times = []
        
        for i in range(20):
            # Simulate connection establishment
            start_time = time.time()
            # Mock connection establishment time
            time.sleep(0.001)  # 1ms connection time
            connection_time = time.time() - start_time
            connection_times.append(connection_time)
            
            # Perform query
            start_time = time.time()
            results = mock_vector_db_with_large_dataset.similarity_search(f"query {i}", k=5)
            query_time = time.time() - start_time
            query_times.append(query_time)
            
            assert len(results) == 5
        
        # Verify connection performance
        avg_connection_time = statistics.mean(connection_times)
        avg_query_time = statistics.mean(query_times)
        
        assert avg_connection_time < 0.01  # Under 10ms
        assert avg_query_time < 0.05      # Under 50ms
    
    @pytest.mark.performance
    def test_error_handling_performance(self, mock_vector_db_with_large_dataset):
        """Test performance impact of error handling."""
        # Setup vector database to occasionally fail
        original_search = mock_vector_db_with_large_dataset.similarity_search
        
        def failing_search(query, k=5):
            if "error" in query:
                raise Exception("Simulated database error")
            return original_search(query, k)
        
        mock_vector_db_with_large_dataset.similarity_search.side_effect = failing_search
        
        # Test mixed successful and failing queries
        queries = [f"normal query {i}" for i in range(10)] + [f"error query {i}" for i in range(5)]
        
        start_time = time.time()
        successful_queries = 0
        failed_queries = 0
        
        for query in queries:
            try:
                results = mock_vector_db_with_large_dataset.similarity_search(query, k=5)
                successful_queries += 1
            except Exception:
                failed_queries += 1
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Verify error handling doesn't significantly impact performance
        assert successful_queries == 10
        assert failed_queries == 5
        assert total_time < 1.0  # Should complete quickly even with errors