"""
文件处理工具类
"""
import os
import uuid
from werkzeug.utils import secure_filename


class FileHandler:
    """文件处理工具类"""
    
    @staticmethod
    def allowed_file(filename, allowed_extensions):
        """
        检查文件类型是否允许
        
        Args:
            filename: 文件名
            allowed_extensions: 允许的扩展名集合
        
        Returns:
            bool: 是否允许
        """
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in allowed_extensions
    
    @staticmethod
    def generate_unique_filename(original_filename):
        """
        生成唯一文件名
        
        Args:
            original_filename: 原始文件名
        
        Returns:
            str: 唯一文件名
        """
        ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
        unique_name = f"{uuid.uuid4().hex}.{ext}" if ext else uuid.uuid4().hex
        return unique_name
    
    @staticmethod
    def save_file(file, upload_folder, allowed_extensions):
        """
        保存上传的文件
        
        Args:
            file: 文件对象
            upload_folder: 上传目录
            allowed_extensions: 允许的扩展名集合
        
        Returns:
            dict: 包含文件名、路径、大小等信息的字典
        
        Raises:
            ValueError: 文件类型不允许
        """
        if file is None or file.filename == '':
            raise ValueError('未选择文件')
        
        # 用原始文件名检查扩展名（中文文件名友好）
        original_filename = file.filename
        if not FileHandler.allowed_file(original_filename, allowed_extensions):
            raise ValueError(f'不支持的文件类型。允许的类型: {", ".join(allowed_extensions)}')
        
        # 生成安全文件名用于保存（secure_filename 会移除中文，所以若为空则用 UUID）
        safe_name = secure_filename(original_filename)
        if not safe_name or '.' not in safe_name:
            ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'dat'
            safe_name = f"{uuid.uuid4().hex}.{ext}"
        
        # 生成唯一文件名
        unique_filename = FileHandler.generate_unique_filename(safe_name)
        file_path = os.path.join(upload_folder, unique_filename)
        
        # 保存文件
        file.save(file_path)
        
        # 获取文件大小和类型
        file_size = os.path.getsize(file_path)
        file_type = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
        
        return {
            'original_filename': original_filename,
            'unique_filename': unique_filename,
            'file_path': file_path,
            'file_size': file_size,
            'file_type': file_type
        }
    
    @staticmethod
    def delete_file(file_path):
        """
        删除文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            bool: 是否成功删除
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception:
            return False
    
    @staticmethod
    def read_file_content(file_path, encoding='utf-8'):
        """
        读取文件内容
        
        Args:
            file_path: 文件路径
            encoding: 编码格式
        
        Returns:
            str: 文件内容
        
        Raises:
            ValueError: 读取失败
        """
        try:
            ext = file_path.rsplit('.', 1)[1].lower() if '.' in file_path else ''
            
            if ext == 'txt':
                with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                    return f.read()
            
            elif ext in ['doc', 'docx']:
                return FileHandler._read_word_document(file_path)
            
            elif ext == 'pdf':
                return FileHandler._read_pdf_document(file_path)
            
            else:
                raise ValueError(f'不支持的文件格式: {ext}')
                
        except Exception as e:
            raise ValueError(f'读取文件失败: {str(e)}')
    
    @staticmethod
    def _read_word_document(file_path):
        """读取 Word 文档内容"""
        try:
            from docx import Document
            doc = Document(file_path)
            return '\n'.join([paragraph.text for paragraph in doc.paragraphs])
        except ImportError:
            raise ValueError('请安装 python-docx 库以读取 Word 文档: pip install python-docx')
        except Exception as e:
            raise ValueError(f'读取 Word 文档失败: {str(e)}')
    
    @staticmethod
    def _read_pdf_document(file_path):
        """读取 PDF 文档内容"""
        try:
            import PyPDF2
            with open(file_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                text = ''
                for page in pdf_reader.pages:
                    text += page.extract_text() + '\n'
                return text
        except ImportError:
            raise ValueError('请安装 PyPDF2 库以读取 PDF 文档: pip install PyPDF2')
        except Exception as e:
            raise ValueError(f'读取 PDF 文档失败: {str(e)}')
    
    @staticmethod
    def format_file_size(size_bytes):
        """
        格式化文件大小
        
        Args:
            size_bytes: 字节数
        
        Returns:
            str: 格式化后的文件大小
        """
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.2f} MB"
