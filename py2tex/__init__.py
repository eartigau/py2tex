"""
py2tex
======

Store Python-derived quantities in per-project YAML files and export them
as LaTeX ``\\newcommand`` macros.

Typical workflow
----------------

.. code-block:: python

    import py2tex

    # Add quantities from anywhere in your pipeline
    py2tex.add('metal_host',  0.12,        0.15,         'dex',          'my_paper')
    py2tex.add('teff',        5780,         50,           'K',            'my_paper')
    py2tex.add('log_g',       4.43,        [0.04, 0.06], r'cm~s$^{-2}$', 'my_paper')
    py2tex.add('distance',    142.3,        3.1,          'pc',           'my_paper')

    # Generate the .tex file
    py2tex.report('my_paper')          # writes  my_paper_quantities.tex

In your LaTeX document::

    \\input{my_paper_quantities.tex}

    % Then simply use:
    The host metallicity is \\metalHost{} and the effective
    temperature is \\teff{}.

"""

from .core import add, report, list_quantities, remove

__all__ = ["add", "report", "list_quantities", "remove"]
__version__ = "0.1.0"
