#User input functions
#Handles user selections, manual data entry and input validation.
#Also coordinates the application of atomic shifts to NEB structures.

import math #Mathematical functions
from geometry import build_shift, apply_shift #Atomic shifting functions
import os #Operating system

_current_mode = None #Store the selected shift mode for reuse throughout the program

#Request an integer and repeat the prompt until a valid integer is entered
def get_int(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Invalid input. Please enter an integer (e.g., -1, 0, 1).")

#Request a finite floating-point number and repeat the prompt until a valid integer is entered
def get_float(prompt):
    while True:
        try:
            value = float(input(prompt))
            if math.isfinite(value): #Check that the floating value is valid
                return value
            print("Invalid input. Please enter a finite number.")
        except ValueError:
            print("Invalid input. Please enter a number.")

#Select whether and how a reference structure will be used for visualisation
def get_reference_settings(reference_symbols, reference_folder="Reference"):
    while True:
        reference_mode = input(
            "Select reference mode:\n"
            "1: No reference\n"
            "2: Use first NEB image as reference\n"
            "3: Use external reference folder\n"
            "Enter 1, 2, or 3: "
        ).strip()

        if reference_mode == "1": #Disable reference structure usage
            return None, None

        elif reference_mode == "2": #Use selected elements from the first NEB image as the reference
            if reference_symbols is None or len(reference_symbols) == 0:
                print("Reference symbols must be specified for mode 2.")
                continue
            return None, reference_symbols

        elif reference_mode == "3": #Use selected elements from an external reference structure
            if reference_symbols is None or len(reference_symbols) == 0:
                print("Reference symbols must be specified for mode 3.")
                continue

            if not reference_folder or not os.path.isdir(reference_folder): #Check that the specified reference folder exists
                print(f"Reference folder not found: {reference_folder}.")
                continue

            return reference_folder, reference_symbols

        else:
            print("Invalid selection. Enter 1, 2, or 3.")

#Select which NEB structures will be displayed
def choose_neb_display():

    while True:
        print("\nSelect NEB structure display:")
        print("1: Initial / Final")
        print("2: Initial / TS / Final")
        print("3: Initial / All NEB images / Final")

        mode = get_int("Enter display mode (1/2/3): ")

        if mode not in (1, 2, 3):
            print("Invalid display mode, try again.\n")
            continue

        if not confirm(f"Confirm display mode {mode}?"):
            continue

        if mode == 1:
            return "ini_fin"
        elif mode == 2:
            return "ini_ts_fin"
        elif mode == 3:
            return "ini_all_fin"

#Select whether DFT energies will be calculated from input data or entered manually
def choose_energyinput_mode():

    while True:
        print("\nSelect energy input method:")
        print("1: Calculate from DFT energies, with optional ZPE and vibrational entropy contributions")
        print("2: Enter energy values manually")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue

        if not confirm(f"Confirm energy input method {mode}?"):
            continue

        if mode == 1:
            return "calculate"
        else:
            return "manual"

#Request manual selection of the transition-state image
def manual_ts_image(image_numbers):
    
    if not image_numbers:
        raise ValueError("No NEB image numbers are available.")

    while True:
        ts_image = get_int("Enter TS image number: ")

        if ts_image in image_numbers:
            return ts_image

        print("Invalid image number. Please select an available NEB image.")

#Manually enter relative DFT energies for NEB images and the overall reaction energy
def manual_image_energies(image_numbers):

    if not image_numbers:
        raise ValueError("No NEB image numbers are available.")

    if len(image_numbers) < 2:
        raise ValueError("At least two NEB images are required.")

    image_energies = {}

    for image_number in image_numbers:
        if image_number == image_numbers[0]: #Keep here to avoid asking
            image_energies[image_number] = 0.0
            continue

        #Handle the final image separately using the overall reaction energy
        if image_number == image_numbers[-1]:
            continue

        energy = get_float(f"Enter relative energy for image {image_number} in eV. (Image {image_numbers[0]} = 0 eV): ")
        image_energies[image_number] = energy

    #Request the overall reaction energy separately
    reaction_energy = get_float("Enter overall reaction energy (final image, eV): ")

    return image_energies, reaction_energy

#Manually enter ZPE for an individual NEB image
def manual_zpe(image_number, system=""):

    #Include the system name in the prompt when available
    if system:
        prompt = f"Enter ZPE for image {image_number} in {system} (eV): "
    else:
        prompt = f"Enter ZPE for image {image_number} (eV): "

    while True:
        zpe = get_float(prompt)
        if zpe >= 0:
            return zpe
        print("ZPE must be zero or greater.")

#Manually enter vibrational entropy for an individual NEB image
def manual_entropy(image_number, system=""):

    #Include the system name in the prompt when available
    if system:
        prompt = f"Enter vibrational entropy for image {image_number} in {system} (eV/K): "
    else:
        prompt = f"Enter vibrational entropy for image {image_number} (eV/K): "

    while True:
        entropy = get_float(prompt)
        if entropy >= 0:
            return entropy
        print("Entropy must be zero or greater.")

#Manually enter the temperature used for the Gibbs energy calculation
def manual_temperature(system=None):

    #Distinguish between global and system-specific temperature input
    if system is None:
        prompt = "Enter global temperature (K): "
    else:
        prompt = f"Enter temperature for system {system} (K): "

    while True:
        temperature = get_float(prompt)

        if temperature > 0:
            return temperature

        print("Temperature must be greater than zero.")

#Select the atomic shifting method
def choose_shift_mode():

    global _current_mode

    if _current_mode is not None: #Reuse the previously selected mode if one has already been chosen
        return _current_mode

    while True:
        print("\nSelect shift mode")
        print("1: MANUAL shift for EACH image")
        print("2: SAME shift for ALL images in EACH SYSTEM")
        print("3: NO shift to ANY image")

        mode = get_int("Enter mode (1/2/3): ")

        if mode not in (1, 2, 3):
            print("Invalid shift mode, try again.\n")
            continue

        if not confirm(f"Confirm shift mode {mode}?"):
            continue

        _current_mode = mode #Store the selected mode for subsequent calls
        return mode

#Select which energy values will be displayed in the figures
def choose_energy_mode():

    while True:

        print("\nSelect energy information.")
        print("1: KEY energies (Initial / TS / Final).")
        print("2: ALL energies (every NEB image).")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            continue

        if not confirm(f"Confirm energy mode {mode}?"):
            print("Please select the energy display mode again.\n")
            continue
        
        if mode == 1:
            return "key"
        elif mode == 2:
            return "all"

#Choose whether energy information will be displayed in the figures
def choose_energy_display():

    while True:

        print("\nAdd energy information to figures?")
        print("1: YES")
        print("2: NO")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid energy display option, try again.\n")
            continue

        if not confirm(f"Confirm mode {mode}?"):
            continue

        if mode == 1:
            return True
        elif mode == 2:
            return False

#Request user confirmation and return the corresponding Boolean value
def confirm(prompt="Accept this result/outcome?"):
    while True:
        ans = input(f"{prompt} (y/n): ").strip().lower()
        if ans in ("y", "n"):
            return ans == "y"
        print("Please enter 'y' or 'n'.")

#Select the source of DFT energies
def choose_dft_energy_source():

    while True:
        print("\nSelect DFT energy input method:")
        print("1: Read from files (OUTCAR/ OSZICAR / neb.dat)")
        print("2: Enter energies manually")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue
        
        if not confirm(f"Confirm DFT energy input method {mode}?"):
            continue

        if mode == 1:
            return "file"
        else:
            return "manual"

#Choose whether ZPE contributions will be included in the Gibbs energy calculations
def choose_zpe_mode():

    while True:
        print("\nInclude zero-point energy (ZPE) contribution?")
        print("1: YES")
        print("2: NO")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue

        if not confirm(f"Confirm ZPE inclusion mode {mode}?"):
            continue

        return mode == 1

#Choose whether vibrational entropy contributions will be included in the Gibbs energy calculations
def choose_entropy_mode():

    while True:
        print("\nInclude vibrational entropy contributions?")
        print("1: YES")
        print("2: NO")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue

        if not confirm(f"Confirm vibrational entropy inclusion mode {mode}?"):
            continue

        return mode == 1

#Select the source of ZPE values
def choose_zpe_source():

    while True:
        print("\nSelect ZPE input method:")
        print("1: Read from ZPE.dat files")
        print("2: Enter ZPE values manually")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue

        if not confirm(f"Confirm ZPE input method {mode}?"):
            continue

        if mode == 1:
            return "file"
        else:
            return "manual"

#Select the source of vibrational entropy values
def choose_entropy_source():

    while True:
        print("\nSelect vibrational entropy input method:")
        print("1: Read from Vibentropy.dat files")
        print("2: Enter entropy values manually")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue

        if not confirm(f"Confirm entropy input method {mode}?"):
            continue

        if mode == 1:
            return "file"
        else:
            return "manual"

#Choose whether a thermodynamic setting applies globally or individually to each system
def choose_setting_mode(setting):

    while True:
        print(f"\nSelect {setting} mode:")
        print("1: Global setting (all systems)")
        print("2: Individual setting (each system)")

        mode = get_int("Enter option (1/2): ")

        if mode not in (1, 2):
            print("Invalid selection. Try again.")
            continue

        if not confirm(f"Confirm {setting} mode {mode}?"):
            continue

        if mode == 1:
            return "global"
        else:
            return "individual"

#Apply the selected atomic shifting method to the NEB structures
def process_structures(neb_structures):

    from plotting import view_cleanup #Temporarily visualise structures to check the applied shifts

    if not neb_structures:
        raise ValueError("No NEB structures are available for processing.")

    mode = choose_shift_mode() #Obtain the selected shifting method

    if mode == 1: #Mode 1: Apply and check a separate manual shift for each NEB image

        test_structures = {}

        for image_number, atoms in neb_structures.items():
            while True:
                shift = build_shift(atoms,get_int) #Define the shift for the current image
                test = apply_shift(atoms,shift) #Apply the shift
                view_cleanup(test) #Temporarily display the shifted structure

                if confirm():
                    test_structures[image_number] = test
                    break

        return test_structures

    elif mode == 2: #Mode 2: Apply the same manually defined shift to every image in the current system

        while True:
            #Use the first NEB image to define the common shift
            first_image = neb_structures[min(neb_structures)]
                            
            shift = build_shift(first_image,get_int) #Prepare shift

            #Apply the common shift to all NEB images
            test_structures = {image_number: apply_shift(atoms, shift) for image_number, atoms in neb_structures.items()}
                
            #Temporarily display the shifted structures for visual inspection
            for atoms in test_structures.values():
                view_cleanup(atoms)
                
            if confirm():
                return test_structures
    
    elif mode == 3: #Mode 3: Return the original NEB structures without applying any shifts

        return neb_structures