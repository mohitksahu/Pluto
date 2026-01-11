"""
Simple standalone validation - checks file changes only
No runtime dependencies needed
"""
from pathlib import Path
import re


def check_file_for_pattern(file_path, pattern, should_exist=False):
    """Check if a pattern exists in a file"""
    content = file_path.read_text(encoding='utf-8')
    found = re.search(pattern, content, re.MULTILINE | re.DOTALL)
    return found is not None


def validate_embedder_fix():
    """Check multimodal_embedder.py has error instead of warning"""
    print("\n=== Validating Embedder Fix ===")
    
    embedder_file = Path("backend/app/embeddings/models/multimodal_embedder.py")
    
    # Should have ERROR message (not just warning)
    has_error = check_file_for_pattern(
        embedder_file,
        r'logger\.error.*CRITICAL.*Text exceeds CLIP limit'
    )
    
    # Should NOT have old warning-only behavior
    has_old_warning = check_file_for_pattern(
        embedder_file,
        r'logger\.warning.*truncating to 235'
    )
    
    if has_error and not has_old_warning:
        print("✅ Embedder enforces upstream chunking (error on oversized text)")
        return True
    else:
        print("❌ Embedder still has old truncation behavior")
        return False


def validate_audio_processor_fix():
    """Check audio_processor.py chunks transcripts"""
    print("\n=== Validating Audio Processor Fix ===")
    
    audio_file = Path("backend/app/ingestion/processors/audio_processor.py")
    
    # Should import micro_chunk_text
    has_import = check_file_for_pattern(
        audio_file,
        r'from app\.ingestion\.chunking\.text_chunker import micro_chunk_text'
    )
    
    # Should aggregate full transcript
    has_aggregation = check_file_for_pattern(
        audio_file,
        r'full_transcript.*join'
    )
    
    # Should chunk when needed
    has_chunking = check_file_for_pattern(
        audio_file,
        r'chunks = micro_chunk_text.*full_transcript'
    )
    
    # Should log chunking
    has_logging = check_file_for_pattern(
        audio_file,
        r'Transcript exceeds.*splitting into chunks'
    )
    
    # Should preserve chunk metadata
    has_metadata = check_file_for_pattern(
        audio_file,
        r'prev_chunk_id.*next_chunk_id'
    )
    
    checks = {
        "Import micro_chunk_text": has_import,
        "Aggregate full transcript": has_aggregation,
        "Chunk long transcripts": has_chunking,
        "Log chunking operation": has_logging,
        "Preserve chunk metadata": has_metadata
    }
    
    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")
    
    return all(checks.values())


def validate_text_processor_fix():
    """Check text_processor.py chunks long files"""
    print("\n=== Validating Text Processor Fix ===")
    
    text_file = Path("backend/app/ingestion/processors/text_processor.py")
    
    # Should import micro_chunk_text
    has_import = check_file_for_pattern(
        text_file,
        r'from app\.ingestion\.chunking\.text_chunker import micro_chunk_text'
    )
    
    # Should check content length
    has_length_check = check_file_for_pattern(
        text_file,
        r'if len\(content\) > 235'
    )
    
    # Should chunk when needed
    has_chunking = check_file_for_pattern(
        text_file,
        r'chunks = micro_chunk_text\(content'
    )
    
    # Should return list of chunks
    has_chunk_return = check_file_for_pattern(
        text_file,
        r"'chunk_id'.*chunk_data\['id'\]"
    )
    
    checks = {
        "Import micro_chunk_text": has_import,
        "Check content length": has_length_check,
        "Chunk long content": has_chunking,
        "Return chunk list": has_chunk_return
    }
    
    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")
    
    return all(checks.values())


def validate_image_processor_fix():
    """Check image_processor.py chunks OCR text"""
    print("\n=== Validating Image Processor Fix ===")
    
    image_file = Path("backend/app/ingestion/processors/image_processor.py")
    
    # Should import micro_chunk_text
    has_import = check_file_for_pattern(
        image_file,
        r'from app\.ingestion\.chunking\.text_chunker import micro_chunk_text'
    )
    
    # Should check OCR length
    has_length_check = check_file_for_pattern(
        image_file,
        r'ocr_length = len\(ocr_text\)'
    )
    
    # Should chunk long OCR
    has_chunking = check_file_for_pattern(
        image_file,
        r'ocr_chunks = micro_chunk_text\(ocr_text'
    )
    
    # Should log OCR chunking
    has_logging = check_file_for_pattern(
        image_file,
        r'OCR text exceeds limit.*splitting'
    )
    
    checks = {
        "Import micro_chunk_text": has_import,
        "Check OCR length": has_length_check,
        "Chunk long OCR": has_chunking,
        "Log OCR chunking": has_logging
    }
    
    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")
    
    return all(checks.values())


def validate_orchestrator_fix():
    """Check orchestrator preserves chunk metadata"""
    print("\n=== Validating Orchestrator Fix ===")
    
    orchestrator_file = Path("backend/app/ingestion/orchestrator.py")
    
    # Should preserve chunk_id
    preserves_id = check_file_for_pattern(
        orchestrator_file,
        r"chunk_id = chunk\.get\('chunk_id'\)"
    )
    
    # Should preserve prev/next links
    preserves_links = check_file_for_pattern(
        orchestrator_file,
        r"'prev_chunk_id'.*chunk\.get\('prev_chunk_id'\)"
    )
    
    # Should check chunk size before embedding
    has_safety_check = check_file_for_pattern(
        orchestrator_file,
        r'if len\(content\) > 235.*CRITICAL.*chunking failure'
    )
    
    checks = {
        "Preserve chunk_id": preserves_id,
        "Preserve prev/next links": preserves_links,
        "Safety check before embedding": has_safety_check
    }
    
    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")
    
    return all(checks.values())


def validate_vector_store_fix():
    """Check vector store saves chunk metadata"""
    print("\n=== Validating Vector Store Fix ===")
    
    vector_store_file = Path("backend/app/storage/vector_store.py")
    
    # Should include source_type
    has_source_type = check_file_for_pattern(
        vector_store_file,
        r"'source_type'.*chunk\.get\('source_type'"
    )
    
    # Should save prev/next links
    saves_links = check_file_for_pattern(
        vector_store_file,
        r"metadata\['prev_chunk_id'\].*chunk\.get\('prev_chunk_id'\)"
    )
    
    checks = {
        "Include source_type": has_source_type,
        "Save chunk links": saves_links
    }
    
    for check, passed in checks.items():
        status = "✅" if passed else "❌"
        print(f"  {status} {check}")
    
    return all(checks.values())


def main():
    """Run all validation checks"""
    print("=" * 60)
    print("CHUNKING FIX VALIDATION - Static Code Analysis")
    print("=" * 60)
    
    validators = [
        ("Embedder", validate_embedder_fix),
        ("Audio Processor", validate_audio_processor_fix),
        ("Text Processor", validate_text_processor_fix),
        ("Image Processor", validate_image_processor_fix),
        ("Orchestrator", validate_orchestrator_fix),
        ("Vector Store", validate_vector_store_fix),
    ]
    
    results = []
    for name, validator in validators:
        try:
            passed = validator()
            results.append((name, passed))
        except Exception as e:
            print(f"❌ {name} validation FAILED: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {name}")
    
    all_passed = all(passed for _, passed in results)
    
    if all_passed:
        print("\n🎉 ALL VALIDATIONS PASSED!")
        print("\nCode changes are correct. Next steps:")
        print("  1. Restart backend server")
        print("  2. Test with actual long audio/text files")
        print("  3. Check logs for chunking messages")
        print("  4. Verify chunks in ChromaDB")
        return 0
    else:
        print("\n⚠️ SOME VALIDATIONS FAILED")
        print("Review the errors above and fix the code.")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
