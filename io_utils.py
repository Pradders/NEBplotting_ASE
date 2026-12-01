#File discovery, data reading and structure loading
#Locates NEB structures and associated data files, and reads DFT and thermodynamic data.

import os #Operating system
from ase.io import read  # Read atomic structures
import math #Mathematical functions

#Locate a structure file, preferring CONTCAR over POSCAR
def find_structure(folder):

    #Check for CONTCAR and POSCAR in the specified folder
    contcar = os.path.join(folder, "CONTCAR")
    poscar = os.path.join(folder, "POSCAR")

    if os.path.isfile(contcar):
        return contcar
    elif os.path.isfile(poscar):
        return poscar
    else:
        return None

#Locate the NEB energy data file in the system folder
def get_neb_file(folder, files, neb_filenames=("neb.dat", "NEB.dat")):

    for filename in neb_filenames:
        if filename in files:
            return os.path.join(folder, filename)

    return None #Return None if no recognised NEB data file is found

#Locate the available DFT energy, ZPE and entropy files for an NEB image
def get_image_data_files(folder,outcar_filenames,oszicar_filenames,zpe_filenames,entropy_filenames):

    #Return the first existing file from a list of candidate filenames
    def find_file(filenames):
        for filename in filenames:
            path = os.path.join(folder, filename)
            if os.path.isfile(path):
                return path
        return None

    return {
        "outcar_file": find_file(outcar_filenames),
        "oszicar_file": find_file(oszicar_filenames),
        "zpe_file": find_file(zpe_filenames),
        "entropy_file": find_file(entropy_filenames)
    }

#Read image numbers and relative energies from the NEB data file
def read_neb_data(path):

    #Check that the NEB data file exists
    if not path or not os.path.isfile(path):
        return None

    #Initialise NEB data
    neb_data = {}

    #Open the NEB data file
    with open(path, "r") as f:

        #Read each line
        for line_number, line in enumerate(f, start=1):

            #Ignore blank lines
            if not line.strip():
                continue

            #Split the line into columns
            columns = line.split()

            #Skip lines with fewer than five columns
            if len(columns) < 5:
                continue

            #Extract the image number and corresponding energy
            try:
                image_number = int(columns[0])
            except ValueError:
                raise ValueError(f"Invalid image number in {path}, line {line_number}: '{columns[0]}'.")
            try:
                energy = float(columns[2])
            except ValueError:
                raise ValueError(f"Invalid energy in {path}, line {line_number}: '{columns[2]}'.")

            #Check that the energy is a finite number
            if not math.isfinite(energy):
                raise ValueError(f"Non-finite energy in {path}, line {line_number}: '{columns[2]}'.")

            #Store the energy against the image number
            neb_data[image_number] = energy

    if not neb_data:
        return None

    return neb_data

#Read the final DFT energy from OUTCAR
def read_outcar_energy(path):

    if not path or not os.path.isfile(path):
        return None

    energy = None #Store the most recently found valid energy

    #Extract the last valid energy(sigma->0) value
    with open(path, "r") as f:
        for line in f:
            if "energy(sigma->0)" in line:
                try:
                    value = float(line.split("energy(sigma->0) =")[-1].strip())
                    if math.isfinite(value):
                        energy = value
                except ValueError:
                    continue

    return energy

#Read the final DFT energy from OSZICAR
def read_oszicar_energy(path):

    if not path or not os.path.isfile(path):
        return None

    energy = None #Store the most recently found valid energy

    #Extract the last valid E0 value
    with open(path, "r") as f:
        for line in f:
            if "E0=" in line:
                try:
                    value = float(line.split("E0=")[-1].split()[0])
                    if math.isfinite(value):
                        energy = value
                except (ValueError, IndexError):
                    continue

    return energy

#Read the DFT energy from OUTCAR, using OSZICAR as a fallback
def read_dft_energy(outcar_file, oszicar_file):

    #Try OUTCAR first
    energy = read_outcar_energy(outcar_file)

    #If OUTCAR is unavailable or contains no valid energy, try OSZICAR
    if energy is None:
        energy = read_oszicar_energy(oszicar_file)

    return energy

#Read a ZPE or vibrational entropy value from its data file
def read_thermo_data(path):

    if not path or not os.path.isfile(path):
        return None

    value = None #Store the first valid numerical value

    #Read the first line containing a valid finite numerical value
    with open(path, "r") as f:
        for line in f:
            try:
                number = float(line.strip())
                if math.isfinite(number):
                    value = number
                    break
            except ValueError:
                continue

    return value

#Load a reference structure, preferring CONTCAR over POSCAR
def get_reference_structure(folder,repeat=(1,1,1)):

    if not folder or not os.path.isdir(folder):
        print(f"Could not load reference structure from: {folder}.")
        return None

    for filename in ("CONTCAR", "POSCAR"):
        path = os.path.join(folder, filename)
        if os.path.isfile(path):
            try:
                atoms = read(path)
                if repeat != (1, 1, 1):
                    atoms = atoms.repeat(repeat)
                return atoms
            except Exception as e:
                print(f"Could not load reference structure: {path}: {e}.")

    #Return None if neither structure file can be loaded
    print(f"No readable CONTCAR or POSCAR found in: {folder}.")
    return None

#Locate NEB systems, their structures and associated data files
def find_transition(base=None,neb_filenames=("neb.dat", "NEB.dat"),outcar_filenames=("OUTCAR",),
                    oszicar_filenames=("OSZICAR",),zpe_filenames=("ZPE.dat",),entropy_filenames=("Vibentropy.dat",)):

    #Use the current working directory if no base directory is specified
    if base is None:
        base = os.getcwd()

    #Check that the specified base directory exists
    if not os.path.isdir(base):
        raise ValueError(f"Base directory does not exist or is not a directory: {base}")
    
    structure_files = []

    for root, dirs, files in os.walk(base): #Search the base directory and all its subdirectories

        #Collect the structures and data files for each NEB system
        neb_structures = {}
        image_files = {}

        #Identify numbered image folders containing a valid structure file
        for folder in dirs:

            if folder.isdigit():

                image_number = int(folder)
                image_dir = os.path.join(root, folder)

                # Locate the image structure and associated data files
                image_struct = find_structure(image_dir)

                if image_struct is not None:
                    neb_structures[image_number] = image_struct
                    image_files[image_number] = get_image_data_files(image_dir,outcar_filenames,oszicar_filenames,zpe_filenames,entropy_filenames)

        if neb_structures:

            #Identify the system relative to the base directory
            transition = os.path.relpath(root, base)

            #Sort structures and data files by image number
            neb_structures = dict(sorted(neb_structures.items()))
            image_files = dict(sorted(image_files.items()))

            #Locate the NEB energy data file in the system folder
            neb_file = get_neb_file(root,files,neb_filenames)

            #Store the system information and associated file paths
            structure_files.append({
                "transition": transition,
                "neb_structures": neb_structures,
                "neb_file": neb_file,
                "image_files": image_files
                })

    return structure_files