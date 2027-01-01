"""Write the reference that yamc's bundled materials are tested against.

The density and the atoms per volume of every bundled material, as OpenMC makes
them with the Python package neutronics_material_maker. The Rust crate that yamc
uses has the same data files, but works out the densities and the isotopes in
other code, with yamc's own abundances and atomic masses.

    python runners/material_reference.py <yamc-and-yani>/crates/yamc-materials/tests/collections_reference.txt

It needs openmc and the neutronics_material_maker release of the version in the
Cargo.lock of yamc-and-yani. Only run it when a material is meant to change, and
check that nothing else did.
"""

from __future__ import annotations

import argparse
import os
import re
import warnings
from collections import defaultdict
from pathlib import Path

os.environ.pop("OPENMC_CROSS_SECTIONS", None)  # it limits the isotopes that are used

import neutronics_material_maker as nmm
from openmc.data import NATURAL_ABUNDANCE

HEADER = """\
# What every bundled material is made of, to test the collections against.
#
# Made with OpenMC and the Python package neutronics_material_maker, by
# runners/material_reference.py of yamc-and-yani-verification-and-validation.
# None of it comes from yamc.
#
# [abundance]    element|isotope atom-fraction ...
# [collection]   name|conditions|density in g/cm3|element or isotope atoms/barn-cm ...
#
# The conditions are the temperature in K, the pressure in Pa and the atom percent
# of Li6, if the material is not at its default.
"""


def element_of(nuclide: str) -> str:
    return re.match("[A-Z][a-z]*", nuclide)[0]


def conditions(entry: dict) -> list[dict]:
    """The conditions to test a material at: the default if it has one, and more
    if its density depends on them"""
    density = entry.get("density")
    calculated = density if isinstance(density, dict) else {}
    cases = [{}]
    if "linear" in calculated:
        fit = calculated["linear"]
        low, high = fit["min_temperature"], fit["max_temperature"]
        cases = [{"temperature": round(low + part * (high - low), 2)} for part in (0.1, 0.9)]
    elif "equation_of_state" in calculated:
        cases = [
            {"temperature": temperature, "pressure": pressure}
            for temperature, pressure in [(293.15, 1e5), (573.15, 8e6), (600.0, 15.5e6)]
        ]
    if "default" in calculated:
        cases.insert(0, {})
    if entry.get("enrichment_target") == "Li6":
        cases.append({**cases[-1], "enrichment": 60.0})
    return cases


def line(name: str, library: str, case: dict, elements: set) -> str:
    """One material, with the isotopes of a natural element added up"""
    given = nmm.AvailableMaterials(library)[name].get("isotopes", {})
    enriched = {"enrichment_target": "Li6", "enrichment_type": "ao"} if "enrichment" in case else {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        material = nmm.Material.from_library(name, library, **case, **enriched).openmc_material
    atoms = defaultdict(float)
    for nuclide, density in material.get_nuclide_atom_densities().items():
        single = nuclide in given or (enriched and element_of(nuclide) == "Li")
        atoms[nuclide if single else element_of(nuclide)] += density
    elements.update(k for k in atoms if k.isalpha())
    composition = " ".join(f"{k} {v:.6g}" for k, v in atoms.items())
    values = " ".join(f"{k} {v:g}" for k, v in case.items())
    return f"{name}|{values}|{material.get_mass_density():.6g}|{composition}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("out", type=Path, help="the file to write")
    out = parser.parse_args().out
    elements: set[str] = set()
    text = []
    for library in ("nmm", "pnnl"):
        text.append(f"[{library}]")
        for name, entry in nmm.AvailableMaterials(library).items():
            text += [line(name, library, case, elements) for case in conditions(entry)]
    abundance = defaultdict(list)
    for nuclide, fraction in NATURAL_ABUNDANCE.items():
        if element_of(nuclide) in elements:
            abundance[element_of(nuclide)].append(f"{nuclide} {fraction:.8g}")
    natural = [f"{k}|{' '.join(v)}" for k, v in sorted(abundance.items())]
    text = ["[abundance]", *natural, *text]
    out.write_text(HEADER + "\n".join(text) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
