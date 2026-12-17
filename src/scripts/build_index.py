"""Build the legal field index (index/vectors.npy, meta.json) with Param 2 Embedding.

    python src/scripts/build_index.py
Needs BHARATGEN_API_KEY. Run scripts/build_fields.py afterwards."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import index
print(index.build())
