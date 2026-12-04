# WFST_21081982263886345 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_21081982263886345 |
| Label | unknown |
| MJD range | 61063.5 to 61094.5 (span = 31 d) |
| Total points | 39 (g: 19, r: 20, u: 0) |
| Peak flux | 103.2 uJy (g-band, day 16.0) |
| Rise time | 16 d |
| Decline rate | -3.512 uJy/d |
| Cadence | ~0.8 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +6.19 uJy/d | fast |
| Decline | -3.512 uJy/d | steep |

### 2.2 Color (g minus r)

| Phase | N pairs | g-r (uJy) | sigma | Trend |
|-------|:-------:|:---------:|:-----:|:-----:|
| Early (0-30 pct) | 15 | +5.8 | 6.5 | Red |
| Mid (30-70 pct) | 16 | +13.4 | 5.4 | Red |
| Late (70-100 pct) | 8 | -0.0 | 3.7 | Blue |
| **Evolution** | -- | delta = -5.8 | -- | **Red to Blue (TDE-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (uJy) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:-----:|
| 10% | 5 | 3/2/0 | -0.667 | -1.7 +/- 1.9 | rise |
| 20% | 9 | 5/4/0 | -0.851 | +3.3 +/- 3.1 | rise |
| 30% | 15 | 8/7/0 | -0.594 | +12.8 +/- 1.0 | rise |
| 40% | 20 | 10/10/0 | -0.829 | +13.5 +/- 3.2 | rise |
| 50% | 25 | 12/13/0 | -0.616 | +14.0 +/- 2.4 | rise |
| 70% | 31 | 15/16/0 | +0.228 | +9.7 +/- 4.4 | fall |
| 100% | 39 | 19/20/0 | +0.425 | -0.7 +/- 4.0 | fall |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | MEDIUM | 5 pts in 10% window |
| Color (early) | HIGH | 15 g-r pairs, sigma=6.5 |
| Color (late) | HIGH | 8 pairs, sigma=3.7 |
| Decline | HIGH | 14 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 61063.5. Phase: -1=rising, +1=falling. g-r: positive=red.

| Num | Day | B | Flux | Err | Phase | g-r |
|-----|-----|---|:----:|:---:|:-----:|:---:|
| 1 | 0.0 | g | 4.2 | 0.60 | -0.503 | -5.4 |
| 2 | 2.0 | r | 9.6 | 1.01 | -0.806 | -0.2 |
| 3 | 2.0 | g | 9.5 | 0.72 | -0.503 | -0.2 |
| 4 | 3.0 | g | 13.7 | 1.21 | -0.717 | -1.3 |
| 5 | 3.0 | r | 15.1 | 1.44 | -0.806 | -1.3 |
| 6 | 4.0 | g | 22.1 | 0.95 | -0.943 | +2.2 |
| 7 | 4.0 | r | 19.9 | 1.40 | -0.767 | +2.2 |
| 8 | 6.0 | r | 30.7 | 1.32 | -0.816 | +6.8 |
| 9 | 6.0 | g | 37.6 | 1.39 | -0.922 | +6.8 |
| 10 | 7.0 | r | 39.6 | 1.47 | -0.950 | +12.8 |
| 11 | 7.0 | g | 52.4 | 2.28 | -0.996 | +12.8 |
| 12 | 8.0 | r | 42.3 | 1.23 | -0.520 | +11.7 |
| 13 | 8.0 | g | 54.1 | 1.48 | -0.334 | +11.7 |
| 14 | 9.0 | g | 58.3 | 1.66 | -0.723 | +13.9 |
| 15 | 9.0 | r | 44.4 | 4.64 | -0.396 | +13.9 |
| 16 | 10.0 | g | 65.7 | 1.48 | -0.914 | +14.8 |
| 17 | 10.0 | r | 50.9 | 7.49 | -0.878 | +14.8 |
| 18 | 11.0 | r | 61.1 | 0.64 | -0.974 | +9.8 |
| 19 | 11.0 | g | 70.9 | 0.85 | -0.786 | +9.8 |
| 20 | 12.0 | r | 64.4 | 1.76 | -0.592 | +18.0 |
| 21 | 13.0 | g | 82.4 | 0.77 | -0.839 | +16.5 |
| 22 | 13.0 | r | 65.8 | 0.85 | -0.296 | +16.5 |
| 23 | 14.0 | r | 71.9 | 0.79 | -0.857 | +13.3 |
| 24 | 14.0 | g | 85.2 | 0.75 | -0.516 | +13.3 |
| 25 | 15.0 | r | 75.0 | 0.83 | -0.569 | +10.2 |
| 26 | 16.0 | g | 103.2 | 10.70 | -0.957 | +28.2 |
| 27 | 17.0 | r | 76.5 | 1.06 | -0.154 | +13.2 |
| 28 | 17.0 | g | 89.6 | 0.90 | +0.992 | +13.2 |
| 29 | 19.0 | r | 73.6 | 1.13 | +0.285 | +10.5 |
| 30 | 20.0 | g | 84.2 | 0.62 | +0.366 | +10.5 |
| 31 | 21.0 | r | 77.1 | 0.77 | -0.350 | +1.4 |
| 32 | 22.0 | g | 78.5 | 0.87 | +0.536 | +1.4 |
| 33 | 25.0 | g | 68.1 | 4.46 | +0.619 | +4.2 |
| 34 | 26.0 | r | 63.8 | 1.33 | +0.504 | -2.4 |
| 35 | 27.0 | g | 61.5 | 0.65 | +0.600 | -2.4 |
| 36 | 28.0 | g | 57.6 | 1.02 | +0.666 | -2.1 |
| 37 | 28.0 | r | 59.7 | 1.31 | +0.408 | -2.1 |
| 38 | 29.0 | r | 61.6 | 1.98 | -0.373 | -3.9 |
| 39 | 31.0 | r | 50.5 | 1.33 | +0.822 | +7.2 |

## Section 4: Classification Protocol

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