"""
LLaMA client using llama.cpp for local inference
"""
import logging
from typing import List, Dict, Any, Optional
from llama_cpp import Llama

from app.config import settings

logger = logging.getLogger(__name__)


class LlamaClient:
    """Client for LLaMA model inference using llama.cpp"""

    def __init__(self):
        self.model = None
        self.model_path = None

    def _load_model(self):
        """Load LLaMA model"""
        try:
            model_path = settings.models_dir / settings.llama_model_name
            if not model_path.exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")

            logger.info(f"Loading LLaMA model: {model_path}")
            self.model = Llama(
                model_path=str(model_path),
                n_ctx=settings.context_window,
                n_threads=4,  # Adjust based on CPU cores
                verbose=False
            )
            self.model_path = model_path
            logger.info("LLaMA model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load LLaMA model: {e}")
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

    async def generate(self, prompt: str, max_tokens: Optional[int] = None) -> str:
        """
        Async wrapper for generate_response
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated response
        """
        import asyncio
        
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            self.generate_response,
            prompt,
            max_tokens
        )
        return response
