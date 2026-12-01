#Arrange NEB images horizontally or vertically in Matplotlib figures

import matplotlib.pyplot as plt #Plot adsorption surfaces
import numpy as np #Mathematical calculations

#Create a figure and axes using the selected layout
def create_axes(layout, n_rot, n_structures):
    if n_rot == 0 or n_structures == 0:
        raise ValueError("Cannot create plots: no rotations or structures were provided.")

    if layout == "horizontal":
        fig, axes = plt.subplots(n_rot, n_structures, figsize=(6*n_structures, 6*n_rot), squeeze=False)
        return fig, axes

    elif layout == "vertical":
        fig, axes = plt.subplots(n_structures, n_rot, figsize=(6*n_rot, 6*n_structures), squeeze=False)
        return fig, axes

    else:
        raise ValueError(f"Unknown layout: {layout}.")

#Iterate over all Matplotlib axes, regardless of their container type
def iter_axes(axes): #generator function
    if isinstance(axes, dict): #Iterate through the dictionary values
        for v in axes.values():
            if isinstance(v, list):
                for ax in v:
                    yield ax
            else:
                yield v
    else:
        for ax in np.ravel(axes):
            yield ax #Flatten the axes array to allow consistent iteration