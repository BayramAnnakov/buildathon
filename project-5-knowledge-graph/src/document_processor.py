import requests
from bs4 import BeautifulSoup
import chardet
import tiktoken
from typing import List, Dict, Optional, Generator
import re
from src.logger import logger

class DocumentProcessor:
    def __init__(self, chunk_size: int = 1500, overlap: int = 200):
        """
        Initialize document processor with optimized settings for large files.
        
        Args:
            chunk_size: Number of tokens per chunk (increased for better context)
            overlap: Number of tokens to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.encoding = tiktoken.encoding_for_model("gpt-4")
        logger.info(f"DocumentProcessor initialized with chunk_size={chunk_size}, overlap={overlap}")
    
    def process_text_file(self, file_content: bytes) -> Dict[str, any]:
        """
        Process text file with memory optimization - no longer stores full content.
        """
        # Detect encoding
        detected = chardet.detect(file_content[:10000])  # Sample first 10KB
        encoding = detected['encoding'] or 'utf-8'
        
        try:
            text = file_content.decode(encoding)
        except:
            text = file_content.decode('utf-8', errors='ignore')
        
        # Calculate statistics before chunking
        total_chars = len(text)
        total_tokens = len(self.encoding.encode(text))
        
        # Generate chunks with overlap
        chunks = list(self.chunk_text_with_overlap(text))
        
        logger.info(f"Processed file: {total_chars} chars, {total_tokens} tokens, {len(chunks)} chunks")
        
        return {
            'source_type': 'file',
            'chunks': chunks,
            'metadata': {
                'encoding': encoding,
                'num_chunks': len(chunks),
                'total_tokens': total_tokens,
                'total_chars': total_chars,
                'chunk_size': self.chunk_size,
                'overlap': self.overlap
            }
        }
    
    def process_url(self, url: str) -> Dict[str, any]:
        """Process URL with same optimizations as file processing."""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove scripts and styles
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract text
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks_raw = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks_raw if chunk)
            
            # Clean up whitespace
            text = re.sub(r'\s+', ' ', text).strip()
            
            # Calculate statistics
            total_chars = len(text)
            total_tokens = len(self.encoding.encode(text))
            
            # Generate chunks
            chunks = list(self.chunk_text_with_overlap(text))
            
            logger.info(f"Processed URL {url}: {total_chars} chars, {len(chunks)} chunks")
            
            return {
                'source_type': 'url',
                'source_url': url,
                'chunks': chunks,
                'metadata': {
                    'title': soup.title.string if soup.title else url,
                    'num_chunks': len(chunks),
                    'total_tokens': total_tokens,
                    'total_chars': total_chars
                }
            }
        except Exception as e:
            logger.error(f"Failed to process URL {url}: {str(e)}")
            raise Exception(f"Failed to process URL: {str(e)}")
    
    def chunk_text_with_overlap(self, text: str) -> Generator[Dict, None, None]:
        """
        Generate chunks with overlap for better context preservation.
        Uses a generator to avoid loading all chunks in memory at once.
        """
        # Encode entire text
        tokens = self.encoding.encode(text)
        total_tokens = len(tokens)
        
        chunk_index = 0
        position = 0
        
        while position < total_tokens:
            # Calculate chunk boundaries
            chunk_start = position
            chunk_end = min(position + self.chunk_size, total_tokens)
            
            # Extract chunk tokens
            chunk_tokens = tokens[chunk_start:chunk_end]
            
            # Decode back to text
            try:
                chunk_text = self.encoding.decode(chunk_tokens)
            except:
                # Skip problematic chunks
                logger.warning(f"Failed to decode chunk {chunk_index} at position {position}")
                position += self.chunk_size - self.overlap
                continue
            
            # Find sentence boundaries for cleaner chunks
            if chunk_end < total_tokens:
                # Try to end at a sentence boundary
                last_period = chunk_text.rfind('. ')
                last_question = chunk_text.rfind('? ')
                last_exclaim = chunk_text.rfind('! ')
                
                # Find the last sentence ending
                last_sentence = max(last_period, last_question, last_exclaim)
                
                if last_sentence > len(chunk_text) * 0.8:  # If we're near the end anyway
                    chunk_text = chunk_text[:last_sentence + 2]
                    # Adjust tokens to match
                    chunk_tokens = self.encoding.encode(chunk_text)
            
            yield {
                'text': chunk_text,
                'token_count': len(chunk_tokens),
                'chunk_index': chunk_index,
                'start_position': chunk_start,
                'end_position': chunk_start + len(chunk_tokens),
                'total_tokens': total_tokens,
                'progress': (chunk_start + len(chunk_tokens)) / total_tokens * 100
            }
            
            chunk_index += 1
            
            # Move position with overlap
            position += self.chunk_size - self.overlap
            
            # Prevent infinite loop on very small texts
            if self.chunk_size <= self.overlap:
                position += self.chunk_size
    
    def chunk_text(self, text: str) -> List[Dict[str, any]]:
        """
        Legacy method for backward compatibility.
        Converts generator to list.
        """
        return list(self.chunk_text_with_overlap(text))
    
    def validate_input_size(self, content: str) -> bool:
        """Check if content is within size limits."""
        size_mb = len(content.encode('utf-8')) / (1024 * 1024)
        is_valid = size_mb <= 100
        
        if not is_valid:
            logger.warning(f"Content too large: {size_mb:.2f} MB (limit: 100 MB)")
        
        return is_valid
    
    def estimate_processing_time(self, num_chunks: int) -> float:
        """
        Estimate processing time based on number of chunks.
        Assumes ~2 seconds per chunk for API calls.
        """
        base_time = 2.0  # seconds per chunk
        return num_chunks * base_time