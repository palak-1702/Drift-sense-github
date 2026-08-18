# DRAM / FinFET Structural Notes

Plain-language reference for the team (VLSI Engineer 1), translating the
literature in `citations.md` into concrete parameters used by
`dataset_generator/`.

## DRAM cell arrays

A DRAM array stores each bit in a capacitor + access-transistor pair. Laid
out top-down, this becomes a regular grid:

- **Word lines** run horizontally, connecting the gates of the access
  transistors in a row.
- **Bit lines** run vertically, connecting the drains of the access
  transistors in a column.
- **Contact/via dots** appear at (nearly) every word-line x bit-line
  intersection, connecting the transistor to its storage capacitor or to
  the bit line.

The spacing between neighbouring lines ("pitch") is conventionally
expressed as a multiple of the minimum lithographic feature size, F — real
arrays use pitches like 2F (word line) and 4F or 3F (bit line), depending on
the specific folded/open-bitline architecture (citations [1]-[3]). Our
generator (`layouts_dram.py`) does not target a specific, real process
node's exact F value (that would require proprietary data, which the FAQ
explicitly disallows); instead it uses a single tunable `pitch` parameter
in pixels (default range 55-95 px, i.e. "nm" at native resolution) that
reproduces the *qualitative* structure — perpendicular line grid with a via
at every crossing — described in the public patent literature.

## FinFET arrays

A FinFET replaces the flat MOSFET channel with a thin vertical "fin" of
silicon, gated on 2-3 sides for better electrostatic control. Top-down, a
FinFET array looks like:

- **Parallel fins** — a dense set of thin vertical lines, evenly spaced at
  the "fin pitch."
- **Gate bar(s)** — one or two horizontal bars crossing all the fins,
  representing the gate electrode wrapping over them.

Fin pitch is repeatedly identified in the literature as a first-order
density and parasitic-capacitance driver (citation [4]): tighter pitch
means more fins per unit area but higher parasitic coupling. Reported SEM
fin widths are on the order of ~10 nm at advanced nodes with high aspect
ratio (citation [5]). Our generator (`layouts_finfet.py`) uses a tunable
`fin_pitch` (default 30-55 px) with `fin_width` set to 20-30% of the pitch,
matching the qualitative "thin fin, wider gap" appearance in real top-down
FinFET SEM images, and 1-2 gate bars per the FAQ's own sample-prompt
description.

## SEM imaging characteristics

Unlike an optical camera, an SEM forms its image by scanning a focused
electron beam across the sample and counting secondary/backscattered
electrons at each scan position. Two consequences matter for our generator:

1. **Noise is fundamentally different from a photo's.** It is dominated by
   the discrete, random *arrival* of electrons — a Poisson process whose
   variance scales with the local signal level — not a fixed-variance
   Gaussian process (citations [7]-[9]). See `sem_noise_notes.md` for the
   full noise-model writeup.
2. **Edges look brighter.** More secondary electrons escape near a
   topographic edge or corner than from a flat surface, producing the
   characteristic "edge brightening" or "edge effect" seen in real SEM
   images (citation [10]).

## Why arrays are not perfectly periodic in practice

Every DRAM patent cited above (citations [1]-[3]) describes a *finite*
array with well-defined edges, redundancy/repair rows or columns, and
sense-amp / word-driver structures at the array boundary — not a literally
infinite repeating tile. Real inspection targets also commonly include
alignment marks and occasional process-induced local defects. This matters
directly for our localization problem: a *perfectly* infinite periodic
pattern is translation-ambiguous by construction (every pitch-aligned crop
is identical), which would make the localization task genuinely impossible
to solve from image content alone, no matter how good the algorithm is.

Our generator therefore includes sparse, structurally-motivated "landmark"
features (`generate.py::_add_landmarks`) standing in for these real,
non-periodic anchors — while still allowing a landmark-free, fully periodic
test case (`edge_case="high_periodicity"`) to be generated on purpose, to
honestly demonstrate what happens when that real-world disambiguating
information genuinely isn't present in the captured frame (see
`evaluation/results/failure_case.md`).
