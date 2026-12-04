# WFST_12205006417560235 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_12205006417560235 |
| Gaia Sep | 0.028 arcsec |
| Label | unknown |
| MJD range | 60844.7 to 61242.7 (span = 398 d) |
| Total points | 13 (g: 6, r: 6, u: 1) |
| Peak flux | 23.1 uJy (g-band, day 291.1) |
| Rise time | 291 d |
| Decline rate | -0.296 uJy/d |
| Cadence | ~30.6 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.12 uJy/d | slow |
| Decline | -0.296 uJy/d | steep |

### 2.2 Color Evolution (mag)

> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)

> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.

> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.


#### g − r

| Phase | N pairs | g-r (mag) | sigma | g-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 0 | -- | -- | -- | -- |
| Mid (30-70 pct) | 1 | +0.085 | 0.000 | -0.8 | Red |
| Late (70-100 pct) | 8 | -0.165 | 0.264 | +5.0 | Blue |

#### u − g

| Phase | N pairs | u-g (mag) | sigma | u-g (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 0 | -- | -- | -- | -- |
| Mid (30-70 pct) | 2 | +0.269 | 0.000 | -4.1 | Red |
| Late (70-100 pct) | 5 | +0.156 | 0.271 | -1.6 | Red |

#### u − r

| Phase | N pairs | u-r (mag) | sigma | u-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 0 | -- | -- | -- | -- |
| Mid (30-70 pct) | 1 | +0.355 | 0.000 | -2.8 | Red |
| Late (70-100 pct) | 3 | +0.075 | 0.201 | +2.1 | Red |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (mag) | u-g (mag) | u-r (mag) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:---------:|:-----:|
| 10% | 2 | 0/2/0 | -0.196 | -- +/- nan | -- +/- nan | -- +/- nan | plat |
| 20% | 2 | 0/2/0 | -0.196 | -- +/- nan | -- +/- nan | -- +/- nan | plat |
| 30% | 2 | 0/2/0 | -0.196 | -- +/- nan | -- +/- nan | -- +/- nan | plat |
| 40% | 2 | 0/2/0 | -0.196 | -- +/- nan | -- +/- nan | -- +/- nan | plat |
| 50% | 2 | 0/2/0 | -0.196 | -- +/- nan | -- +/- nan | -- +/- nan | plat |
| 70% | 4 | 1/2/1 | -0.333 | +0.085 +/- 0.000 | +0.269 +/- 0.000 | +0.355 +/- 0.000 | rise |
| 100% | 13 | 6/6/1 | +0.332 | +0.036 +/- 0.035 | -0.064 +/- 0.034 | -0.017 +/- 0.000 | fall |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | LOW | 2 pts in 10% window |
| Color coverage | HIGH | 0 g-r pairs, 7 u-g, 4 u-r |
| Decline | MEDIUM | 6 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 60844.7. Phase: -1=rising, +1=falling.

| Num | Day | B | Flux | Err | Phase | g-r (mag) | g-r (uJy) | u-g (mag) | u-g (uJy) | u-r (mag) | u-r (uJy) |
|-----|-----|---|:----:|:---:|:-----:|:---------:|:---------:|:---------:|:---------:|:---------:|:---------:|
| 1 | 0.0 | r | -11.7 | 0.86 | -0.196 | -- | +30.5 | -- | +0.0 | -- | +26.4 |
| 2 | 27.9 | r | -10.2 | 0.84 | -0.196 | -- | +28.9 | -- | +0.0 | -- | +24.8 |
| 3 | 278.0 | u | 14.7 | 1.25 | -0.000 | -- | +0.0 | +0.269 | -4.1 | +0.355 | -5.7 |
| 4 | 278.1 | g | 18.8 | 0.87 | -0.941 | +0.085 | -1.5 | +0.269 | -4.1 | -- | +0.0 |
| 5 | 286.1 | r | 20.3 | 2.04 | -0.394 | -0.125 | +2.5 | -- | +0.0 | +0.355 | -5.7 |
| 6 | 286.2 | g | 22.8 | 1.61 | -0.941 | -0.125 | +2.5 | +0.479 | -8.1 | -- | +0.0 |
| 7 | 291.0 | r | 13.2 | 1.17 | +1.000 | -0.606 | +9.9 | -- | +0.0 | -0.112 | +1.4 |
| 8 | 291.1 | g | 23.1 | 1.43 | -0.219 | -0.606 | +9.9 | +0.494 | -8.4 | -- | +0.0 |
| 9 | 319.1 | g | 13.3 | 1.95 | +0.843 | +0.086 | -1.1 | -0.103 | +1.3 | -- | +0.0 |
| 10 | 324.1 | r | 14.4 | 1.43 | -0.129 | +0.003 | -0.0 | -- | +0.0 | -0.017 | +0.2 |
| 11 | 329.1 | g | 14.4 | 0.83 | -0.359 | +0.003 | -0.0 | -0.020 | +0.3 | -- | +0.0 |
| 12 | 333.1 | g | 13.8 | 1.01 | +0.506 | +0.052 | -0.7 | -0.069 | +0.9 | -- | +0.0 |
| 13 | 397.9 | r | -8.6 | 1.11 | +0.800 | -- | +22.3 | -- | +0.0 | -- | +23.2 |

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