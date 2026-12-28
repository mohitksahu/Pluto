"""
Audio Processor - Transcribe audio using Whisper and create text embeddings
"""
import io
import wave
from pathlib import Path

from app.config import settings
from app.services.model_manager import manager, Priority
from typing import Dict, Any, List, Optional
from .chunks import chunks as make_chunks

from app.core.logging_config import get_safe_logger
from app.ingestion.processors.base_processor import BaseProcessor

logger = get_safe_logger(__name__)


class AudioProcessor(BaseProcessor):
    """Process audio files with Whisper transcription"""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.wma']
        self.chunk_size = 512
        self.chunk_overlap = 80
    
    def process(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Process audio file and return transcription chunks"""
        file_path = Path(file_path)
        metadata = metadata or {}
        
        logger.info(f"Processing document_id={file_path.stem}")
        
        try:
            transcript = manager.run("whisper", Priority.AUDIO, str(file_path))
            full_text = transcript["text"]
            duration = transcript["duration"]
            if not full_text:
                logger.warning(f"No speech detected in {file_path.name}")
                return []
            
            logger.info(f"Transcribed {duration:.1f}s audio: {len(full_text)} chars")
            
            # Create chunks from transcription
            chunks = self._create_chunks(
                text=full_text,
                file_path=file_path,
                duration=duration,
                metadata=metadata
            )
            
            # A short clip can accompany its entire transcript without time alignment.
            if settings.embed_audio_clips and duration <= 30 and len(chunks) == 1:
                from faster_whisper.audio import decode_audio
                pcm = decode_audio(str(file_path), sampling_rate=16000)
                buf = io.BytesIO()
                with wave.open(buf, "wb") as wav:
                    wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
                    wav.writeframes((pcm.clip(-1, 1) * 32767).astype("<i2").tobytes())
                chunks[0]["audio_data"] = buf.getvalue()
            return chunks
            
        except Exception as e:
            logger.error(f"[FAIL] Audio processing failed document_id={file_path.stem}")
            raise
    
    def _create_chunks(self, text, file_path, duration, metadata):
        return make_chunks(text, "audio", source_type="audio", file_name=file_path.name,
                           duration=duration)
