#Structure consistency and validation checks

from collections import Counter
from ase.io import read
from ase.data import chemical_symbols
import numpy as np

#Check that two atomic structures have equivalent unit cells
def check_cell_compatibility(atoms, reference_atoms, tolerance=1e-5):

    #Obtain the cell matrices for both structures
    cell = atoms.get_cell().array
    reference_cell = reference_atoms.get_cell().array

    #Check that the cell dimensions and orientations match within the specified tolerance
    if not np.allclose(cell, reference_cell, atol=tolerance, rtol=0):
        raise ValueError("Cell mismatch: the structures have incompatible cell dimensions or orientation.")

#Check that all NEB images have consistent atom counts and element ordering
def check_consistency(item):

    #Collect the NEB structure file paths
    neb_structures = item["neb_structures"]

    if not neb_structures:
        raise ValueError(f"No NEB structures found for {item['transition']}.")

    #Sort the image numbers and use the first image as the reference
    image_numbers = sorted(neb_structures)
    reference_number = image_numbers[0]
    reference_atoms = read(neb_structures[reference_number])

    #Compare every subsequent image with the reference structure
    for image_number in image_numbers[1:]:
        atoms = read(neb_structures[image_number])

        #Check that all images contain the same number of atoms
        if len(atoms) != len(reference_atoms):
            raise ValueError(f"Atom count mismatch in {item['transition']}: image {reference_number}={len(reference_atoms)}, image {image_number}={len(atoms)}.")

        #Check that atoms appear in the same element order in every image
        for i, (a_reference, a_current) in enumerate(zip(reference_atoms, atoms)):
            if a_reference.symbol != a_current.symbol:
                raise ValueError(f"Element mismatch at index {i} in {item['transition']}: image {reference_number}={a_reference.symbol}, image {image_number}={a_current.symbol}.")

#Validate the reference structure against the selected NEB structure
def check_reference_structure(atoms,reference_atoms,reference_symbols):

    #Check that at least one valid chemical element has been specified
    if reference_symbols is None or len(reference_symbols) == 0:
        raise ValueError("Reference symbols must contain at least one element symbol.")
    
    for symbol in reference_symbols:
        if symbol not in chemical_symbols[1:]:
            raise ValueError(f"Invalid chemical element symbol: '{symbol}'.")

    #Check that the cells between the images and the reference structure are equivalent
    check_cell_compatibility(atoms, reference_atoms)     

    #Count the atoms of each element in both structures
    reference_counts = Counter(reference_atoms.get_chemical_symbols())
    atoms_counts = Counter(atoms.get_chemical_symbols())

    #Check that each requested reference element exists in the reference structure
    for symbol in reference_symbols: #Provide data about the missing elements

        if reference_counts[symbol] == 0:
            raise ValueError(f"Reference structure does not contain the requested element '{symbol}'.")

        #Check that the NEB structure contains the same number of each requested reference element
        if atoms_counts[symbol] != reference_counts[symbol]:
            raise ValueError(
                f"Reference atom count mismatch for '{symbol}': reference contains {reference_counts[symbol]} atoms, but the NEB structure contains {atoms_counts[symbol]}.")