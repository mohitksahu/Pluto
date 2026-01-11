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
		self.device = "cuda" if torch.cuda.is_available() else "cpu"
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
		except Exception as e:
			logger.error(f"Failed to load CLIP model: {e}")
			raise

	def embed(self, input_data: Union[str, Image.Image]) -> list:
		"""
		Embed text or image into a 512D vector using CLIP.
		Args:
			input_data: str (text) or PIL.Image (image)
		Returns:
			list: 1D list of 512 floats (for ChromaDB compatibility)
		"""
		if isinstance(input_data, str):
			# Text embedding (handle 77-token limit with truncation warning)
			if len(input_data) > 235:  # ~77 tokens
				logger.warning(f"Text exceeds CLIP limit ({len(input_data)} chars), truncating to 235 chars")
			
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
			logger.debug(f"Generated text embedding: {len(embedding)}D (CLIP unified space)")
			return embedding
		elif isinstance(input_data, Image.Image):
			# Image embedding
			inputs = self.processor(images=[input_data], return_tensors="pt").to(self.device)
			with torch.no_grad():
				image_features = self.model.get_image_features(**inputs)
				image_features = image_features / image_features.norm(dim=-1, keepdim=True)
			
			embedding = image_features[0].cpu().numpy().astype(float).tolist()
			logger.debug(f"Generated image embedding: {len(embedding)}D (CLIP unified space)")
			return embedding
		else:
			raise ValueError("Input must be a string (text) or PIL.Image (image)")
