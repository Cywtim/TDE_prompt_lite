# WFST_17292998622577237 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_17292998622577237 |
| Gaia Sep | 0.435 arcsec |
| Label | unknown |
| MJD range | 60989.9 to 61177.8 (span = 188 d) |
| Total points | 18 (g: 13, r: 3, u: 2) |
| Peak flux | 12.7 uJy (g-band, day 137.9) |
| Rise time | 138 d |
| Decline rate | -0.028 uJy/d |
| Cadence | ~10.4 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.05 uJy/d | slow |
| Decline | -0.028 uJy/d | power-law |

### 2.2 Color Evolution (mag)

> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)

> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.

> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.


#### g − r

| Phase | N pairs | g-r (mag) | sigma | g-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 5 | -0.008 | 0.273 | +0.3 | Blue |
| Mid (30-70 pct) | 4 | +0.023 | 0.181 | -0.0 | Red |
| Late (70-100 pct) | 7 | -0.321 | 0.230 | +2.1 | Blue |
| **Evolution** | -- | delta = -0.313 mag | -- | -- | **Red to Blue (TDE-like)** |

#### u − g

| Phase | N pairs | u-g (mag) | sigma | u-g (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 4 | -0.383 | 0.298 | +2.2 | Blue |
| Mid (30-70 pct) | 2 | -0.562 | 0.116 | +2.1 | Blue |
| Late (70-100 pct) | 9 | +0.010 | 0.206 | -0.2 | Red |
| **Evolution** | -- | delta = +0.393 mag | -- | -- | **Blue to Red (SN-like)** |

#### u − r

| Phase | N pairs | u-r (mag) | sigma | u-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 1 | -0.421 | 0.000 | +0.7 | Blue |
| Mid (30-70 pct) | 2 | -0.397 | 0.014 | +1.6 | Blue |
| Late (70-100 pct) | 2 | -0.307 | 0.076 | +0.5 | Blue |
| **Evolution** | -- | delta = +0.114 mag | -- | -- | **Blue to Red (SN-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (mag) | u-g (mag) | u-r (mag) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:---------:|:-----:|
| 10% | 4 | 3/1/0 | +0.535 | -0.085 +/- 0.251 | -0.271 +/- 0.259 | -0.421 +/- 0.000 | fall |
| 20% | 5 | 4/1/0 | +0.475 | -0.008 +/- 0.273 | -0.383 +/- 0.298 | -0.421 +/- 0.000 | fall |
| 30% | 5 | 4/1/0 | +0.475 | -0.008 +/- 0.273 | -0.383 +/- 0.298 | -0.421 +/- 0.000 | fall |
| 40% | 5 | 4/1/0 | +0.475 | -0.008 +/- 0.273 | -0.383 +/- 0.298 | -0.421 +/- 0.000 | fall |
| 50% | 5 | 4/1/0 | +0.475 | -0.008 +/- 0.273 | -0.383 +/- 0.298 | -0.421 +/- 0.000 | fall |
| 70% | 9 | 6/3/0 | +0.011 | +0.078 +/- 0.197 | -0.615 +/- 0.121 | -0.397 +/- 0.014 | plat |
| 100% | 18 | 13/3/2 | -0.020 | -0.235 +/- 0.243 | -0.016 +/- 0.221 | -0.231 +/- 0.000 | plat |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | MEDIUM | 4 pts in 10% window |
| Color coverage | MEDIUM | 5 g-r pairs, 15 u-g, 5 u-r |
| Decline | MEDIUM | 7 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 60989.9. Phase: -1=rising, +1=falling.

| Num | Day | B | Flux | Err | Phase | g-r (mag) | g-r (uJy) | u-g (mag) | u-g (uJy) | u-r (mag) | u-r (uJy) |
|-----|-----|---|:----:|:---:|:-----:|:---------:|:---------:|:---------:|:---------:|:---------:|:---------:|
| 1 | 13.0 | g | 6.3 | 0.56 | +0.142 | +0.110 | -0.7 | -0.531 | +4.0 | -- | +0.0 |
| 2 | 0.0 | g | 11.2 | 1.57 | +1.000 | -0.504 | +4.1 | +0.083 | -0.8 | -- | +0.0 |
| 3 | 1.0 | g | 7.4 | 0.95 | +1.000 | -0.057 | +0.4 | -0.364 | +2.9 | -- | +0.0 |
| 4 | 13.0 | r | 7.0 | 0.78 | -0.001 | +0.110 | -0.7 | -- | +0.0 | -0.421 | +3.3 |
| 5 | 20.0 | g | 5.3 | 0.68 | +0.235 | +0.301 | -1.7 | -0.722 | +5.0 | -- | +0.0 |
| 6 | 102.8 | g | 5.5 | 0.62 | -0.004 | +0.267 | -1.5 | -0.679 | +4.8 | -- | +0.0 |
| 7 | 117.7 | g | 6.9 | 0.70 | -0.143 | +0.034 | -0.2 | -0.446 | +3.5 | -- | +0.0 |
| 8 | 118.8 | r | 7.1 | 0.97 | -0.001 | +0.034 | -0.2 | -- | +0.0 | -0.412 | +3.3 |
| 9 | 128.8 | r | 7.3 | 0.85 | -0.031 | -0.245 | +1.8 | -- | +0.0 | -0.383 | +3.1 |
| 10 | 133.8 | g | 9.1 | 0.83 | -0.225 | -0.245 | +1.8 | -0.138 | +1.2 | -- | +0.0 |
| 11 | 133.8 | u | 10.3 | 1.33 | +0.099 | -- | +0.0 | -0.138 | +1.2 | -0.383 | +3.1 |
| 12 | 137.9 | g | 12.7 | 1.23 | -0.888 | -0.608 | +5.5 | +0.225 | -2.4 | -- | +0.0 |
| 13 | 144.9 | g | 11.0 | 1.59 | +0.378 | -0.452 | +3.8 | +0.221 | -2.0 | -- | +0.0 |
| 14 | 149.9 | g | 10.9 | 1.06 | +0.043 | -0.439 | +3.6 | +0.208 | -1.9 | -- | +0.0 |
| 15 | 155.8 | g | 8.2 | 0.66 | +0.621 | -0.134 | +1.0 | -0.097 | +0.8 | -- | +0.0 |
| 16 | 155.9 | u | 9.0 | 1.35 | +0.099 | -- | +0.0 | -0.097 | +0.8 | -0.231 | +1.7 |
| 17 | 183.9 | g | 6.5 | 0.76 | +0.098 | +0.115 | -0.7 | -0.346 | +2.5 | -- | +0.0 |
| 18 | 187.9 | g | 11.3 | 1.29 | -0.960 | -0.482 | +4.1 | +0.251 | -2.3 | -- | +0.0 |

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