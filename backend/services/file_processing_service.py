#type: ignore
import os
from typing import Dict, List, Tuple
import traceback

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from PIL import Image
    import pytesseract
    IMAGE_OCR_AVAILABLE = True
except ImportError:
    IMAGE_OCR_AVAILABLE = False

try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import pandas as pd
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False

class FileProcessingService:
    """Service for processing and analyzing uploaded files with fallback support"""
    
    def __init__(self, upload_folder: str):
        self.upload_folder = upload_folder
        self.supported_types = {
            'pdf': ['application/pdf', '.pdf'],
            'image': ['image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/tiff', 'image/webp'],
            'document': [
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 
                'application/msword', 'text/plain', '.docx', '.doc', '.txt', '.rtf'
            ],
            'spreadsheet': [
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'application/vnd.ms-excel', 'text/csv', '.xlsx', '.xls', '.csv'
            ]
        }
        
        # Check available libraries
        self.capabilities = {
            'pdf': PDF_AVAILABLE,
            'image_ocr': IMAGE_OCR_AVAILABLE,
            'docx': DOCX_AVAILABLE,
            'excel': EXCEL_AVAILABLE,
            'magic': MAGIC_AVAILABLE
        }
        
        # print(f"[FILE] File processing capabilities: {self.capabilities}")
    
    def process_file(self, file_path: str, file_info: Dict) -> Dict:
        """Process uploaded file and extract content with fallback support"""
        try:
            if not os.path.exists(file_path):
                return {'success': False, 'error': 'File not found'}
            
            file_type = self._detect_file_type(file_path, file_info)
            content = ""
            analysis = {}
            
            print(f"[FILE] Processing file: {file_info.get('original_name')} as {file_type}")
            
            if file_type == 'pdf' and self.capabilities['pdf']:
                content, analysis = self._process_pdf(file_path)
            elif file_type == 'image' and self.capabilities['image_ocr']:
                content, analysis = self._process_image(file_path)
            elif file_type == 'document':
                content, analysis = self._process_document(file_path, file_info)
            elif file_type == 'spreadsheet' and self.capabilities['excel']:
                content, analysis = self._process_spreadsheet(file_path, file_info)
            else:
                content, analysis = self._process_generic_file(file_path, file_info)
            
            return {
                'success': True,
                'file_type': file_type,
                'content': content,
                'analysis': analysis,
                'file_info': file_info,
                'capabilities_used': self.capabilities
            }
            
        except Exception as e:
            print(f"[FILE] Error processing file: {e}")
            traceback.print_exc()
            return {'success': False, 'error': str(e)}
    
    def _detect_file_type(self, file_path: str, file_info: Dict) -> str:
        """Detect file type from path and info with fallback"""
        try:
            # Try magic library first if available
            if self.capabilities['magic']:
                try:
                    mime_type = magic.from_file(file_path, mime=True)
                    for category, types in self.supported_types.items():
                        if mime_type in types:
                            return category
                except Exception as e:
                    print(f"[FILE] Magic detection failed: {e}")
            
            # Fallback to file extension
            file_name = file_info.get('original_name', file_info.get('filename', ''))
            if not file_name:
                return 'unknown'
            
            ext = os.path.splitext(file_name.lower())[1]
            
            if ext in ['.pdf']:
                return 'pdf'
            elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp']:
                return 'image'
            elif ext in ['.docx', '.doc', '.txt', '.rtf']:
                return 'document'
            elif ext in ['.xlsx', '.xls', '.csv']:
                return 'spreadsheet'
            
            # Check file category from existing file info
            category = file_info.get('category', 'unknown')
            if category in ['images']:
                return 'image'
            elif category in ['documents']:
                return 'document'
            elif category in ['spreadsheets']:
                return 'spreadsheet'
            
            return 'unknown'
            
        except Exception as e:
            print(f"[FILE] Error detecting file type: {e}")
            return 'unknown'
    
    def _process_pdf(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from PDF with fallback"""
        try:
            if not self.capabilities['pdf']:
                return self._pdf_fallback(file_path)
            
            content = ""
            page_count = 0
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page_count = len(pdf_reader.pages)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            content += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                    except Exception as e:
                        content += f"\n--- Page {page_num + 1} (Error extracting text) ---\n"
                        print(f"[FILE] Error extracting page {page_num + 1}: {e}")
            
            analysis = {
                'page_count': page_count,
                'text_length': len(content),
                'has_text': len(content.strip()) > 0,
                'method': 'PyPDF2'
            }
            
            if not content.strip():
                content = f"PDF file with {page_count} pages. Text extraction may require OCR for scanned documents."
            
            return content.strip(), analysis
            
        except Exception as e:
            print(f"[FILE] Error processing PDF: {e}")
            return self._pdf_fallback(file_path)
    
    def _pdf_fallback(self, file_path: str) -> Tuple[str, Dict]:
        """Fallback for PDF processing"""
        try:
            file_size = os.path.getsize(file_path)
            return (
                f"PDF file detected (size: {self._format_size(file_size)}). PDF text extraction requires PyPDF2 library. Please install with: pip install PyPDF2",
                {'error': 'PyPDF2 not available', 'file_size': file_size, 'method': 'fallback'}
            )
        except Exception as e:
            return f"PDF file detected but could not be analyzed: {str(e)}", {'error': str(e)}
    
    def _process_image(self, file_path: str) -> Tuple[str, Dict]:
        """Extract text from image using OCR with fallback"""
        try:
            if not self.capabilities['image_ocr']:
                return self._image_fallback(file_path)
            
            # Try to open and process image
            image = Image.open(file_path)
            
            # Extract text using OCR
            try:
                extracted_text = pytesseract.image_to_string(image)
            except Exception as ocr_error:
                print(f"[FILE] OCR failed: {ocr_error}")
                extracted_text = ""
            
            analysis = {
                'image_size': image.size,
                'image_mode': image.mode,
                'text_extracted': len(extracted_text.strip()) > 0,
                'text_length': len(extracted_text),
                'method': 'Tesseract OCR'
            }
            
            if extracted_text.strip():
                content = f"Text extracted from image:\n{extracted_text}"
            else:
                content = f"Image file ({image.size[0]}x{image.size[1]} pixels). No readable text found with OCR."
            
            return content, analysis
            
        except Exception as e:
            print(f"[FILE] Error processing image: {e}")
            return self._image_fallback(file_path)
    
    def _image_fallback(self, file_path: str) -> Tuple[str, Dict]:
        """Fallback for image processing"""
        try:
            file_size = os.path.getsize(file_path)
            return (
                f"Image file detected (size: {self._format_size(file_size)}). OCR text extraction requires PIL and pytesseract libraries.",
                {'error': 'PIL/pytesseract not available', 'file_size': file_size, 'method': 'fallback'}
            )
        except Exception as e:
            return f"Image file detected but could not be analyzed: {str(e)}", {'error': str(e)}
    
    def _process_document(self, file_path: str, file_info: Dict) -> Tuple[str, Dict]:
        """Process Word documents and text files with fallback"""
        try:
            file_name = file_info.get('original_name', file_info.get('filename', ''))
            content = ""
            analysis = {}
            
            if file_name.lower().endswith('.docx') and self.capabilities['docx']:
                # Process DOCX file
                doc = docx.Document(file_path)
                content = "\n".join([paragraph.text for paragraph in doc.paragraphs])
                
                analysis = {
                    'paragraph_count': len(doc.paragraphs),
                    'text_length': len(content),
                    'method': 'python-docx'
                }
                
            elif file_name.lower().endswith(('.txt', '.rtf')) or 'text' in file_info.get('mime_type', ''):
                # Process text files
                encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
                
                for encoding in encodings:
                    try:
                        with open(file_path, 'r', encoding=encoding) as file:
                            content = file.read()
                        analysis = {
                            'line_count': len(content.split('\n')),
                            'text_length': len(content),
                            'encoding': encoding,
                            'method': 'text file'
                        }
                        break
                    except UnicodeDecodeError:
                        continue
                
                if not content:
                    content = "Text file detected but encoding could not be determined."
                    analysis = {'error': 'encoding_error'}
            
            else:
                # Generic document fallback
                file_size = os.path.getsize(file_path)
                content = f"Document file detected (size: {self._format_size(file_size)}). Content extraction may require specific libraries."
                analysis = {
                    'file_size': file_size,
                    'method': 'fallback',
                    'note': 'Specific document processing libraries may be needed'
                }
            
            return content, analysis
            
        except Exception as e:
            print(f"[FILE] Error processing document: {e}")
            file_size = os.path.getsize(file_path)
            return (
                f"Document file detected but could not be processed: {str(e)}",
                {'error': str(e), 'file_size': file_size}
            )
    
    def _process_spreadsheet(self, file_path: str, file_info: Dict) -> Tuple[str, Dict]:
        """Process Excel and CSV files with fallback"""
        try:
            if not self.capabilities['excel']:
                return self._spreadsheet_fallback(file_path, file_info)
            
            file_name = file_info.get('original_name', file_info.get('filename', ''))
            content = ""
            
            try:
                if file_name.lower().endswith('.csv'):
                    df = pd.read_csv(file_path, nrows=100)  # Limit to first 100 rows for preview
                else:
                    df = pd.read_excel(file_path, nrows=100)  # Limit to first 100 rows for preview
                
                # Create summary of the spreadsheet
                content = f"Spreadsheet Summary:\n"
                content += f"Rows: {len(df)}, Columns: {len(df.columns)}\n\n"
                content += f"Column names: {', '.join(df.columns.tolist())}\n\n"
                
                # Show first few rows
                if len(df) > 0:
                    content += "First 5 rows:\n"
                    content += df.head().to_string(index=False)
                    
                    if len(df) > 5:
                        content += f"\n\n... (showing first 5 rows of {len(df)}+ total rows)"
                
                analysis = {
                    'row_count': len(df),
                    'column_count': len(df.columns),
                    'columns': df.columns.tolist(),
                    'method': 'pandas',
                    'note': 'Limited to first 100 rows for preview'
                }
                
            except Exception as read_error:
                print(f"[FILE] Error reading spreadsheet: {read_error}")
                return self._spreadsheet_fallback(file_path, file_info)
            
            return content, analysis
            
        except Exception as e:
            print(f"[FILE] Error processing spreadsheet: {e}")
            return self._spreadsheet_fallback(file_path, file_info)
    
    def _spreadsheet_fallback(self, file_path: str, file_info: Dict) -> Tuple[str, Dict]:
        """Fallback for spreadsheet processing"""
        try:
            file_size = os.path.getsize(file_path)
            file_name = file_info.get('original_name', 'spreadsheet')
            return (
                f"Spreadsheet file '{file_name}' detected (size: {self._format_size(file_size)}). Content extraction requires pandas library.",
                {'error': 'pandas not available', 'file_size': file_size, 'method': 'fallback'}
            )
        except Exception as e:
            return f"Spreadsheet file detected but could not be analyzed: {str(e)}", {'error': str(e)}
    
    def _process_generic_file(self, file_path: str, file_info: Dict) -> Tuple[str, Dict]:
        """Process unknown file types"""
        try:
            file_size = os.path.getsize(file_path)
            file_name = file_info.get('original_name', 'unknown file')
            file_category = file_info.get('category', 'unknown')
            
            content = f"File '{file_name}' uploaded successfully.\n"
            content += f"Type: {file_category}\n"
            content += f"Size: {self._format_size(file_size)}\n"
            content += f"Content analysis not available for this file type."
            
            analysis = {
                'file_size': file_size,
                'category': file_category,
                'method': 'generic',
                'capabilities_available': self.capabilities
            }
            
            return content, analysis
            
        except Exception as e:
            return f"File uploaded but could not be analyzed: {str(e)}", {'error': str(e)}
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human readable format"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_names[i]}"
    
    def get_file_summary(self, processed_files: List[Dict]) -> str:
        """Generate summary of all processed files"""
        if not processed_files:
            return "No files to analyze."
        
        summary_parts = []
        
        for file_data in processed_files:
            if not file_data.get('success'):
                continue
                
            file_info = file_data.get('file_info', {})
            file_name = file_info.get('original_name', 'Unknown file')
            file_type = file_data.get('file_type', 'unknown')
            content = file_data.get('content', '')
            
            # Truncate content for summary
            content_preview = content[:500] + "..." if len(content) > 500 else content
            
            summary_parts.append(f"📄 {file_name} ({file_type}):\n{content_preview}")
        
        return "\n\n".join(summary_parts)
    
    def get_capabilities_info(self) -> Dict:
        """Get information about available processing capabilities"""
        missing_libraries = []
        
        if not self.capabilities['pdf']:
            missing_libraries.append("PyPDF2 (for PDF text extraction)")
        if not self.capabilities['image_ocr']:
            missing_libraries.append("PIL + pytesseract (for image OCR)")
        if not self.capabilities['docx']:
            missing_libraries.append("python-docx (for Word documents)")
        if not self.capabilities['excel']:
            missing_libraries.append("pandas + openpyxl (for Excel files)")
        if not self.capabilities['magic']:
            missing_libraries.append("python-magic (for file type detection)")
        
        return {
            'capabilities': self.capabilities,
            'missing_libraries': missing_libraries,
            'install_command': f"pip install {' '.join([lib.split(' ')[0] for lib in missing_libraries])}" if missing_libraries else None
        }
