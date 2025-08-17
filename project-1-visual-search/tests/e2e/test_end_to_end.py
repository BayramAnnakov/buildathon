"""End-to-end tests for complete workflows."""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import json
import sys
import tempfile
import shutil

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

@pytest.mark.e2e
@pytest.mark.slow
class TestEndToEnd:
    """Test complete end-to-end scenarios."""
    
    @patch('visual_memory.client')
    def test_complete_index_and_search_workflow(self, mock_client, sample_images, env_with_api_key):
        """TC-018: Test complete workflow from indexing to searching."""
        from visual_memory import VisualMemorySearch
        
        # Mock OpenAI responses for different images
        responses = [
            {"text_content": "Error: Authentication failed", 
             "visual_description": "Red error dialog with warning icon", 
             "topics": ["error", "authentication", "security"]},
            {"text_content": "Welcome to dashboard", 
             "visual_description": "Blue UI with graphs and charts", 
             "topics": ["dashboard", "analytics", "ui"]},
            {"text_content": "Submit button", 
             "visual_description": "Green submit button at bottom", 
             "topics": ["form", "button", "ui"]},
            {"text_content": "Code editor view", 
             "visual_description": "Dark theme code editor", 
             "topics": ["development", "coding", "ide"]}
        ]
        
        mock_response = Mock()
        mock_client.chat.completions.create.side_effect = [
            Mock(choices=[Mock(message=Mock(content=json.dumps(resp)))]) 
            for resp in responses
        ]
        
        # Create temporary database
        with tempfile.TemporaryDirectory() as temp_db:
            vms = VisualMemorySearch(db_path=temp_db)
            
            # Index screenshots
            vms.index_screenshots(str(sample_images[0].parent))
            
            # Search for authentication error
            results = vms.search("authentication error", n_results=3)
            assert len(results) > 0
            assert any("authentication" in r.get('text_preview', '').lower() or 
                      "authentication" in str(r.get('topics', [])).lower() 
                      for r in results)
            
            # Search for visual elements
            results = vms.search("blue dashboard with graphs", n_results=3)
            assert len(results) > 0
            
            # Verify persistence
            vms2 = VisualMemorySearch(db_path=temp_db)
            count = vms2.collection.count()
            assert count == len(responses)
    
    @patch('visual_memory.client')
    def test_mixed_file_types_workflow(self, mock_client, mixed_files, env_with_api_key):
        """TC-004: Test indexing folder with mixed file types."""
        from visual_memory import VisualMemorySearch
        
        # Mock responses only for image files
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content=json.dumps({
            "text_content": "Image content",
            "visual_description": "A test image",
            "topics": ["test"]
        })))]
        mock_client.chat.completions.create.return_value = mock_response
        
        with tempfile.TemporaryDirectory() as temp_db:
            vms = VisualMemorySearch(db_path=temp_db)
            
            # Index mixed folder - should only process images
            vms.index_screenshots(str(mixed_files))
            
            # Verify only images were indexed
            count = vms.collection.count()
            # Should have 4 images from sample_images fixture
            assert count == 4
    
    @patch('visual_memory.client')
    def test_large_file_handling(self, mock_client, temp_dir, large_image, env_with_api_key):
        """TC-005: Test handling of large image files."""
        from visual_memory import VisualMemorySearch
        
        # Create a mix of normal and large images
        normal_img = temp_dir / "normal.png"
        from PIL import Image
        img = Image.new('RGB', (100, 100), color='blue')
        img.save(normal_img)
        
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content=json.dumps({
            "text_content": "Normal image",
            "visual_description": "Small blue image",
            "topics": ["normal"]
        })))]
        mock_client.chat.completions.create.return_value = mock_response
        
        with tempfile.TemporaryDirectory() as temp_db:
            vms = VisualMemorySearch(db_path=temp_db)
            
            # Index folder with large image
            vms.index_screenshots(str(temp_dir))
            
            # Only normal image should be indexed (large one skipped)
            count = vms.collection.count()
            assert count == 1
    
    @patch('visual_memory.client')
    def test_persistence_across_sessions(self, mock_client, sample_images, env_with_api_key):
        """TC-016: Test data persistence across sessions."""
        from visual_memory import VisualMemorySearch
        
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content=json.dumps({
            "text_content": "Persistent content",
            "visual_description": "Test image",
            "topics": ["persistence"]
        })))]
        mock_client.chat.completions.create.return_value = mock_response
        
        with tempfile.TemporaryDirectory() as temp_db:
            # Session 1: Index images
            vms1 = VisualMemorySearch(db_path=temp_db)
            vms1.index_screenshots(str(sample_images[0].parent))
            initial_count = vms1.collection.count()
            
            # Session 2: Verify data persists
            vms2 = VisualMemorySearch(db_path=temp_db)
            persistent_count = vms2.collection.count()
            
            assert initial_count == persistent_count
            assert persistent_count > 0
            
            # Can search indexed data
            results = vms2.search("persistent", n_results=5)
            assert len(results) > 0
    
    @patch('visual_memory.client')
    def test_combined_query_search(self, mock_client, env_with_api_key):
        """TC-018: Test combined text and visual queries."""
        from visual_memory import VisualMemorySearch
        
        # Setup mock data with combined attributes
        mock_client.chat.completions.create.return_value = Mock(
            choices=[Mock(message=Mock(content=json.dumps({
                "text_content": "Login Error: Invalid credentials",
                "visual_description": "Red error box with warning icon on blue background",
                "topics": ["error", "login", "authentication"]
            })))]
        )
        
        with tempfile.TemporaryDirectory() as temp_db:
            vms = VisualMemorySearch(db_path=temp_db)
            
            # Create and index a test image
            temp_img = Path(temp_db) / "test.png"
            from PIL import Image
            img = Image.new('RGB', (100, 100), color='blue')
            img.save(temp_img)
            
            vms.index_screenshots(temp_db)
            
            # Search with combined query
            results = vms.search("error message on blue background", n_results=1)
            
            assert len(results) > 0
            assert "error" in results[0]['text_preview'].lower() or \
                   "blue" in results[0]['visual_preview'].lower()
    
    def test_empty_folder_handling(self, temp_dir, env_with_api_key):
        """TC-002: Test indexing empty folder."""
        from visual_memory import VisualMemorySearch
        
        with tempfile.TemporaryDirectory() as temp_db:
            vms = VisualMemorySearch(db_path=temp_db)
            
            # Index empty folder
            vms.index_screenshots(str(temp_dir))
            
            # Should handle gracefully
            count = vms.collection.count()
            assert count == 0