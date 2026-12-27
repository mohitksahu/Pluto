"""
Audio Processor - Transcribe audio using Whisper and create text embeddings
"""
import io
import wave
from pathlib import Path

from app.config import settings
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
        self._whisper_model = None
        self.chunk_size = 512
        self.chunk_overlap = 80
    
    @property
    def whisper_model(self):
        """Lazy load Whisper model"""
        if self._whisper_model is None:
            from faster_whisper import WhisperModel
            self._whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
        return self._whisper_model

    def process(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Process audio file and return transcription chunks"""
        file_path = Path(file_path)
        metadata = metadata or {}
        
        logger.info(f"Processing audio: {file_path}")
        
        if not self.whisper_model:
            logger.error("[FAIL] Whisper model not available")
            return []
        
        try:
            # Transcribe audio
            segments, info = self.whisper_model.transcribe(
                str(file_path),
                beam_size=5,
                vad_filter=True
            )
            
            # Collect full transcription
            full_text = ""
            for segment in segments:
                full_text += segment.text + " "
            
            full_text = full_text.strip()
            
            if not full_text:
                logger.warning(f"No speech detected in {file_path.name}")
                return []
            
            logger.info(f"Transcribed {info.duration:.1f}s audio: {len(full_text)} chars")
            
            # Create chunks from transcription
            chunks = self._create_chunks(
                text=full_text,
                file_path=file_path,
                duration=info.duration,
                metadata=metadata
            )
            
            # A short clip can accompany its entire transcript without time alignment.
            if settings.embed_audio_clips and info.duration <= 30 and len(chunks) == 1:
                from faster_whisper.audio import decode_audio
                pcm = decode_audio(str(file_path), sampling_rate=16000)
                buf = io.BytesIO()
                with wave.open(buf, "wb") as wav:
                    wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
                    wav.writeframes((pcm.clip(-1, 1) * 32767).astype("<i2").tobytes())
                chunks[0]["audio_data"] = buf.getvalue()
            return chunks
            
        except Exception as e:
            logger.error(f"[FAIL] Audio processing failed: {e}")
            raise
    
    def _create_chunks(self, text, file_path, duration, metadata):
        return make_chunks(text, "audio", source_type="audio", file_name=file_path.name,
                           duration=duration)
