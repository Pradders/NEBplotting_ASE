#Thermodynamic data collection and analysis
#Collects DFT energies, ZPE and vibrational entropy contributions, and calculates relative Gibbs energies for NEB systems.

from inputs import (choose_energyinput_mode, choose_dft_energy_source, manual_ts_image, manual_image_energies,
                    manual_zpe, manual_entropy, manual_temperature, confirm, get_float)
from io_utils import read_dft_energy, read_thermo_data, read_neb_data

#Collect available absolute DFT energies from individual NEB image files
def find_dft_energies(image_files, image_numbers):

    dft_energies = {}

    #Read the DFT energy from OUTCAR, using OSZICAR as a fallback
    for image_number in image_numbers:
        files = image_files[image_number]
        energy = read_dft_energy(files["outcar_file"],files["oszicar_file"])
        if energy is not None:
            dft_energies[image_number] = energy

    return dft_energies

#Identify the highest-energy NEB image to use as the transition-state structure
def find_ts_image(neb_data, image_numbers, transition=""):

    #Display the system currently being processed
    print("\nFinding transition-state image...")

    if transition:
        print(f"System: {transition}.") #Print the system to be viewed

    if neb_data is not None:
        #Check that the NEB data contains image energies and a final reaction-energy entry
        if len(neb_data) < 2:
            raise ValueError("Insufficient NEB energy data: at least one NEB image and one final reaction energy entry are required.")
        #Exclude the final reaction-energy entry
        final_image = max(neb_data)
        neb_image_data = {number: energy for number, energy in neb_data.items() if number != final_image}

        #Identify the image with the highest NEB energy
        ts_image = max(neb_image_data, key=neb_image_data.get)

    else:
        #Display the available NEB images
        print(f"Available images: {image_numbers}.")

        #Request manual selection because NEB energy data are unavailable
        ts_image = manual_ts_image(image_numbers)

    #Check that the identified transition-state image has a corresponding structure
    if ts_image not in image_numbers:
        raise ValueError(f"TS image {ts_image} from the energy data is not available among the NEB structures for {transition}: {image_numbers}.")

    return ts_image

#Collect relative DFT energies for individual NEB images and the overall reaction energy
def find_image_energies(neb_data, image_numbers):

    if neb_data is None:
        #Request manual input when NEB energy data are unavailable
        return manual_image_energies(image_numbers)

    #Check that the NEB data contains image energies and a final reaction-energy entry
    if len(neb_data) < 2:
        raise ValueError("Insufficient NEB energy data: at least one NEB image and one final reaction energy entry are required.")

    #Identify the final reaction-energy entry
    final_image = max(neb_data)
    reaction_energy = neb_data[final_image]

    #Separate individual NEB image energies from the final reaction energy
    neb_image_data = {number: energy for number, energy in neb_data.items() if number != final_image}

    #Collect energies for the initial and intermediate images
    image_energies = {}

    for image_number in image_numbers[:-1]:
        if image_number not in neb_image_data:
            raise ValueError(f"Energy data for NEB image {image_number} is missing.")
        image_energies[image_number] = neb_image_data[image_number]

    return image_energies, reaction_energy

#Collect thermodynamic data and calculate relative Gibbs energies
def calculate_relative_gibbs_energies(image_files, image_numbers, neb_file=None, temperature=None, system="", include_zpe=False,
    include_entropy=False, zpe_source=None, entropy_source=None):

    if len(image_numbers) < 2:
        raise ValueError("At least two NEB images are required to calculate relative Gibbs energies.")

    #Read NEB energy data, if available
    neb_data = read_neb_data(neb_file)

    #Select how DFT energies will be obtained
    energy_input_mode = choose_energyinput_mode()

    #Option 1: Manually enter the DFT energies
    if energy_input_mode == "manual":
        relative_dft, dft_reaction_energy = manual_image_energies(image_numbers)

    #Option 2: Obtain DFT energies from available files or manual input
    else:
        dft_source = choose_dft_energy_source()

        #Use neb.dat when selected and available
        if dft_source == "file" and neb_data is not None:
            relative_dft, dft_reaction_energy = find_image_energies(neb_data, image_numbers)

        else:
            #Collect available absolute DFT energies from individual image files
            if dft_source == "file":
                dft_energies = find_dft_energies(image_files, image_numbers)
            else:
                dft_energies = {}

            #Manually enter any energies that could not be read
            for image_number in image_numbers:

                if image_number not in dft_energies:
                    dft_energies[image_number] = get_float(f"Enter DFT energy for image {image_number} (eV): ")

            #Normalise all DFT energies against the initial image
            initial_energy = dft_energies[image_numbers[0]]

            #Store relative energies for the initial and intermediate images
            relative_dft = {image_number: dft_energies[image_number] - initial_energy for image_number in image_numbers[:-1]}

            #Store the final reaction energy separately, relative to the initial image
            dft_reaction_energy = (dft_energies[image_numbers[-1]] - initial_energy)

    #Collect ZPE contributions for each NEB image
    zpe_data = {}

    if include_zpe:
        print("\nZPE values must be provided in eV.")
        for image_number in image_numbers:
            zpe = None

            #Attempt to read ZPE from the corresponding file
            if zpe_source == "file":
                zpe = read_thermo_data(image_files[image_number]["zpe_file"])

            #Reject negative ZPE values
            if zpe is not None and zpe < 0:
                raise ValueError(f"Negative ZPE value found for image {image_number}: {zpe} eV.")

            #Request manual input if the file is unavailable or contains invalid data
            if zpe is None:
                zpe = manual_zpe(image_number, system)

            zpe_data[image_number] = zpe

    else:
        #Set ZPE contributions to zero when the correction is excluded
        zpe_data = {image_number: 0.0 for image_number in image_numbers}

    # Collect vibrational entropy contributions for each NEB image
    entropy_data = {}

    if include_entropy:
        print("\nVibrational entropy values must be provided in eV/K.")
        for image_number in image_numbers:
            entropy = None

            #Attempt to read entropy from the corresponding file
            if entropy_source == "file":
                entropy = read_thermo_data(image_files[image_number]["entropy_file"])

            #Reject negative entropy values
            if entropy is not None and entropy < 0:
                raise ValueError(f"Negative vibrational entropy found for image {image_number}: {entropy} eV/K.")

            # Request manual input if the file is unavailable or contains invalid data
            if entropy is None:
                entropy = manual_entropy(image_number, system)

            entropy_data[image_number] = entropy

    else:
        #Set entropy contributions to zero when the correction is excluded
        entropy_data = {image_number: 0.0 for image_number in image_numbers}

    #Obtain temperature only when vibrational entropy is included
    if include_entropy and temperature is None:
        temperature = manual_temperature(system)

    #Calculate corrected energies for all NEB images
    corrected_energies = {}

    for image_number in image_numbers:

        #Use the relative DFT energy or the overall DFT reaction energy for the final image
        if image_number == image_numbers[-1]:
            dft_energy = dft_reaction_energy
        else:
            dft_energy = relative_dft[image_number]

        #Calculate the ZPE and vibrational entropy contributions
        zpe_correction = zpe_data[image_number] if include_zpe else 0.0
        entropy_correction = (temperature * entropy_data[image_number] if include_entropy else 0.0)

        #Apply the Gibbs energy corrections: G = E_DFT + ZPE - T*S
        corrected_energies[image_number] = (dft_energy + zpe_correction - entropy_correction)

    #Use the initial image as the reference for relative Gibbs energies
    initial_gibbs = corrected_energies[image_numbers[0]]

    #Calculate relative Gibbs energies for the initial and intermediate images
    relative_gibbs = {image_number: corrected_energies[image_number] - initial_gibbs for image_number in image_numbers[:-1]}

    #Set the initial image energy exactly to zero
    relative_gibbs[image_numbers[0]] = 0.0

    #Calculate the overall reaction energy separately
    reaction_energy = (corrected_energies[image_numbers[-1]] - initial_gibbs)

    #Report excluded thermodynamic corrections
    if not include_zpe:
        print("\nZPE correction excluded.")
    if not include_entropy:
        print("\nVibrational entropy correction excluded.")

    #Display the collected thermodynamic data and calculated relative Gibbs energies
    print("\nCollected thermodynamic data:")
    print(
        f"{'Image':<10}"
        f"{'Relative DFT (eV)':<20}"
        f"{'ZPE (eV)':<16}"
        f"{'Entropy (eV/K)':<20}"
        f"{'Relative Gibbs (eV)':<20}"
    )

    for image_number in image_numbers:

        # Display the final reaction energy separately
        if image_number == image_numbers[-1]:
            dft_energy = dft_reaction_energy
            gibbs_energy = reaction_energy
        else:
            dft_energy = relative_dft[image_number]
            gibbs_energy = relative_gibbs[image_number]

        #Print a table of key output data
        print(
            f"{image_number:<10}"
            f"{dft_energy:<20.8f}"
            f"{zpe_data[image_number]:<16.8f}"
            f"{entropy_data[image_number]:<20.8f}"
            f"{gibbs_energy:<20.8f}"
        )

    #Display temperature when vibrational entropy is included
    if include_entropy:
        print(f"\nTemperature: {temperature:.2f} K")

    print(f"Overall reaction energy: {reaction_energy:.8f} eV")

    #Request confirmation of the input data and calculated energies
    if not confirm("\nAre all input values and calculated energies correct?"):
        raise ValueError("Thermodynamic data were not confirmed. Please review the inputs.")

    #Return relative Gibbs energies for the NEB images and the overall reaction energy
    return relative_gibbs, reaction_energy