# Research Paper Dataset

This repository contains metadata and text extracted from **~565 research papers**.  
The raw data can be found in the **Releases** section of this GitHub repository.

---

## Data Processing

The script [`src/create_csv_data.py`](src/create_csv_data.py) generates a CSV summary for each paper with the following columns:

- `filename`: Name of the file  
- `original_path`: Original PDF path  
- `windows_path`: Windows-compatible file path  
- `file_size_kb`: File size in KB (calculated from UTF-8 encoded text)  
- `page_count`: Number of pages in the PDF  
- `pdf_title`: Title from PDF metadata  
- `pdf_author`: Author(s) from PDF metadata  
- `pdf_subject`: Subject from PDF metadata  
- `pdf_creator`: PDF creator metadata  
- `pdf_producer`: PDF producer metadata  
- `creation_date`: Creation date from metadata  
- `modification_date`: Last modification date from metadata  
- `paper_info`: Extracted content (title, abstract, keywords)  
- `full_text`: Cleaned full text of the paper  

---

## Search for Code References

A keyword search is performed to identify papers that reference **GitHub repositories**.  
The search looks for the keyword **"github"** appearing **before the REFERENCES section**.

---

## Exploratory Data Analysis

The notebook [`notebook/eda.ipynb`](notebook/eda.ipynb) is used for filtering and exploring papers, particularly those related to **Machine Learning**.

---
