"""Integration tests for CLI commands."""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call
from typer.testing import CliRunner
import json
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

runner = CliRunner()

@pytest.mark.integration
class TestCLICommands:
    """Test CLI command integration."""
    
    @patch('visual_memory.VisualMemorySearch')
    def test_index_command_valid_folder(self, mock_vms_class, sample_images, env_with_api_key):
        """TC-001: Test index command with valid folder."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        
        folder_path = str(sample_images[0].parent)
        result = runner.invoke(app, ["index", folder_path])
        
        assert result.exit_code == 0
        assert "Indexing screenshots from:" in result.stdout
        mock_vms.index_screenshots.assert_called_once_with(folder_path)
    
    @patch('visual_memory.VisualMemorySearch')
    def test_index_command_nonexistent_folder(self, mock_vms_class, env_with_api_key):
        """TC-003: Test index command with non-existent folder."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        
        result = runner.invoke(app, ["index", "/nonexistent/folder"])
        
        assert result.exit_code == 1
        assert "does not exist" in result.stdout
    
    @patch('visual_memory.VisualMemorySearch')
    def test_search_command_with_results(self, mock_vms_class, env_with_api_key):
        """TC-006: Test search command returning results."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        mock_vms.search.return_value = [
            {
                'filename': 'test.png',
                'path': '/path/test.png',
                'confidence': 85.5,
                'text_preview': 'Sample text content',
                'visual_preview': 'Blue button interface',
                'topics': ['ui', 'button']
            }
        ]
        
        result = runner.invoke(app, ["search", "blue button"])
        
        assert result.exit_code == 0
        assert "Searching for: blue button" in result.stdout
        assert "test.png" in result.stdout
        assert "85.5%" in result.stdout
    
    @patch('visual_memory.VisualMemorySearch')
    def test_search_command_no_results(self, mock_vms_class, env_with_api_key):
        """TC-009: Test search command with no results."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        mock_vms.search.return_value = []
        
        result = runner.invoke(app, ["search", "nonexistent content"])
        
        assert result.exit_code == 0
        assert "No results found" in result.stdout
    
    @patch('visual_memory.VisualMemorySearch')
    def test_search_command_with_limit(self, mock_vms_class, env_with_api_key):
        """TC-008: Test search command with custom limit."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        mock_vms.search.return_value = []
        
        result = runner.invoke(app, ["search", "test query", "--limit", "10"])
        
        assert result.exit_code == 0
        mock_vms.search.assert_called_once_with("test query", n_results=10)
    
    @patch('visual_memory.VisualMemorySearch')
    def test_stats_command(self, mock_vms_class, env_with_api_key):
        """TC-011: Test stats command."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        mock_vms.collection.count.return_value = 42
        
        result = runner.invoke(app, ["stats"])
        
        assert result.exit_code == 0
        assert "Total indexed screenshots: 42" in result.stdout
    
    @patch('visual_memory.VisualMemorySearch')
    def test_clear_command(self, mock_vms_class, env_with_api_key):
        """TC-012: Test clear command."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        
        result = runner.invoke(app, ["clear"])
        
        assert result.exit_code == 0
        assert "Clearing all indexed screenshots" in result.stdout
        mock_vms.chroma_client.delete_collection.assert_called_once_with("screenshots")
    
    def test_missing_api_key(self, env_without_api_key):
        """TC-013: Test commands without API key."""
        # Clear any cached modules
        if 'visual_memory' in sys.modules:
            del sys.modules['visual_memory']
        
        from visual_memory import app
        
        result = runner.invoke(app, ["stats"])
        
        assert result.exit_code == 1
        assert "OPENAI_API_KEY not found" in result.stdout
    
    @patch('visual_memory.VisualMemorySearch')
    def test_search_special_characters(self, mock_vms_class, env_with_api_key):
        """TC-010: Test search with special characters."""
        from visual_memory import app
        
        mock_vms = Mock()
        mock_vms_class.return_value = mock_vms
        mock_vms.search.return_value = []
        
        special_query = "test @#$% & (special) [chars]"
        result = runner.invoke(app, ["search", special_query])
        
        assert result.exit_code == 0
        mock_vms.search.assert_called_once_with(special_query, n_results=5)