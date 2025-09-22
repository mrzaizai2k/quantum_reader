import pandas as pd
import re

def extract_text_to_references(text: str, preprocess_keyword: str = "REFERENCES") -> str:
    matches = [m.start() for m in re.finditer(rf'\b{preprocess_keyword}\b', text)]
    if not matches:
        return ""
    end_pos = matches[-1] + len(preprocess_keyword) + 100
    return text[:end_pos]

def check_keyword(text: str, filename: str, keyword: str = "github.com") -> bool:
    if re.search(rf'\b{keyword}\b', text):
        with open('output/has_code.txt', 'a') as f:
            f.write(f"{filename}\n")
        return True
    return False

def create_filtered_csv(df: pd.DataFrame, output_csv: str = 'output/output_has_code.csv') -> None:
    df.to_csv(output_csv, index=False, encoding='utf-8')

def process_csv_and_check_github(csv_file_path: str, text_column: str = 'full_text', filename_column: str = 'filename', keyword: str = 'github.com', preprocess_keyword: str = 'REFERENCES', subset: int = None) -> str:
    try:
        df = pd.read_csv(csv_file_path, encoding='utf-8')
        if text_column not in df.columns:
            return f"Error: Column '{text_column}' not found"
        if filename_column not in df.columns:
            return f"Error: Column '{filename_column}' not found"
        if len(df) == 0:
            return "Error: CSV file is empty"
        
        df = df[:subset] if subset is not None else df
        filtered_rows = []
        
        for _, row in df.iterrows():
            text = str(row[text_column])
            filtered_text = extract_text_to_references(text, preprocess_keyword)
            if filtered_text and check_keyword(filtered_text, row[filename_column], keyword):
                filtered_rows.append(row)
        
        if filtered_rows:
            filtered_df = pd.DataFrame(filtered_rows)
            create_filtered_csv(filtered_df)
            return "GitHub found, wrote filenames to has_code.txt and created output_has_code.csv"
        
        return "No GitHub reference found"
    
    except FileNotFoundError:
        return f"Error: File not found - {csv_file_path}"
    except Exception as e:
        return f"Error processing CSV: {str(e)}"

if __name__ == "__main__":
    test_csv_path = "output/quant_paper_summary.csv"
    result = process_csv_and_check_github(
        csv_file_path=test_csv_path,
        text_column="full_text",
        filename_column="windows_path",
        keyword="github.com",
        preprocess_keyword="REFERENCES",
        subset=None
    )
    print(result)