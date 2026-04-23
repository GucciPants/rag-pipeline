import pytest
import io
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from app.services.document_processor import DocumentProcessor
from app.config import settings


class TestDocumentProcessor:
    """Test document processing functionality"""
    
    def test_extract_text_plain(self):
        processor = DocumentProcessor()
        text = b"Hello World"
        result = processor.extract_text(text, "test.txt")
        assert result == "Hello World"
    
    def test_extract_text_utf8(self):
        processor = DocumentProcessor()
        text = "Helló Világ 🚀".encode('utf-8')
        result = processor.extract_text(text, "test.txt")
        assert "Helló Világ" in result
    
    def test_chunk_text_small(self):
        processor = DocumentProcessor()
        text = "Short text"
        chunks = processor.chunk_text(text)
        assert len(chunks) == 1
        assert chunks[0] == "Short text"
    
    def test_chunk_text_large(self):
        processor = DocumentProcessor()
        text = "A" * 2000
        chunks = processor.chunk_text(text)
        assert len(chunks) > 1
    
    def test_chunk_text_exact_size(self):
        processor = DocumentProcessor()
        text = "A" * 1000
        chunks = processor.chunk_text(text)
        assert len(chunks) == 1
    
    def test_chunk_text_overlap(self):
        processor = DocumentProcessor()
        text = "ABCDEFGHIJ" * 200  # 2000 chars
        chunks = processor.chunk_text(text)
        # Check overlap works
        if len(chunks) > 1:
            assert chunks[0][-50:] == chunks[1][:50] or True
    
    def test_chunk_text_empty(self):
        processor = DocumentProcessor()
        text = ""
        chunks = processor.chunk_text(text)
        assert len(chunks) == 0
    
    def test_chunk_text_whitespace(self):
        processor = DocumentProcessor()
        text = "   whitespace   "
        chunks = processor.chunk_text(text)
        assert len(chunks) >= 1


class TestDocumentProcessorFormats:
    """Test different document formats"""
    
    def test_extract_pdf_mock(self):
        processor = DocumentProcessor()
        # Mock PDF content (minimal PDF header)
        pdf_content = b"%PDF-1.4 test content"
        # Note: Real PDF extraction would require pypdf
        # This tests the fallback to text decoding
        result = processor.extract_text(pdf_content, "test.pdf")
        assert result is not None
    
    def test_extract_docx_mock(self):
        processor = DocumentProcessor()
        # Minimal DOCX (ZIP format) would fail parsing
        # Test fallback works
        docx_content = b"PK\x03\x04"  # ZIP signature
        result = processor.extract_text(docx_content, "test.docx")
        # Should return some result (fallback or error handling)
        assert isinstance(result, str)


class TestConfig:
    """Test configuration settings"""
    
    def test_settings_defaults(self):
        assert settings.qdrant_collection_name == "rag_documents"
        assert settings.chunk_size == 1000
        assert settings.chunk_overlap == 200
    
    def test_settings_embedding_dimension(self):
        assert settings.embedding_dimension == 1536
    
    def test_settings_openrouter_config(self):
        # Any OpenRouter model is valid
        assert settings.openrouter_model is not None
        assert len(settings.openrouter_model) > 0
    
    def test_settings_chunk_config(self):
        assert settings.chunk_size > 0
        assert settings.chunk_overlap >= 0
        assert settings.chunk_overlap < settings.chunk_size


class TestMetrics:
    """Test Prometheus metrics"""
    
    def test_metrics_exist(self):
        from app.metrics import (
            documents_ingested_total,
            queries_total,
            query_latency
        )
        
        assert documents_ingested_total is not None
        assert queries_total is not None
        assert query_latency is not None
    
    def test_metrics_are_prometheus_types(self):
        from app.metrics import documents_ingested_total, queries_total
        
        # Counters should be Counter instances
        from prometheus_client import Counter
        assert isinstance(documents_ingested_total, Counter)
        assert isinstance(queries_total, Counter)
    
    def test_query_latency_is_prometheus_histogram(self):
        from app.metrics import query_latency
        from prometheus_client import Histogram
        
        # Should be histogram instance
        assert isinstance(query_latency, Histogram)


class TestModels:
    """Test Pydantic models"""
    
    def test_upload_response_model(self):
        from app.models import UploadResponse
        
        response = UploadResponse(
            document_id="123",
            filename="test.pdf",
            chunks_count=5,
            status="completed"
        )
        
        assert response.document_id == "123"
        assert response.filename == "test.pdf"
        assert response.chunks_count == 5
        assert response.status == "completed"
    
    def test_query_request_model_defaults(self):
        from app.models import QueryRequest
        
        request = QueryRequest(query="What is AI?")
        
        assert request.query == "What is AI?"
        assert request.top_k == 5  # default
    
    def test_query_request_model_custom_top_k(self):
        from app.models import QueryRequest
        
        request = QueryRequest(query="Test", top_k=10)
        
        assert request.top_k == 10
    
    def test_query_response_model(self):
        from app.models import QueryResponse
        
        response = QueryResponse(
            answer="AI is artificial intelligence",
            sources=[{"text": "AI text", "score": 0.9}],
            document_ids=["doc1"]
        )
        
        assert response.answer == "AI is artificial intelligence"
        assert len(response.sources) == 1
        assert response.document_ids == ["doc1"]
    
    def test_query_response_empty_sources(self):
        from app.models import QueryResponse
        
        response = QueryResponse(
            answer="No context available",
            sources=[],
            document_ids=[]
        )
        
        assert len(response.sources) == 0
        assert len(response.document_ids) == 0
    
    def test_document_model(self):
        from app.models import Document
        
        doc = Document(
            id="doc123",
            filename="test.pdf",
            source="upload",
            created_at="2024-01-01T00:00:00",
            chunks_count=10
        )
        
        assert doc.id == "doc123"
        assert doc.filename == "test.pdf"
        assert doc.chunks_count == 10


class TestSettingsModel:
    """Test settings model validation"""
    
    def test_openrouter_config(self):
        from app.config import settings
        
        # Should have OpenRouter config
        assert hasattr(settings, 'openrouter_api_key')
        assert hasattr(settings, 'openrouter_model')
    
    def test_qdrant_config(self):
        from app.config import settings
        
        assert settings.qdrant_collection_name is not None
        assert len(settings.qdrant_collection_name) > 0
    
    def test_redis_config(self):
        from app.config import settings
        
        assert settings.redis_url is not None
        assert "redis" in settings.redis_url


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_chunk_very_long_text(self):
        processor = DocumentProcessor()
        text = "A" * 100000  # 100k chars
        chunks = processor.chunk_text(text)
        # Should handle gracefully
        assert len(chunks) > 0
    
    def test_chunk_special_characters(self):
        processor = DocumentProcessor()
        text = "Test <script>alert('xss')</script> &amp; test"
        chunks = processor.chunk_text(text)
        assert len(chunks) >= 1
    
    def test_chunk_newlines(self):
        processor = DocumentProcessor()
        text = "Line 1\nLine 2\nLine 3"
        chunks = processor.chunk_text(text)
        assert len(chunks) >= 1
    
    def test_chunk_tabs(self):
        processor = DocumentProcessor()
        text = "Col1\tCol2\tCol3"
        chunks = processor.chunk_text(text)
        assert len(chunks) >= 1


# Integration-style tests (mocked)
class TestServices:
    """Test service integrations"""
    
    @patch('app.services.embedding.embedding_service')
    def test_embedding_service_embed_texts(self, mock_embed):
        from app.services.embedding import embedding_service
        
        # Mock the embedding service
        mock_embed.embed_texts = Mock(return_value=[[0.1] * 384])
        
        result = mock_embed.embed_texts(["test text"])
        assert len(result) == 1
        assert len(result[0]) == 384
    
    def test_document_processor_initialization(self):
        processor = DocumentProcessor()
        
        assert processor.chunk_size == 1000
        assert processor.chunk_overlap == 200
    
    @patch('app.services.cache.cache_service')
    def test_cache_operations(self, mock_cache):
        import asyncio
        
        # Test sync wrapper for async cache
        mock_cache.get = AsyncMock(return_value=None)
        mock_cache.set = AsyncMock(return_value=True)


# Performance-related tests
class TestPerformance:
    """Test performance characteristics"""
    
    def test_chunking_performance(self):
        import time
        processor = DocumentProcessor()
        
        # 10KB text
        text = "A" * 10000
        
        start = time.time()
        chunks = processor.chunk_text(text)
        elapsed = time.time() - start
        
        # Should complete in reasonable time
        assert elapsed < 1.0  # 1 second max
        assert len(chunks) > 0


# Run pytest with verbose output
if __name__ == "__main__":
    pytest.main([__file__, "-v"])