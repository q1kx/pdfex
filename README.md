# PDF Content & Table Extractor

从医学学术论文 PDF 中高质量提取文本内容和表格数据的工具。

## 功能

- 5 个 PDF 提取器（PyMuPDF、pdfplumber、Marker、Docling、Nougat）
- 自动基准测试与评分比较
- 批量提取，输出结构化 Markdown + JSON
- 四维评分系统：文本完整性、表格准确率、速度、输出质量

## 基准测试结果

| Extractor | Text (25%) | Table (35%) | Speed (20%) | Quality (20%) | Total |
|-----------|-----------|------------|------------|--------------|-------|
| Docling | 97.2 | 82.4 | 7.9 | 96.4 | **74.0** |
| pdfplumber | 100.0 | 31.5 | 99.6 | 59.1 | 67.8 |
| PyMuPDF | 100.0 | 13.2 | 60.5 | 75.9 | 56.9 |

> Marker 和 Nougat 需要 Python 3.10+

## 安装

```bash
# 基础依赖
pip install pymupdf4llm pdfplumber pdfminer.six tqdm pandas tabulate

# AI 提取器（需要 PyTorch，约 2GB）
pip install docling          # 推荐，表格准确率最高
pip install marker-pdf       # 需要 Python 3.10+
pip install nougat-ocr       # 需要 Python 3.10+
```

## 使用

```bash
# 提取单个 PDF
python extract.py /path/to/file.pdf

# 批量提取目录下所有 PDF
python extract.py /path/to/dir/

# 指定提取器
python extract.py --extractor Docling /path/to/file.pdf
python extract.py --extractor pdfplumber /path/to/dir/

# 指定输出目录
python extract.py -o /path/to/output /path/to/file.pdf

# 运行基准测试
python benchmark.py
```

## 输出格式

每个 PDF 生成三个文件：

```
output/{pdf_name}/
├── content.md      # 完整 Markdown 文本
├── tables.json     # 结构化表格数据
└── metadata.json   # 标题、作者、章节等元数据
```

tables.json 示例：
```json
{
  "tables": [{
    "id": 1,
    "page": 3,
    "caption": "",
    "headers": ["Variable", "Total (N=103)", "P value"],
    "rows": [["Male gender", "81 (79)", ".130"]]
  }]
}
```

## 项目结构

```
├── config.py              # 路径配置
├── extract.py             # 提取主程序
├── benchmark.py           # 基准测试运行器
├── scoring.py             # 评分逻辑
├── extractors/
│   ├── base.py            # 抽象基类
│   ├── pymupdf_extractor.py
│   ├── pdfplumber_extractor.py
│   ├── marker_extractor.py
│   ├── docling_extractor.py
│   └── nougat_extractor.py
├── results/               # 基准测试报告
└── output/                # 提取结果
```

## License

MIT
