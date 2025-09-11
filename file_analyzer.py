"""
File content analyzer for extracting text from various file formats.
"""

import mimetypes
from pathlib import Path
from typing import Optional, Dict, Any
import json

from logger import logger


class FileAnalyzer:
    """Extract and analyze content from various file types."""
    
    def __init__(self, max_content_length: int = 5000):
        self.max_content_length = max_content_length
        self.supported_extensions = {
            '.txt', '.md', '.log', '.csv', '.json', '.xml', '.yaml', '.yml',
            '.py', '.js', '.java', '.cpp', '.c', '.h', '.cs', '.php', '.rb',
            '.go', '.rs', '.swift', '.kt', '.sh', '.bat', '.ps1'
        }
    
    def extractContent(self, file_path: Path) -> Dict[str, Any]:
        """
        Extract content from a file and return analysis data.
        """
        result = {
            "file_path": str(file_path),
            "file_name": file_path.name,
            "extension": file_path.suffix.lower(),
            "content": None,
            "content_type": None,
            "error": None
        }
        
        try:
            # Get MIME type
            mime_type, _ = mimetypes.guess_type(str(file_path))
            result["mime_type"] = mime_type
            
            # Determine extraction method based on file type
            if file_path.suffix.lower() == '.pdf':
                content = self._extractPdfContent(file_path)
            elif file_path.suffix.lower() in ['.docx', '.doc']:
                content = self._extractDocxContent(file_path)
            elif file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']:
                content = self._extractImageContent(file_path)
            elif file_path.suffix.lower() in self.supported_extensions:
                content = self._extractTextContent(file_path)
            else:
                content = None
                result["error"] = "Unsupported file type"
            
            if content:
                # Truncate content if too long
                if len(content) > self.max_content_length:
                    content = content[:self.max_content_length] + "..."
                result["content"] = content
                result["content_type"] = "text"
                
        except Exception as e:
            logger.error(f"Error extracting content from {file_path}: {str(e)}")
            result["error"] = str(e)
        
        return result
    
    def _extractTextContent(self, file_path: Path) -> Optional[str]:
        """Extract content from text-based files."""
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                        return content
                except UnicodeDecodeError:
                    continue
            
            return None
            
        except Exception as e:
            logger.error(f"Error reading text file {file_path}: {str(e)}")
            return None
    
    def _extractPdfContent(self, file_path: Path) -> Optional[str]:
        """Extract text content from PDF files."""
        try:
            import pymupdf
            
            doc = pymupdf.open(str(file_path))
            text_content = []
            
            # Extract text from first few pages
            max_pages = min(5, len(doc))
            for page_num in range(max_pages):
                page = doc[page_num]
                text = page.get_text()
                if text.strip():
                    text_content.append(text)
            
            doc.close()
            
            return "\n".join(text_content) if text_content else None
            
        except ImportError:
            logger.warning("PyMuPDF not installed, cannot extract PDF content")
            return None
        except Exception as e:
            logger.error(f"Error extracting PDF content from {file_path}: {str(e)}")
            return None
    
    def _extractDocxContent(self, file_path: Path) -> Optional[str]:
        """Extract text content from DOCX files."""
        try:
            from docx import Document
            
            doc = Document(str(file_path))
            text_content = []
            
            # Extract text from paragraphs
            for paragraph in doc.paragraphs[:50]:  # Limit to first 50 paragraphs
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            return "\n".join(text_content) if text_content else None
            
        except ImportError:
            logger.warning("python-docx not installed, cannot extract DOCX content")
            return None
        except Exception as e:
            logger.error(f"Error extracting DOCX content from {file_path}: {str(e)}")
            return None
    
    def _extractImageContent(self, file_path: Path) -> Optional[str]:
        """Extract text from images using OCR."""
        try:
            import easyocr
            from PIL import Image
            
            # Initialize EasyOCR reader (English only for now)
            reader = easyocr.Reader(['en'], gpu=False)
            
            # Read text from image
            results = reader.readtext(str(file_path))
            
            if results:
                # Extract just the text portions
                text_content = [result[1] for result in results]
                return " ".join(text_content)
            
            return None
            
        except ImportError:
            logger.warning("EasyOCR or PIL not installed, cannot extract image content")
            return None
        except Exception as e:
            logger.error(f"Error extracting image content from {file_path}: {str(e)}")
            return None
    
    def analyzeDirectory(self, dir_path: Path) -> Dict[str, Any]:
        """Analyze a directory's contents."""
        try:
            # Count files by type
            file_types = {}
            total_size = 0
            file_count = 0
            
            for file_path in dir_path.rglob('*'):
                if file_path.is_file():
                    file_count += 1
                    ext = file_path.suffix.lower()
                    file_types[ext] = file_types.get(ext, 0) + 1
                    
                    try:
                        total_size += file_path.stat().st_size
                    except:
                        pass
            
            return {
                "path": str(dir_path),
                "file_count": file_count,
                "total_size": total_size,
                "file_types": file_types
            }
            
        except Exception as e:
            logger.error(f"Error analyzing directory {dir_path}: {str(e)}")
            return {"error": str(e)}
