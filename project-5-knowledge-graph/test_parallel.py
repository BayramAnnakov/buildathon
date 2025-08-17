#!/usr/bin/env python3
"""
Test parallel processing performance with War and Peace
"""

import time
import sys
import os
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from document_processor import DocumentProcessor
from graph_builder import GraphBuilder
from logger import logger

def test_parallel_processing():
    """Test parallel vs sequential processing performance."""
    
    load_dotenv()
    
    # Initialize components
    processor = DocumentProcessor()
    builder = GraphBuilder()
    
    # Load War and Peace
    war_and_peace_path = "data/war_and_peace.txt"
    
    if not os.path.exists(war_and_peace_path):
        logger.error(f"War and Peace file not found at {war_and_peace_path}")
        return
    
    logger.info("Loading War and Peace...")
    with open(war_and_peace_path, 'rb') as f:
        content = f.read()
    
    # Process document
    logger.info("Processing document...")
    processed_doc = processor.process_text_file(content)
    chunks = processed_doc['chunks']
    num_chunks = len(chunks)
    
    logger.info(f"Document stats:")
    logger.info(f"  - Total chunks: {num_chunks}")
    logger.info(f"  - Total tokens: {processed_doc['metadata']['total_tokens']}")
    logger.info(f"  - Total chars: {processed_doc['metadata']['total_chars']}")
    
    # Test with subset of chunks for faster testing
    test_chunks = chunks[:20]  # Test with first 20 chunks
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Testing with {len(test_chunks)} chunks")
    logger.info(f"{'='*60}")
    
    # Test sequential processing
    logger.info("\n1. Testing SEQUENTIAL processing...")
    start_time = time.time()
    
    sequential_result = builder.build_graph_from_chunks(
        test_chunks,
        use_parallel=False
    )
    
    sequential_time = time.time() - start_time
    logger.info(f"Sequential processing completed in {sequential_time:.2f} seconds")
    logger.info(f"  - Entities: {sequential_result['stats']['total_entities']}")
    logger.info(f"  - Relationships: {sequential_result['stats']['total_relationships']}")
    
    # Test parallel processing
    logger.info("\n2. Testing PARALLEL processing...")
    start_time = time.time()
    
    parallel_result = builder.build_graph_from_chunks(
        test_chunks,
        use_parallel=True
    )
    
    parallel_time = time.time() - start_time
    logger.info(f"Parallel processing completed in {parallel_time:.2f} seconds")
    logger.info(f"  - Entities: {parallel_result['stats']['total_entities']}")
    logger.info(f"  - Relationships: {parallel_result['stats']['total_relationships']}")
    logger.info(f"  - Workers used: {parallel_result['stats']['parallel_workers']}")
    
    # Calculate speedup
    speedup = sequential_time / parallel_time if parallel_time > 0 else 0
    logger.info(f"\n{'='*60}")
    logger.info(f"PERFORMANCE COMPARISON:")
    logger.info(f"  - Sequential: {sequential_time:.2f} seconds")
    logger.info(f"  - Parallel: {parallel_time:.2f} seconds")
    logger.info(f"  - Speedup: {speedup:.2f}x faster")
    logger.info(f"  - Time saved: {sequential_time - parallel_time:.2f} seconds")
    logger.info(f"{'='*60}")
    
    # Estimate for full document
    if num_chunks > len(test_chunks):
        est_sequential = (sequential_time / len(test_chunks)) * num_chunks
        est_parallel = (parallel_time / len(test_chunks)) * num_chunks
        
        logger.info(f"\nEstimated time for full document ({num_chunks} chunks):")
        logger.info(f"  - Sequential: {est_sequential/60:.1f} minutes")
        logger.info(f"  - Parallel: {est_parallel/60:.1f} minutes")
        logger.info(f"  - Estimated speedup: {speedup:.1f}x")
    
    # Close connections
    builder.close()
    
    return speedup

if __name__ == "__main__":
    try:
        speedup = test_parallel_processing()
        if speedup and speedup > 1:
            logger.info(f"\n✅ Parallel processing successful! Achieved {speedup:.1f}x speedup")
            sys.exit(0)
        else:
            logger.warning("\n⚠️ Parallel processing did not improve performance")
            sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ Test failed: {str(e)}", exc_info=True)
        sys.exit(1)