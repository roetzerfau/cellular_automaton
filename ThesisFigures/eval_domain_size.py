import openpyxl
import glob, os
import xlsxwriter

def eval():
	domain_sizes = [100,250,500, 750,1000, 1250,1500]#,1750,2000,2250,2500]
	folder = ['goethite_illite_5','goethite_illite_45','goethite_illite_55','goethite_illite_95', 'illite_medium_edge_to_face', 'illite_fine_edge_to_face', 'illite_medium_face_to_face', 'illite_fine_face_to_face']
	folder = ['illite_medium_edge_to_face', 'illite_medium_face_to_face',]
	folder = ['goethite_illite_5','goethite_illite_45','goethite_illite_55','goethite_illite_95', 'illite_medium_edge_to_face' ,'illite_medium_face_to_face']
	parameters_name = ['specific_surface_area','contact_area_per_volume','mean_diameter']

	for f in folder:
		workbook = xlsxwriter.Workbook('eval_scripts/' + f + '.xlsx')
		worksheet = workbook.add_worksheet()
		row = 1
		for pn in parameters_name:
			worksheet.write(row,0, pn)
			row = row + 1
		col = 1
		for ds in domain_sizes:
			worksheet.write(0,col, str(ds))
			file = 'output_2D/' + str(ds) + '/raw/' + f + '.xlsx'
			# print(file)
			dataframe = openpyxl.load_workbook(file)
			ws = dataframe.active
			worksheet.write(1,col, ws['H5002'].value)
			worksheet.write(2,col, ws['I5002'].value)
			worksheet.write(3,col, ws['J5002'].value)
			col = col + 1
			
			
		workbook.close()
   
    # Define variable to read sheet
    #dataframe1 = dataframe.active
if __name__ == "__main__":
  eval() #len(sys.argv) > 1 and sys.argv[1] == "True"
