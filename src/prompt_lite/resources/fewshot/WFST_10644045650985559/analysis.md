# WFST_10644045650985559 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_10644045650985559 |
| Gaia Sep | 0.180 arcsec |
| WISE W1/W2/W1-W2 | 16.171 / 15.372 / 0.799 |
| Label | TDE |
| MJD range | 60788.7 to 61138.8 (span = 350 d) |
| Total points | 55 (g: 31, r: 16, u: 8) |
| Peak flux | 10.0 uJy (g-band, day 88.9) |
| Rise time | 89 d |
| Decline rate | -0.026 uJy/d |
| Cadence | ~6.4 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.151 uJy/d | slow |
| Decline | -0.026 uJy/d | steep |

### 2.2 Color (g minus r)

| Phase | N pairs | g-r (uJy) | sigma | Trend |
|-------|:-------:|:---------:|:-----:|:-----:|
| Early (0-30 pct) | 23 | +1.987 | 2.670 | Red |
| Mid (30-70 pct) | 0 | -- | -- | -- |
| Late (70-100 pct) | 32 | +0.671 | 0.915 | Red |
| **Evolution** | -- | delta = -1.316 | -- | **Red to Blue (TDE-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (uJy) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:-----:|
| 10% | 3 | 0/3/0 | +0.337 | +7.997 +/- 0.588 | fall |
| 20% | 13 | 7/4/2 | -0.368 | +1.094 +/- 0.784 | rise |
| 30% | 23 | 12/9/2 | -0.242 | +0.825 +/- 1.444 | rise |
| 40% | 23 | 12/9/2 | -0.242 | +0.825 +/- 1.444 | rise |
| 50% | 23 | 12/9/2 | -0.242 | +0.825 +/- 1.444 | rise |
| 70% | 23 | 12/9/2 | -0.242 | +0.825 +/- 1.444 | rise |
| 100% | 55 | 31/16/8 | +0.024 | -0.018 +/- 0.312 | plat |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | LOW | 3 pts in 10% window |
| Color (early) | HIGH | 23 g-r pairs, sigma=2.670 |
| Color (late) | HIGH | 32 pairs, sigma=0.915 |
| Decline | HIGH | 36 post-peak pts |

## Section 3: Predictive Features

| Signal | Value | TDE? | SN? |
|--------|-------|:----:|:---:|
| Rise time | 89 d | atypical | most SN slower |
| Red to Blue | delta = -1.316 | yes | no |
| No plateau | yes | yes | ok |
| g-dominated | yes | blue (TDE) | young SN too |

## Section 4: Raw Light Curve

> Flux in uJy. Day = MJD - 60788.7. Phase: -1=rising, +1=falling. g-r: positive=red.

| Num | Day | B | Flux | Err | Phase | g-r |
|-----|-----|---|:----:|:---:|:-----:|:---:|
| 1 | 0.0 | r | -3.4 | 0.40 | +0.238 | 7.4 |
| 2 | 5.0 | r | -3.9 | 0.52 | +0.238 | 7.8 |
| 3 | 8.9 | r | -4.8 | 0.70 | +0.536 | 8.8 |
| 4 | 37.0 | u | 5.2 | 0.69 | +0.091 | 0.0 |
| 5 | 53.0 | u | 4.6 | 0.59 | +0.091 | 0.0 |
| 6 | 55.9 | g | 4.0 | 0.47 | +0.639 | 0.3 |
| 7 | 57.0 | g | 3.6 | 0.48 | +0.639 | -0.1 |
| 8 | 58.0 | g | 3.1 | 0.42 | +0.890 | -0.6 |
| 9 | 61.0 | g | 4.4 | 0.52 | -0.796 | 0.7 |
| 10 | 63.0 | g | 3.5 | 0.54 | +0.805 | -0.2 |
| 11 | 63.9 | r | 3.7 | 0.47 | -0.374 | 1.5 |
| 12 | 64.0 | g | 5.2 | 0.40 | -1.000 | 1.5 |
| 13 | 67.0 | g | 5.8 | 0.54 | -0.473 | 2.1 |
| 14 | 80.9 | r | 7.6 | 0.76 | -0.527 | 1.0 |
| 15 | 81.9 | g | 8.7 | 0.68 | -0.453 | 3.1 |
| 16 | 82.9 | r | 5.5 | 0.59 | +0.991 | 3.6 |
| 17 | 82.9 | g | 9.1 | 0.50 | -0.838 | 3.6 |
| 18 | 87.9 | r | 6.8 | 0.61 | -0.562 | 1.1 |
| 19 | 87.9 | g | 7.9 | 0.66 | +0.563 | 1.1 |
| 20 | 88.9 | g | 10.0 | 0.66 | -1.000 | 2.4 |
| 21 | 88.9 | r | 7.7 | 0.83 | -0.978 | 2.4 |
| 22 | 91.9 | r | 8.8 | 0.91 | -0.738 | -0.9 |
| 23 | 91.9 | g | 7.9 | 0.92 | +0.944 | -0.9 |
| 24 | 258.2 | g | 7.1 | 1.09 | +0.013 | 2.5 |
| 25 | 259.2 | g | 5.8 | 0.95 | +0.997 | 1.2 |
| 26 | 262.3 | g | 7.1 | 0.87 | -0.802 | 2.6 |
| 27 | 263.3 | g | 6.7 | 0.64 | +0.765 | 2.2 |
| 28 | 266.2 | u | 5.7 | 0.74 | -0.013 | 0.0 |
| 29 | 266.2 | g | 4.9 | 0.49 | +0.910 | 0.4 |
| 30 | 266.3 | r | 4.6 | 0.61 | +0.061 | 0.4 |
| 31 | 272.3 | g | 5.1 | 0.57 | -0.077 | 0.8 |
| 32 | 273.2 | g | 4.9 | 0.45 | +0.624 | 0.5 |
| 33 | 273.3 | r | 4.4 | 0.61 | +0.076 | 0.5 |
| 34 | 278.2 | u | 7.3 | 0.96 | -0.319 | 0.0 |
| 35 | 278.2 | r | 4.4 | 0.64 | +0.004 | 1.3 |
| 36 | 279.2 | g | 5.7 | 0.70 | -0.339 | 1.3 |
| 37 | 281.2 | r | 4.0 | 0.61 | +0.259 | 1.6 |
| 38 | 292.2 | g | 4.0 | 0.62 | +0.309 | -0.8 |
| 39 | 294.2 | g | 5.5 | 0.43 | -0.945 | 0.7 |
| 40 | 295.1 | g | 4.1 | 0.45 | +0.998 | -0.7 |
| 41 | 295.2 | u | 4.8 | 0.65 | +0.355 | 0.0 |
| 42 | 301.1 | r | 4.8 | 0.50 | -0.097 | 0.2 |
| 43 | 301.2 | g | 5.0 | 0.41 | -0.357 | 0.2 |
| 44 | 302.1 | g | 4.8 | 0.36 | +0.555 | 1.6 |
| 45 | 302.2 | u | 5.3 | 0.58 | -0.190 | 0.0 |
| 46 | 302.2 | r | 3.2 | 0.47 | +0.999 | 1.6 |
| 47 | 304.1 | u | 4.3 | 0.56 | +0.878 | 0.0 |
| 48 | 304.2 | r | 3.2 | 0.42 | -0.066 | 1.9 |
| 49 | 305.2 | g | 5.1 | 0.42 | -0.249 | 1.9 |
| 50 | 307.2 | g | 2.9 | 0.47 | +0.992 | -0.4 |
| 51 | 320.1 | u | 5.8 | 0.82 | -0.238 | 0.0 |
| 52 | 330.2 | g | 2.8 | 0.43 | +0.011 | -0.5 |
| 53 | 334.1 | g | 3.7 | 0.41 | -0.552 | 0.5 |
| 54 | 335.1 | g | 3.1 | 0.34 | +0.931 | -0.2 |
| 55 | 350.0 | g | 3.3 | 0.46 | -0.031 | 0.0 |

## Section 5: Classification Protocol

### System Instruction
Classify this transient light curve as **TDE / SN / Others / AGN**.

### Knowledge Base
- **TDE:** fast rise (t^-5/3), red-to-blue color reversal, power-law decay, no late plateau
- **SN:** diverse rise times, Ni-56 decay tail. SLSNe: long plateaus. SN IIn: fast rise.
- **Key:** color reversal direction; plateau presence; decline power-law slope

### Evidence Weighting
1. Form hypothesis from Derived Features (Sections 2-3)
2. Verify against Raw Data (Section 4)
3. Agreement = HIGH confidence; conflict = explain and downgrade

### Output Format
Return ONLY valid JSON:
```
{"classification":{"label":"TDE","confidence":"medium","score":0.6},
"reasoning":{"summary":"...","feature_based":"...","raw_audit":"...",
"indicators":[{"name":"...","value":"...","weight":0.3,"direction":"TDE","note":"..."}]},
"quality":{"overall":"medium","flags":[]}}
```