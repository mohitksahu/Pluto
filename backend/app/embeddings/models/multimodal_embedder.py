# Multimodal Embedder using CLIP (openai/clip-vit-base-patch32)
import logging
from typing import Union
import torch
from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import numpy as np

from app.config import settings

logger = logging.getLogger(__name__)

class MultimodalEmbedder:
	"""Unified embedder for text and images using CLIP."""
	def __init__(self):
		self.model_name = getattr(settings, 'clip_model_name', 'openai/clip-vit-base-patch32')
		
		# STRICT GPU REQUIREMENT - DO NOT FALLBACK TO CPU
		if not torch.cuda.is_available():
			errorMsg = (
				"FATAL: CUDA/GPU not available! "
				"This system requires GPU acceleration for embeddings. "
				"CPU execution is disabled for performance reasons. "
				"Please ensure CUDA is installed and a compatible GPU is available."
			)
			logger.error(errorMsg)
			raise RuntimeError(errorMsg)
		
		self.device = "cuda"
		logger.info(f"GPU detected: {torch.cuda.get_device_name(0)}")
		logger.info(f"CUDA version: {torch.version.cuda}")
		logger.info(f"Using device: {self.device}")
		
		self.model = None
		self.processor = None
		self._load_model()

	def _load_model(self):
		try:
			logger.info(f"Loading CLIP model: {self.model_name}")
			# Check if model exists in data/models/clip/ (HuggingFace format)
			import os
			local_model_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'data', 'models', 'clip', self.model_name.replace('/', '_')))
			if os.path.isdir(local_model_dir) and os.path.exists(os.path.join(local_model_dir, 'pytorch_model.bin')):
				logger.info(f"Found local CLIP model at {local_model_dir}")
				self.model = CLIPModel.from_pretrained(local_model_dir, local_files_only=True).to(self.device)
				self.processor = CLIPProcessor.from_pretrained(local_model_dir, local_files_only=True)
			else:
				logger.info("Local model not found, will download from HuggingFace.")
				self.model = CLIPModel.from_pretrained(self.model_name, local_files_only=False).to(self.device)
				self.processor = CLIPProcessor.from_pretrained(self.model_name, local_files_only=False)
			logger.info("CLIP model loaded successfully")
			logger.info(f"[CLIP] Embedding dimension: 512D (unified text/image space)")
			logger.info(f"[CLIP] Model type: {self.model.__class__.__name__}")
		except Exception as e:
			logger.error(f"Failed to load CLIP model: {e}")
			raise

	def embed(self, input_data: Union[str, Image.Image]) -> list:
		"""
		Embed text or image into a 512D vector using CLIP.
		NON-NEGOTIABLE: CLIP is the ONLY model used for embeddings.
		
		WARNING: Text MUST be pre-chunked to ≤235 chars before calling this method.
		This method does NOT chunk - it will silently truncate oversized text.
		Args:
			input_data: str (text) or PIL.Image (image)
		Returns:
			list: 1D list of 512 floats (for ChromaDB compatibility)
		"""
		if isinstance(input_data, str):
			# Text embedding via CLIP text encoder
			if len(input_data) > 235:  # ~77 tokens
				logger.error(f"CRITICAL: Text exceeds CLIP limit ({len(input_data)} chars) - data loss will occur! Chunking MUST happen before embedding.")
			
			logger.debug(f"[CLIP] Embedding text via CLIP text encoder: {input_data[:50]}...")
			inputs = self.processor(
				text=[input_data],
				return_tensors="pt",
				padding=True,
				truncation=True,
				max_length=77
			).to(self.device)
			with torch.no_grad():
				text_features = self.model.get_text_features(**inputs)
				text_features = text_features / text_features.norm(dim=-1, keepdim=True)
			
			embedding = text_features[0].cpu().numpy().astype(float).tolist()
			logger.debug(f"[CLIP] Generated text embedding: {len(embedding)}D (CLIP unified space)")
			return embedding
		elif isinstance(input_data, Image.Image):
			# Image embedding via CLIP image encoder
			logger.debug("[CLIP] Embedding image via CLIP image encoder")
			inputs = self.processor(images=[input_data], return_tensors="pt").to(self.device)
			with torch.no_grad():
				image_features = self.model.get_image_features(**inputs)
				image_features = image_features / image_features.norm(dim=-1, keepdim=True)
			
			embedding = image_features[0].cpu().numpy().astype(float).tolist()
			logger.debug(f"[CLIP] Generated image embedding: {len(embedding)}D (CLIP unified space)")
			return embedding
		else:
			raise ValueError("Input must be a string (text) or PIL.Image (image)")
