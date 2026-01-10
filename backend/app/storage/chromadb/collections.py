import chromadb
from chromadb.config import Settings
import os

# Path to persistent ChromaDB storage (relative to project root)
CHROMA_PERSIST_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'data', 'vectorstore', 'chromadb'))

def get_chroma_client():
	return chromadb.PersistentClient(path=CHROMA_PERSIST_DIR, settings=Settings(allow_reset=True))

def get_pluto_main_collection():
	client = get_chroma_client()
	# Create or get the collection with correct config
	collection = client.get_or_create_collection(
		name="pluto_main",
		metadata={"hnsw:space": "cosine"},
		embedding_function=None,
		dimension=512
	)
	return collection
