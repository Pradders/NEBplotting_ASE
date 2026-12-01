#Structure visualisation and plotting
#Prepares NEB structures for visualisation and generates figures with optional Gibbs energy information.

from ase.visualize.plot import plot_atoms #Use to collect, and visualise atomic structures
from ase.io import write, read #Use to write temporary files and read atomic structures
from ase.data import chemical_symbols #Import valid chemical elements

import matplotlib.pyplot as plt #Plot adsorption surfaces
import numpy as np #Numerical analysis
import os #Operating system

#Import external functions
from inputs import process_structures
from colors import get_atom_colors
from layouts import create_axes, iter_axes
from check import check_consistency, check_reference_structure
from analysis import find_ts_image
from io_utils import get_reference_structure, read_neb_data

#Default labels for the initial, transition-state and final structures
DEFAULT_LABELS = {
    "initial": "Initial",
    "ts": "Transition",
    "final": "Final"
}

#Default figure heading style
DEFAULT_STYLES = {
    "heading": {
        "fontname": "Times New Roman",
        "fontsize": 24,
        "fontweight": "bold"
    }
}

#Temporarily display an atomic structure for inspection
def view_cleanup(atoms, filename="temp_view.png", pause=True):

    #Save the structure as a temporary image
    write(filename, atoms,format="png",rotation="0x,0y,0z",show_unit_cell=1)

    #Display the image
    img = plt.imread(filename)
    plt.figure()
    plt.imshow(img)
    plt.axis("off")
    plt.show(block=False)

    #Wait for user inspection if requested
    if pause:
        input("Press Enter to close the figure...")

    #Close the temporary figure
    plt.close()

    #Remove the temporary image file
    try:
        os.remove(filename)
    except OSError:
        pass

#Divide selected NEB images and their labels into groups for separate figures
def split_images(selected_images, selected_labels, max_images):

    #Validate the maximum number of images per figure
    if max_images < 1:
        raise ValueError("max_images must be at least 1.")

    #Ensure that each selected image has a corresponding label
    if len(selected_images) != len(selected_labels):
        raise ValueError("The number of selected images must match the number of labels.")

    #Divide images and labels into matching groups
    image_groups = []
    label_groups = []

    for i in range(0, len(selected_images), max_images): 
        image_groups.append(selected_images[i:i + max_images])
        label_groups.append(selected_labels[i:i + max_images])

    return image_groups, label_groups

#Prepare an NEB structure for visualisation using the periodic representation of a reference structure
def prepare_visual_structure(atoms,reference_atoms,reference_symbols):

    #Create a copy of the reference structure
    visual_reference = reference_atoms.copy()

    #Obtain fractional coordinates for the current and reference structures
    current_scaled = atoms.get_scaled_positions(wrap=False)
    reference_scaled = reference_atoms.get_scaled_positions(wrap=True)

    #Get the cell dimensions
    cell = atoms.get_cell()

    #Match reference and NEB atoms by element
    #This also supports reference structures containing multiple substrate elements
    reference_indices = {}
    current_indices = {}

    for symbol in reference_symbols:

        reference_indices[symbol] = [
            i for i, atom_symbol in enumerate(reference_atoms.get_chemical_symbols())
            if atom_symbol == symbol
        ]

        current_indices[symbol] = [
            i for i, atom_symbol in enumerate(atoms.get_chemical_symbols())
            if atom_symbol == symbol
        ]

        # Check that corresponding atoms can be matched
        if len(reference_indices[symbol]) != len(current_indices[symbol]):
            raise ValueError(
                f"Reference atom count mismatch for {symbol}: {len(reference_indices[symbol])} reference atoms and {len(current_indices[symbol])} NEB atoms."
            )

    #Find the common periodic translation that minimises the distance between corresponding reference atoms
    best_shift = np.zeros(3)
    best_distance = np.inf

    #Apply candidate translations in the x and y directions
    for x_shift in (-1, 0, 1):

        for y_shift in (-1, 0, 1):

            total_distance = 0.0

            for symbol in reference_symbols:

                for reference_index, current_index in zip(
                    reference_indices[symbol],
                    current_indices[symbol]):

                    #Current atom with a common periodic translation.
                    candidate = current_scaled[current_index].copy()
                    candidate[0] += x_shift
                    candidate[1] += y_shift

                    #Difference from the corresponding reference atom.
                    difference = candidate - reference_scaled[reference_index]

                    #Convert to Cartesian distance.
                    distance = np.linalg.norm(difference @ cell)

                    #Calculate the total squared distance between corresponding atoms
                    total_distance += distance**2

            #Retain the translation giving the smallest total distance
            if total_distance < best_distance:
                best_distance = total_distance
                best_shift = np.array([x_shift, y_shift, 0.0])

    #Apply the same periodic translation to the entire reference structure
    reference_scaled += best_shift
    visual_reference.set_cell(cell)
    visual_reference.set_scaled_positions(reference_scaled)

    #Identify atoms that are not part of the reference substrate
    non_reference_indices = [
        i for i, symbol in enumerate(atoms.get_chemical_symbols())
        if symbol not in reference_symbols]

    visual_adsorbates = atoms[non_reference_indices]

    #Combine the reference substrate with the remaining NEB atoms
    visual_atoms = visual_reference + visual_adsorbates

    return visual_atoms

#Prepare and save visualisations of NEB structures, with optional Gibbs energy information
def plot_structure(res,repeat=(1,1,1),save_dir="NEB_plots",views=None,element_colors=None,layout="horizontal",
                   labels=None,styles=None,display="ini_fin",add_energies=False,energy_mode="key",reference_folder=None,
                   reference_symbols=None,max_images=10,image_energies=None,reaction_energy=None):

    #Use the default viewing rotation if none is provided. Validate the viewing rotations
    if views is None:
        views = [('0x,0y,0z')]
    if not views:
        raise ValueError("At least one viewing rotation must be provided.")
    
    #Validate the energy display mode
    if energy_mode not in ("key", "all"):
        raise ValueError("energy_mode must be either 'key' or 'all'.")

    #Use default labels if the supplied labels are incomplete or invalid
    try:
        labels["initial"]
        labels["ts"]
        labels["final"]
    except (TypeError, KeyError):
        labels = DEFAULT_LABELS

    #Use default styles if the supplied styles are incomplete or invalid
    try:
        styles["heading"]
    except (TypeError, KeyError):
        styles = DEFAULT_STYLES

    #Validate reference element symbols when reference processing is enabled
    if reference_folder is not None or reference_symbols is not None:
        if isinstance(reference_symbols, str) or not reference_symbols: #This check ensures that the string is located within the tuple/array
            raise ValueError("Reference symbols must contain at least one element symbol.")

        for symbol in reference_symbols:
            if symbol not in chemical_symbols[1:]:
                raise ValueError(f"Invalid chemical element symbol: '{symbol}'.")

    check_consistency(res) #Check consistency of atomic structures across the NEB images

    #Load the external reference structure if a reference folder is provided
    if reference_folder is not None:
        reference_atoms = get_reference_structure(reference_folder, repeat)

        if reference_atoms is None:
            raise FileNotFoundError(f"Could not load reference structure from: {reference_folder}.")
    else:
        reference_atoms = None

    #Read and prepare all NEB structures
    neb_structures = {}
    reference_warning_printed = False #Prevent repeated warnings for the same system
    reference_checked = False #Check reference compatibility only once per system

    for image_number, path in sorted(res["neb_structures"].items()):

        #Load the atomic structure
        atoms = read(path)

        #Repeat the structure if requested
        if repeat != (1, 1, 1):
            atoms = atoms.repeat(repeat)

        #Use the supplied reference structure when available
        if reference_atoms is not None:
            reference_indices = [i for i, symbol in enumerate(atoms.get_chemical_symbols()) if symbol in reference_symbols]
            if reference_indices:
                #Check reference compatibility once per system
                if not reference_checked:
                    check_reference_structure(atoms,reference_atoms,reference_symbols)
                    reference_checked = True
                #Prepare the visual structure using the reference
                visual_atoms = prepare_visual_structure(atoms,reference_atoms,reference_symbols)
            else:
                if not reference_warning_printed:
                    print(f"Warning: No atoms matching {reference_symbols} found in system '{res['transition']}'. Plotting original structure without reference.")
                    reference_warning_printed = True
                visual_atoms = atoms.copy()

        #Otherwise, use the first NEB image as the reference if requested
        elif reference_folder is None and reference_symbols is not None and image_number == min(res["neb_structures"]):
            reference_indices = [i for i, symbol in enumerate(atoms.get_chemical_symbols()) if symbol in reference_symbols]
            #Extract the selected reference atoms from the first NEB image
            if reference_indices:
                reference_atoms = atoms[reference_indices].copy()
                #Prepare the visual structure using the extracted reference
                visual_atoms = prepare_visual_structure(atoms,reference_atoms,reference_symbols)
            else:
                if not reference_warning_printed:
                    print(f"Warning: No atoms matching {reference_symbols} found in system '{res['transition']}'. Plotting original structure without reference.")
                    reference_warning_printed = True
                visual_atoms = atoms.copy()

        #Retain the original structure when reference processing is unavailable
        else:
            visual_atoms = atoms.copy()

        #Store the prepared structure
        neb_structures[image_number] = visual_atoms

    #Apply the selected atomic shifting method
    neb_structures = process_structures(neb_structures)

    #Ensure that at least one NEB structure is available
    if not neb_structures:
        raise ValueError(f"No NEB structures found for {res['transition']}.")

    #Collect the available NEB image numbers
    image_numbers = sorted(neb_structures)

    #Initialise variables for transition-state and energy information
    neb_data = None
    ts_image = None
    ts_energy = None

    #Use calculated Gibbs energies when energy display is enabled
    if add_energies:

        #Check that the calculated energy information was supplied
        if image_energies is None or reaction_energy is None:
            raise ValueError("Calculated image energies and reaction energy must be supplied when energy display is enabled.")

        #Check that all initial and intermediate image energies are available
        missing_images = [number for number in image_numbers[:-1] if number not in image_energies]

        if missing_images:
            raise ValueError(f"Energy data are missing for NEB images: {missing_images}.")

        #Identify the TS image and its relative Gibbs energy when required for display
        if display in ("ini_ts_fin", "ini_all_fin"):
            #Exclude the final image when identifying the TS
            neb_image_numbers = image_numbers[:-1]

            #Find the image with the highest relative Gibbs energy
            ts_image = max(neb_image_numbers, key=lambda number: image_energies[number])
            ts_energy = image_energies[ts_image]

    #Identify the TS image from NEB data when Gibbs energy calculations are disabled
    elif display in ("ini_ts_fin", "ini_all_fin"):
        neb_data = read_neb_data(res["neb_file"])
        ts_image = find_ts_image(neb_data,image_numbers,res["transition"])

    #Select the NEB structures and corresponding labels for display
    if display == "ini_fin": #Display only the initial and final structures
        selected_images = [image_numbers[0], image_numbers[-1]]
        selected_labels = [labels["initial"], labels["final"]]
    elif display == "ini_ts_fin": #Include the identified TS structure
        selected_images = [image_numbers[0], ts_image, image_numbers[-1]]
        selected_labels = [labels["initial"], labels["ts"], labels["final"]]
    elif display == "ini_all_fin": #Display all available NEB structures
        selected_images = image_numbers
        
        #Use image numbers as labels for intermediate structures
        selected_labels = [str(image_number) for image_number in selected_images]
        
        #Assign the initial and final labels
        selected_labels[0] = labels["initial"]
        selected_labels[-1] = labels["final"]
        
        #Replace the TS image label when the TS has been identified
        if ts_image is not None and ts_image in selected_images:
            ts_position = selected_images.index(ts_image)
            selected_labels[ts_position] = labels["ts"]

    else:
        raise ValueError(f"Unknown NEB display mode: {display}.")

    #Divide the selected images into separate figures
    image_groups, label_groups = split_images(selected_images,selected_labels,max_images)

    #Assign element colours using the first NEB structure
    atom_colors = get_atom_colors(neb_structures[image_numbers[0]],element_colors)

    #Determine the number of viewing rotations
    n_rot = len(views)

    #Create the output directory
    os.makedirs(save_dir, exist_ok=True)

    #Extract the system directory name for the output filenames
    parts = res["transition"].split(os.sep)

    #Create the system-specific output folder
    base_folder = os.path.join(save_dir,parts[0])
    #Use *parts if separating further
    os.makedirs(base_folder, exist_ok=True)

    #Generate figures using the selected layout
    for group_number, (image_group, label_group) in enumerate(zip(image_groups, label_groups),start=1):

        #Determine the number of structures in the current figure
        n_structures = len(image_group)

        fig, axes = create_axes(layout, n_rot, n_structures) #Create figure and axes

        #Plot each viewing rotation
        for i,rotation in enumerate(views):

            for j,image_number in enumerate(image_group): #In case of multiple rotations

                #Get the current atomic structure
                atoms = neb_structures[image_number]

                if layout == "horizontal": #Select the corresponding horizontal axis
                    ax = axes[i,j]
                elif layout == "vertical": #Select the corresponding vertical axis
                    ax = axes[j,i]

                #Draw the atomic structure
                plot_atoms(atoms, ax, rotation=rotation, show_unit_cell=0, colors=atom_colors)

                #Add the structure label
                ax.set_title(label_group[j], **styles["heading"])

                #Display the corresponding energy when enabled
                if add_energies:

                    #Display the energy profile for all images
                    if energy_mode == "all":
                        #Use the overall reaction energy for the final image
                        if image_number == image_numbers[-1]:
                            energy = reaction_energy
                        #Use the relative Gibbs energy for the other images
                        elif image_number in image_energies:
                            energy = image_energies[image_number]
                        else:
                            energy = None

                    else:
                        #Set the initial image energy to zero
                        if image_number == image_numbers[0]:
                            energy = 0.0
                        #Display the TS energy
                        elif image_number == ts_image:
                            energy = ts_energy
                        #Display the overall reaction energy for the final image
                        elif image_number == image_numbers[-1]:
                            energy = reaction_energy
                        else:
                            energy = None

                    #Add the energy label below the structure
                    if energy is not None:
                        ax.text(0.5, -0.05,f"{energy:.2f} eV",transform=ax.transAxes,ha="center",va="top",**DEFAULT_STYLES["heading"])

        #Apply common viewing limits to structures shown with the same rotation
        for i in range(n_rot):
            if layout == "horizontal":
                rotation_axes = [axes[i, j] for j in range(n_structures)]
            else:
                rotation_axes = [axes[j, i] for j in range(n_structures)]

            x_limits = [ax.get_xlim() for ax in rotation_axes]
            y_limits = [ax.get_ylim() for ax in rotation_axes]

            common_xlim = (min(min(lim) for lim in x_limits), max(max(lim) for lim in x_limits))
            common_ylim = (min(min(lim) for lim in y_limits), max(max(lim) for lim in y_limits))

            for ax in rotation_axes:
                ax.set_xlim(common_xlim)
                ax.set_ylim(common_ylim)

        #Remove figure axes and tick marks
        for ax in iter_axes(axes):
            #ax.set_xticks([]) #Tick marks, uncheck if border should remain
            #ax.set_yticks([])
            ax.set_axis_off()

        if len(image_groups) == 1: #Set the output filename
            filename = "_".join(parts) + ".png"
        else:
            filename = "_".join(parts) + f"_{group_number}.png"

        #Save figure to desired directory
        save_path = os.path.join(base_folder, filename)

        #Save the figure and close it
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

    #Display figures interactively if required
    #plt.show()