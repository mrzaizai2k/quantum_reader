import os
import fitz
import pandas as pd
from tqdm import tqdm
import re
import csv
import json
import unicodedata

def clean_text(text):
    """Clean text to make it CSV-safe while preserving content."""
    if not text:
        return ""
    
    # Remove or replace problematic characters
    # First, normalize unicode characters
    text = unicodedata.normalize('NFKD', text)
    
    # Replace various whitespace characters with single space
    text = re.sub(r'\s+', ' ', text)  # Multiple whitespace -> single space
    
    # Remove control characters (except basic ones we want to preserve)
    text = ''.join(char for char in text if unicodedata.category(char)[0] != 'C' or char in '\n\r\t')
    
    # Replace newlines and tabs with space for CSV safety
    text = text.replace('\n', ' ')
    text = text.replace('\r', ' ')
    text = text.replace('\t', ' ')
    
    # Handle quotes more carefully - replace with smart quotes or remove
    text = text.replace('"', '"')  # Replace with smart quote
    text = text.replace("'", "'")  # Replace with smart quote
    
    # Remove any remaining problematic characters
    text = re.sub(r'[^\x20-\x7E\u00A0-\u024F\u2000-\u206F\u20A0-\u20CF\u2100-\u214F]', '', text)
    
    # Truncate if too long (optional - you can adjust or remove this)
    # if len(text) > 100000:  # 100KB limit
    #     text = text[:100000] + "... [TRUNCATED]"
    
    return text.strip()

def extract_basic_info(text):
    """Extract basic paper information from text."""
    # Try to extract title (usually in first few hundred characters)
    title_match = re.search(r'^(.{10,200}?)\n', text[:1000])
    title = title_match.group(1).strip() if title_match else ""
    
    # Try to extract abstract
    abstract_pattern = r'(?i)abstract[:\s]*\n?(.*?)(?=\n\s*(?:keywords|introduction|1\.|references))'
    abstract_match = re.search(abstract_pattern, text[:5000], re.DOTALL)
    abstract = abstract_match.group(1).strip() if abstract_match else ""
    
    # Try to extract keywords
    keywords_pattern = r'(?i)keywords[:\s]*\n?(.*?)(?=\n\s*(?:introduction|1\.))'
    keywords_match = re.search(keywords_pattern, text[:5000], re.DOTALL)
    keywords = keywords_match.group(1).strip() if keywords_match else ""
    
    return {
        'extracted_title': clean_text(title),
        'extracted_abstract': clean_text(abstract),
        'extracted_keywords': clean_text(keywords)
    }

def create_pdfs_detail(root_folder, output_file="output/quant_paper_summary.csv", subset=None):
    data = []
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # Collect all PDF paths
    pdf_files = [
        os.path.join(dirpath, file)
        for dirpath, _, filenames in os.walk(root_folder)
        for file in filenames if file.lower().endswith(".pdf")
    ]
    print(f"🔍 Total PDF files found: {len(pdf_files)}")
    
    # Apply subset if specified
    if subset is not None:
        pdf_files = pdf_files[:subset]
    
    # Process with tqdm
    for i, pdf_path in enumerate(tqdm(pdf_files, desc="Processing PDFs")):
        try:
            doc = fitz.open(pdf_path)
            text = ""
            
            # Extract text from all pages
            for page_num, page in enumerate(doc):
                page_text = page.get_text("text")
                if page_text:
                    text += f"[PAGE {page_num + 1}] {page_text}\n"
            
            # Clean the full text
            cleaned_text = clean_text(text)
            
            # Extract basic paper information
            paper_info = extract_basic_info(text)
            
            # Convert path to Windows format
            win_path = re.sub(r'/mnt/([a-zA-Z])/', r'\1:\\', pdf_path)
            win_path = win_path.replace('/', '\\')
            
            # Get filename without extension
            filename = os.path.splitext(os.path.basename(pdf_path))[0]
            
            # Collect metadata
            metadata = doc.metadata or {}
            
            # Create entry with better structure
            entry = {
                "filename": filename,
                "original_path": pdf_path,
                "windows_path": win_path,
                "file_size_kb": round(len(cleaned_text.encode('utf-8')) / 1024, 2),
                "page_count": doc.page_count,
                "pdf_title": clean_text(metadata.get('title', '')),
                "pdf_author": clean_text(metadata.get('author', '')),
                "pdf_subject": clean_text(metadata.get('subject', '')),
                "pdf_creator": clean_text(metadata.get('creator', '')),
                "pdf_producer": clean_text(metadata.get('producer', '')),
                "creation_date": str(metadata.get('creationDate', '')),
                "modification_date": str(metadata.get('modDate', '')),
                **paper_info,  # Add extracted title, abstract, keywords
                "full_text": cleaned_text,
            }
            
            data.append(entry)
            doc.close()
            
            # Save every 5 files (more frequent saves)
            if (i + 1) % 5 == 0 or i == len(pdf_files) - 1:
                save_data(data, output_file)
                print(f"💾 Saved progress: {i + 1}/{len(pdf_files)} files processed")
                
        except Exception as e:
            print(f"[ERROR] Could not process {pdf_path}: {e}")
            # Add error entry to maintain consistency
            error_entry = {
                "filename": os.path.splitext(os.path.basename(pdf_path))[0] if pdf_path else "unknown",
                "original_path": pdf_path,
                "windows_path": "",
                "error": str(e),
                "full_text": "",
            }
            data.append(error_entry)
    
    print("\n✅ Processing finished!")
    if data:
        save_data(data, output_file)
        print(f"💾 Final save to {output_file}")
        print(f"📊 Total processed: {len(data)} files")

def save_data(data, output_file):
    """Save data with robust CSV handling."""
    if not data:
        return
    
    try:
        df = pd.DataFrame(data)
        
        # Additional text cleaning before saving
        text_columns = ['full_text', 'extracted_abstract', 'extracted_title', 'extracted_keywords']
        for col in text_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).apply(lambda x: clean_text(x) if x else "")
        
        # Use the most robust CSV settings possible
        df.to_csv(
            output_file, 
            index=False, 
            encoding='utf-8',  # Standard UTF-8 encoding
            quoting=csv.QUOTE_ALL,  # Quote all fields
            quotechar='"',  # Use standard quote character
            escapechar=None,  # Don't use escape characters
            doublequote=True,  # Handle internal quotes by doubling them
            lineterminator='\n',  # Standard line endings
            sep=',',  # Explicit comma separator
            na_rep=''  # Empty string for NaN values
        )
        
    except Exception as e:
        print(f"[ERROR] Could not save CSV: {e}")
        print("Attempting alternative save methods...")
        
        # Try with different encoding
        try:
            df.to_csv(
                output_file, 
                index=False, 
                encoding='latin1',  # Fallback encoding
                quoting=csv.QUOTE_ALL,
                errors='replace'  # Replace problematic characters
            )
            print(f"💾 Saved with latin1 encoding: {output_file}")
            return
        except Exception as e2:
            print(f"[ERROR] Latin1 encoding also failed: {e2}")
        
        # Ultimate fallback: save as JSON
        json_file = output_file.replace('.csv', '_backup.json')
        try:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"💾 Saved as JSON backup: {json_file}")
            
            # Also try to create a simplified CSV with just key fields
            simple_csv = output_file.replace('.csv', '_simple.csv')
            simple_df = df[['filename', 'page_count', 'extracted_title', 'extracted_abstract']].copy()
            simple_df.to_csv(simple_csv, index=False, encoding='utf-8', quoting=csv.QUOTE_ALL)
            print(f"💾 Saved simplified CSV: {simple_csv}")
            
        except Exception as json_error:
            print(f"[ERROR] Could not save JSON backup: {json_error}")
            
            # Last resort: save as text file
            txt_file = output_file.replace('.csv', '_text_dump.txt')
            with open(txt_file, 'w', encoding='utf-8', errors='replace') as f:
                for i, entry in enumerate(data):
                    f.write(f"=== DOCUMENT {i+1} ===\n")
                    for key, value in entry.items():
                        f.write(f"{key}: {str(value)[:200]}...\n")
                    f.write("\n")
            print(f"💾 Saved as text dump: {txt_file}")


def read_csv_and_extract_text(csv_file_path, text_column='full_text'):
    try:
        df = pd.read_csv(csv_file_path, encoding='utf-8')
        if text_column not in df.columns:
            return f"Error: Column '{text_column}' not found"
        if len(df) == 0:
            return "Error: CSV file is empty"
        first_text = str(df[text_column].iloc[0])
        return first_text[-500:] if len(first_text) > 500 else first_text
    except FileNotFoundError:
        return f"Error: File not found - {csv_file_path}"
    except:
        return "Error reading CSV"
    
if __name__ == "__main__":
    root_folder = "/mnt/d/Study/Quantum Machine Learning/QCE_2025_proceeding/QCE 2025/pdfs/QCE2025-1pFBGFXLHVsKtDwGZTAmaf"
    output_file = "output/quant_paper_summary.csv"
    subset = None  # Process first 2 PDFs for testing
    create_pdfs_detail(root_folder, output_file, subset=subset)
    # print(read_csv_and_extract_text(output_file))