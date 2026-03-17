# py2tex

Store Python-derived quantities in per-project YAML files and export them
as LaTeX `\newcommand` macros — keeping your manuscript numbers always in
sync with your analysis code.

## Installation

```bash
pip install -e .
```

## Quick start

```python
import py2tex

# Any script in your pipeline can add quantities
py2tex.add('metal_host', 0.12,   0.15,         'dex',           'white_dwarf_paper')
py2tex.add('teff',       5780,   50,            'K',             'white_dwarf_paper')
py2tex.add('log_g',      4.43,   [0.04, 0.06], r'cm~s$^{-2}$',  'white_dwarf_paper')
py2tex.add('distance',   142.3,  3.1,           'pc',            'white_dwarf_paper')

# Once all quantities are stored, generate the .tex file
py2tex.report('white_dwarf_paper')
```

Output:

```
[py2tex] 'metal_host' → \metalHost = $0.12\pm0.15$~dex  (project: 'white_dwarf_paper')
[py2tex] Report written to: /path/to/white_dwarf_paper_quantities.tex
         Add \input{...} to your LaTeX preamble.
         Available macros: \distance, \logG, \metalHost, \teff
```

In your LaTeX document:

```latex
\input{white_dwarf_paper_quantities.tex}

% Then simply write:
The host metallicity is \metalHost{} and the effective temperature is \teff{}.
```

## API

### `py2tex.add(designation, value, errors, units, project)`

| Parameter     | Type                         | Description                                      |
|---------------|------------------------------|--------------------------------------------------|
| `designation` | `str`                        | Unique key, e.g. `'metal_host'`                  |
| `value`       | `float`                      | Central value                                    |
| `errors`      | `float` or `[float, float]`  | Symmetric error **or** `[error_minus, error_plus]` for asymmetric |
| `units`       | `str`                        | Units label; LaTeX is fine, e.g. `r'M_\odot'`   |
| `project`     | `str`                        | Project name — determines which YAML is used     |

### `py2tex.report(project, output_path=None)`

Generates `<project>_quantities.tex` (or the path you specify) containing
one `\newcommand` per stored quantity.

### `py2tex.list_quantities(project)`

Print a table of everything stored for a project.

### `py2tex.remove(designation, project)`

Delete a quantity from the YAML store.

## Naming convention

Designations are converted to camelCase LaTeX macro names
(LaTeX control sequences can only contain letters):

| Designation            | Macro           |
|------------------------|-----------------|
| `metal_host`           | `\metalHost`    |
| `log_g`                | `\logG`         |
| `teff`                 | `\teff`         |
| `white_dwarf_mass`     | `\whiteDwarfMass` |

## Error formatting rules

| First significant digit of error | Sig figs kept | Example            |
|-----------------------------------|---------------|--------------------|
| 1, 2, or 3                        | 2             | 0.023 → 0.023      |
| 4–9                               | 1             | 0.67  → 0.7        |

The **value** is always rounded to the same decimal position as the
(rounded) error.

### Examples

| `value`  | `error`   | Displayed as       |
|----------|-----------|--------------------|
| 0.12     | 0.15      | $0.12\pm0.15$      |
| 5.32154  | 0.023141  | $5.322\pm0.023$    |
| 142.3    | 3.1       | $142\pm3$          |
| 1234.5   | 253       | $1230\pm250$       |
| 0.12     | [0.10,0.15]| $0.12^{+0.15}_{-0.10}$ |

## Storage

Quantities are stored in `~/.py2tex/<project>.yaml`.  
You can inspect or hand-edit these files at any time.
