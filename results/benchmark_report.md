# PDF Extractor Benchmark Report

## Notes

- Marker and Nougat failed due to Python 3.9 incompatibility (surya-ocr uses `X | None` syntax requiring Python 3.10+)
- Docling achieved highest overall score with best table extraction (82.4) and output quality (96.4), but is ~15x slower
- pdfplumber is fastest with good text completeness, but weaker table structure detection
- PyMuPDF has good output quality (Markdown headings) but missed many tables with `strategy='lines'`

## Overall Scores

| Extractor | Text (25%) | Table (35%) | Speed (20%) | Quality (20%) | **Total** |
|-----------|-----------|------------|------------|--------------|-----------|
| Docling | 97.2 | 82.4 | 7.9 | 96.4 | **74.0** |
| pdfplumber | 100.0 | 31.5 | 99.6 | 59.1 | **67.8** |
| PyMuPDF | 100.0 | 13.2 | 60.5 | 75.9 | **56.9** |
| Marker | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** |
| Nougat | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** |

## Per-PDF Details

### Long-Term Results of Physician-Modified Endografts for the Treatment of Elective, Symptomatic, and Ruptured Juxtarenal Abdominal Aortic Aneurysms.pdf

| Extractor | Text Len | Tables | Time (s) | Score | Error |
|-----------|----------|--------|----------|-------|-------|
| Docling | 45837 | 4 | 33.81 | 79.9 |  |
| Marker | 0 | 0 | 0 | 0 | unsupported operand type(s) for |: 'torch._C._Tens |
| Nougat | 0 | 0 | 0 | 0 | Command '['nougat', '/Users/wang/Desktop/pdfex/pdf |
| PyMuPDF | 45493 | 0 | 2.84 | 49.6 |  |
| pdfplumber | 39827 | 0 | 1.14 | 56.5 |  |

### Physician-Modified Endografts Versus ChimneySnorkel for Ruptured and Symptomatic Juxtarenal and Paravisceral Aneurysms in the Vascular.pdf

| Extractor | Text Len | Tables | Time (s) | Score | Error |
|-----------|----------|--------|----------|-------|-------|
| Docling | 43324 | 6 | 26.8 | 79.0 |  |
| Marker | 0 | 0 | 0 | 0 | unsupported operand type(s) for |: 'torch._C._Tens |
| Nougat | 0 | 0 | 0 | 0 | Command '['nougat', '/Users/wang/Desktop/pdfex/pdf |
| PyMuPDF | 30214 | 0 | 1.78 | 59.9 |  |
| pdfplumber | 29514 | 0 | 1.81 | 59.3 |  |

### Early report from an investigator-initiated investigational device exemption clinical trial on physician-modified endovascular grafts.pdf

| Extractor | Text Len | Tables | Time (s) | Score | Error |
|-----------|----------|--------|----------|-------|-------|
| Docling | 34629 | 7 | 12.96 | 81.0 |  |
| Marker | 0 | 0 | 0 | 0 | unsupported operand type(s) for |: 'torch._C._Tens |
| Nougat | 0 | 0 | 0 | 0 | Command '['nougat', '/Users/wang/Desktop/pdfex/pdf |
| PyMuPDF | 31775 | 0 | 1.87 | 49.4 |  |
| pdfplumber | 29626 | 0 | 0.89 | 57.0 |  |

### Five-year outcomes of physician-modified endografts for repair of complex abdominal and thoracoabdominal aortic aneurysms.pdf

| Extractor | Text Len | Tables | Time (s) | Score | Error |
|-----------|----------|--------|----------|-------|-------|
| Docling | 67313 | 8 | 27.21 | 79.8 |  |
| Marker | 0 | 0 | 0 | 0 | unsupported operand type(s) for |: 'torch._C._Tens |
| Nougat | 0 | 0 | 0 | 0 | Command '['nougat', '/Users/wang/Desktop/pdfex/pdf |
| PyMuPDF | 61738 | 6 | 5.48 | 67.1 |  |
| pdfplumber | 50200 | 6 | 1.71 | 75.9 |  |

### Fenestrations of a Standardised Physician Modified Endograft for the Treatment of Complex Abdominal Aortic Aneurysm Demonstrate Similar on Bench Mechanical Performance Compared with a Manufactured Custom Made Device.pdf

| Extractor | Text Len | Tables | Time (s) | Score | Error |
|-----------|----------|--------|----------|-------|-------|
| Docling | 54328 | 1 | 20.21 | 50.3 |  |
| Marker | 0 | 0 | 0 | 0 | unsupported operand type(s) for |: 'torch._C._Tens |
| Nougat | 0 | 0 | 0 | 0 | Command '['nougat', '/Users/wang/Desktop/pdfex/pdf |
| PyMuPDF | 39753 | 1 | 3.92 | 58.4 |  |
| pdfplumber | 36998 | 7 | 3.27 | 90.1 |  |
