"""Shared fixtures and configuration for all tests."""
import os
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
import pytest
from PIL import Image
import numpy as np

@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)

@pytest.fixture
def sample_images(temp_dir):
    """Create sample test images with different characteristics."""
    images = []
    
    # Create a simple text image
    img1 = Image.new('RGB', (800, 600), color='white')
    img1_path = temp_dir / "text_screenshot.png"
    img1.save(img1_path)
    images.append(img1_path)
    
    # Create a colorful UI image
    img2 = Image.new('RGB', (1024, 768), color='blue')
    img2_path = temp_dir / "ui_screenshot.png"
    img2.save(img2_path)
    images.append(img2_path)
    
    # Create a large image
    img3 = Image.new('RGB', (4000, 3000), color='green')
    img3_path = temp_dir / "large_screenshot.png"
    img3.save(img3_path)
    images.append(img3_path)
    
    # Create a small image
    img4 = Image.new('RGB', (100, 100), color='red')
    img4_path = temp_dir / "small_screenshot.png"
    img4.save(img4_path)
    images.append(img4_path)
    
    return images

@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client for testing without API calls."""
    with patch('visual_memory.OpenAI') as mock_client:
        mock_instance = Mock()
        mock_client.return_value = mock_instance
        
        # Mock chat completions
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content='{"text_content": "test text", "visual_description": "test visual", "topics": ["test"]}'))]
        mock_instance.chat.completions.create.return_value = mock_response
        
        yield mock_instance

@pytest.fixture
def mock_chromadb():
    """Mock ChromaDB for testing without actual database."""
    with patch('visual_memory.chromadb') as mock_db:
        mock_client = Mock()
        mock_collection = Mock()
        
        # Set up mock behavior
        mock_db.PersistentClient.return_value = mock_client
        mock_client.get_collection.return_value = mock_collection
        mock_client.create_collection.return_value = mock_collection
        
        # Mock collection methods
        mock_collection.add.return_value = None
        mock_collection.query.return_value = {
            'metadatas': [[{
                'filename': 'test.png',
                'path': '/path/to/test.png',
                'text_preview': 'test text',
                'visual_preview': 'test visual',
                'topics': '["test"]'
            }]],
            'distances': [[0.1]],
            'documents': [['test document']]
        }
        mock_collection.count.return_value = 5
        
        yield mock_collection

@pytest.fixture
def env_with_api_key():
    """Set up environment with mock API key."""
    original_key = os.environ.get('OPENAI_API_KEY')
    os.environ['OPENAI_API_KEY'] = 'test-api-key-12345'
    yield
    if original_key:
        os.environ['OPENAI_API_KEY'] = original_key
    else:
        del os.environ['OPENAI_API_KEY']

@pytest.fixture
def env_without_api_key():
    """Remove API key from environment."""
    original_key = os.environ.get('OPENAI_API_KEY')
    if 'OPENAI_API_KEY' in os.environ:
        del os.environ['OPENAI_API_KEY']
    yield
    if original_key:
        os.environ['OPENAI_API_KEY'] = original_key

@pytest.fixture
def corrupt_image(temp_dir):
    """Create a corrupted image file."""
    corrupt_path = temp_dir / "corrupt.png"
    with open(corrupt_path, 'wb') as f:
        f.write(b'Not a valid image file content')
    return corrupt_path

@pytest.fixture
def mixed_files(temp_dir, sample_images):
    """Create a directory with mixed file types."""
    # Add some non-image files
    text_file = temp_dir / "readme.txt"
    text_file.write_text("This is a text file")
    
    pdf_file = temp_dir / "document.pdf"
    pdf_file.write_bytes(b'%PDF-1.4 fake pdf content')
    
    return temp_dir

@pytest.fixture
def large_image(temp_dir):
    """Create an image larger than 20MB."""
    large_path = temp_dir / "huge.png"
    # Create a file larger than 20MB
    with open(large_path, 'wb') as f:
        f.write(b'PNG' + b'0' * (21 * 1024 * 1024))
    return large_path