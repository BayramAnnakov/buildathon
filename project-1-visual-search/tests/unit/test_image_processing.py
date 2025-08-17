"""Unit tests for image processing functions."""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import base64
import json
import sys
import os

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

@pytest.mark.unit
class TestImageProcessing:
    """Test image encoding and analysis functions."""
    
    def test_encode_image_success(self, sample_images, env_with_api_key):
        """TC-001: Test successful image encoding to base64."""
        from visual_memory import VisualMemorySearch
        
        vms = VisualMemorySearch()
        image_path = str(sample_images[0])
        
        result = vms.encode_image(image_path)
        
        assert result is not None
        assert isinstance(result, str)
        # Check if it's valid base64
        try:
            base64.b64decode(result)
            valid_base64 = True
        except:
            valid_base64 = False
        assert valid_base64
    
    def test_encode_image_file_not_found(self, env_with_api_key):
        """TC-013: Test encoding with non-existent file."""
        from visual_memory import VisualMemorySearch
        
        vms = VisualMemorySearch()
        result = vms.encode_image("/path/to/nonexistent/file.png")
        
        assert result is None
    
    def test_encode_image_corrupt_file(self, corrupt_image, env_with_api_key):
        """TC-014: Test encoding with corrupted file."""
        from visual_memory import VisualMemorySearch
        
        vms = VisualMemorySearch()
        result = vms.encode_image(str(corrupt_image))
        
        # Should still encode the corrupted content
        assert result is not None
    
    @patch('visual_memory.client')
    def test_analyze_screenshot_success(self, mock_client, sample_images, env_with_api_key):
        """TC-006: Test successful screenshot analysis."""
        from visual_memory import VisualMemorySearch
        
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content=json.dumps({
            "text_content": "Sample text content",
            "visual_description": "A screenshot with blue background",
            "topics": ["ui", "test"]
        })))]
        mock_client.chat.completions.create.return_value = mock_response
        
        vms = VisualMemorySearch()
        result = vms.analyze_screenshot(str(sample_images[0]))
        
        assert result is not None
        assert "text_content" in result
        assert "visual_description" in result
        assert "topics" in result
        assert result["text_content"] == "Sample text content"
    
    @patch('visual_memory.client')
    def test_analyze_screenshot_api_error(self, mock_client, sample_images, env_with_api_key):
        """TC-015: Test screenshot analysis with API error."""
        from visual_memory import VisualMemorySearch
        
        # Mock API error
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        vms = VisualMemorySearch()
        result = vms.analyze_screenshot(str(sample_images[0]))
        
        assert result is not None
        assert result["text_content"] == ""
        assert result["visual_description"] == ""
        assert result["topics"] == []
    
    @patch('visual_memory.client')
    def test_analyze_screenshot_invalid_json(self, mock_client, sample_images, env_with_api_key):
        """Test analysis with invalid JSON response."""
        from visual_memory import VisualMemorySearch
        
        # Mock invalid JSON response
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="Invalid JSON"))]
        mock_client.chat.completions.create.return_value = mock_response
        
        vms = VisualMemorySearch()
        result = vms.analyze_screenshot(str(sample_images[0]))
        
        assert result is not None
        assert result["text_content"] == ""
        assert result["visual_description"] == ""
        assert result["topics"] == []