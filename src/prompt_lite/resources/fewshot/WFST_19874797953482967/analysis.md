# WFST_19874797953482967 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_19874797953482967 |
| Gaia Sep | 0.146 arcsec |
| Label | unknown |
| MJD range | 61040.8 to 61170.8 (span = 130 d) |
| Total points | 21 (g: 14, r: 7, u: 0) |
| Peak flux | 17.2 uJy (r-band, day 36.9) |
| Rise time | 37 d |
| Decline rate | -0.067 uJy/d |
| Cadence | ~6.2 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.08 uJy/d | moderate |
| Decline | -0.067 uJy/d | power-law |

### 2.2 Color Evolution (mag)

> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)

> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.

> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.


#### g − r

| Phase | N pairs | g-r (mag) | sigma | g-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 9 | +0.106 | 0.137 | -1.3 | Red |
| Mid (30-70 pct) | 7 | +0.183 | 0.067 | -2.1 | Red |
| Late (70-100 pct) | 5 | +0.182 | 0.097 | -1.9 | Red |
| **Evolution** | -- | delta = +0.076 mag | -- | -- | **Blue to Red (SN-like)** |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (mag) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:-----:|
| 10% | 5 | 4/1/0 | +0.015 | +0.197 +/- 0.110 | plat |
| 20% | 5 | 4/1/0 | +0.015 | +0.197 +/- 0.110 | plat |
| 30% | 9 | 6/3/0 | +0.020 | +0.063 +/- 0.153 | plat |
| 40% | 10 | 7/3/0 | +0.021 | +0.023 +/- 0.083 | plat |
| 50% | 10 | 7/3/0 | +0.021 | +0.023 +/- 0.083 | plat |
| 70% | 16 | 12/4/0 | +0.201 | +0.193 +/- 0.077 | fall |
| 100% | 21 | 14/7/0 | +0.003 | +0.182 +/- 0.097 | plat |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | MEDIUM | 5 pts in 10% window |
| Color coverage | HIGH | 9 g-r pairs |
| Decline | HIGH | 16 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 61040.8. Phase: -1=rising, +1=falling.

| Num | Day | B | Flux | Err | Phase | g-r (mag) | g-r (uJy) |
|-----|-----|---|:----:|:---:|:-----:|:---------:|:---------:|
| 1 | 0.0 | g | 14.1 | 1.46 | -0.003 | +0.091 | -1.2 |
| 2 | 5.0 | g | 14.6 | 1.69 | -0.003 | +0.052 | -0.7 |
| 3 | 6.0 | g | 12.2 | 1.47 | +0.079 | +0.247 | -3.1 |
| 4 | 7.1 | r | 15.3 | 1.03 | -0.002 | +0.247 | -3.1 |
| 5 | 11.9 | g | 11.1 | 1.04 | +0.006 | +0.350 | -4.2 |
| 6 | 36.9 | r | 17.2 | 1.17 | -0.002 | +0.051 | -0.8 |
| 7 | 37.0 | g | 16.4 | 0.97 | -0.007 | +0.051 | -0.8 |
| 8 | 37.9 | r | 14.7 | 1.47 | +0.080 | -0.068 | +0.9 |
| 9 | 37.9 | g | 15.6 | 1.08 | +0.025 | -0.068 | +0.9 |
| 10 | 51.9 | g | 12.8 | 0.74 | +0.007 | +0.150 | -1.9 |
| 11 | 68.9 | g | 11.6 | 0.91 | +0.002 | +0.169 | -1.9 |
| 12 | 73.9 | g | 10.8 | 0.65 | +0.005 | +0.247 | -2.8 |
| 13 | 73.9 | g | 10.1 | 0.75 | +1.000 | +0.313 | -3.4 |
| 14 | 82.9 | g | 12.4 | 0.74 | -0.008 | +0.098 | -1.2 |
| 15 | 87.1 | g | 11.8 | 1.06 | +0.005 | +0.152 | -1.8 |
| 16 | 87.1 | r | 13.5 | 0.81 | +0.001 | +0.152 | -1.8 |
| 17 | 94.0 | g | 11.4 | 1.66 | +0.001 | +0.139 | -1.6 |
| 18 | 94.1 | r | 13.0 | 1.48 | +0.002 | +0.139 | -1.6 |
| 19 | 101.1 | g | 9.3 | 0.75 | +0.010 | +0.368 | -3.7 |
| 20 | 114.0 | r | 10.1 | 0.99 | +0.005 | +0.089 | -0.8 |
| 21 | 130.0 | r | 10.9 | 0.92 | -0.002 | +0.177 | -1.6 |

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