#type: ignore
import os
import uuid
import glob
import mimetypes
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from PIL import Image

upload_bp = Blueprint('upload', __name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {
    'images': {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'tiff'},
    'documents': {'pdf', 'doc', 'docx', 'txt', 'rtf', 'odt'},
    'spreadsheets': {'xls', 'xlsx', 'csv', 'ods'},
    'presentations': {'ppt', 'pptx', 'odp'},
    'archives': {'zip', 'rar', '7z', 'tar', 'gz'}
}

ALL_ALLOWED_EXTENSIONS = set()
for ext_list in ALLOWED_EXTENSIONS.values():
    ALL_ALLOWED_EXTENSIONS.update(ext_list)

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALL_ALLOWED_EXTENSIONS

def get_file_category(filename):
    """Get file category based on extension"""
    if not filename or '.' not in filename:
        return 'other'
    
    ext = filename.rsplit('.', 1)[1].lower()
    for category, extensions in ALLOWED_EXTENSIONS.items():
        if ext in extensions:
            return category
    return 'other'

def compress_image(file_path, max_size=(1920, 1080), quality=85):
    """Compress image if it's too large"""
    try:
        with Image.open(file_path) as img:
            # Convert RGBA to RGB if necessary
            if img.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            
            # Resize if image is too large
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Save with compression
            img.save(file_path, optimize=True, quality=quality)
            return True
    except Exception as e:
        print(f"Error compressing image: {e}")
        return False

def get_file_icon(file_category, file_ext):
    """Get appropriate icon for file type"""
    icons = {
        'images': '🖼️',
        'documents': {
            'pdf': '📄',
            'doc': '📝', 'docx': '📝',
            'txt': '📋', 'rtf': '📋',
            'odt': '📝'
        },
        'spreadsheets': {
            'xls': '📊', 'xlsx': '📊',
            'csv': '📈',
            'ods': '📊'
        },
        'presentations': {
            'ppt': '📽️', 'pptx': '📽️',
            'odp': '📽️'
        },
        'archives': {
            'zip': '🗜️', 'rar': '🗜️',
            '7z': '🗜️', 'tar': '🗜️',
            'gz': '🗜️'
        }
    }
    
    if file_category in icons:
        category_icons = icons[file_category]
        if isinstance(category_icons, dict):
            return category_icons.get(file_ext, '📎')
        return category_icons
    return '📎'

def process_file_content(file_path, file_metadata):
    """Process file content using the file processing service"""
    try:
        # Get file processing service from app
        file_processor = getattr(current_app, 'file_processing_service', None)
        
        if not file_processor:
            print("[UPLOAD] File processing service not available")
            return {
                'processed': False,
                'error': 'File processing service not available',
                'content_preview': 'File uploaded successfully but content analysis is not available.'
            }
        
        # Process the file
        result = file_processor.process_file(file_path, file_metadata)
        
        if result.get('success'):
            content = result.get('content', '')
            analysis = result.get('analysis', {})
            
            # Create content preview (first 300 characters)
            content_preview = content[:300] + "..." if len(content) > 300 else content
            
            return {
                'processed': True,
                'success': True,
                'file_type': result.get('file_type', 'unknown'),
                'content_preview': content_preview,
                'full_content_length': len(content),
                'analysis': analysis,
                'capabilities_used': result.get('capabilities_used', {}),
                'processing_method': analysis.get('method', 'unknown')
            }
        else:
            error_msg = result.get('error', 'Unknown processing error')
            print(f"[UPLOAD] File processing failed: {error_msg}")
            
            return {
                'processed': False,
                'success': False,
                'error': error_msg,
                'content_preview': f'File uploaded successfully. Content processing failed: {error_msg}'
            }
            
    except Exception as e:
        print(f"[UPLOAD] Error processing file content: {e}")
        return {
            'processed': False,
            'success': False,
            'error': str(e),
            'content_preview': f'File uploaded successfully. Content processing error: {str(e)}'
        }

@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    """Handle single file upload with enhanced content processing"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        # Check if file was selected
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        # Check file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)  # Reset file pointer
        
        if file_size > MAX_FILE_SIZE:
            return jsonify({
                'success': False, 
                'error': f'File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB'
            }), 400
        
        if file and allowed_file(file.filename):
            # Secure the filename
            original_filename = secure_filename(file.filename)
            
            # Generate unique filename
            file_ext = original_filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4()}.{file_ext}"
            
            # Ensure upload directory exists
            upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
            os.makedirs(upload_path, exist_ok=True)
            
            # Full file path
            file_path = os.path.join(upload_path, unique_filename)
            
            # Save file
            file.save(file_path)
            
            # Get file info
            file_category = get_file_category(original_filename)
            mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
            
            # Compress image if it's an image
            if file_category == 'images':
                compress_image(file_path)
                # Recalculate file size after compression
                file_size = os.path.getsize(file_path)
            
            # File URL for access
            file_url = f"/api/upload/files/{unique_filename}"
            
            # Base file metadata
            file_metadata = {
                'id': str(uuid.uuid4()),
                'original_name': original_filename,
                'filename': unique_filename,
                'stored_name': unique_filename,  # For compatibility
                'name': unique_filename,  # For compatibility
                'size': file_size,
                'size_formatted': format_file_size(file_size),
                'mime_type': mime_type,
                'category': file_category,
                'extension': file_ext,
                'icon': get_file_icon(file_category, file_ext),
                'url': file_url,
                'uploaded_at': datetime.utcnow().isoformat() + 'Z'
            }
            
            # ENHANCED: Process file content
            processing_result = process_file_content(file_path, file_metadata)
            
            # Add processing results to metadata
            file_metadata.update(processing_result)
            
            # Create enhanced response
            response_data = {
                'success': True,
                'message': 'File uploaded successfully',
                'file': file_metadata,
                'url': file_url,
                'name': original_filename,
                'size': file_size,
                'type': mime_type
            }
            
            # Add detailed processing information
            if processing_result.get('success'):
                response_data['processing'] = {
                    'success': True,
                    'file_type': processing_result.get('file_type'),
                    'content_preview': processing_result.get('content_preview'),
                    'content_length': processing_result.get('full_content_length', 0),
                    'analysis': processing_result.get('analysis', {}),
                    'method': processing_result.get('processing_method', 'unknown')
                }
                
                # Add specific info based on file type
                analysis = processing_result.get('analysis', {})
                if file_category == 'documents' and 'pdf' in file_ext:
                    response_data['processing']['pdf_info'] = {
                        'pages': analysis.get('page_count', 0),
                        'has_text': analysis.get('has_text', False),
                        'text_length': analysis.get('text_length', 0)
                    }
                elif file_category == 'images':
                    response_data['processing']['image_info'] = {
                        'size': analysis.get('image_size', [0, 0]),
                        'mode': analysis.get('image_mode', 'unknown'),
                        'text_found': analysis.get('text_extracted', False),
                        'text_length': analysis.get('text_length', 0)
                    }
                elif file_category == 'spreadsheets':
                    response_data['processing']['spreadsheet_info'] = {
                        'rows': analysis.get('row_count', 0),
                        'columns': analysis.get('column_count', 0),
                        'column_names': analysis.get('columns', [])
                    }
            else:
                response_data['processing'] = {
                    'success': False,
                    'error': processing_result.get('error', 'Processing failed'),
                    'fallback_message': processing_result.get('content_preview', 'File uploaded successfully')
                }
            
            # Log successful upload with processing info
            print(f"File uploaded: {original_filename} -> {unique_filename}")
            print(f"   Processing: {'Success' if processing_result.get('success') else 'Failed'}")
            if processing_result.get('success'):
                content_length = processing_result.get('full_content_length', 0)
                print(f"   Content extracted: {content_length} characters")
            
            return jsonify(response_data)
        
        else:
            allowed_ext_str = ', '.join(sorted(ALL_ALLOWED_EXTENSIONS))
            return jsonify({
                'success': False, 
                'error': f'File type not allowed. Allowed types: {allowed_ext_str}'
            }), 400
    
    except Exception as e:
        print(f"Upload error: {e}")
        return jsonify({
            'success': False, 
            'error': 'File upload failed. Please try again.'
        }), 500

@upload_bp.route('/upload/analyze/<filename>', methods=['POST'])
def analyze_file(filename):
    """Analyze a specific uploaded file"""
    try:
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        file_path = os.path.join(upload_path, filename)
        
        # Security check
        if not os.path.exists(file_path) or not os.path.commonpath([upload_path, file_path]) == upload_path:
            return jsonify({'success': False, 'error': 'File not found'}), 404
        
        # Get analysis request data
        data = request.get_json() or {}
        analysis_type = data.get('analysis_type', 'full')
        
        # Get basic file info
        file_size = os.path.getsize(file_path)
        mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        file_category = get_file_category(filename)
        
        # Create file metadata for processing
        file_metadata = {
            'original_name': filename,
            'filename': filename,
            'stored_name': filename,
            'size': file_size,
            'mime_type': mime_type,
            'category': file_category,
            'extension': file_ext
        }
        
        # Process file content
        processing_result = process_file_content(file_path, file_metadata)
        
        if processing_result.get('success'):
            return jsonify({
                'success': True,
                'filename': filename,
                'analysis_type': analysis_type,
                'file_info': file_metadata,
                'content_preview': processing_result.get('content_preview'),
                'content_length': processing_result.get('full_content_length', 0),
                'analysis': processing_result.get('analysis', {}),
                'processing_method': processing_result.get('processing_method'),
                'capabilities_used': processing_result.get('capabilities_used', {})
            })
        else:
            return jsonify({
                'success': False,
                'filename': filename,
                'error': processing_result.get('error', 'Analysis failed'),
                'fallback_info': processing_result.get('content_preview', 'File exists but could not be analyzed')
            }), 500
            
    except Exception as e:
        print(f"Error analyzing file {filename}: {e}")
        return jsonify({
            'success': False, 
            'error': f'Failed to analyze file: {str(e)}'
        }), 500

@upload_bp.route('/upload/content/<filename>')
def get_file_content(filename):
    """Get full content of a processed file"""
    try:
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        file_path = os.path.join(upload_path, filename)
        
        # Security check
        if not os.path.exists(file_path) or not os.path.commonpath([upload_path, file_path]) == upload_path:
            return jsonify({'success': False, 'error': 'File not found'}), 404
        
        # Get file processor
        file_processor = getattr(current_app, 'file_processing_service', None)
        
        if not file_processor:
            return jsonify({
                'success': False, 
                'error': 'File processing service not available'
            }), 503
        
        # Create file metadata
        file_size = os.path.getsize(file_path)
        mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        file_category = get_file_category(filename)
        
        file_metadata = {
            'original_name': filename,
            'filename': filename,
            'size': file_size,
            'mime_type': mime_type,
            'category': file_category,
            'extension': file_ext
        }
        
        # Process file
        result = file_processor.process_file(file_path, file_metadata)
        
        if result.get('success'):
            return jsonify({
                'success': True,
                'filename': filename,
                'file_type': result.get('file_type'),
                'content': result.get('content', ''),
                'analysis': result.get('analysis', {}),
                'file_info': file_metadata
            })
        else:
            return jsonify({
                'success': False,
                'filename': filename,
                'error': result.get('error', 'Processing failed')
            }), 500
            
    except Exception as e:
        print(f"Error getting file content {filename}: {e}")
        return jsonify({
            'success': False, 
            'error': f'Failed to get file content: {str(e)}'
        }), 500

@upload_bp.route('/upload/files/<filename>')
def serve_file(filename):
    """Serve uploaded files"""
    try:
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        file_path = os.path.join(upload_path, filename)
        
        # Security check - ensure file exists and is within upload directory
        if not os.path.exists(file_path) or not os.path.commonpath([upload_path, file_path]) == upload_path:
            return jsonify({'error': 'File not found'}), 404
        
        return send_from_directory(upload_path, filename)
    except Exception as e:
        print(f"Error serving file {filename}: {e}")
        return jsonify({'error': 'File not found'}), 404

@upload_bp.route('/upload/info/<filename>')
def get_file_info(filename):
    """Get file metadata with processing information"""
    try:
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        file_path = os.path.join(upload_path, filename)
        
        # Security check
        if not os.path.exists(file_path) or not os.path.commonpath([upload_path, file_path]) == upload_path:
            return jsonify({'error': 'File not found'}), 404
        
        file_size = os.path.getsize(file_path)
        mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        file_category = get_file_category(filename)
        modified_time = datetime.fromtimestamp(os.path.getmtime(file_path))
        
        # Basic file info
        file_info = {
            'success': True,
            'filename': filename,
            'size': file_size,
            'size_formatted': format_file_size(file_size),
            'mime_type': mime_type,
            'category': file_category,
            'extension': file_ext,
            'icon': get_file_icon(file_category, file_ext),
            'url': f"/api/upload/files/{filename}",
            'modified_at': modified_time.isoformat() + 'Z'
        }
        
        # Add processing capabilities info
        file_processor = getattr(current_app, 'file_processing_service', None)
        if file_processor:
            capabilities = file_processor.get_capabilities_info()
            file_info['processing_capabilities'] = capabilities
            
            # Quick processing check (just metadata, not full content)
            try:
                file_metadata = {
                    'original_name': filename,
                    'filename': filename,
                    'category': file_category,
                    'extension': file_ext
                }
                
                processing_result = process_file_content(file_path, file_metadata)
                file_info['can_be_processed'] = processing_result.get('success', False)
                if processing_result.get('success'):
                    file_info['processing_info'] = {
                        'file_type': processing_result.get('file_type'),
                        'content_length': processing_result.get('full_content_length', 0),
                        'method': processing_result.get('processing_method')
                    }
                else:
                    file_info['processing_error'] = processing_result.get('error')
                    
            except Exception as proc_error:
                file_info['can_be_processed'] = False
                file_info['processing_error'] = str(proc_error)
        else:
            file_info['processing_capabilities'] = None
            file_info['can_be_processed'] = False
            file_info['processing_error'] = 'File processing service not available'
        
        return jsonify(file_info)
    
    except Exception as e:
        print(f"Error getting file info {filename}: {e}")
        return jsonify({'error': 'Failed to get file info'}), 500

@upload_bp.route('/upload/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    """Delete uploaded file"""
    try:
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        file_path = os.path.join(upload_path, filename)
        
        # Security check
        if not os.path.commonpath([upload_path, file_path]) == upload_path:
            return jsonify({'error': 'Invalid file path'}), 400
        
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"File deleted: {filename}")
            return jsonify({'success': True, 'message': 'File deleted successfully'})
        else:
            return jsonify({'error': 'File not found'}), 404
    
    except Exception as e:
        print(f"Error deleting file {filename}: {e}")
        return jsonify({'error': 'Failed to delete file'}), 500

@upload_bp.route('/upload/config')
def get_upload_config():
    """Get upload configuration with processing capabilities"""
    try:
        # Get processing capabilities
        file_processor = getattr(current_app, 'file_processing_service', None)
        processing_info = {}
        
        if file_processor:
            processing_info = file_processor.get_capabilities_info()
        
        config_data = {
            'success': True,
            'config': {
                'max_file_size': MAX_FILE_SIZE,
                'max_file_size_mb': MAX_FILE_SIZE // (1024 * 1024),
                'max_file_size_formatted': format_file_size(MAX_FILE_SIZE),
                'allowed_extensions': ALLOWED_EXTENSIONS,
                'all_allowed_extensions': list(sorted(ALL_ALLOWED_EXTENSIONS)),
                'upload_folder': UPLOAD_FOLDER
            },
            'processing': {
                'available': file_processor is not None,
                'capabilities': processing_info.get('capabilities', {}),
                'missing_libraries': processing_info.get('missing_libraries', []),
                'install_command': processing_info.get('install_command')
            }
        }
        
        return jsonify(config_data)
        
    except Exception as e:
        print(f"Error getting upload config: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to get upload configuration'
        }), 500

@upload_bp.route('/upload/batch', methods=['POST'])
def upload_multiple_files():
    """Handle multiple file uploads with processing"""
    try:
        uploaded_files = []
        errors = []
        
        # Check if files are in request
        if 'files' not in request.files:
            return jsonify({'success': False, 'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        
        if not files or all(file.filename == '' for file in files):
            return jsonify({'success': False, 'error': 'No files selected'}), 400
        
        # Ensure upload directory exists
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        os.makedirs(upload_path, exist_ok=True)
        
        # Process each file
        for file in files:
            if file.filename == '':
                continue
                
            try:
                # Check file size
                file.seek(0, os.SEEK_END)
                file_size = file.tell()
                file.seek(0)  # Reset file pointer
                
                if file_size > MAX_FILE_SIZE:
                    errors.append({
                        'filename': file.filename,
                        'error': f'File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB'
                    })
                    continue
                
                if allowed_file(file.filename):
                    # Secure the filename
                    original_filename = secure_filename(file.filename)
                    
                    # Generate unique filename
                    file_ext = original_filename.rsplit('.', 1)[1].lower()
                    unique_filename = f"{uuid.uuid4()}.{file_ext}"
                    
                    # Full file path
                    file_path = os.path.join(upload_path, unique_filename)
                    
                    # Save file
                    file.save(file_path)
                    
                    # Get file info
                    file_category = get_file_category(original_filename)
                    mime_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
                    
                    # Compress image if it's an image
                    if file_category == 'images':
                        compress_image(file_path)
                        # Recalculate file size after compression
                        file_size = os.path.getsize(file_path)
                    
                    # File URL for access
                    file_url = f"/api/upload/files/{unique_filename}"
                    
                    # File metadata
                    file_metadata = {
                        'id': str(uuid.uuid4()),
                        'original_name': original_filename,
                        'filename': unique_filename,
                        'stored_name': unique_filename,
                        'size': file_size,
                        'size_formatted': format_file_size(file_size),
                        'mime_type': mime_type,
                        'category': file_category,
                        'extension': file_ext,
                        'icon': get_file_icon(file_category, file_ext),
                        'url': file_url,
                        'uploaded_at': datetime.utcnow().isoformat() + 'Z'
                    }
                    
                    # Process file content
                    processing_result = process_file_content(file_path, file_metadata)
                    file_metadata.update(processing_result)
                    
                    uploaded_files.append(file_metadata)
                    print(f"File uploaded: {original_filename} -> {unique_filename}")
                    print(f"   Processing: {'Success' if processing_result.get('success') else '❌ Failed'}")
                
                else:
                    allowed_ext_str = ', '.join(sorted(ALL_ALLOWED_EXTENSIONS))
                    errors.append({
                        'filename': file.filename,
                        'error': f'File type not allowed. Allowed types: {allowed_ext_str}'
                    })
            
            except Exception as e:
                print(f"Error uploading file {file.filename}: {e}")
                errors.append({
                    'filename': file.filename,
                    'error': f'Upload failed: {str(e)}'
                })
        
        return jsonify({
            'success': len(uploaded_files) > 0,
            'message': f'{len(uploaded_files)} files uploaded successfully' + (f', {len(errors)} failed' if errors else ''),
            'files': uploaded_files,
            'errors': errors,
            'total_uploaded': len(uploaded_files),
            'total_errors': len(errors)
        })
    
    except Exception as e:
        print(f"Batch upload error: {e}")
        return jsonify({
            'success': False, 
            'error': 'Batch file upload failed. Please try again.'
        }), 500

@upload_bp.route('/upload/cleanup', methods=['POST'])
def cleanup_old_files():
    """Clean up old uploaded files (admin only)"""
    try:
        # Get cleanup age from request (default 30 days)
        data = request.get_json() or {}
        cleanup_days = data.get('days', 30)
        
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        
        if not os.path.exists(upload_path):
            return jsonify({'success': True, 'message': 'Upload directory does not exist'})
        
        # Get all files older than specified days
        cutoff_date = datetime.now() - timedelta(days=cleanup_days)
        deleted_files = []
        total_size_freed = 0
        
        for file_path in glob.glob(os.path.join(upload_path, '*')):
            if os.path.isfile(file_path):
                file_modified_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                if file_modified_time < cutoff_date:
                    try:
                        file_size = os.path.getsize(file_path)
                        os.remove(file_path)
                        deleted_files.append({
                            'filename': os.path.basename(file_path),
                            'size': file_size,
                            'modified_at': file_modified_time.isoformat()
                        })
                        total_size_freed += file_size
                        print(f"Cleaned up old file: {os.path.basename(file_path)}")
                    except Exception as e:
                        print(f"Error deleting old file {file_path}: {e}")
        
        return jsonify({
            'success': True,
            'message': f'Cleaned up {len(deleted_files)} old files',
            'deleted_files': deleted_files,
            'total_files_deleted': len(deleted_files),
            'total_size_freed': total_size_freed,
            'total_size_freed_formatted': format_file_size(total_size_freed),
            'cleanup_days': cleanup_days
        })
    
    except Exception as e:
        print(f"Cleanup error: {e}")
        return jsonify({
            'success': False,
            'error': 'File cleanup failed'
        }), 500

@upload_bp.route('/upload/stats')
def get_upload_stats():
    """Get upload statistics"""
    try:
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        
        if not os.path.exists(upload_path):
            return jsonify({
                'success': True,
                'stats': {
                    'total_files': 0,
                    'total_size': 0,
                    'total_size_formatted': '0 B',
                    'file_types': {},
                    'file_categories': {},
                    'recent_files': []
                }
            })
        
        total_files = 0
        total_size = 0
        file_types = {}
        file_categories = {}
        recent_files = []
        
        # Get all files with their info
        files_info = []
        for file_path in glob.glob(os.path.join(upload_path, '*')):
            if os.path.isfile(file_path):
                filename = os.path.basename(file_path)
                file_size = os.path.getsize(file_path)
                modified_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                total_files += 1
                total_size += file_size
                
                # Count file types
                file_ext = os.path.splitext(filename)[1].lower()
                if file_ext:
                    file_types[file_ext] = file_types.get(file_ext, 0) + 1
                
                # Count file categories
                category = get_file_category(filename)
                file_categories[category] = file_categories.get(category, 0) + 1
                
                files_info.append({
                    'filename': filename,
                    'size': file_size,
                    'size_formatted': format_file_size(file_size),
                    'modified_at': modified_time.isoformat(),
                    'category': category,
                    'extension': file_ext,
                    'icon': get_file_icon(category, file_ext.lstrip('.'))
                })
        
        # Sort by modification time and get recent files
        files_info.sort(key=lambda x: x['modified_at'], reverse=True)
        recent_files = files_info[:10]  # Get 10 most recent files
        
        return jsonify({
            'success': True,
            'stats': {
                'total_files': total_files,
                'total_size': total_size,
                'total_size_formatted': format_file_size(total_size),
                'file_types': file_types,
                'file_categories': file_categories,
                'recent_files': recent_files,
                'upload_path': upload_path,
                'average_file_size': total_size // total_files if total_files > 0 else 0,
                'average_file_size_formatted': format_file_size(total_size // total_files) if total_files > 0 else '0 B'
            }
        })
    
    except Exception as e:
        print(f"Error getting upload stats: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to get upload statistics'
        }), 500

@upload_bp.route('/upload/list')
def list_files():
    """List all uploaded files with pagination"""
    try:
        # Get pagination parameters
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)  # Max 100 items per page
        category = request.args.get('category', '')
        
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        
        if not os.path.exists(upload_path):
            return jsonify({
                'success': True,
                'files': [],
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': 0,
                    'pages': 0
                }
            })
        
        # Get all files
        all_files = []
        for file_path in glob.glob(os.path.join(upload_path, '*')):
            if os.path.isfile(file_path):
                filename = os.path.basename(file_path)
                file_size = os.path.getsize(file_path)
                modified_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                file_category = get_file_category(filename)
                file_ext = os.path.splitext(filename)[1].lower()
                
                # Filter by category if specified
                if category and file_category != category:
                    continue
                
                all_files.append({
                    'filename': filename,
                    'size': file_size,
                    'size_formatted': format_file_size(file_size),
                    'modified_at': modified_time.isoformat(),
                    'category': file_category,
                    'extension': file_ext,
                    'icon': get_file_icon(file_category, file_ext.lstrip('.')),
                    'url': f"/api/upload/files/{filename}"
                })
        
        # Sort by modification time (newest first)
        all_files.sort(key=lambda x: x['modified_at'], reverse=True)
        
        # Pagination
        total_files = len(all_files)
        start_index = (page - 1) * per_page
        end_index = start_index + per_page
        files_page = all_files[start_index:end_index]
        
        total_pages = (total_files + per_page - 1) // per_page
        
        return jsonify({
            'success': True,
            'files': files_page,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_files,
                'pages': total_pages,
                'has_next': page < total_pages,
                'has_prev': page > 1
            },
            'filter': {
                'category': category
            }
        })
    
    except Exception as e:
        print(f"Error listing files: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to list files'
        }), 500

def format_file_size(size_bytes):
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"

# Error handlers for upload blueprint
@upload_bp.errorhandler(413)
def file_too_large(error):
    """Handle file too large error"""
    return jsonify({
        'success': False,
        'error': f'File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB'
    }), 413

@upload_bp.errorhandler(400)
def bad_request(error):
    """Handle bad request error"""
    return jsonify({
        'success': False,
        'error': 'Bad request. Please check your file upload.'
    }), 400

@upload_bp.errorhandler(404)
def not_found(error):
    """Handle not found error"""
    return jsonify({
        'success': False,
        'error': 'File not found.'
    }), 404

@upload_bp.errorhandler(500)
def internal_error(error):
    """Handle internal server error"""
    return jsonify({
        'success': False,
        'error': 'Internal server error occurred during file operation.'
    }), 500
