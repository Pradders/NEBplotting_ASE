# NEBplotting_ASE

A Python plotting and analysis tool leveraging [ASE](https://wiki.fysik.dtu.dk/ase/) to visualise atomic structures from Nudged Elastic Band (NEB) calculations.

Version 4.0.0 (v4.0.0) - current release
* Introduced Gibbs free energy calculations incorporating DFT energies, zero-point energy (ZPE) and vibrational entropy.
* Added temperature-dependent Gibbs energy corrections.
* Added multiple DFT energy input options, including `neb.dat`, `OUTCAR`, `OSZICAR` and manual input.
* Added file-based and manual input options for ZPE and vibrational entropy.
* Added global and individual settings for thermodynamic contributions and temperature.
* Improved handling of missing or unavailable energy and thermodynamic data, including manual input fallbacks.
* Added options to display key energies or all relative Gibbs energies along the NEB pathway.
* Improved energy reporting, including the separation of relative image energies and the overall reaction energy.
* Revised and expanded code comments across the project modules to improve readability and clarify function responsibilities.
* Streamlined input handling by removing redundant functionality and consolidating manual input responsibilities.
* Improved code organisation and consistency across the project modules.

# Related projects
This repository is part of a collection of ASE-based tools for visualising VASP structures and analysing Bader charge changes.
* [StructurePlotting_ASE](https://github.com/Pradders/StructurePlotting_ASE) — General visualisation of VASP structures, including top and side views, atomic shifting and optional reference-surface alignment.
* [BaderTransition_atomplot](https://github.com/Pradders/BaderTransition_atomplot) — Visualisation of Bader charge differences between initial and final structures.
* [BaderTransition_catalyst](https://github.com/Pradders/BaderTransition_catalyst) — Catalyst-specific Bader charge analysis, comparing corresponding catalyst atoms even when the total number of atoms differs between structures.
* [NEBplotting_ASE](https://github.com/Pradders/NEBplotting_ASE) — General top-view visualisation of NEB structures calculated by VASP, including atomic shifting and optional reference-surface alignment.
* [SurfaceMovie_ASE](https://github.com/Pradders/SurfaceMovie_ASE) — Video visualisation of VASP structures, including top and side views, atomic shifting and optional reference-surface alignment.

# General procedure

## Overview

This code searches for NEB transition systems and generates figures showing selected structures along the reaction pathway.

The available display modes are:

1. ****Initial / Final****

2. ****Initial / Transition State / Final****

3. ****Initial / All NEB images / Final****

The program can optionally calculate Gibbs free energies by incorporating DFT energies, zero-point energy (ZPE) and vibrational entropy contributions at a specified temperature. Energy information can be obtained from available calculation files or entered manually.

The atomic structures are read from `CONTCAR` files where available, with `POSCAR` used as a fallback. As adsorbates and surfaces can extend over the unit cell boundaries in the x and y directions, the code allows for the user to shift the structure to prevent this overlap.

An optional reference surface can be supplied for visual consistency between NEB images. The selected reference atoms are taken from the reference structure, while the remaining atoms, such as adsorbates, are retained from each individual NEB image. If no external reference structure is supplied, the selected surface atoms from the first NEB image are used as the reference.

## Folder and file access

A transition/reaction system should contain numbered NEB image folders as collected from e.g., VASP. The image directories must remain numbered so that the code can determine the order of the NEB pathway, e.g.,

```text

00

01

02

03

04

```

The lowest numbered image is the ****initial structure, reactant, etc.**** and the highest numbered image is the ****final structure, product, etc.****.

Each numbered folder (i.e., image directory) must contain either CONTCAR or POSCAR, the former of which is preferred, as this tends to represent the relaxed structure.

## Reference structure

An optional reference structure can be supplied to provide a consistent surface for visualising all NEB images. The reference folder should contain either `CONTCAR` or `POSCAR`, with `CONTCAR` preferred.

The reference folder and reference elements can be defined in `main.py`, for example:

```python

reference_folder = os.path.join(base,"Reference")

reference_symbols = ("Ni",)

```

The `reference_symbols` argument specifies which atoms belong to the reference surface. These atoms are taken from the reference structure while the non-reference atoms, such as adsorbates, are retained from each individual NEB image.

If no external reference structure is supplied, the selected surface atoms from the **first NEB image** are used instead. This provides a consistent surface representation across the complete NEB pathway without requiring a separate reference folder.

The reference structure is checked to ensure that it contains the requested reference elements and the same number of reference atoms as the NEB structures. The reference atoms are matched by their occurrence order for each selected element. The unit-cell dimensions and orientation of the reference structure are also checked against the first NEB image. The implementation assumes that all NEB images share the same unit cell. Full atom-by-atom geometric correspondence is not established.

## NEB energy data

An NEB energy file can be placed in the same directory as the numbered image folders. The program currently recognises **`neb.dat`** and **`NEB.dat`**. That is,

```text

00

01

02

03

04

neb.dat/NEB.dat

```

These filenames are defined in the relevant function in **`io_utils.py`**, specifically `find_transition()` through its `neb_filenames` argument/default. That is,

```python

def find_transition(base=None, neb_filenames=("neb.dat", "NEB.dat")):

```

If a different filename is required, it can be changed **in this function** rather than in `main.py`. For example:

```python

neb_filenames=("neb.dat", "NEB.dat", "my_energy_file.dat")

```

The program can obtain DFT energies from several sources:

* `neb.dat` or `NEB.dat`: Reads relative NEB image energies and the overall reaction energy.
* `OUTCAR`: Extracts the final energy(`sigma->0`) value.
* `OSZICAR`: Extracts the final `E0` value when an OUTCAR energy is unavailable.
* Manual input: Allows the user to enter the required DFT energies directly.

When individual DFT energies are read from files, `OUTCAR` is preferred, with `OSZICAR` used as a fallback.

If the selected data source is unavailable or incomplete, the program can request manual input for missing energy values.

The interpretation of the NEB data is:

* NEB image rows contain the energy associated with each image.
* The final entry is treated separately as the **overall reaction energy**, rather than as another NEB image energy.
* The initial image is displayed with a relative energy of `0.00 eV`.
* The transition state is determined from the highest-energy NEB image when sufficient NEB energy information is available.

The energy analysis assumes the expected ordering of the VASP-generated NEB data, with the final entry interpreted as the reaction enthalpy.

# Gibbs free energy calculations

The Gibbs free energy is calculated using:

[
G = E_{\mathrm{DFT}} + E_{\mathrm{ZPE}} - TS
]

where:
* (E_{\mathrm{DFT}}) is the DFT energy.
* (E_{\mathrm{ZPE}}) is the zero-point energy contribution.
* (T) is the temperature in Kelvin.
* (S) is the vibrational entropy.

The initial NEB image is used as the reference state. Consequently, the displayed Gibbs energies are relative to the initial structure, which is assigned a value of `0.00 eV`.

The overall reaction energy is calculated separately using the final NEB state.

## Energy input

The program offers two approaches to obtaining energy information:

### Automatic calculation

DFT energies can be collected from `neb.dat`, `OUTCAR` or `OSZICAR` files. The user can also choose whether ZPE and vibrational entropy contributions are included.

### Manual input

The user can manually enter the required DFT energies, ZPE contributions and vibrational entropy values.

If file-based data are unavailable or incomplete, the program can request manual input for the missing values.

## Zero-point energy (ZPE)

ZPE contributions can be obtained from individual image files or entered manually.

The ZPE contribution is specified in eV for each NEB image. When ZPE is excluded, its contribution is set to zero.

## Vibrational entropy

Vibrational entropy contributions can also be obtained from individual image files or entered manually.

The entropy values are specified in eV/K for each NEB image. When entropy is included, the user must also specify the temperature in Kelvin.

When entropy is excluded, its contribution is set to zero.

## Global and individual settings

The program allows thermodynamic settings to be applied globally or individually to each NEB system.

This includes the selection of DFT energy input, ZPE inclusion and source, entropy inclusion and source, and temperature.

Global settings can be reused across multiple systems, while individual settings allow different inputs for each system.

## Energy display

Two energy display modes are available:

* Key energies: Displays the initial energy, transition-state energy and overall reaction energy.
* All energies: Displays the relative Gibbs free energy of every NEB image, together with the overall reaction energy.

The transition-state image is identified from the highest-energy intermediate NEB image when the relevant energy information is available.

The calculated Gibbs energies are displayed alongside the corresponding atomic structures.

# Key inputs and validations

Interactive inputs are validated, and the relevant question is repeated when an invalid response is supplied. Structural inconsistencies and invalid configuration settings raise appropriate errors.

These include:

* invalid mode numbers
* invalid yes/no responses
* invalid integer shifts
* invalid floating-point energies
* invalid transition-state image numbers
* invalid chemical element symbols
* invalid user-defined colour values
* transition-state images that do not exist
* insufficient NEB energy data
* empty NEB structure collections
* inconsistent atom counts or element ordering between NEB images
* missing reference elements or inconsistent selected reference-atom counts

This prevents an invalid input from being silently accepted.

# Display modes

When the program starts, the user selects which structures should be displayed.

## Mode 1 — Initial / Final

Only the first and last NEB structures are displayed. If energy display is enabled, only the reaction enthalpy is required alongside the automatically defined initial energy of `0.00 eV`. A transition-state image or transition-state energy is **not required** for this mode.

## Mode 2 — Initial / Transition State / Final

The figure displays the first, last and main transition NEB structures. If Gibbs energy calculations are enabled, the transition-state image is identified using the highest relative Gibbs energy among the initial and intermediate NEB images. If Gibbs energy calculations are disabled, the transition-state image is identified using the NEB energy data file, or entered manually if the file is unavailable.

## Mode 3 — Initial / All NEB images / Final

All NEB images are displayed. The program can display either **Key energies** (only initial, transition state, and enthalpic energies) or **All energies**. When all image energies are supplied, the transition-state image can be identified automatically as the highest-energy NEB image. Long image selections can be split across multiple figures using the max_images setting in plot_structure().

# Energy input

Energy information can be collected through automatic file-based input or manual user input.

DFT energies can be obtained from `neb.dat`, `OUTCAR` or `OSZICAR`, while ZPE and vibrational entropy contributions can be obtained from their corresponding files or entered manually.

The program also allows the user to include or exclude ZPE and vibrational entropy contributions from the Gibbs energy calculations.

When file-based information is unavailable or incomplete, the user can manually provide the missing values.

Thermodynamic settings, including temperature, can be applied globally or individually to each system.

# Projection and structure shifting

The atomic structures can optionally be shifted before plotting. The shift is based on the largest covalent radius present in the structure. The user then supplies integer values for the x and y shifts. Negative integer values shift the structure left/down, while positive values shift it right/up. As such, the shift is calculated by:

```text

Shift = integer × maximum covalent diameter

```

# Shift modes

Three shifting modes are available: **Mode 1 — MANUAL shift for EACH image** (every individual NEB image is treated separately), **Mode 2 — SAME shift for ALL images in EACH SYSTEM** (same shift applied to each image in each system), and **Mode 3 — NO shift** (no shifting of atoms).

The shifting is visually previewed through a temporary image prior to confirmation.

## Shift preview and confirmation

Whenever a shift needs to be selected, the structure is previewed before the shift is confirmed. If the result is rejected, the shift can be entered again. Inputs are repeatedly requested until an appropriate value is supplied.

# Image features

## Colour coding

Atoms are colour-coded according to their chemical element. The code uses ASE/Jmol colours by default. Specific element colours can also be supplied manually; elements which are not user-defined retain the default colour. For example,

```python

element_colors = {
    "Ni": "lightgray",
    "C": "black"
}

```

## Views and periodicity

The default view is a top view:

```python

views = ["0x,0y,0z"]

```

Additional views can be configured if required.

The default periodic repetition is:

```python

repeat = (1, 1, 1)

```

This means that the original unit cell is displayed once. Larger values can be employed if desired.

## Figure layout

The structures can be arranged as either "horizontal" or "vertical". When a large number of structures is selected, max_images controls the maximum number of images displayed in each figure.

## Plot styles

Plot fonts, sizes and other visual properties can be configured through the plotting/style settings.

# Image saving

The output directory to store the figures can be changed using:

```python

save_dir = "NEB_plots"

```

The transition path is converted into an image name using underscores. Before an image is generated, the transition/system name is printed to the terminal so that the user can identify which structure is currently being processed. If a transition is split into multiple figures, numbered suffixes are added to the output filenames.

# Structure consistency

All NEB images belonging to the same transition system are checked for consistency. The program verifies that the structures contain the same number of atoms and the same element ordering. A mismatch can indicate that the structures are not directly comparable.

The selected reference elements are also checked to ensure that they are present in the reference structure and that the number of atoms for each selected element matches the corresponding NEB structures. When an external reference structure is supplied, its unit-cell dimensions and orientation are checked against the first NEB image. The implementation assumes that all NEB images share the same unit cell.

# Usage

The code is run from the **main.py** file.

## External function files

The project is divided into separate function files.

### `io_utils.py`

Handles file and directory discovery, including optional reference-structure discovery. Also reads DFT energies, NEB energy data, ZPE and vibrational entropy values.

### `check.py`

Checks structural consistency between NEB images and validates the reference structure.

### `plotting.py`

Handles the creation and saving of the figures, including preparation of the reference-surface visualisation. Also displays optional Gibbs energy information.

### `colors.py`

Controls atomic colours.

### `layouts.py`

Controls the arrangement of ASE views in the matplotlib figure.

### `geometry.py`

Handles structure geometry and shifting.

### `inputs.py`

Handles user interaction. Also manages manual energy input, thermodynamic settings and atomic shifting selections.

### `analysis.py`

Collects DFT energies, ZPE and vibrational entropy contributions, and calculates relative Gibbs free energies for NEB systems.

### `main.py`

Coordinates user inputs, energy calculations and structure plotting.

# Example

Please note that step 2 of furfural (F-CHO) transformation to F-H involves F-CO decarbonylation to F, which is what the images provided below display. The key files and folders for analysis are provided in the **Decarbonylation** folder. Step 1, the dehydrogenation step, is also provided, including ZPE and vibentropy files. 

![Figure 1](Figures/Decarbonylation_Step2_inifin_noenergy.png)

<p align="center">

<em>Figure 1: Example figure of F-CO decarbonylation to F with the initial and final images displayed without their energies.</em>

</p>

![Figure 2](Figures/Decarbonylation_Step2_initsfin_energy.png)

<p align="center">

<em>Figure 2: Example figure of F-CO decarbonylation to F with the initial, transition and final images and energies displayed.</em>

</p>

![Figure 3](Figures/Decarbonylation_Step2_allimages_initsfin_energy.png)

<p align="center">

<em>Figure 3: Example figure of F-CO decarbonylation to F with all images included, but only the initial, transition and final energies displayed.</em>

</p>

![Figure 4](Figures/Decarbonylation_Step2_allimagesenergies.png)

<p align="center">

<em>Figure 4: Example figure of F-CO decarbonylation to F with all images and corresponding energies displayed.</em>

</p>

![Figure 5](Figures/Dehydrogenation_Step1.png)

<p align="center">

<em>Figure 5: Example figure of F-CHO dehydrogenation to F-CO with only the initial, transition and final subfigures and energies displayed.</em>

</p>