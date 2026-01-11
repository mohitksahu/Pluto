"""
GPU Availability Check - Validates CUDA/GPU before starting the application
"""
import logging
import sys
import torch

logger = logging.getLogger(__name__)


def validate_gpu_availability():
    """
    Validate that GPU/CUDA is available before starting the application.
    
    This system requires GPU acceleration for:
    1. CLIP embeddings (text and image)
    2. LLaMA reasoning/generation
    
    CPU execution is explicitly disabled for performance reasons.
    
    Raises:
        RuntimeError: If GPU/CUDA is not available
    """
    logger.info("=" * 80)
    logger.info("GPU VALIDATION CHECK")
    logger.info("=" * 80)
    
    # Check PyTorch CUDA availability
    if not torch.cuda.is_available():
        error_msg = (
            "\n"
            "=" * 80 + "\n"
            "FATAL ERROR: GPU/CUDA NOT AVAILABLE\n"
            "=" * 80 + "\n"
            "This application requires GPU acceleration and will NOT run on CPU.\n"
            "\n"
            "Requirements:\n"
            "  - NVIDIA GPU with CUDA support\n"
            "  - CUDA Toolkit installed (version 11.8 or higher recommended)\n"
            "  - PyTorch with CUDA support\n"
            "\n"
            "Models requiring GPU:\n"
            "  1. CLIP (embeddings for text and images)\n"
            "  2. LLaMA (reasoning and generation)\n"
            "\n"
            "Installation:\n"
            "  1. Install CUDA Toolkit: https://developer.nvidia.com/cuda-downloads\n"
            "  2. Install PyTorch with CUDA:\n"
            "     pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118\n"
            "  3. Install llama-cpp-python with CUDA support:\n"
            "     pip install llama-cpp-python --force-reinstall --no-cache-dir \\\n"
            "         --config-settings=cmake.args=-DLLAMA_CUBLAS=on\n"
            "\n"
            "Verification:\n"
            "  python -c \"import torch; print(f'CUDA available: {torch.cuda.is_available()}')\"\n"
            "\n"
            "=" * 80
        )
        logger.error(error_msg)
        raise RuntimeError("GPU/CUDA is required but not available. See log for installation instructions.")
    
    # GPU is available - log details
    gpu_count = torch.cuda.device_count()
    logger.info(f"[OK] CUDA is available: {torch.cuda.is_available()}")
    logger.info(f"[OK] CUDA version: {torch.version.cuda}")
    logger.info(f"[OK] cuDNN version: {torch.backends.cudnn.version()}")
    logger.info(f"[OK] Number of GPUs: {gpu_count}")
    
    for i in range(gpu_count):
        gpu_name = torch.cuda.get_device_name(i)
        gpu_memory = torch.cuda.get_device_properties(i).total_memory / 1024**3  # GB
        logger.info(f"[OK] GPU {i}: {gpu_name} ({gpu_memory:.1f} GB)")
    
    # Set default GPU
    logger.info(f"[OK] Primary GPU: {torch.cuda.get_device_name(0)}")
    logger.info("=" * 80)
    logger.info("GPU VALIDATION PASSED - All models will run on GPU")
    logger.info("=" * 80)
    
    return True


def get_gpu_info() -> dict:
    """
    Get detailed GPU information for logging/debugging.
    
    Returns:
        dict: GPU information including name, memory, CUDA version
    """
    if not torch.cuda.is_available():
        return {"available": False}
    
    return {
        "available": True,
        "cuda_version": torch.version.cuda,
        "cudnn_version": torch.backends.cudnn.version(),
        "gpu_count": torch.cuda.device_count(),
        "gpu_name": torch.cuda.get_device_name(0),
        "total_memory_gb": torch.cuda.get_device_properties(0).total_memory / 1024**3,
        "device": "cuda"
    }


if __name__ == "__main__":
    # Allow testing this module directly
    logging.basicConfig(level=logging.INFO)
    try:
        validate_gpu_availability()
        print("\nOK GPU validation passed!")
        print("\nGPU Info:")
        info = get_gpu_info()
        for key, value in info.items():
            print(f"  {key}: {value}")
    except RuntimeError as e:
        print(f"\nFAIL GPU validation failed: {e}")
        sys.exit(1)
