#Main file
#Coordinates the input settings, energy calculations and plotting of NEB structures.
#Individual functions are defined in separate modules and imported below.

from io_utils import find_transition #Locate NEB systems and their input files
from plotting import plot_structure #Visualise NEB structures and their energies
from analysis import calculate_relative_gibbs_energies #Calculate relative Gibbs Free Energy 
from inputs import (get_reference_settings, choose_neb_display, choose_energy_display, choose_energy_mode, 
                    choose_setting_mode, choose_zpe_mode, choose_entropy_mode, choose_zpe_source, 
                    choose_entropy_source, manual_temperature) #Collect user settings
import os #Operating system

#Main function controlling the NEB analysis and plotting workflow
def main(base,repeat=(1,1,1),save_dir="NEB_plots",views=None,element_colors=None,layout="horizontal",
         labels=None,styles=None,reference_folder=None,reference_symbols=None):

    #Select which NEB structures to display
    display = choose_neb_display()

    #Choose whether to calculate and display Gibbs energies
    add_energies = choose_energy_display()

    #Select the energy display mode when all NEB images are shown
    if add_energies and display == "ini_all_fin":
        energy_mode = choose_energy_mode()
    else:
        energy_mode = "key"

    #Locate all NEB systems and their associated input files
    structure_files = find_transition(base)
    if not structure_files:
        print(f"No valid NEB transitions found in: {base}.")
        return
    
    #Choose whether ZPE settings apply globally or individually
    if add_energies:

        #Choose whether ZPE settings apply globally or individually
        zpe_mode = choose_setting_mode("ZPE")
        global_include_zpe = None
        global_zpe_source = None

        #Collect global ZPE settings if global mode is selected
        if zpe_mode == "global":
            global_include_zpe = choose_zpe_mode()
            if global_include_zpe:
                global_zpe_source = choose_zpe_source()

        #Choose whether vibrational entropy settings apply globally or individually
        entropy_mode = choose_setting_mode("vibrational entropy")
        global_include_entropy = None
        global_entropy_source = None

        #Collect global entropy settings if global mode is selected
        if entropy_mode == "global":
            global_include_entropy = choose_entropy_mode()
            if global_include_entropy:
                global_entropy_source = choose_entropy_source()

        #Select the temperature setting mode only if entropy is to be included
        if entropy_mode == "individual" or global_include_entropy:
            temperature_mode = choose_setting_mode("temperature")
        else:
            temperature_mode = None

        #Initialise the global temperature; it will be requested when first needed
        global_temperature = None
    
    #Process each NEB system individually
    for res in structure_files:

        #Generate a readable name for the current NEB system
        parts = res["transition"].split(os.sep)
        transition_name = "_".join(parts)
        print(f"\nProcessing: {transition_name}...")

        try:
            #Collect thermodynamic settings only when Gibbs energy calculations are requested
            if add_energies:
                #Set ZPE inclusion and data source for the current system
                if zpe_mode == "global":
                    include_zpe = global_include_zpe
                    zpe_source = global_zpe_source
                else:
                    #Request individual ZPE settings
                    include_zpe = choose_zpe_mode()
                    zpe_source = choose_zpe_source() if include_zpe else None

                #Set vibrational entropy inclusion and data source for the current system
                if entropy_mode == "global":
                    include_entropy = global_include_entropy
                    entropy_source = global_entropy_source
                else:
                    #Request individual entropy settings
                    include_entropy = choose_entropy_mode()
                    entropy_source = choose_entropy_source() if include_entropy else None

                #Collect temperature only when vibrational entropy is included
                temperature = None

                if include_entropy:
                    if temperature_mode == "global":
                        #Request the global temperature only once and reuse it for subsequent systems
                        if global_temperature is None:
                            global_temperature = manual_temperature()
                        temperature = global_temperature
                    #Request a separate temperature for the current system
                    elif temperature_mode == "individual":
                        temperature = manual_temperature(transition_name)

            #Initialise the energy information
            image_energies = None
            reaction_energy = None

            #Calculate relative Gibbs energies only when energy display is enabled
            if add_energies:
                #Sort NEB image numbers into ascending order
                image_numbers = sorted(res["neb_structures"])
                #Calculate relative Gibbs energies and the overall reaction energy
                image_energies, reaction_energy = calculate_relative_gibbs_energies(image_files=res["image_files"], image_numbers=image_numbers, neb_file=res["neb_file"],
                                                                                        temperature=temperature, system=transition_name, include_zpe=include_zpe,
                                                                                        include_entropy=include_entropy, zpe_source=zpe_source,
                                                                                        entropy_source=entropy_source)
            #Plot the NEB structures, including energy labels when enabled
            plot_structure(res, repeat, save_dir, views, element_colors, layout, labels, styles, display, add_energies, energy_mode, reference_folder,
                            reference_symbols, image_energies=image_energies, reaction_energy=reaction_energy)

        except Exception as e:
            #Report errors for the current system and continue processing the remaining systems
            print(f"Error processing {res['transition']}: {type(e).__name__}: {e}")
            continue

#Entry point: run the main function when this script is executed directly
if __name__ == "__main__":
    base = os.getcwd() #Use the current working directory as the starting directory

    #Optional reference structure for consistent substrate visualisation.
    #The reference and input structures should have compatible cell dimensions, cell orientation and ordering of the selected substrate atoms.
    #The reference structure is used for visualisation only; it does not affect energy calculations.

    #Set reference structure options
    reference_symbols = ("Ni",) #Elements to select from the reference structure; use None to disable selection
    reference_folder = "Reference" #Folder containing the reference structure; use None to disable the referenc
    reference_folder, reference_symbols = get_reference_settings(reference_symbols,reference_folder)

    repeat = (1,1,1) #Repeat the unit cell to improve visualisation of structures extending across cell boundaries

    save_dir="NEB_plots" #Directory in which the generated plots are saved

    views = [ #Specify viewing orientations for the structures
    ('0x,0y,0z'),     #Top view
    #('-90x,0y,0z'),    #Side view
    #('-90x,-90y,0z'), #Front view
    ] #Add or modify orientations as required

    element_colors = { #Define custom colors for selected elements
        "Ni": "lightgray",
        "C": "black",
        #"O": "red", #O is already red by default
        #"H": "white", #H is already white by default
        }
    
    layout = "horizontal" #Arrange plots horizontally; alternatively, use "vertical"

    #Define labels for the initial, transition-state and final structures
    labels = {
    "initial": "Initial",
    "ts": "Transition",
    "final": "Final"}

    #Define font styles for plot headings
    styles = {
    "heading": {
        "fontname": "Times New Roman",
        "fontsize": 24,
        "fontweight": "bold"}
    }

    #Run the NEB analysis and plotting workflow
    main(base, repeat, save_dir, views, element_colors, layout, labels, styles, reference_folder, reference_symbols) #Start main function