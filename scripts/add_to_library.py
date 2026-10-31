"""
Add (or re-index) a document in the shared Library that every student's search includes.

    python scripts/add_to_library.py "path/to/UG Syllabus 2022-25.pdf" [--name "UG Syllabus 2022-25.pdf"]

Run it while the backend is stopped (two processes writing to Chroma at once can corrupt it).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.chroma_manager import chroma_manager  # noqa: E402


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    path = Path(argv[0])
    name = argv[argv.index("--name") + 1] if "--name" in argv else path.name
    result = chroma_manager.add_library_document(str(path), name)
    print(result)
    return 0 if result["success"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
