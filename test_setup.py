#!/usr/bin/env python
"""
Test script to verify the file organizer installation and basic functionality.
"""

import sys
from pathlib import Path


def checkImports() -> bool:
    """Check if all required modules can be imported."""
    print("Checking module imports...")
    
    required_modules = [
        ('logger', 'Logger module'),
        ('db_utils', 'Database utilities'),
        ('ai_utils', 'AI utilities'),
        ('file_analyzer', 'File analyzer'),
        ('utils', 'Utility functions'),
        ('organize_fs', 'Main organizer'),
        ('server', 'Web server')
    ]
    
    all_ok = True
    for module_name, description in required_modules:
        try:
            __import__(module_name)
            print(f"✓ {description} ({module_name})")
        except ImportError as e:
            print(f"✗ {description} ({module_name}): {str(e)}")
            all_ok = False
    
    return all_ok


def checkDependencies() -> bool:
    """Check if all required dependencies are installed."""
    print("\nChecking dependencies...")
    
    dependencies = [
        ('openai', 'OpenAI API'),
        ('flask', 'Flask web framework'),
        ('flask_cors', 'Flask CORS'),
        ('pymupdf', 'PyMuPDF (PDF processing)'),
        ('docx', 'python-docx (Word processing)'),
        ('easyocr', 'EasyOCR (image text extraction)'),
        ('PIL', 'Pillow (image processing)')
    ]
    
    all_ok = True
    for module_name, description in dependencies:
        try:
            __import__(module_name)
            print(f"✓ {description}")
        except ImportError:
            print(f"✗ {description} - Run: pip install {module_name}")
            all_ok = False
    
    return all_ok


def checkEnvironment() -> bool:
    """Check environment setup."""
    print("\nChecking environment...")
    
    import os
    
    # Check for OpenAI API key
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        print(f"✓ OpenAI API key found (starts with: {api_key[:10]}...)")
        return True
    else:
        print("✗ OpenAI API key not found")
        print("  Set it with: export OPENAI_API_KEY='your-key-here'")
        return False


def testBasicFunctionality() -> bool:
    """Test basic functionality."""
    print("\nTesting basic functionality...")
    
    try:
        # Test logger
        from logger import logger
        logger.info("Test log message")
        print("✓ Logger working")
        
        # Test file system database
        from db_utils import FileSystemDatabase
        db = FileSystemDatabase()
        print("✓ Database utilities working")
        
        # Test utils
        from utils import getSafeFileName
        safe_name = getSafeFileName("test<>file:name?.txt")
        assert safe_name == "test__file_name_.txt"
        print("✓ Utility functions working")
        
        return True
        
    except Exception as e:
        print(f"✗ Error in basic functionality: {str(e)}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("File Organizer Setup Test")
    print("=" * 60)
    
    results = []
    
    # Run tests
    results.append(checkImports())
    results.append(checkDependencies())
    results.append(checkEnvironment())
    results.append(testBasicFunctionality())
    
    # Summary
    print("\n" + "=" * 60)
    if all(results):
        print("✅ All tests passed! The file organizer is ready to use.")
        print("\nTry running: python organize_fs.py --help")
    else:
        print("❌ Some tests failed. Please fix the issues above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
