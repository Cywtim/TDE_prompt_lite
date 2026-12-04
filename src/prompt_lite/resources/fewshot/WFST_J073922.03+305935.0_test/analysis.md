# WFST_J073922.03+305935.0_test -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_J073922.03+305935.0_test |
| Label | unknown |
| MJD range | 61051.6 to 61117.7 (span = 66 d) |
| Total points | 19 (g: 0, r: 10, u: 9) |
| Peak flux | 144.7 uJy (u-band, day 15.0) |
| Rise time | 15 d |
| Decline rate | -2.595 uJy/d |
| Cadence | ~3.5 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +6.96 uJy/d | fast |
| Decline | -2.595 uJy/d | steep |

### 2.2 Color Evolution (mag)

> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)

> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.

> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.


#### u − r

| Phase | N pairs | u-r (mag) | sigma | u-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 10 | -0.587 | 0.355 | +37.8 | Blue |
| Mid (30-70 pct) | 7 | +0.553 | 0.414 | -34.0 | Red |
| Late (70-100 pct) | 2 | -0.416 | 0.440 | +7.0 | Blue |
| **Evolution** | -- | delta = +0.171 mag | -- | -- | **Blue to Red (SN-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (mag) | u-r (mag) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:---------:|:-----:|
| 10% | 6 | 0/2/4 | -0.629 | -- +/- nan | -0.884 +/- 0.100 | rise |
| 20% | 8 | 0/4/4 | -0.500 | -- +/- nan | -0.628 +/- 0.387 | rise |
| 30% | 10 | 0/5/5 | -0.332 | -- +/- nan | -0.331 +/- 0.337 | rise |
| 40% | 11 | 0/6/5 | -0.135 | -- +/- nan | -0.094 +/- 0.137 | plat |
| 50% | 12 | 0/6/6 | +0.172 | -- +/- nan | -0.061 +/- 0.136 | plat |
| 70% | 17 | 0/8/9 | +0.763 | -- +/- nan | +0.738 +/- 0.341 | fall |
| 100% | 19 | 0/10/9 | +0.707 | -- +/- nan | +0.414 +/- 0.758 | fall |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | MEDIUM | 6 pts in 10% window |
| Color coverage | LOW | , 19 u-r |
| Decline | HIGH | 10 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 61051.6. Phase: -1=rising, +1=falling.

| Num | Day | B | Flux | Err | Phase | g-r (mag) | g-r (uJy) | u-r (mag) | u-r (uJy) |
|-----|-----|---|:----:|:---:|:-----:|:---------:|:---------:|:---------:|:---------:|
| 1 | 0.0 | r | 40.0 | 1.51 | +0.082 | -- | +0.0 | -0.803 | +43.8 |
| 2 | 0.0 | r | 40.0 | 1.51 | +0.082 | -- | +0.0 | -0.803 | +43.8 |
| 3 | 3.1 | u | 83.8 | 2.17 | -0.666 | -- | +0.0 | -0.803 | +43.8 |
| 4 | 3.1 | u | 83.8 | 2.17 | -0.666 | -- | +0.0 | -0.803 | +43.8 |
| 5 | 5.1 | u | 101.0 | 2.58 | -0.968 | -- | +0.0 | -1.006 | +61.0 |
| 6 | 5.1 | u | 101.0 | 2.58 | -0.928 | -- | +0.0 | -1.006 | +61.0 |
| 7 | 12.0 | r | 124.5 | 1.43 | -0.934 | -- | +0.0 | -0.163 | +20.2 |
| 8 | 12.0 | r | 124.5 | 1.43 | +0.994 | -- | +0.0 | -0.163 | +20.2 |
| 9 | 15.0 | r | 124.6 | 2.01 | -0.007 | -- | +0.0 | -0.162 | +20.1 |
| 10 | 15.0 | u | 144.7 | 2.66 | -0.783 | -- | +0.0 | -0.162 | +20.1 |
| 11 | 23.2 | r | 122.8 | 1.66 | +0.052 | -- | +0.0 | +0.180 | -18.8 |
| 12 | 29.0 | u | 104.0 | 1.85 | +0.603 | -- | +0.0 | +0.001 | -0.0 |
| 13 | 34.0 | r | 104.1 | 1.88 | +0.394 | -- | +0.0 | +0.393 | -31.6 |
| 14 | 34.0 | u | 72.5 | 1.58 | +0.910 | -- | +0.0 | +0.393 | -31.6 |
| 15 | 38.0 | r | 89.7 | 1.35 | +0.698 | -- | +0.0 | +0.792 | -46.5 |
| 16 | 38.0 | u | 43.3 | 1.48 | +0.943 | -- | +0.0 | +0.792 | -46.5 |
| 17 | 41.0 | u | 26.6 | 1.36 | +0.869 | -- | +0.0 | +1.319 | -63.1 |
| 18 | 56.1 | r | 27.2 | 0.79 | +0.680 | -- | +0.0 | +0.024 | -0.6 |
| 19 | 66.1 | r | 12.1 | 0.99 | +0.347 | -- | +0.0 | -0.856 | +14.5 |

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