#Calculate covalent radii and apply atomic shifts

import numpy as np #Mathematical calculations
from ase.data import covalent_radii, atomic_numbers #Collect atomic data

#Determine the maximum covalent radius among the atoms in a structure
def max_radius(atoms):
    symbols = atoms.get_chemical_symbols()
    radii = [covalent_radii[atomic_numbers[s]] for s in symbols]
    return max(radii) #The maximum radius is used to calculate the shift distance

#Generate a translation vector from manually entered integer multiples
def build_shift(atoms,get_int):

    from plotting import view_cleanup #Import here to avoid a circular module dependency
    
    shift = np.zeros(3) #Initialise the shift vector
    d = 2*max_radius(atoms) #Calculate the maximum covalent diameter to use as the shift unit

    #Display the original structure before requesting a shift
    print("\nPreviewing structure.")
    view_cleanup(atoms)

    #Display the calculated shift distance
    print(f"\nManual shift using the maximum radius (converted to diameter) = {d:.3f} Å.")

    #Request integer multiples of the diameter for the x and y directions
    #Negative values shift left/down; positive values shift right/up
    nx = get_int("Shift in x (multiples of diameter, N.B. negative = left, positive = right): ")
    ny = get_int("Shift in y (multiples of diameter, N.B. negative = down, positive = up): ")

    #Convert the requested multiples into Cartesian displacement values
    shift[0] = nx*d
    shift[1] = ny*d

    return shift

#Apply a translation to an atomic structure without modifying the original
def apply_shift(atoms, shift):

    #Work on a copy to preserve the original atomic structure
    atoms_translate = atoms.copy()

    #Apply the translation and wrap atoms back into the unit cell
    atoms_translate.translate(shift)
    atoms_translate.wrap()

    return atoms_translate