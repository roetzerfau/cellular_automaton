import pandas as pd 
import os 
import glob

input_folder = r"/home/am1member/Documents/cellular_automaton/python_examples/output_2D/500/data/" 
output_file = os.path.join(input_folder, "Combined_Excel.xlsx")

excel_files = glob.glob(os.path.join(input_folder, "*.xlsx"))
#print(excel_files)
all_sheets = {}

for file in excel_files: 
    print(file)
    if os.path.abspath(file) == os.path.abspath(output_file): 
       continue

    file_name = os.path.splitext(os.path.basename(file))[0]
    excel_data = pd.ExcelFile(file)

    for sheet_name in excel_data.sheet_names:
        df = pd.read_excel(file, sheet_name=sheet_name)

        new_sheet_name = f"{file_name}"[:31]# _{sheet_name}
        original_name = new_sheet_name
        counter = 1

        while new_sheet_name in all_sheets:
            suffix = f"_{counter}"
            new_sheet_name = original_name[:31-len(suffix)] + suffix
            counter += 1

        all_sheets[new_sheet_name] = df
        print(f"Extracted: {file_name} -> {sheet_name}")


    with pd.ExcelWriter(output_file, engine="openpyxl") as writer: 
        for sheet_name, df in all_sheets.items(): df.to_excel(writer, sheet_name=sheet_name, index=False)

 #       print("\nDone!") print(f"Output: {output_file}") print(f"Total sheets extracted: {len(all_sheets)}")