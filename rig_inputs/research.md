# Domain research (rig-side investigation completed before invoking the core)

## Reference: temperature conversion formulas
- F → C: `(F - 32) * 5/9`
- C → F: `C * 9/5 + 32`

Note the **sign** on the additive constant: subtracted when going F → C,
added when going C → F. Off-by-sign errors here are the most common bug.

## Similar patterns in this codebase
This file is currently the only conversion code. No prior patterns to draw on.

## Known-good test references
The test cases use standard reference points: freezing (0°C / 32°F),
boiling (100°C / 212°F). Roundtrip should be lossless within float epsilon.
