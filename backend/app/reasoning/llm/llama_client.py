"""
LLaMA client using llama.cpp for local inference
"""
import logging
from typing import List, Dict, Any, Optional
from llama_cpp import Llama
import torch

from app.config import settings

logger = logging.getLogger(__name__)


class LlamaClient:
    """Client for LLaMA model inference using llama.cpp with GPU acceleration"""

    def __init__(self):
        self.model = None
        self.model_path = None
        self._check_gpu_availability()

    def _check_gpu_availability(self):
        """Verify GPU is available before loading model"""
        if not torch.cuda.is_available():
            errorMsg = (
                "FATAL: CUDA/GPU not available! "
                "LLaMA reasoning requires GPU acceleration. "
                "CPU execution is disabled for performance reasons. "
                "Please ensure CUDA is installed and a compatible GPU is available."
            )
            logger.error(errorMsg)
            raise RuntimeError(errorMsg)
        
        gpu_name = torch.cuda.get_device_name(0)
        cuda_version = torch.version.cuda
        logger.info(f"GPU detected for LLaMA: {gpu_name}")
        logger.info(f"CUDA version: {cuda_version}")

    def _load_model(self):
        """Load LLaMA model with GPU acceleration"""
        try:
            model_path = settings.models_dir / settings.llama_model_name
            if not model_path.exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")

            logger.info(f"Loading LLaMA model: {model_path}")
            
            # GPU ACCELERATION: Offload all layers to GPU
            # n_gpu_layers=-1 means offload ALL layers to GPU
            # This requires llama-cpp-python compiled with CUDA support
            self.model = Llama(
                model_path=str(model_path),
                n_ctx=settings.context_window,
                n_gpu_layers=-1,  # Offload ALL layers to GPU
                n_threads=4,      # CPU threads for preprocessing
                verbose=False
            )
            self.model_path = model_path
            logger.info("LLaMA model loaded successfully on GPU")
            logger.info("All model layers offloaded to GPU (n_gpu_layers=-1)")
        except Exception as e:
            logger.error(f"Failed to load LLaMA model: {e}")
            logger.error("Ensure llama-cpp-python is compiled with CUDA support: pip install llama-cpp-python --force-reinstall --no-cache-dir --config-settings=cmake.args=-DLLAMA_CUBLAS=on")
            raise

    def generate_response(self, prompt: str, max_tokens: Optional[int] = None) -> str:
        """Generate response from prompt"""
        try:
            if self.model is None:
                self._load_model()

            if max_tokens is None:
                max_tokens = settings.max_tokens

            response = self.model(
                prompt,
                max_tokens=max_tokens,
                temperature=0.1,  # Low temperature for more deterministic, focused responses
                top_p=0.9,
                repeat_penalty=1.1,
                stop=["\n\nQuestion:", "\n\nPlease", "\n\nAlso"],  # Stop tokens to prevent conversational drift
                echo=False
            )

            generated_text = response["choices"][0]["text"].strip()
            # Ensure JSON completion if it ends with }
            if generated_text.endswith('}'):
                return generated_text
            # Try to fix incomplete JSON
            elif '{' in generated_text and not generated_text.endswith('}'):
                # Find the last complete } 
                last_brace = generated_text.rfind('}')
                if last_brace > 0:
                    return generated_text[:last_brace+1]
            return generated_text
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            raise

    def generate_with_context(self, context: str, question: str) -> str:
        """Generate response with retrieved context"""
        prompt = f"""Based on the following context, answer the question. Only use information from the provided context. If the context doesn't contain enough information to answer, say so explicitly.

Context:
{context}

Question: {question}

Answer:"""

        return self.generate_response(prompt)

    def evaluate_evidence(self, question: str, evidence: List[str]) -> Dict[str, Any]:
        """Evaluate evidence quality and sufficiency"""
        try:
            if self.model is None:
                self._load_model()

            evidence_text = "\n".join(evidence)

            prompt = f"""Evaluate the following evidence for answering this question: {question}

Evidence:
{evidence_text}

Assessment:
- Sufficiency: Does the evidence provide enough information to answer the question? (Yes/No/Partial)
- Confidence: How confident are you in the evidence? (High/Medium/Low)
- Gaps: Any missing information?

Provide your assessment:"""

            assessment = self.generate_response(prompt)

            return {
                "assessment": assessment,
                "evidence_count": len(evidence),
                "question": question
            }
        except Exception as e:
            logger.error(f"Failed to evaluate evidence: {e}")
            raise

    async def generate(self, prompt: str, max_tokens: Optional[int] = None, stop_sequences: Optional[List[str]] = None) -> str:
        """
        Async wrapper for generate_response with stop sequences support
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            stop_sequences: List of stop sequences to halt generation
            
        Returns:
            Generated response
        """
        import asyncio
        
        loop = asyncio.get_event_loop()
        
        # FIX 1: Support stop_sequences parameter
        if stop_sequences:
            response = await loop.run_in_executor(
                None,
                lambda: self.generate_with_stop(prompt, max_tokens, stop_sequences)
            )
        else:
            response = await loop.run_in_executor(
                None,
                self.generate_response,
                prompt,
                max_tokens
            )
        return response
    
    def generate_with_stop(self, prompt: str, max_tokens: Optional[int] = None, stop_sequences: Optional[List[str]] = None) -> str:
        """Generate response with custom stop sequences"""
        try:
            if self.model is None:
                self._load_model()

            if max_tokens is None:
                max_tokens = settings.max_tokens
            
            # Default stop sequences + custom ones
            default_stops = ["\\n\\nQuestion:", "\\n\\nPlease", "\\n\\nAlso"]
            all_stops = list(set(default_stops + (stop_sequences or [])))

            response = self.model(
                prompt,
                max_tokens=max_tokens,
                temperature=0.1,  # Low temperature for deterministic output
                top_p=0.9,
                repeat_penalty=1.3,  # FIX 1: Higher penalty to prevent repetition
                stop=all_stops,
                echo=False
            )

            generated_text = response["choices"][0]["text"].strip()
            return generated_text
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            raise
