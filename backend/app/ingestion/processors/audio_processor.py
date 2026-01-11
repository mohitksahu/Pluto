from app.embeddings.models.multimodal_embedder import MultimodalEmbedder
import re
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

    def extract_text(self, file_path: Path):
        """
        Transcribe audio file using Whisper, split into sentences or 20s segments, embed each with CLIP Text Encoder.
        Returns: List[Dict] with segment text, timestamps, embedding, and metadata.
        """
        try:
            logger.info(f"Processing audio: {file_path}")
            self._load_model()
            # Use absolute path and ensure it exists
            audio_path = file_path.resolve()
            if not audio_path.exists():
                raise FileNotFoundError(f"Audio file not found: {audio_path}")
            result = self.model.transcribe(str(audio_path))
            metadata = {
                'duration': result.get('duration', 0),
                'language': result.get('language', 'unknown'),
                'file_size': file_path.stat().st_size,
            }
            segments = result['segments']
            embedder = MultimodalEmbedder()
            processed_segments = []
            for seg in segments:
                seg_text = seg['text'].strip()
                seg_start = seg['start']
                seg_end = seg['end']
                # If segment is longer than 20s, split further by sentence
                if seg_end - seg_start > 20:
                    # Split by sentence using regex
                    sentences = re.split(r'(?<=[.!?]) +', seg_text)
                    sent_start = seg_start
                    sent_duration = (seg_end - seg_start) / max(len(sentences), 1)
                    for i, sent in enumerate(sentences):
                        sent = sent.strip()
                        if not sent:
                            continue
                        sent_end = sent_start + sent_duration
                        embedding = embedder.embed(sent)
                        processed_segments.append({
                            'text': sent,
                            'start': float(sent_start),
                            'end': float(sent_end),
                            'embedding': embedding,
                            'metadata': metadata,
                            'file_path': str(file_path)
                        })
                        sent_start = sent_end
                else:
                    if seg_text:
                        embedding = embedder.embed(seg_text)
                        processed_segments.append({
                            'text': seg_text,
                            'start': float(seg_start),
                            'end': float(seg_end),
                            'embedding': embedding,
                            'metadata': metadata,
                            'file_path': str(file_path)
                        })
            logger.info(f"Audio processed: {len(processed_segments)} segments with embeddings.")
            return processed_segments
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
            audio_path = file_path.resolve()
            audio = whisper.load_audio(str(audio_path))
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