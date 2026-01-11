from app.embeddings.models.multimodal_embedder import MultimodalEmbedder
from app.ingestion.chunking.text_chunker import micro_chunk_text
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
        Transcribe audio file using Whisper, aggregate full transcript, chunk properly, embed each chunk.
        Returns: List[Dict] with chunked text, timestamps, embeddings, and complete metadata.
        """
        try:
            logger.info(f"Processing audio: {file_path}")
            self._load_model()
            # Use absolute path and ensure it exists
            audio_path = file_path.resolve()
            if not audio_path.exists():
                raise FileNotFoundError(f"Audio file not found: {audio_path}")
            
            # Step 1: Transcribe full audio
            result = self.model.transcribe(str(audio_path))
            metadata = {
                'duration': result.get('duration', 0),
                'language': result.get('language', 'unknown'),
                'file_size': file_path.stat().st_size,
            }
            
            # Step 2: Aggregate FULL transcript (NO truncation)
            segments = result['segments']
            full_transcript = ' '.join(seg['text'].strip() for seg in segments if seg['text'].strip())
            transcript_length = len(full_transcript)
            
            logger.info(f"Full transcript length: {transcript_length} chars")
            
            # Step 3: Check if chunking is needed
            if transcript_length <= 235:
                # Single chunk - no splitting needed
                embedder = MultimodalEmbedder()
                embedding = embedder.embed(full_transcript)
                processed_segments = [{
                    'text': full_transcript,
                    'start': float(segments[0]['start']) if segments else 0.0,
                    'end': float(segments[-1]['end']) if segments else metadata['duration'],
                    'embedding': embedding,
                    'metadata': metadata,
                    'file_path': str(file_path),
                    'chunk_index': 0,
                    'total_chunks': 1,
                    'prev_chunk_id': None,
                    'next_chunk_id': None
                }]
                logger.info(f"Audio processed: 1 chunk (no splitting needed)")
            else:
                # Multiple chunks needed - split transcript
                logger.info(f"Transcript exceeds embedding limit — splitting into chunks")
                chunks = micro_chunk_text(full_transcript, chunk_size=235, chunk_overlap=30)
                
                embedder = MultimodalEmbedder()
                processed_segments = []
                
                # Calculate timestamp distribution (best-effort)
                total_duration = metadata['duration']
                chars_per_second = transcript_length / total_duration if total_duration > 0 else 0
                
                cumulative_chars = 0
                for chunk_data in chunks:
                    chunk_text = chunk_data['chunk']
                    chunk_length = len(chunk_text)
                    
                    # Estimate timestamps based on character position
                    start_time = cumulative_chars / chars_per_second if chars_per_second > 0 else 0
                    end_time = (cumulative_chars + chunk_length) / chars_per_second if chars_per_second > 0 else total_duration
                    
                    # Embed the chunk
                    embedding = embedder.embed(chunk_text)
                    
                    processed_segments.append({
                        'text': chunk_text,
                        'start': float(start_time),
                        'end': float(end_time),
                        'embedding': embedding,
                        'metadata': metadata,
                        'file_path': str(file_path),
                        'chunk_id': chunk_data['id'],
                        'prev_chunk_id': chunk_data['prev_chunk_id'],
                        'next_chunk_id': chunk_data['next_chunk_id']
                    })
                    
                    cumulative_chars += chunk_length
                
                logger.info(f"Audio processed: {len(processed_segments)} chunks stored")
            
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