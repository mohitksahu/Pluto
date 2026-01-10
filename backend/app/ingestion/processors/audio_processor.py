"""
Audio processor using Whisper for transcription
"""
import logging
from pathlib import Path
from typing import List, Dict, Any

import whisper
import torch

from app.config import settings

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Processor for audio files using Whisper"""

    def __init__(self):
        self.supported_extensions = ['.mp3', '.wav', '.flac', '.m4a', '.aac', '.ogg']
        self.model = None
        self.model_name = getattr(settings, 'WHISPER_MODEL', 'base')

    def _load_model(self):
        """Load Whisper model if not already loaded"""
        if self.model is None:
            logger.info(f"Loading Whisper model: {self.model_name}")
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = whisper.load_model(self.model_name, device=device)
            logger.info("Whisper model loaded successfully")

    def can_process(self, file_path: Path) -> bool:
        """Check if the processor can handle the file"""
        return file_path.suffix.lower() in self.supported_extensions

    def extract_text(self, file_path: Path) -> Dict[str, Any]:
        """
        Transcribe audio file using Whisper

        Args:
            file_path: Path to the audio file

        Returns:
            Dictionary containing transcribed text and metadata
        """
        try:
            logger.info(f"Processing audio: {file_path}")

            # Load model if needed
            self._load_model()

            # Transcribe audio
            result = self.model.transcribe(str(file_path))

            # Get audio metadata
            metadata = {
                'duration': result.get('duration', 0),
                'language': result.get('language', 'unknown'),
                'file_size': file_path.stat().st_size,
            }

            # Extract segments with timestamps
            segments = []
            for segment in result['segments']:
                segments.append({
                    'start': segment['start'],
                    'end': segment['end'],
                    'text': segment['text'].strip(),
                    'confidence': segment.get('confidence', 0)
                })

            # Combine all text
            full_text = result['text'].strip()

            transcription_result = {
                'content': full_text,
                'metadata': metadata,
                'segments': segments,
                'total_chars': len(full_text),
                'modality': 'text',
                'source_type': 'audio',
                'language': result.get('language', 'unknown'),
                'duration': result.get('duration', 0)
            }

            logger.info(f"Successfully transcribed audio: {len(full_text)} characters, duration: {result.get('duration', 0):.2f}s")
            return transcription_result

        except Exception as e:
            logger.error(f"Failed to process audio {file_path}: {e}")
            raise Exception(f"Audio processing failed: {str(e)}")

    def extract_segments(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Extract individual segments as separate chunks

        Args:
            file_path: Path to the audio file

        Returns:
            List of segment dictionaries
        """
        result = self.extract_text(file_path)
        segments = result['segments']

        # Add source metadata to each segment
        for segment in segments:
            segment.update({
                'source_file': str(file_path),
                'modality': 'text',
                'source_type': 'audio',
                'metadata': result['metadata']
            })

        return segments

    def get_summary(self, file_path: Path) -> Dict[str, Any]:
        """
        Get a summary of the audio file without full transcription

        Args:
            file_path: Path to the audio file

        Returns:
            Summary dictionary
        """
        try:
            # Get basic file info
            file_size = file_path.stat().st_size

            # Try to get duration using whisper (loads model)
            self._load_model()
            audio = whisper.load_audio(str(file_path))
            duration = len(audio) / whisper.audio.SAMPLE_RATE

            return {
                'file_name': file_path.name,
                'file_size': file_size,
                'duration': duration,
                'can_process': True
            }

        except Exception as e:
            logger.error(f"Failed to get audio summary: {e}")
            return {
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'can_process': False,
                'error': str(e)
            }