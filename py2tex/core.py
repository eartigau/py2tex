"""
py2tex core — store Python-derived quantities in per-project YAML files
and export them as LaTeX \\newcommand macros.
"""

import math
from pathlib import Path
from datetime import datetime

import yaml

# Default storage location: ~/.py2tex/<project>.yaml
STORAGE_DIR = Path.home() / ".py2tex"


# ---------------------------------------------------------------------------
# YAML helpers
# ---------------------------------------------------------------------------

def _get_yaml_path(project: str) -> Path:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    return STORAGE_DIR / f"{project}.yaml"


def _load_project(project: str) -> dict:
    path = _get_yaml_path(project)
    if path.exists():
        with open(path, "r") as fh:
            return yaml.safe_load(fh) or {}
    return {}


def _save_project(project: str, data: dict) -> None:
    path = _get_yaml_path(project)
    with open(path, "w") as fh:
        yaml.dump(data, fh, default_flow_style=False, allow_unicode=True, sort_keys=True)


# ---------------------------------------------------------------------------
# Number-formatting helpers
# ---------------------------------------------------------------------------

def _first_significant_digit(x: float) -> int:
    """Return the first significant digit (1–9) of x."""
    if x == 0:
        return 0
    x = abs(x)
    exp = int(math.floor(math.log10(x)))
    return int(x / 10 ** exp)


def _round_to_sig(x: float, n: int) -> float:
    """Round x to n significant figures."""
    if x == 0:
        return 0.0
    exp = int(math.floor(math.log10(abs(x))))
    factor = 10 ** (n - 1 - exp)
    return round(x * factor) / factor


def _round_to_position(x: float, position: int) -> float:
    """
    Round x to the nearest 10^position.

    position < 0  →  decimal places (-position decimal places)
    position = 0  →  nearest integer
    position > 0  →  nearest tens / hundreds / ...
    """
    if position <= 0:
        return round(x, -position)
    factor = 10 ** position
    return float(round(x / factor) * factor)


def _err_formatting(err: float):
    """
    Determine rounding for a single error value.

    Rules
    -----
    - First significant digit is 1, 2, or 3  →  keep 2 sig figs
    - First significant digit is 4–9          →  keep 1 sig fig

    Returns
    -------
    (rounded_error, decimal_places, last_sig_position)
        last_sig_position < 0  means a decimal position
        last_sig_position ≥ 0  means integer/tens/... position
    """
    if err == 0:
        return 0.0, 0, 0
    err = abs(err)
    fd = _first_significant_digit(err)
    n_sig = 2 if fd in (1, 2, 3) else 1
    exp = int(math.floor(math.log10(err)))
    last_pos = exp - (n_sig - 1)        # position of least significant digit
    dp = max(0, -last_pos)              # decimal places needed for display
    rounded = _round_to_sig(err, n_sig)
    return rounded, dp, last_pos


def _fmt(x: float, dp: int) -> str:
    """Format x to dp decimal places."""
    return f"{x:.{dp}f}"


def _format_quantity(value: float, error_minus: float = None, error_plus: float = None):
    """
    Returns (fmt_value, fmt_err_minus, fmt_err_plus) as strings.
    fmt_err_* are None when no error is provided.
    """
    if error_minus is None:
        # No error: show 4 significant figures
        return f"{value:.4g}", None, None

    r_minus, dp_minus, pos_minus = _err_formatting(error_minus)
    r_plus,  dp_plus,  pos_plus  = _err_formatting(
        error_plus if error_plus is not None else error_minus
    )

    # Round value to the more precise of the two error positions
    value_pos = min(pos_minus, pos_plus)
    value_dp  = max(dp_minus,  dp_plus)
    r_value   = _round_to_position(value, value_pos)

    return _fmt(r_value, value_dp), _fmt(r_minus, dp_minus), _fmt(r_plus, dp_plus)


# ---------------------------------------------------------------------------
# LaTeX helpers
# ---------------------------------------------------------------------------

def _make_macro_name(designation: str) -> str:
    """
    Convert a snake_case / hyphenated designation to a valid camelCase
    LaTeX control sequence name (letters only).

    Examples
    --------
    'metal_host'           → 'metalHost'
    'log_g'                → 'logG'
    'white-dwarf-companion'→ 'whiteDwarfCompanion'
    'teff'                 → 'teff'
    """
    parts = designation.replace("-", "_").split("_")
    result = parts[0].lower()
    for part in parts[1:]:
        if part:
            result += part[0].upper() + part[1:].lower()
    # Strip anything that isn't a letter (LaTeX macro names are letters only)
    return "".join(c for c in result if c.isalpha()) or "quantity"


def _compact_error_int(rounded_err: float, last_pos: int) -> int:
    """Return the error as an integer at *last_pos* (the parenthetical digit string)."""
    return round(rounded_err / (10 ** last_pos))


def _build_latex_value(value: float, error_minus: float, error_plus: float, units: str) -> str:
    """Produce the LaTeX math string + unit for a quantity."""
    unit_str = f"~{units}" if units else ""

    if error_minus is None:
        fmt_v, _, _ = _format_quantity(value)
        return f"${fmt_v}${unit_str}"

    r_minus, dp_minus, pos_minus = _err_formatting(error_minus)
    ep = error_plus if error_plus is not None else error_minus
    r_plus,  dp_plus,  pos_plus  = _err_formatting(ep)

    value_pos = min(pos_minus, pos_plus)
    value_dp  = max(dp_minus,  dp_plus)
    r_value   = _round_to_position(value, value_pos)
    fmt_v     = _fmt(r_value, value_dp)

    # Compact parenthetical notation when error starts at or after 5th decimal
    if value_dp >= 5:
        em_int = _compact_error_int(r_minus, pos_minus)
        ep_int = _compact_error_int(r_plus,  pos_plus)
        if em_int == ep_int and pos_minus == pos_plus:
            math_body = rf"{fmt_v}({em_int})"
        else:
            math_body = rf"{fmt_v}(+{ep_int}-{em_int})"
    else:
        fmt_em = _fmt(r_minus, dp_minus)
        fmt_ep = _fmt(r_plus,  dp_plus)
        if fmt_em == fmt_ep:
            math_body = rf"{fmt_v}\pm{fmt_em}"
        else:
            math_body = rf"{fmt_v}^{{+{fmt_ep}}}_{{-{fmt_em}}}"

    return f"${math_body}${unit_str}"


def _build_entry(designation: str, entry: dict):
    """Return (macro_name, latex_value_string) for one YAML entry."""
    value     = entry["value"]
    units     = entry.get("units", "")
    err_minus = entry.get("error_minus")
    err_plus  = entry.get("error_plus")
    macro     = _make_macro_name(designation)
    latex_val = _build_latex_value(value, err_minus, err_plus, units)
    return macro, latex_val


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add(designation: str, value: float, errors=None, units: str = "", project: str = "default") -> None:
    """
    Add a named quantity to the per-project YAML store.

    Parameters
    ----------
    designation : str
        Unique key for this quantity (e.g. ``'metal_host'``).
    value : float
        Central value.
    errors : float | list[float] | None
        * Single float → symmetric error.
        * ``[error_minus, error_plus]`` → asymmetric errors.
        * ``None`` → store value only (no error).
    units : str
        Units label; may contain LaTeX (e.g. ``r'M_\\odot'``).
    project : str
        Project name — determines which YAML file is used
        (``~/.py2tex/<project>.yaml``).

    Examples
    --------
    >>> import py2tex
    >>> py2tex.add('metal_host', 0.12, 0.15, 'dex', 'white_dwarf_paper')
    >>> py2tex.add('v_rot', 3.4, [0.3, 0.5], r'km~s$^{-1}$', 'white_dwarf_paper')
    """
    # Parse errors argument
    if errors is None:
        err_minus = err_plus = None
    elif isinstance(errors, (list, tuple)):
        if len(errors) == 2:
            err_minus, err_plus = float(errors[0]), float(errors[1])
        elif len(errors) == 1:
            err_minus = err_plus = float(errors[0])
        else:
            raise ValueError("errors must be a single value or [error_minus, error_plus]")
    else:
        err_minus = err_plus = float(errors)

    data  = _load_project(project)
    entry = {"value": float(value), "units": units}
    if err_minus is not None:
        entry["error_minus"] = err_minus
        entry["error_plus"]  = err_plus

    data[designation] = entry
    _save_project(project, data)

    macro, latex_val = _build_entry(designation, entry)
    print(f"[py2tex] '{designation}' → \\{macro} = {latex_val}  (project: '{project}')")


def report(project: str, output_path: str = None) -> str:
    """
    Generate a LaTeX ``.tex`` file of ``\\newcommand`` definitions for every
    quantity stored under *project*.

    In your LaTeX document add::

        \\input{<output_path>}

    and then use the macros (e.g. ``\\metalHost``) anywhere in the text.

    Parameters
    ----------
    project : str
        Project name (must match the name used in :func:`add`).
    output_path : str | None
        Destination file.  Defaults to ``<project>_quantities.tex`` in the
        current working directory.

    Returns
    -------
    str
        Absolute path of the written file.
    """
    data = _load_project(project)
    if not data:
        print(f"[py2tex] No data found for project '{project}'")
        return None

    if output_path is None:
        output_path = f"{project}_quantities.tex"

    lines = [
        f"% py2tex — quantities for project: {project}",
        f"% Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "%",
        "% designation                  macro              value",
        "% " + "-" * 62,
    ]

    macros_seen = []
    for designation in sorted(data):
        entry  = data[designation]
        macro, latex_val = _build_entry(designation, entry)
        macros_seen.append(macro)
        lines.append(f"% {designation:<30} \\{macro}")
    lines.append("%")

    for designation in sorted(data):
        entry  = data[designation]
        macro, latex_val = _build_entry(designation, entry)
        lines.append(f"% {designation}")
        lines.append(f"\\newcommand{{\\{macro}}}{{{latex_val}}}")
        lines.append("")

    tex_content = "\n".join(lines)

    output_path = str(Path(output_path).resolve())
    with open(output_path, "w") as fh:
        fh.write(tex_content)

    print(f"[py2tex] Report written to: {output_path}")
    print(f"         Add \\input{{{output_path}}} to your LaTeX preamble.")
    print(f"         Available macros: {', '.join('\\' + m for m in macros_seen)}")
    return output_path


def list_quantities(project: str) -> None:
    """Print a formatted table of all quantities stored for *project*."""
    data = _load_project(project)
    if not data:
        print(f"[py2tex] No data found for project '{project}'")
        return

    print(f"\n[py2tex] Quantities for project '{project}':")
    print(f"  {'Designation':<28} {'Macro':<26} Formatted value")
    print("  " + "-" * 72)
    for designation in sorted(data):
        entry  = data[designation]
        macro, latex_val = _build_entry(designation, entry)
        print(f"  {designation:<28} \\{macro:<25} {latex_val}")
    print()


def remove(designation: str, project: str = "default") -> None:
    """Remove a quantity from the per-project YAML store."""
    data = _load_project(project)
    if designation not in data:
        print(f"[py2tex] '{designation}' not found in project '{project}'")
        return
    del data[designation]
    _save_project(project, data)
    print(f"[py2tex] Removed '{designation}' from project '{project}'")
