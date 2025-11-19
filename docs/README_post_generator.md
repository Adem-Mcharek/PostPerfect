# PostGenerator Service

The PostGenerator service is the core component of the LinkedIn Post Generator application that orchestrates the entire post generation workflow using Retrieval-Augmented Generation (RAG) and Azure AI integration.

## Overview

The PostGenerator service combines:
- **RAG Context Retrieval**: Searches the vector database for relevant content from uploaded files and scraped posts
- **Azure AI Integration**: Uses Azure OpenAI to generate professional LinkedIn posts
- **Post Processing**: Formats and validates the generated content
- **Error Handling**: Provides robust error handling and fallback mechanisms

## Key Features

- **Asynchronous Operations**: Supports both async and sync post generation
- **Context Optimization**: Intelligently selects and optimizes RAG context
- **Multiple Writing Styles**: Supports professional, casual, and thought-leadership styles
- **Post Validation**: Validates generated posts for LinkedIn best practices
- **Service Monitoring**: Provides health checks and status monitoring

## Usage

### Basic Post Generation

```python
from services.post_generator import PostGeneratorFactory

# Create a PostGenerator instance
post_generator = PostGeneratorFactory.create_default()

# Generate a post
generated_post = post_generator.generate_post_sync(
    query="How can leaders foster innovation in remote teams?",
    style="professional"
)

print(generated_post.generated_content)
```

### Advanced Post Generation

```python
import asyncio
from services.post_generator import PostGenerator
from config import Config

async def generate_advanced_post():
    # Create with custom configuration
    config = Config()
    post_generator = PostGenerator(config=config)
    
    # Generate with custom parameters
    generated_post = await post_generator.generate_post(
        query="The future of AI in business transformation",
        context_limit=5,
        style="thought-leadership",
        max_tokens=600,
        temperature=0.8
    )
    
    # Validate the post
    validation = post_generator.validate_generated_post(
        generated_post.generated_content
    )
    
    return generated_post, validation

# Run the async function
post, validation = asyncio.run(generate_advanced_post())
```

### Post Regeneration

```python
# Regenerate a post with different parameters
new_post = await post_generator.regenerate_post(
    original_post=generated_post,
    new_style="casual",
    new_context_limit=3
)
```

## API Reference

### PostGenerator Class

#### Methods

- `generate_post(query, context_limit=5, style="professional", max_tokens=500, temperature=0.7)`: Generate a LinkedIn post
- `generate_post_sync(...)`: Synchronous wrapper for post generation
- `get_rag_context(query, limit=5)`: Retrieve relevant context from vector database
- `validate_generated_post(content)`: Validate post content
- `regenerate_post(original_post, new_style=None, new_context_limit=None)`: Regenerate with new parameters
- `get_service_status()`: Get service health status

#### Parameters

- **query** (str): The topic or request for the LinkedIn post
- **context_limit** (int): Maximum number of RAG context chunks to use (default: 5)
- **style** (str): Writing style - "professional", "casual", or "thought-leadership" (default: "professional")
- **max_tokens** (int): Maximum tokens for AI generation (default: 500)
- **temperature** (float): AI generation temperature 0.0-1.0 (default: 0.7)

### PostGeneratorFactory Class

#### Methods

- `create_default()`: Create PostGenerator with default configuration
- `create_with_config(config)`: Create PostGenerator with custom configuration
- `create_for_testing(vector_db_service, azure_client)`: Create PostGenerator for testing

## Configuration

The PostGenerator service uses the following configuration options:

```python
# Vector Database settings
VECTOR_DB_URL = "path/to/chroma/db"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Azure AI settings
AZURE_ENDPOINT = "https://your-azure-endpoint.openai.azure.com/"
AZURE_API_KEY = "your-api-key"
AZURE_MODEL_NAME = "your-model-deployment-name"

# Generation settings
MAX_CONTEXT_CHUNKS = 5
MAX_CONTEXT_TOKENS = 2000
DEFAULT_MAX_TOKENS = 500
DEFAULT_TEMPERATURE = 0.7
```

## Error Handling

The service provides comprehensive error handling:

- **PostGenerationError**: Raised for post generation failures
- **Empty Query**: Validates that queries are not empty
- **Azure AI Failures**: Handles API failures with meaningful error messages
- **Context Retrieval**: Gracefully handles vector database failures
- **Validation Errors**: Provides detailed validation feedback

## Testing

The service includes comprehensive test coverage:

- **Unit Tests**: `tests/unit/test_post_generator.py`
- **Integration Tests**: `tests/integration/test_post_generator_integration.py`
- **Example Usage**: `examples/post_generator_example.py`

Run tests with:
```bash
python -m pytest tests/unit/test_post_generator.py -v
```

## Dependencies

- **Vector Database**: ChromaDB with sentence-transformers
- **Azure AI**: Azure OpenAI API
- **Utilities**: Prompt formatting and response processing utilities
- **Data Models**: GeneratedPost and related models

## Performance Considerations

- **Async Operations**: Use async methods for better performance
- **Context Optimization**: Service automatically optimizes context length
- **Caching**: Consider implementing caching for frequently used contexts
- **Rate Limiting**: Azure client includes built-in rate limiting

## Monitoring

Check service health:

```python
status = post_generator.get_service_status()
print(f"Service Status: {status['status']}")
print(f"Vector DB Documents: {status['vector_db']['document_count']}")
print(f"Azure Client: {status['azure_client']['authenticated']}")
```

## Best Practices

1. **Use Async Methods**: For better performance in web applications
2. **Validate Posts**: Always validate generated posts before publishing
3. **Handle Errors**: Implement proper error handling for production use
4. **Monitor Performance**: Track generation times and success rates
5. **Optimize Context**: Use appropriate context limits for your use case
6. **Test Thoroughly**: Use the provided test utilities for validation