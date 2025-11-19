"""
File processing utilities for extracting text content from various file formats.
"""

import os
import logging
from typing import Dict, List, Optional
import PyPDF2
import docx
from striprtf.striprtf import rtf_to_text


class FileProcessingError(Exception):
    """Custom exception for file processing errors."""
    pass


class FileProcessor:
    """
    Utility class for processing and extracting text from uploaded files.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def process_file(self, file_path: str, file_extension: str) -> Dict[str, any]:
        """
        Process a file and extract its text content.
        
        Args:
            file_path: Path to the file to process
            file_extension: File extension (pdf, txt, docx, etc.)
            
        Returns:
            Dict containing extracted text and metadata
        """
        try:
            if not os.path.exists(file_path):
                raise FileProcessingError(f"File not found: {file_path}")
            
            # Extract text based on file type
            if file_extension == 'pdf':
                text_content = self._extract_pdf_text(file_path)
            elif file_extension == 'txt':
                text_content = self._extract_txt_text(file_path)
            elif file_extension == 'docx':
                text_content = self._extract_docx_text(file_path)
            elif file_extension == 'doc':
                # For .doc files, we'll try to read as text (limited support)
                text_content = self._extract_txt_text(file_path)
            elif file_extension == 'rtf':
                text_content = self._extract_rtf_text(file_path)
            elif file_extension == 'md':
                text_content = self._extract_txt_text(file_path)
            else:
                raise FileProcessingError(f"Unsupported file extension: {file_extension}")
            
            # Clean and validate extracted text
            cleaned_text = self._clean_text(text_content)
            
            if not cleaned_text or len(cleaned_text.strip()) < 10:
                raise FileProcessingError("Extracted text is too short or empty")
            
            return {
                'success': True,
                'text_content': cleaned_text,
                'word_count': len(cleaned_text.split()),
                'char_count': len(cleaned_text),
                'file_extension': file_extension
            }
            
        except Exception as e:
            self.logger.error(f"File processing failed for {file_path}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'text_content': '',
                'word_count': 0,
                'char_count': 0
            }
    
    def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF file with multiple fallback methods."""
        try:
            text_content = []
            
            # Method 1: Try PyPDF2 first
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    
                    for page_num in range(len(pdf_reader.pages)):
                        page = pdf_reader.pages[page_num]
                        page_text = page.extract_text()
                        if page_text.strip():
                            text_content.append(page_text)
                
                combined_text = '\n'.join(text_content)
                
                # Check if we got meaningful text (more than just whitespace/symbols)
                meaningful_chars = len([c for c in combined_text if c.isalnum()])
                if meaningful_chars > 50:  # At least 50 alphanumeric characters
                    return combined_text
                    
            except Exception as e:
                self.logger.warning(f"PyPDF2 extraction failed: {str(e)}")
            
            # Method 2: Try pdfplumber as fallback
            try:
                import pdfplumber
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text and page_text.strip():
                            text_content.append(page_text.strip())
                
                combined_text = '\n'.join(text_content)
                if len([c for c in combined_text if c.isalnum()]) > 50:
                    return combined_text
                    
            except ImportError:
                self.logger.info("pdfplumber not available, skipping fallback method")
            except Exception as e:
                self.logger.warning(f"pdfplumber extraction failed: {str(e)}")
            
            # If both methods failed or produced poor results
            if not text_content or len(''.join(text_content).strip()) < 50:
                raise FileProcessingError(
                    "PDF text extraction failed - document may be image-based or corrupted. "
                    "Consider converting to a text-based format or using OCR."
                )
            
            return '\n'.join(text_content)
            
        except FileProcessingError:
            raise
        except Exception as e:
            raise FileProcessingError(f"Failed to extract PDF text: {str(e)}")
    
    def _extract_txt_text(self, file_path: str) -> str:
        """Extract text from plain text file."""
        try:
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        return file.read()
                except UnicodeDecodeError:
                    continue
            
            raise FileProcessingError("Unable to decode text file with any supported encoding")
            
        except Exception as e:
            raise FileProcessingError(f"Failed to extract text: {str(e)}")
    
    def _extract_docx_text(self, file_path: str) -> str:
        """Extract text from DOCX file."""
        try:
            doc = docx.Document(file_path)
            text_content = []
            
            for paragraph in doc.paragraphs:
                text_content.append(paragraph.text)
            
            return '\n'.join(text_content)
            
        except Exception as e:
            raise FileProcessingError(f"Failed to extract DOCX text: {str(e)}")
    
    def _extract_rtf_text(self, file_path: str) -> str:
        """Extract text from RTF file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                rtf_content = file.read()
                return rtf_to_text(rtf_content)
                
        except Exception as e:
            raise FileProcessingError(f"Failed to extract RTF text: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:  # Skip empty lines
                cleaned_lines.append(line)
        
        # Join lines with single newlines
        cleaned_text = '\n'.join(cleaned_lines)
        
        # Remove excessive spaces
        import re
        cleaned_text = re.sub(r' +', ' ', cleaned_text)
        
        return cleaned_text.strip()
    
    def chunk_text(self, text: str, chunk_size: int = 800, overlap: int = 100, min_chunk_size: int = 50) -> List[Dict[str, any]]:
        """
        Split text into semantically meaningful chunks for vector database storage.
        
        Args:
            text: Text to chunk
            chunk_size: Target characters per chunk (increased default)
            overlap: Number of characters to overlap between chunks
            min_chunk_size: Minimum chunk size to avoid tiny chunks
            
        Returns:
            List of text chunks with metadata
        """
        if not text or not text.strip():
            return []
        
        text = text.strip()
        
        # If text is smaller than chunk size, return as single chunk
        if len(text) <= chunk_size:
            return [{
                'content': text,
                'chunk_index': 0,
                'total_chunks': 1,
                'start_pos': 0,
                'end_pos': len(text),
                'word_count': len(text.split())
            }]
        
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = min(start + chunk_size, len(text))
            
            # Try to find the best split point (in order of preference)
            best_split = end
            
            if end < len(text):
                # 1. Look for paragraph break (double newline)
                paragraph_break = text.rfind('\n\n', start, end)
                if paragraph_break > start + chunk_size // 3:
                    best_split = paragraph_break + 2
                
                # 2. Look for sentence ending with proper spacing
                elif True:
                    sentence_endings = ['. ', '! ', '? ', '.\n', '!\n', '?\n']
                    best_sentence_end = -1
                    
                    for ending in sentence_endings:
                        pos = text.rfind(ending, start + chunk_size // 2, end)
                        if pos > best_sentence_end:
                            best_sentence_end = pos + len(ending)
                    
                    if best_sentence_end > start + chunk_size // 2:
                        best_split = best_sentence_end
                
                # 3. Look for line break
                elif True:
                    line_break = text.rfind('\n', start + chunk_size // 2, end)
                    if line_break > start + chunk_size // 2:
                        best_split = line_break + 1
                
                # 4. Look for word boundary (last resort)
                else:
                    word_boundary = text.rfind(' ', start + chunk_size // 2, end)
                    if word_boundary > start + chunk_size // 2:
                        best_split = word_boundary + 1
            
            chunk_content = text[start:best_split].strip()
            
            # Only add chunks that meet minimum size requirement
            if chunk_content and len(chunk_content) >= min_chunk_size:
                chunks.append({
                    'content': chunk_content,
                    'chunk_index': chunk_index,
                    'start_pos': start,
                    'end_pos': best_split,
                    'word_count': len(chunk_content.split()),
                    'char_count': len(chunk_content)
                })
                chunk_index += 1
            
            # Calculate next start position with overlap
            if best_split >= len(text):
                break
                
            # Find a good overlap point (try to start at sentence/word boundary)
            next_start = max(start + min_chunk_size, best_split - overlap)
            
            # Try to start the next chunk at a word boundary
            if next_start > start:
                word_start = text.find(' ', next_start)
                if word_start != -1 and word_start < best_split:
                    next_start = word_start + 1
            
            start = next_start
            
            # Prevent infinite loops
            if start >= best_split:
                start = best_split
        
        # Add total chunks count to all chunks
        total_chunks = len(chunks)
        for chunk in chunks:
            chunk['total_chunks'] = total_chunks
        
        # Log chunking statistics
        if chunks:
            avg_chunk_size = sum(chunk['char_count'] for chunk in chunks) / len(chunks)
            self.logger.debug(f"Created {len(chunks)} chunks, average size: {avg_chunk_size:.0f} characters")
        
        return chunks