"""
AI utilities for file classification and organization using OpenAI API.
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional, List, Tuple
import re

from logger import logger
from file_analyzer import FileAnalyzer
from utils import getSafeFileName, getFileCategory


class AIOrganizer:
    """AI-powered file organization using OpenAI API."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.file_analyzer = FileAnalyzer()
        self.client = None
        
        if self.api_key:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            except ImportError:
                logger.error("OpenAI library not installed")
            except Exception as e:
                logger.error(f"Error initializing OpenAI client: {str(e)}")
    
    def classifyFile(self, file_path: Path, content_data: Optional[Dict] = None) -> Dict[str, str]:
        """
        Classify a file and suggest organization.
        Returns: {
            "suggested_name": "new_file_name.ext",
            "root_folder": "Documents",
            "sub_folders": ["Finance", "Receipts", "2025"],
            "reasoning": "This appears to be a receipt from 2025..."
        }
        """
        # Extract content if not provided
        if content_data is None:
            content_data = self.file_analyzer.extractContent(file_path)
        
        # If no AI client or content extraction failed, use fallback
        if not self.client or not content_data.get("content"):
            return self._fallbackClassification(file_path)
        
        try:
            # Prepare context for AI
            context = self._prepareFileContext(file_path, content_data)
            
            # Create prompt
            prompt = self._createClassificationPrompt(context)
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": self._getSystemPrompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            # Parse response
            result = self._parseAIResponse(response.choices[0].message.content, file_path)
            return result
            
        except Exception as e:
            logger.error(f"Error in AI classification for {file_path}: {str(e)}")
            return self._fallbackClassification(file_path)
    
    def _getSystemPrompt(self) -> str:
        """Get the system prompt for file classification."""
        return """You are a file organization assistant. Your task is to analyze files and suggest:
1. A descriptive, meaningful filename (keeping the original extension)
2. The appropriate root folder from: Applications, Desktop, Development, Documents, Downloads, Favorites, Games, Music, Pictures, Videos
3. Relevant subfolders based on content (e.g., Documents/Finance/Receipts/2025)
4. Brief reasoning for your classification

Respond in JSON format:
{
    "suggested_name": "descriptive_name.ext",
    "root_folder": "Documents",
    "sub_folders": ["Finance", "Receipts", "2025"],
    "reasoning": "This appears to be a financial receipt from 2025..."
}

Guidelines:
- Keep original file extensions
- Create logical subfolder hierarchies
- Use clear, descriptive names
- Consider dates when relevant
- Group related content together"""
    
    def _createClassificationPrompt(self, context: Dict) -> str:
        """Create the classification prompt for a file."""
        prompt_parts = [
            f"Analyze this file and suggest organization:",
            f"Current name: {context['file_name']}",
            f"File type: {context['extension']}",
            f"Size: {context['size']}",
        ]
        
        if context.get('content'):
            # Truncate content if too long
            content = context['content']
            if len(content) > 1000:
                content = content[:1000] + "..."
            prompt_parts.append(f"Content preview:\n{content}")
        
        if context.get('metadata'):
            prompt_parts.append(f"Metadata: {json.dumps(context['metadata'])}")
        
        return "\n".join(prompt_parts)
    
    def _prepareFileContext(self, file_path: Path, content_data: Dict) -> Dict:
        """Prepare context information about a file."""
        from utils import extractFileMetadata
        
        metadata = extractFileMetadata(file_path)
        
        return {
            "file_name": file_path.name,
            "extension": file_path.suffix,
            "size": metadata.get("size_readable", "Unknown"),
            "content": content_data.get("content", ""),
            "metadata": {
                "modified": str(metadata.get("modified", "")),
                "mime_type": content_data.get("mime_type", "")
            }
        }
    
    def _parseAIResponse(self, response_text: str, file_path: Path) -> Dict[str, str]:
        """Parse AI response and validate the classification."""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{[^}]+\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = json.loads(response_text)
            
            # Validate and sanitize
            valid_roots = {"Applications", "Desktop", "Development", "Documents", 
                          "Downloads", "Favorites", "Games", "Music", "Pictures", "Videos"}
            
            if result.get("root_folder") not in valid_roots:
                result["root_folder"] = getFileCategory(file_path)
            
            # Ensure suggested name keeps extension
            if "suggested_name" in result:
                suggested_stem = Path(result["suggested_name"]).stem
                result["suggested_name"] = getSafeFileName(suggested_stem) + file_path.suffix
            else:
                result["suggested_name"] = file_path.name
            
            # Ensure sub_folders is a list
            if not isinstance(result.get("sub_folders"), list):
                result["sub_folders"] = []
            
            # Sanitize subfolder names
            result["sub_folders"] = [getSafeFileName(f) for f in result["sub_folders"]]
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing AI response: {str(e)}")
            return self._fallbackClassification(file_path)
    
    def _fallbackClassification(self, file_path: Path) -> Dict[str, str]:
        """Fallback classification when AI is not available."""
        from datetime import datetime
        
        # Basic classification based on file type
        root_folder = getFileCategory(file_path)
        
        # Create basic subfolders
        sub_folders = []
        
        # Add year folder for organization
        year = datetime.now().year
        sub_folders.append(str(year))
        
        # Add extension-based subfolder for some categories
        if root_folder in ["Documents", "Pictures", "Videos", "Music"]:
            ext = file_path.suffix.lower().strip('.')
            if ext:
                sub_folders.append(ext.upper())
        
        return {
            "suggested_name": file_path.name,
            "root_folder": root_folder,
            "sub_folders": sub_folders,
            "reasoning": "Classified based on file extension (AI unavailable)"
        }
    
    def queryUnknownFileType(self, extension: str) -> Optional[str]:
        """Query web/AI about unknown file types."""
        if not self.client or not extension:
            return None
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that explains file types concisely."},
                    {"role": "user", "content": f"What is a {extension} file? Provide a brief explanation in 2-3 sentences."}
                ],
                temperature=0.3,
                max_tokens=100
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error querying file type {extension}: {str(e)}")
            return None
