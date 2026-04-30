import sys
import os

# Add temp directory to path to import read_docx
temp_dir = r"C:\Users\vishnuprashob\AppData\Local\Temp"
sys.path.append(temp_dir)

try:
    from read_docx import get_docx_text
except ImportError:
    print("Could not import read_docx from temp directory.")
    sys.exit(1)

docx_path = r"E:\2026\Dessertation\Dessertation\st20317730 CST7001 WRIT1.docx"
output_path = r"E:\2026\Dessertation\Dessertation\results\dissertation_objectives.txt"

text = get_docx_text(docx_path)

# Save as UTF-8
with open(output_path, "w", encoding="utf-8") as f:
    f.write(text)

print(f"Content extracted to {output_path}")
