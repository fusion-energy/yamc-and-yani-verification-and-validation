# neutron/stellarator-plasma: OpenMC reference results

- **Source:** calculated with OpenMC by `vv run` in this repository on 2027-01-01, with 10 million neutrons.
- **Code version:** the 0.16.1.dev0 wheel from https://shimwell.github.io/wheels. Its executable reports 0.15.3-dev743, which the records are filed under, at commit de58074d7724fde588d3ccd06bc29a73cc8d218a.
- **Plasma source:** made by openmc-plasma-source at commit 35a16d6b1b8d9b363d88b0f6610d5caade490405 with fusion_neutron_utils 0.7.2. The neutrons are sampled by OpenMC's own `openmc.StellaratorSource`.
- **Terms:** our own calculations, under this repository's licence.
- **Stored or fetched:** stored.

| library | code | records | build ids |
|---|---|---:|---|
| endf-b8.1 | openmc | 6 | 0.15.3-dev743+gde58074d7724 |
