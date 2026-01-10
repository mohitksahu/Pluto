"""
Base validator for ingestion validation
"""
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


class BaseValidator(ABC):
    """Abstract base class for validators"""

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []

    @abstractmethod
    def validate(self, data: Any) -> bool:
        """
        Validate the given data

        Args:
            data: Data to validate

        Returns:
            True if valid, False otherwise
        """
        pass

    def reset(self):
        """Reset validation state"""
        self.errors = []
        self.warnings = []

    def add_error(self, error: str):
        """Add a validation error"""
        self.errors.append(error)
        logger.error(f"Validation error: {error}")

    def add_warning(self, warning: str):
        """Add a validation warning"""
        self.warnings.append(warning)
        logger.warning(f"Validation warning: {warning}")

    def get_results(self) -> Dict[str, Any]:
        """Get validation results"""
        return {
            'is_valid': len(self.errors) == 0,
            'errors': self.errors,
            'warnings': self.warnings,
            'error_count': len(self.errors),
            'warning_count': len(self.warnings)
        }


class FileValidator(BaseValidator):
    """Validator for file-related checks"""

    def __init__(self, max_file_size: int = 100 * 1024 * 1024,  # 100MB
                 allowed_extensions: List[str] = None):
        super().__init__()
        self.max_file_size = max_file_size
        self.allowed_extensions = allowed_extensions or [
            '.pdf', '.txt', '.md', '.jpg', '.jpeg', '.png', '.bmp',
            '.tiff', '.tif', '.mp3', '.wav', '.flac', '.m4a', '.aac', '.ogg'
        ]

    def validate(self, file_path: Path) -> bool:
        """Validate a file"""
        self.reset()

        # Check if file exists
        if not file_path.exists():
            self.add_error(f"File does not exist: {file_path}")
            return False

        # Check if it's actually a file
        if not file_path.is_file():
            self.add_error(f"Path is not a file: {file_path}")
            return False

        # Check file size
        file_size = file_path.stat().st_size
        if file_size > self.max_file_size:
            self.add_error(f"File too large: {file_size} bytes (max: {self.max_file_size})")
            return False

        if file_size == 0:
            self.add_error("File is empty")
            return False

        # Check file extension
        if file_path.suffix.lower() not in self.allowed_extensions:
            self.add_error(f"Unsupported file extension: {file_path.suffix}")
            return False

        # Check if file is readable
        try:
            with open(file_path, 'rb') as f:
                f.read(1)  # Try to read one byte
        except Exception as e:
            self.add_error(f"File is not readable: {e}")
            return False

        return len(self.errors) == 0


class ContentValidator(BaseValidator):
    """Validator for content-related checks"""

    def __init__(self, min_content_length: int = 10, max_content_length: int = 10_000_000):
        super().__init__()
        self.min_content_length = min_content_length
        self.max_content_length = max_content_length

    def validate(self, content: str) -> bool:
        """Validate content"""
        self.reset()

        if not isinstance(content, str):
            self.add_error("Content must be a string")
            return False

        content_length = len(content)

        if content_length < self.min_content_length:
            self.add_error(f"Content too short: {content_length} chars (min: {self.min_content_length})")
            return False

        if content_length > self.max_content_length:
            self.add_error(f"Content too long: {content_length} chars (max: {self.max_content_length})")
            return False

        # Check for empty or whitespace-only content
        if not content.strip():
            self.add_error("Content is empty or contains only whitespace")
            return False

        return len(self.errors) == 0


class BatchValidator(BaseValidator):
    """Validator for batch operations"""

    def __init__(self, max_batch_size: int = 100):
        super().__init__()
        self.max_batch_size = max_batch_size

    def validate(self, file_paths: List[Path]) -> bool:
        """Validate a batch of files"""
        self.reset()

        if not isinstance(file_paths, list):
            self.add_error("Input must be a list of file paths")
            return False

        if len(file_paths) == 0:
            self.add_error("Batch is empty")
            return False

        if len(file_paths) > self.max_batch_size:
            self.add_error(f"Batch too large: {len(file_paths)} files (max: {self.max_batch_size})")
            return False

        # Check for duplicates
        path_strings = [str(path) for path in file_paths]
        if len(path_strings) != len(set(path_strings)):
            self.add_warning("Batch contains duplicate file paths")

        return len(self.errors) == 0