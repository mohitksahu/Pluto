

import os
from pathlib import Path

class FileValidator:
	MAX_SIZE_MB = 50
	SUPPORTED_EXTENSIONS = {'.txt', '.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.wav', '.mp3', '.ogg'}

	def __init__(self):
		self.errors = []

	def validate(self, file_path):
		self.errors = []
		path = Path(file_path)
		# Check existence
		if not path.exists():
			self.errors.append(f"File does not exist: {file_path}")
			return False
		# Check readability
		if not os.access(path, os.R_OK):
			self.errors.append(f"File is not readable: {file_path}")
			return False
		# Check file size
		size_mb = path.stat().st_size / (1024 * 1024)
		if size_mb > self.MAX_SIZE_MB:
			self.errors.append(f"File size {size_mb:.2f}MB exceeds max {self.MAX_SIZE_MB}MB.")
			return False
		# Check extension
		ext = path.suffix.lower()
		if ext not in self.SUPPORTED_EXTENSIONS:
			self.errors.append(f"Unsupported file extension: {ext}. Supported: {sorted(self.SUPPORTED_EXTENSIONS)}")
			return False
		return True



class BatchValidator:
	def __init__(self):
		self.errors = []

	def validate(self, file_list):
		self.errors = []
		validator = FileValidator()
		all_valid = True
		for file_path in file_list:
			if not validator.validate(file_path):
				all_valid = False
				self.errors.append({
					'file': str(file_path),
					'errors': validator.errors.copy()
				})
		return all_valid
