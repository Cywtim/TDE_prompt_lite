# WFST_16166203215053524 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_16166203215053524 |
| Gaia Sep | 0.075 arcsec |
| WISE W1/W2/W1-W2 | 16.373 / 16.476 / -0.103 |
| Label | unknown |
| MJD range | 60969.9 to 61118.8 (span = 149 d) |
| Total points | 59 (g: 26, r: 19, u: 14) |
| Peak flux | 46.3 uJy (g-band, day 25.8) |
| Rise time | 26 d |
| Decline rate | -0.232 uJy/d |
| Cadence | ~2.5 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.02 uJy/d | fast |
| Decline | -0.232 uJy/d | steep |

### 2.2 Color (g minus r)

| Phase | N pairs | g-r (uJy) | sigma | Trend |
|-------|:-------:|:---------:|:-----:|:-----:|
| Early (0-30 pct) | 24 | +5.4 | 3.8 | Red |
| Mid (30-70 pct) | 22 | +2.2 | 4.2 | Red |
| Late (70-100 pct) | 13 | +2.8 | 2.1 | Red |
| **Evolution** | -- | delta = -2.6 | -- | **Red to Blue (TDE-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (uJy) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:-----:|
| 10% | 13 | 6/4/3 | -0.320 | +6.9 +/- 1.7 | rise |
| 20% | 15 | 7/4/4 | -0.128 | +7.0 +/- 4.3 | plat |
| 30% | 24 | 12/5/7 | +0.203 | +4.9 +/- 2.7 | fall |
| 40% | 28 | 15/6/7 | +0.104 | -2.4 +/- 4.8 | plat |
| 50% | 35 | 18/8/9 | +0.451 | +3.5 +/- 2.0 | fall |
| 70% | 46 | 23/12/11 | -0.034 | +2.5 +/- 2.0 | plat |
| 100% | 59 | 26/19/14 | -0.093 | +2.0 +/- 1.3 | plat |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | HIGH | 13 pts in 10% window |
| Color (early) | HIGH | 24 g-r pairs, sigma=3.8 |
| Color (late) | HIGH | 13 pairs, sigma=2.1 |
| Decline | HIGH | 46 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 60969.9. Phase: -1=rising, +1=falling. g-r: positive=red.

| Num | Day | B | Flux | Err | Phase | g-r |
|-----|-----|---|:----:|:---:|:-----:|:---:|
| 1 | 30.9 | g | 45.8 | 0.85 | +0.170 | +9.0 |
| 2 | 0.0 | g | 37.9 | 0.79 | +0.921 | +8.6 |
| 3 | 2.9 | u | 32.4 | 1.71 | +0.458 | +0.0 |
| 4 | 3.0 | g | 35.1 | 0.93 | +0.921 | +5.7 |
| 5 | 4.9 | u | 31.8 | 1.28 | +0.458 | +0.0 |
| 6 | 5.0 | g | 38.1 | 0.78 | -0.987 | +8.8 |
| 7 | 6.9 | u | 33.7 | 1.51 | -0.922 | +0.0 |
| 8 | 7.0 | r | 29.3 | 1.22 | -0.962 | +9.1 |
| 9 | 7.9 | g | 38.4 | 0.88 | -0.162 | +7.9 |
| 10 | 8.0 | r | 30.5 | 1.00 | -0.962 | +7.9 |
| 11 | 10.0 | r | 33.5 | 0.97 | -0.986 | +4.9 |
| 12 | 12.9 | r | 33.2 | 1.69 | +0.144 | +8.5 |
| 13 | 13.0 | g | 41.7 | 1.10 | -0.795 | +8.5 |
| 14 | 14.0 | g | 38.1 | 4.73 | +1.000 | +4.9 |
| 15 | 25.8 | g | 46.3 | 0.97 | -0.821 | +13.0 |
| 16 | 25.9 | u | 35.6 | 1.24 | -0.167 | +0.0 |
| 17 | 30.9 | u | 39.2 | 1.40 | -0.826 | +0.0 |
| 18 | 34.9 | g | 44.0 | 1.18 | +0.641 | +7.2 |
| 19 | 34.9 | u | 38.4 | 1.94 | +0.327 | +0.0 |
| 20 | 35.8 | g | 44.4 | 0.84 | -0.589 | +7.6 |
| 21 | 37.8 | g | 44.2 | 0.91 | +0.140 | +7.4 |
| 22 | 37.9 | u | 35.9 | 1.27 | +0.881 | +0.0 |
| 23 | 41.8 | r | 36.8 | 3.49 | -0.203 | +4.8 |
| 24 | 41.9 | g | 41.6 | 1.29 | +0.788 | +4.8 |
| 25 | 44.9 | g | 38.8 | 2.87 | +0.920 | +2.0 |
| 26 | 51.8 | g | 37.3 | 1.17 | +0.345 | -6.6 |
| 27 | 51.9 | r | 43.9 | 3.49 | -0.831 | -6.6 |
| 28 | 53.8 | g | 38.3 | 0.96 | -0.702 | -5.6 |
| 29 | 61.8 | g | 35.3 | 1.40 | +0.563 | +5.1 |
| 30 | 61.8 | u | 34.5 | 1.52 | +0.097 | +0.0 |
| 31 | 65.7 | r | 30.2 | 1.04 | +0.929 | +3.4 |
| 32 | 65.8 | u | 31.6 | 1.52 | +0.842 | +0.0 |
| 33 | 68.8 | g | 33.6 | 1.37 | +0.378 | +3.4 |
| 34 | 71.8 | g | 34.1 | 1.88 | -0.270 | +5.3 |
| 35 | 71.8 | r | 28.8 | 1.62 | +0.377 | +5.3 |
| 36 | 76.8 | g | 27.7 | 1.81 | +0.974 | +2.8 |
| 37 | 78.8 | r | 25.0 | 1.20 | +0.730 | +8.4 |
| 38 | 78.8 | g | 33.4 | 1.23 | -1.000 | +8.4 |
| 39 | 81.7 | r | 26.5 | 1.77 | -0.729 | +5.5 |
| 40 | 81.7 | g | 32.0 | 1.03 | +0.653 | +5.5 |
| 41 | 84.7 | u | 24.4 | 1.34 | +0.567 | +0.0 |
| 42 | 84.8 | g | 30.3 | 0.74 | +0.731 | +3.8 |
| 43 | 86.7 | g | 30.2 | 2.59 | +0.156 | +3.6 |
| 44 | 86.8 | u | 27.7 | 1.46 | -0.991 | +0.0 |
| 45 | 93.7 | r | 25.3 | 1.24 | +0.178 | +4.9 |
| 46 | 97.7 | r | 25.8 | 3.07 | -0.245 | +0.3 |
| 47 | 105.9 | g | 26.1 | 2.07 | +0.340 | +4.9 |
| 48 | 113.7 | r | 21.3 | 0.85 | +0.447 | +4.9 |
| 49 | 119.7 | u | 24.4 | 1.48 | +0.165 | +0.0 |
| 50 | 119.7 | r | 21.6 | 0.90 | -0.090 | +5.6 |
| 51 | 122.6 | g | 27.2 | 0.80 | -0.108 | +5.6 |
| 52 | 122.7 | u | 23.8 | 1.12 | +0.311 | +0.0 |
| 53 | 134.6 | r | 20.0 | 1.21 | +0.179 | +1.4 |
| 54 | 137.6 | r | 17.0 | 1.20 | +0.930 | +4.4 |
| 55 | 138.6 | r | 17.8 | 0.92 | -0.848 | +3.6 |
| 56 | 142.6 | r | 19.9 | 1.63 | -0.703 | +1.5 |
| 57 | 142.7 | g | 21.4 | 0.93 | +0.451 | +1.5 |
| 58 | 148.8 | u | 19.9 | 1.44 | +0.247 | +0.0 |
| 59 | 148.8 | r | 18.3 | 1.12 | +0.386 | +3.0 |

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