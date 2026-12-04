# WFST_12972452648846295 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_12972452648846295 |
| Gaia Sep | 0.198 arcsec |
| Label | unknown |
| MJD range | 60873.7 to 61241.7 (span = 368 d) |
| Total points | 19 (g: 8, r: 11, u: 0) |
| Peak flux | 43.3 uJy (g-band, day 288.1) |
| Rise time | 288 d |
| Decline rate | -0.294 uJy/d |
| Cadence | ~19.4 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.12 uJy/d | slow |
| Decline | -0.294 uJy/d | steep |

### 2.2 Color Evolution (mag)

> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)

> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.

> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.


#### g − r

| Phase | N pairs | g-r (mag) | sigma | g-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 7 | -0.219 | 0.263 | +2.9 | Blue |
| Mid (30-70 pct) | 2 | +0.119 | 0.000 | -2.5 | Red |
| Late (70-100 pct) | 10 | -0.151 | 0.289 | +3.2 | Blue |
| **Evolution** | -- | delta = +0.068 mag | -- | -- | **Blue to Red (SN-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (mag) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:-----:|
| 10% | 6 | 3/3/0 | +0.598 | -0.303 +/- 0.049 | fall |
| 20% | 7 | 3/4/0 | +0.399 | -0.322 +/- 0.070 | fall |
| 30% | 7 | 3/4/0 | +0.399 | -0.322 +/- 0.070 | fall |
| 40% | 7 | 3/4/0 | +0.399 | -0.322 +/- 0.070 | fall |
| 50% | 7 | 3/4/0 | +0.399 | -0.322 +/- 0.070 | fall |
| 70% | 9 | 4/5/0 | +0.201 | -0.148 +/- 0.229 | fall |
| 100% | 19 | 8/11/0 | +0.003 | -0.314 +/- 0.278 | plat |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | MEDIUM | 6 pts in 10% window |
| Color coverage | HIGH | 7 g-r pairs |
| Decline | MEDIUM | 7 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 60873.7. Phase: -1=rising, +1=falling.

| Num | Day | B | Flux | Err | Phase | g-r (mag) | g-r (uJy) |
|-----|-----|---|:----:|:---:|:-----:|:---------:|:---------:|
| 1 | 0.0 | g | 8.7 | 1.08 | -0.002 | +0.408 | -4.0 |
| 2 | 26.0 | r | 12.2 | 1.19 | +0.994 | -0.333 | +4.4 |
| 3 | 26.0 | r | 12.6 | 1.09 | +0.994 | -0.299 | +4.0 |
| 4 | 26.0 | g | 16.6 | 1.39 | -0.002 | -0.333 | +4.4 |
| 5 | 26.0 | g | 14.8 | 1.39 | +1.000 | -0.210 | +2.6 |
| 6 | 30.1 | r | 10.8 | 0.86 | +0.003 | -0.342 | +4.0 |
| 7 | 38.9 | r | 10.0 | 1.38 | +0.001 | -0.427 | +4.8 |
| 8 | 256.2 | g | 21.4 | 1.67 | -0.000 | +0.119 | -2.5 |
| 9 | 256.2 | r | 23.8 | 1.21 | -0.000 | +0.119 | -2.5 |
| 10 | 263.2 | r | 29.4 | 1.51 | -0.006 | +0.347 | -8.0 |
| 11 | 270.2 | r | 38.0 | 3.01 | -0.009 | +0.033 | -1.1 |
| 12 | 273.2 | g | 36.9 | 1.02 | -0.007 | +0.033 | -1.1 |
| 13 | 288.1 | g | 43.3 | 3.86 | -0.003 | -0.176 | +6.5 |
| 14 | 288.2 | r | 36.8 | 1.72 | +0.000 | -0.176 | +6.5 |
| 15 | 298.1 | r | 30.2 | 1.13 | +0.005 | -0.392 | +13.1 |
| 16 | 324.1 | r | 24.2 | 1.99 | +0.002 | +0.014 | -0.3 |
| 17 | 324.1 | g | 23.9 | 2.50 | +0.004 | +0.014 | -0.3 |
| 18 | 349.0 | r | 11.4 | 1.33 | +0.004 | -0.603 | +8.4 |
| 19 | 368.0 | g | 19.8 | 1.18 | +0.001 | -0.603 | +8.4 |

## Section 4: Classification Protocol

### System Instruction
Classify this transient light curve as **TDE / SN / AGN / Others**.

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