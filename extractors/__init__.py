from .pymupdf_extractor import PyMuPDFExtractor
from .pdfplumber_extractor import PdfPlumberExtractor
from .marker_extractor import MarkerExtractor
from .docling_extractor import DoclingExtractor
from .nougat_extractor import NougatExtractor

ALL_EXTRACTORS = [
    PyMuPDFExtractor,
    PdfPlumberExtractor,
    MarkerExtractor,
    DoclingExtractor,
    NougatExtractor,
]
