"""Unit tests for database operations."""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import json
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

@pytest.mark.unit
class TestDatabaseOperations:
    """Test ChromaDB operations."""
    
    @patch('visual_memory.chromadb')
    @patch('visual_memory.embedding_functions')
    def test_init_new_database(self, mock_embedding, mock_chromadb, env_with_api_key):
        """TC-011: Test initializing a new database."""
        from visual_memory import VisualMemorySearch
        
        mock_client = Mock()
        mock_collection = Mock()
        mock_chromadb.PersistentClient.return_value = mock_client
        mock_client.get_collection.side_effect = Exception("Collection not found")
        mock_client.create_collection.return_value = mock_collection
        
        vms = VisualMemorySearch()
        
        assert vms.collection == mock_collection
        mock_client.create_collection.assert_called_once()
    
    @patch('visual_memory.chromadb')
    @patch('visual_memory.embedding_functions')
    def test_init_existing_database(self, mock_embedding, mock_chromadb, env_with_api_key):
        """TC-016: Test initializing with existing database."""
        from visual_memory import VisualMemorySearch
        
        mock_client = Mock()
        mock_collection = Mock()
        mock_chromadb.PersistentClient.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        
        vms = VisualMemorySearch()
        
        assert vms.collection == mock_collection
        mock_client.get_collection.assert_called_once()
        mock_client.create_collection.assert_not_called()
    
    @patch('visual_memory.chromadb')
    @patch('visual_memory.embedding_functions')
    def test_search_with_results(self, mock_embedding, mock_chromadb, env_with_api_key):
        """TC-007: Test search returning results."""
        from visual_memory import VisualMemorySearch
        
        mock_client = Mock()
        mock_collection = Mock()
        mock_chromadb.PersistentClient.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        
        # Mock search results
        mock_collection.query.return_value = {
            'metadatas': [[
                {
                    'filename': 'test1.png',
                    'path': '/path/test1.png',
                    'text_preview': 'Error message',
                    'visual_preview': 'Red error dialog',
                    'topics': '["error", "auth"]'
                },
                {
                    'filename': 'test2.png',
                    'path': '/path/test2.png',
                    'text_preview': 'Login form',
                    'visual_preview': 'Blue button',
                    'topics': '["login", "ui"]'
                }
            ]],
            'distances': [[0.1, 0.3]],
            'documents': [['doc1', 'doc2']]
        }
        
        vms = VisualMemorySearch()
        results = vms.search("error message", n_results=2)
        
        assert len(results) == 2
        assert results[0]['filename'] == 'test1.png'
        assert results[0]['confidence'] > results[1]['confidence']
    
    @patch('visual_memory.chromadb')
    @patch('visual_memory.embedding_functions')
    def test_search_empty_database(self, mock_embedding, mock_chromadb, env_with_api_key):
        """TC-009: Test search on empty database."""
        from visual_memory import VisualMemorySearch
        
        mock_client = Mock()
        mock_collection = Mock()
        mock_chromadb.PersistentClient.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        
        # Mock empty results
        mock_collection.query.return_value = {
            'metadatas': [[]],
            'distances': [[]],
            'documents': [[]]
        }
        
        vms = VisualMemorySearch()
        results = vms.search("test query")
        
        assert results == []
    
    @patch('visual_memory.chromadb')
    @patch('visual_memory.embedding_functions')
    def test_confidence_score_calculation(self, mock_embedding, mock_chromadb, env_with_api_key):
        """TC-008: Test confidence score calculation."""
        from visual_memory import VisualMemorySearch
        
        mock_client = Mock()
        mock_collection = Mock()
        mock_chromadb.PersistentClient.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        
        # Mock results with specific distances
        mock_collection.query.return_value = {
            'metadatas': [[
                {'filename': 'test1.png', 'path': '/path/test1.png', 
                 'text_preview': 'text', 'visual_preview': 'visual', 'topics': '[]'},
                {'filename': 'test2.png', 'path': '/path/test2.png', 
                 'text_preview': 'text', 'visual_preview': 'visual', 'topics': '[]'},
                {'filename': 'test3.png', 'path': '/path/test3.png', 
                 'text_preview': 'text', 'visual_preview': 'visual', 'topics': '[]'}
            ]],
            'distances': [[0.0, 0.5, 1.0]],  # Perfect match, 50% match, no match
            'documents': [['doc1', 'doc2', 'doc3']]
        }
        
        vms = VisualMemorySearch()
        results = vms.search("test", n_results=3)
        
        assert len(results) == 3
        assert results[0]['confidence'] == 100.0  # Perfect match
        assert results[1]['confidence'] == 50.0   # 50% match
        assert results[2]['confidence'] == 0.0    # No match