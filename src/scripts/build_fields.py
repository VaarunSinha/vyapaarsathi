"""Build the field index (item phrases and chapter names cut from the schedule, plus the
everyday names). Needs index/vectors.npy from scripts/build_index.py first.
    python src/scripts/build_fields.py            # schedule fields + optional names layer
    python src/scripts/build_fields.py --no-names # schedule fields only"""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import fields
t = time.time()
print(fields.build(with_names="--no-names" not in sys.argv), f"in {time.time()-t:.0f}s")
