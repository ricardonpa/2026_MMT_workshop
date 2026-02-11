from wulffpack import (SingleCrystal,
Decahedron,
Icosahedron)
from ase.build import bulk
from ase.io import read, write
import matplotlib.pyplot as plt


prim = read('CoNiP.vasp', format='vasp')

surface_energies = {(0, 0, 1): 1.888554220,
                    (1, 0, 0): 2.076560693,
                    (1, 0, 1): 1.902817889,
                    (1, 1, 0): 2.019988760,
                    (1, 1, 1): 1.646743578}

particle = SingleCrystal(surface_energies,
                         primitive_structure=prim,
                         natoms=5000)

colors = {(0, 0, 1): "#da3a12",
          (1, 0, 0): '#0053b5',
          (1, 0, 1): "#52d532",
          (1, 1, 0): "#ddd726",
          (1, 1, 1): "#9538db"}

# This will now create an interactive plot
particle.view(colors=colors)