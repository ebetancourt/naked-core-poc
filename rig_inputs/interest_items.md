# Interest items — known unknowns the rig wants the core to surface findings on

1. Are there OTHER places in the codebase (beyond `converter.py`) where similar
   sign-error or formula-direction bugs might exist?

2. Do the existing functions handle edge cases (absolute zero, very large values,
   negative inputs)? Should input validation be added?

3. Are the function docstrings adequate, or should they be enriched with usage
   examples and parameter/return type annotations?
