# Atomic colour assignment

from ase.data.colors import jmol_colors
from ase.data import atomic_numbers, chemical_symbols
from matplotlib.colors import is_color_like

#Assign colours to atoms using custom colours or Jmol defaults
def get_atom_colors(atoms,element_colors=None):

    #Validate user-defined colours, if provided
    if element_colors is not None:

        #Check that each element symbol and its corresponding colour are valid
        for symbol, colour in element_colors.items():

            #Validate the chemical element symbol
            if symbol not in chemical_symbols[1:]:
                raise ValueError(f"Invalid chemical element symbol in element_colors: '{symbol}'.")

            #Validate the colour specification
            if not is_color_like(colour):
                raise ValueError(f"Invalid colour for element '{symbol}': {colour}.")

    #Initialise the colour dictionary
    colors = {}

    #Assign a colour to each atom
    for i, atom in enumerate(atoms):
        #Give user-defined colours priority
        if element_colors is not None and atom.symbol in element_colors:
            colors[i] = element_colors[atom.symbol]
        #Otherwise, use the default Jmol colour
        else:
            colors[i] = jmol_colors[atomic_numbers[atom.symbol]]

    #print(colors) #Print color list if desired
    
    return colors