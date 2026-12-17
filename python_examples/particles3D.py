from __future__ import print_function
from datetime import datetime
import os, sys
import numpy as np
import xlsxwriter
import math 
import multiprocessing
import time

def split(x, n):
  ret = [0] * n
  if(x < n):
      print('error',flush=True)
  elif (x % n == 0):
      for i in range(n):
          ret[i] = x//n

  else:
      zp = n - (x % n)
      pp = x//n
      for i in range(n):
          if(i>= zp):
              ret[i] = pp + 1
          else:
              ret[i] = pp
  return ret


def cam_particles(domain_size,n_steps, jump_parameter, distribution,porosity, type_g, charges_g,type_i, charges_i, isRotation_composite, filename = 'output/cam.png', debug_mode=False):
  print("hallo", flush=True)
  start_time = datetime.now()
  print("Starting time is", start_time, flush=True)

  if not os.path.exists(folder + '/data'):  os.makedirs(folder+ '/data')
  workbook = xlsxwriter.Workbook(folder + '/data/'+ filename + '.xlsx', {'nan_inf_to_errors': True})

  worksheet = workbook.add_worksheet()

  eval_measures_names = ['n_solids',
            'n_particles',
           'n_composites',
            'n_solids_in_composites',
            'n_solids_in_discrete_BUs',
            'mean_particle_size',
            'specific_surface_area',
            'contact_area_per_volume',
            'mean_diameter']
  worksheet.write(0, 0, 'time_step')
  column = 1
  for name in eval_measures_names:
    worksheet.write(0,column, name)
    column += 1


  try:
    import CAM
  except (ImportError, ModuleNotFoundError) as error:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)) + os.sep  + ".." + os.sep + "import")
    import CAM

  try:
    from plot import plot, plot_to_file, plot_to_vtk
  except (ImportError, ModuleNotFoundError) as error:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)) + os.sep  + ".." + os.sep +
      "python_functions")
    from plot import plot, plot_to_file, plot_to_vtk

  def stencil_size(jump_param, area):
    return np.floor((jump_param/(area** (1/3))) + 0.5)
  
  const                 = CAM.config()
  const.nx              = domain_size
  # ["DFACE_ATTRACTIVITY", "DROTATION", "DROTATION_COMPOSITES", "DSTENCIL_4_ALL_BUS", "DSUB_COMPOSITES"]
  const.ca_settings      = [True, True, isRotation_composite, False, False]
  const.const_stencil_size = int(stencil_size(jump_parameter,1))
  const.debug_mode      = debug_mode
  PyCAM = CAM.include(const)
  subaggregate_threshold = 0.01
  Domain = PyCAM(jump_parameter, subaggregate_threshold) # for composites

  n_fields = np.prod(const.nx)
  n_solids = round((1 - porosity) * n_fields)

  placement_i = n_solids * distribution
  placement_g = n_solids * (1- distribution)

  size_g = np.prod(type_g)
  size_i = np.prod(type_i)
  n_dim = len(const.nx)
  n_g = round(placement_g/size_g)
  n_i = round(placement_i/size_i)
  n_g_d = split(n_g, n_dim)
  n_i_d = split(n_i, n_dim)

  def diameter(PS):
    return 2 * math.pow(PS * (0.025 * 1000) ** 3 / math.pi * 3 / 4, (1/3))

  summe = 0

  #type 2
  st_si_i = stencil_size(jump_parameter,size_i)
  for d in range(n_dim):
    success = 0
    type_i = list(np.roll(type_i,1))
    #print(type_i)
    charges_i = list(np.roll(charges_i,2))
    while success < n_i_d[d]:
      success = success + Domain.place_plane(st_si_i,type_i ,-1,charges_i)
    summe = summe + success
  success = success + Domain.place_plane(st_si_i,type_i ,-1,charges_i)
  summe = summe + success
  n_i = summe

  #typ 1
  st_si_g = stencil_size(jump_parameter,size_g)

  for d in range(n_dim):
    success = 0
    type_g = list(np.roll(type_g,1))
    #print(type_g)
    charges_g = list(np.roll(charges_g,2))
    while success <  n_g_d[d]:
      success = success + Domain.place_plane(st_si_g,type_g,  -1, charges_g )
    summe = summe + success
  success = success + Domain.place_plane(st_si_g,type_g,  -1, charges_g )
  summe = summe + success
  n_g = summe - n_i





  # Domain.print_array()

  # Domain.place_particles()

  # save_data = np.zeros( (n_steps + 1, np.prod(const.nx)) )
  plot_data = np.zeros( (2, np.prod(const.nx)) )

  # save_data[0] = Domain.fields()
  plot_data[0] = Domain.fields()
  print("Porosity: " ,sum(plot_data[0]> 0)/n_fields)
  eval_data = Domain.eval_measures()
  eval_data[len(eval_measures_names)-1] = (0.025 * 1000) * eval_data[len(eval_measures_names)-1]# diameter(eval_data[5])
  worksheet.write(1, 0, 0)
  for i in range(len(eval_measures_names)):
      worksheet.write(1, i + 1, eval_data[i])

  #simulation
  for step in range(n_steps):
    Domain.do_cam()
    if(step < 500  or (step % 50 == 0) or step == (n_steps-1)):
      eval_data = Domain.eval_measures()
      eval_data[len(eval_measures_names)-1] = (0.025 * 1000) * eval_data[len(eval_measures_names)-1]# diameter(eval_data[5])
      worksheet.write(step + 2, 0, step+1)
      for i in range(len(eval_measures_names)):
        worksheet.write(step + 2, i+1, eval_data[i])
    # save_data[step+1] = Domain.fields()
    print("Step " +str(step + 1), flush=True)
  plot_data[1] = Domain.fields()

  end_time = datetime.now()
  # save_data[(save_data <= n_g) & (save_data > 0)] = 1
  # save_data[save_data > n_g] = 2
  print("n_g: ",n_g,"n_i: ",n_i, )
  plot_data[(plot_data <= n_i) & (plot_data > 0)] = 1
  plot_data[plot_data > n_i] = 2


  plot_to_vtk(folder + filename, plot_data, const.nx)
  # text = 'SSA ' + str(round(eval[6],2)) + ' (L^-1), CA/V ' + str(round(eval[7],2)) + ' (L^-1)'
  # plot_to_file(const.nx, plot_data[-1], filename, text)
  # plot(const.nx, plot_data, 0)
  
  workbook.close()
  print(filename, flush=True)
  print("Program ended at", end_time, "after", end_time-start_time, flush=True)

class setting:
  def __init__(self,
    domain_size = [50,50],
    n_steps = 5000,
    jump_parameter = 20,
    distribution= 0.5,
    porosity = 0.9,
    type_g = [2, 34],
    charges_g = [1] * 4 ,
    type_i = [2, 6],
    charges_i = [-1] * 4 ,
    isRotation_composite = True,
    filename = 'filename',
    debug_mode= False):
    self.domain_size = domain_size
    self.n_steps = n_steps
    self.jump_parameter = jump_parameter
    self.distribution = distribution
    self.porosity = porosity
    self.type_g = type_g
    self.charges_g = charges_g
    self.type_i = type_i
    self.charges_i = charges_i
    self.isRotation_composite = isRotation_composite
    self.filename = filename
    self.debug_mode = debug_mode
def run_test_from_class(s):
  try:
    print(f"Process {multiprocessing.current_process().name} started!", flush=True)
    cam_particles( s.domain_size, s.n_steps, s.jump_parameter, s.distribution, s.porosity, s.type_g, s.charges_g, s.type_i, s.charges_i, isRotation_composite, s.filename, s.debug_mode)
    print(f"Process {multiprocessing.current_process().name} finished!", flush=True)
  except Exception:
    traceback.print_exc()

# --------------------------------------------------------------------------------------------------
# Function main.
# --------------------------------------------------------------------------------------------------
def main(d,isRotation_composite):
  n_steps = 1
  porosity = 0.9
  jump_const = 20
  type_i_addition = 0.95
  debug_mode = False
  domain_size = [d,d,d]
  illite_fine = [2, 6, 6]
  #illite_fine = [2, 2, 6]
  illite_medium = [2, 30, 30]
  #illite_medium = [2, 2, 30]
  goethite_fine = [1, 1,17]
  goethite_coarse = [2,2, 34]

  uniform_positive = [1] * 6
  uniform_negative = [-1] * 6

  face_to_edge = [1,1, -1,-1, -1, -1]
  #face_to_edge = [1,1, 1,1, -1, -1]
  face_to_face = [-1,-1, -1, -1, -1,-1]
  #goethite positive charges
  #basal of illite = long edges
  #illite negative charges on basal planes and pos or negative charges on other egdes

  fun_args  = []

  # type_i_addition = 1- 0.05
  # filename = 'goethite_illite_5'
  # fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity, goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode))
  # cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)
  # type_i_addition = 1 - 0.45
  # filename = 'goethite_illite_45'
  # fun_args.append(setting(domain_size, n_steps,jump_const,type_i_addition, porosity, goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode))
  # cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)

  # type_i_addition = 1 - 0.55
  # filename = 'goethite_illite_55'
  # fun_args.append(setting(domain_size, n_steps,jump_const,type_i_addition, porosity, goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode))
  # cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)
  # type_i_addition = 1 - 0.95
  # filename = 'goethite_illite_95'
  # fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity, goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode))
  # cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)





  for i in range(5, 100, 5):
      type_i_addition = 1 - i / 100
      filename = f'goethite_coarse_illite_fine_{i}'
      fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative, isRotation_composite, filename,debug_mode))
      #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)
  for i in range(5, 100, 5):
      type_i_addition = 1 - i / 100
      filename = f'goethite_fine_illite_fine_{i}'
      fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_fine,uniform_positive, illite_fine,uniform_negative, isRotation_composite,filename,debug_mode))
      #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)
  for i in range(5, 100, 5):
      type_i_addition = 1 - i / 100
      filename = f'goethite_coarse_illite_medium_{i}'
      fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_medium,uniform_negative, isRotation_composite,filename,debug_mode))
      #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)
  for i in range(5, 100, 5):
      type_i_addition = 1 - i / 100
      filename = f'goethite_fine_illite_medium_{i}'
      fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_fine,uniform_positive, illite_medium,uniform_negative, isRotation_composite,filename,debug_mode))
      #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  goethite_coarse,uniform_positive, illite_fine,uniform_negative ,filename,debug_mode)





  type_i_addition = 0.5
  filename = 'illite_medium_edge_to_face'
  fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_medium, face_to_edge, illite_medium, face_to_edge, isRotation_composite ,filename, debug_mode))
  #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_medium, face_to_edge, illite_medium, face_to_edge ,filename, debug_mode)
  filename = 'illite_fine_edge_to_face'
  fun_args.append(setting(  domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_fine, face_to_edge, illite_fine, face_to_edge, isRotation_composite ,filename, debug_mode))
  #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_fine, face_to_edge, illite_fine, face_to_edge ,filename, debug_mode)

  filename = 'illite_medium_face_to_face'
  fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_medium, face_to_face, illite_medium, [i * (-1) for i in face_to_face], isRotation_composite,filename,debug_mode))
  #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_medium, face_to_face, illite_medium, [i * (-1) for i in face_to_face],filename,debug_mode)
  filename = 'illite_fine_face_to_face'
  fun_args.append(setting( domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_fine, face_to_face, illite_fine, [i * (-1) for i in face_to_face], isRotation_composite,filename, debug_mode))
  #cam_particles(domain_size, n_steps,jump_const,type_i_addition, porosity,  illite_fine, face_to_face, illite_fine, [i * (-1) for i in face_to_face] ,filename, debug_mode)

  # processes = []
  # for fun_arg in fun_args:
  #   t = multiprocessing.Process(target=run_test_from_class, args=(fun_arg,))
  #   processes.append(t)
  #   print("start")
  #   t.start()
  #   time.sleep(2)

  MAX_PROCESSES = 7
  processes = []

  for fun_arg in fun_args:

      # Wait until fewer than MAX_PROCESSES are running
      while len(multiprocessing.active_children()) >= MAX_PROCESSES:
          time.sleep(1)

      t = multiprocessing.Process(
          target=run_test_from_class,
          args=(fun_arg,)
      )

      processes.append(t)

      print(f"Starting process {t.name}...", flush=True)
      t.start()

      time.sleep(2)

  # while multiprocessing.active_children():
  #   val = input("Enter your value: ")
  #   if val == "kill_all_children":
  #     active = multiprocessing.active_children()
  #     for child in active:
  #       child.kill()
  #     time.sleep(2)

  for one_process in processes:
    one_process.join()
    time.sleep(2)


# --------------------------------------------------------------------------------------------------
# Define main function.
# --------------------------------------------------------------------------------------------------

if __name__ == "__main__":
  domain_sizes = [100] #100,250,500,750,1000,1250,1500,1750,2000,2250,2500]
  rotation_composite = [False,True]
  for isRotation_composite in rotation_composite:
    for size in domain_sizes:
      folder = 'output_3D_plate/' 'rotationComposite_'+ str(isRotation_composite) + '/'+'domainSize_' + str(size) + '/' 
      if not os.path.exists(folder):  os.makedirs(folder)
      main(size, isRotation_composite)
  print("ALL PROCESSES FINISHED!", flush=True)