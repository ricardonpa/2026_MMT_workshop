#!/usr/bin/env python3
"""
interface_builder.py

Example:
  python3 interface_builder.py POSCAR_A POSCAR_B \
    max_index=1 min_slabA_thickness_A=5.0 min_slabB_thickness_A=5.0 max_interface_area_A2=50
"""

import os
import sys
import argparse
import numpy as np

from pymatgen.core import Structure
from pymatgen.core.surface import generate_all_slabs
from pymatgen.analysis.interfaces.coherent_interfaces import CoherentInterfaceBuilder
from pymatgen.analysis.interfaces.zsl import ZSLGenerator
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.io.vasp import Poscar


def parse_kv_overrides(kv_list):
    """
    Parse CLI tokens like ["max_index=1", "min_slabA_thickness_A=5.0", ...]
    into a dict with proper types for a small set of supported keys.
    """
    supported = {
        "max_index": int,
        "min_slabA_thickness_A": float,
        "min_slabB_thickness_A": float,
        "max_interface_area_A2": float,
        "max_length_tol": float,
    }

    overrides = {}
    for token in kv_list:
        if "=" not in token:
            raise ValueError(f"Bad argument '{token}'. Expected key=value.")
        k, v = token.split("=", 1)
        k = k.strip()
        v = v.strip()

        if k not in supported:
            raise ValueError(
                f"Unsupported key '{k}'. Supported keys are: {', '.join(supported.keys())}"
            )

        try:
            overrides[k] = supported[k](v)
        except Exception:
            raise ValueError(f"Could not convert '{k}={v}' to {supported[k].__name__}.")

    return overrides


def surface_area_ab(structure) -> float:
    """Robust in-plane area (|a x b|), works for non-90° gamma."""
    a_vec = structure.lattice.matrix[0]
    b_vec = structure.lattice.matrix[1]
    return float(np.linalg.norm(np.cross(a_vec, b_vec)))


def make_builder(slabA_bulk, slabB_bulk, slabA_hkl, slabB_hkl, zslgen):
    """
    Version-safe CoherentInterfaceBuilder construction.
    Some pymatgen versions accept filter_out_sym_slabs; others don't.
    """
    base_kwargs = dict(
        substrate_structure=slabA_bulk,
        film_structure=slabB_bulk,
        substrate_miller=slabA_hkl,
        film_miller=slabB_hkl,
        zslgen=zslgen,
    )
    try:
        return CoherentInterfaceBuilder(**base_kwargs, filter_out_sym_slabs=False)
    except TypeError:
        return CoherentInterfaceBuilder(**base_kwargs)


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]

    parser = argparse.ArgumentParser(
        prog="interface_builder.py",
        description="Generate coherent heterojunctions between two POSCARs (slabA + slabB).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("poscar_slabA", help="POSCAR/CONTCAR for slabA bulk structure")
    parser.add_argument("poscar_slabB", help="POSCAR/CONTCAR for slabB bulk structure")
    parser.add_argument(
        "kv",
        nargs="*",
        help="Optional overrides as key=value. Supported: max_index, min_slabA_thickness_A, "
             "min_slabB_thickness_A, max_interface_area_A2",
    )

    args = parser.parse_args(argv)
    overrides = parse_kv_overrides(args.kv)

    # CLI Arguments
    max_index = overrides.get("max_index", 1)
    min_slabA_thickness_A = overrides.get("min_slabA_thickness_A", 5.0)
    min_slabB_thickness_A = overrides.get("min_slabB_thickness_A", 5.0)
    max_interface_area_A2 = overrides.get("max_interface_area_A2", 50.0)
    max_length_tol = overrides.get("max_length_tol", 0.05)

    # Other custom parameters
    gap_junction = 1.75
    gap_vacuum = 1.75
    max_interfaces_to_write = 100

    # ZSL generator setup
    zsl_max_area_A2 = max_interface_area_A2 * 1.25
    zsl_kwargs = dict(
        max_area=zsl_max_area_A2,
        max_length_tol=max_length_tol,
        max_angle_tol=0.05,
    )
    
    zslgen = ZSLGenerator(**zsl_kwargs)

    print("Starting heterojunction screening...")
    print(f"slabA: {args.poscar_slabA}")
    print(f"slabB: {args.poscar_slabB}")
    print(f"max_index={max_index}")
    print(f"min_slabA_thickness_A={min_slabA_thickness_A}")
    print(f"min_slabB_thickness_A={min_slabB_thickness_A}")
    print(f"max_interface_area_A2={max_interface_area_A2}")
    print(f"ZSL max_area={zsl_max_area_A2:.2f} Å²")
    print(f"ZSL max_length_tol={max_length_tol:.3f}")

    slabA_bulk = Structure.from_file(args.poscar_slabA)
    slabB_bulk = Structure.from_file(args.poscar_slabB)

    # Enumerate orientations (no symmetry reduction)
    print("\nGenerating slabA orientations...")
    slabA_slabs = generate_all_slabs(
        slabA_bulk,
        max_index=max_index,
        min_slab_size=min_slabA_thickness_A,
        min_vacuum_size=0.0,
        symmetrize=False,
    )
    print("Generating slabB orientations...")
    slabB_slabs = generate_all_slabs(
        slabB_bulk,
        max_index=max_index,
        min_slab_size=min_slabB_thickness_A,
        min_vacuum_size=0.0,
        symmetrize=False,
    )

    slabA_millers = sorted({s.miller_index for s in slabA_slabs})
    slabB_millers = sorted({s.miller_index for s in slabB_slabs})

    print(f"\nFound {len(slabA_millers)} unique slabA orientations")
    print(f"Found {len(slabB_millers)} unique slabB orientations")

    # Build interfaces
    print("\nBuilding heterojunctions...")
    all_interfaces = []
    total_pairs_tested = 0

    for i, slabA_hkl in enumerate(slabA_millers, start=1):
        for j, slabB_hkl in enumerate(slabB_millers, start=1):
            total_pairs_tested += 1
            print(f"\nProgress: {i}/{len(slabA_millers)} × {j}/{len(slabB_millers)}")
            print(f"Testing: slabA {slabA_hkl}, slabB {slabB_hkl}")

            try:
                builder = make_builder(slabA_bulk, slabB_bulk, slabA_hkl, slabB_hkl, zslgen)

                if not getattr(builder, "terminations", None):
                    print("No terminations found.")
                    continue

                for term in builder.terminations:
                    # Enforce independent thicknesses in Å by using in_layers=False
                    interfaces = builder.get_interfaces(
                        termination=term,
                        gap=gap_junction,
                        vacuum_over_film=gap_vacuum,
                        film_thickness=min_slabB_thickness_A,
                        substrate_thickness=min_slabA_thickness_A,
                        in_layers=False,
                    )

                    for interface in interfaces:
                        area = surface_area_ab(interface)
                        if area <= max_interface_area_A2:
                            all_interfaces.append(
                                dict(
                                    slabA_miller=slabA_hkl,
                                    slabB_miller=slabB_hkl,
                                    termination=term,
                                    area=area,
                                    structure=interface,
                                )
                            )
                            print(f"Found interface: Area = {area:.2f} Å²")

            except Exception as e:
                print(f"Failed for (slabA={slabA_hkl}, slabB={slabB_hkl}): {e}")
                continue

    print(f"\nTotal interfaces found (pre-dedup): {len(all_interfaces)}")
    print(f"Total pairs tested: {total_pairs_tested}")

    # Filtering identical interfaces
    print("\nFiltering identical interfaces...")
    matcher = StructureMatcher(primitive_cell=False, scale=False, ltol=0.2, stol=0.3, angle_tol=5)

    structs = [d["structure"] for d in all_interfaces]
    groups = matcher.group_structures(structs)

    id_to_first_idx = {}
    for idx, s in enumerate(structs):
        id_to_first_idx.setdefault(id(s), idx)

    unique_interfaces = []
    for g in groups:
        rep = g[0]
        rep_idx = id_to_first_idx[id(rep)]
        unique_interfaces.append(all_interfaces[rep_idx])

    unique_interfaces.sort(key=lambda x: x["area"])
    print(f"Found {len(unique_interfaces)} unique interfaces below {max_interface_area_A2} Å²")

    # Write outputs
    os.makedirs("heterojunctions", exist_ok=True)
    for k, interface in enumerate(unique_interfaces[:max_interfaces_to_write], start=1):
        slabA_hkl = interface["slabA_miller"]
        slabB_hkl = interface["slabB_miller"]
        area = interface["area"]

        fname = (
            f"heterojunctions/interface_{k:03d}"
            f"_slabA{slabA_hkl}_slabB{slabB_hkl}"
            f"_A{area:.2f}.vasp"
        ).replace(" ", "")

        try:
            Poscar(interface["structure"]).write_file(fname)
            print(f"\nSaved {fname}")
            print(f"slabA Miller: {slabA_hkl}")
            print(f"slabB Miller: {slabB_hkl}")
            print(f"Termination: {interface['termination']}")
            print(f"Interface area: {area:.2f} Å²")
        except Exception as e:
            print(f"Failed to save {fname}: {e}")

    print("\nScreening complete!")


if __name__ == "__main__":
    main()
