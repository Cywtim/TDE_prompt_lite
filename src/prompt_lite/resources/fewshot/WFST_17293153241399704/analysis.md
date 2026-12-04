# WFST_17293153241399704 -- Light Curve Analysis

## Section 1: Source Metadata

| Property | Value |
|----------|-------|
| Source ID | WFST_17293153241399704 |
| Gaia Sep | 0.160 arcsec |
| WISE W1/W2/W1-W2 | 15.358 / 14.627 / 0.730 |
| Label | unknown |
| MJD range | 60989.9 to 61177.8 (span = 188 d) |
| Total points | 28 (g: 21, r: 6, u: 1) |
| Peak flux | 15.9 uJy (g-band, day 149.9) |
| Rise time | 150 d |
| Decline rate | -0.128 uJy/d |
| Cadence | ~6.7 d mean |

## Section 2: Derived Features

### 2.1 Global Morphology

| Indicator | Value | Hint |
|-----------|-------|------|
| Rise rate | +0.07 uJy/d | slow |
| Decline | -0.128 uJy/d | power-law |

### 2.2 Color Evolution (mag)

> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)

> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.

> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.


#### g − r

| Phase | N pairs | g-r (mag) | sigma | g-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 9 | -0.271 | 0.209 | +2.2 | Blue |
| Mid (30-70 pct) | 11 | -0.431 | 0.168 | +3.3 | Blue |
| Late (70-100 pct) | 7 | -0.603 | 0.143 | +5.6 | Blue |
| **Evolution** | -- | delta = -0.332 mag | -- | -- | **Red to Blue (TDE-like)** |

#### u − g

| Phase | N pairs | u-g (mag) | sigma | u-g (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 7 | +0.148 | 0.292 | -1.2 | Red |
| Mid (30-70 pct) | 8 | +0.307 | 0.138 | -1.9 | Red |
| Late (70-100 pct) | 7 | +0.482 | 0.143 | -4.8 | Red |
| **Evolution** | -- | delta = +0.334 mag | -- | -- | **Blue to Red (SN-like)** |

#### u − r

| Phase | N pairs | u-r (mag) | sigma | u-r (uJy) | Trend |
|-------|:-------:|:---------:|:-----:|:---------:|:-----:|
| Early (0-30 pct) | 2 | -0.101 | 0.232 | +0.1 | Blue |
| Mid (30-70 pct) | 5 | -0.099 | 0.105 | +0.3 | Blue |
| Late (70-100 pct) | 0 | -- | -- | -- | -- |

### 2.3 Per-Phase Summary

| Cutoff | N pts | Bands (g/r/u) | Phase | g-r (mag) | u-g (mag) | u-r (mag) | Trend |
|--------|:-----:|:-------------:|:-----:|:---------:|:---------:|:-----:|
| 10% | 5 | 4/1/0 | +0.126 | -0.316 +/- 0.230 | -0.042 +/- 0.250 | -0.333 +/- 0.000 | plat |
| 20% | 7 | 5/2/0 | -0.329 | -0.241 +/- 0.171 | +0.100 +/- 0.198 | -0.101 +/- 0.232 | rise |
| 30% | 9 | 7/2/0 | -0.179 | -0.255 +/- 0.166 | +0.401 +/- 0.054 | -0.101 +/- 0.232 | plat |
| 40% | 11 | 8/3/0 | +0.099 | -0.311 +/- 0.055 | +0.404 +/- 0.047 | +0.085 +/- 0.000 | plat |
| 50% | 14 | 11/3/0 | +0.215 | -0.511 +/- 0.160 | +0.399 +/- 0.059 | +0.085 +/- 0.000 | fall |
| 70% | 21 | 14/6/1 | -0.161 | -0.303 +/- 0.139 | +0.203 +/- 0.151 | -0.114 +/- 0.009 | plat |
| 100% | 28 | 21/6/1 | +0.029 | -0.620 +/- 0.164 | +0.499 +/- 0.164 | -- +/- nan | plat |

### 2.4 Data Quality Flags

| Feature | Confidence | Reason |
|---------|:----------:|--------|
| Rise phase | MEDIUM | 5 pts in 10% window |
| Color coverage | HIGH | 9 g-r pairs, 22 u-g, 7 u-r |
| Decline | MEDIUM | 5 post-peak pts |

## Section 3: Raw Light Curve

> Flux in uJy. Day = MJD - 60989.9. Phase: -1=rising, +1=falling.

| Num | Day | B | Flux | Err | Phase | g-r (mag) | g-r (uJy) | u-g (mag) | u-g (uJy) | u-r (mag) | u-r (uJy) |
|-----|-----|---|:----:|:---:|:-----:|:---------:|:---------:|:---------:|:---------:|:---------:|:---------:|
| 1 | 10.0 | g | 5.8 | 0.88 | +0.320 | +0.061 | -0.3 | -0.394 | +2.5 | -- | +0.0 |
| 2 | 0.0 | g | 10.7 | 1.24 | +1.000 | -0.610 | +4.6 | +0.278 | -2.4 | -- | +0.0 |
| 3 | 1.0 | g | 7.4 | 1.02 | +1.000 | -0.198 | +1.2 | -0.135 | +1.0 | -- | +0.0 |
| 4 | 13.0 | g | 9.0 | 0.59 | -0.968 | -0.417 | +2.9 | +0.085 | -0.7 | -- | +0.0 |
| 5 | 13.0 | r | 6.1 | 0.70 | -0.721 | -0.417 | +2.9 | -- | +0.0 | -0.333 | +2.2 |
| 6 | 19.9 | r | 9.4 | 1.11 | -0.721 | +0.046 | -0.4 | -- | +0.0 | +0.131 | -1.1 |
| 7 | 33.0 | g | 11.5 | 1.32 | -0.235 | -0.220 | +2.1 | +0.351 | -3.2 | -- | +0.0 |
| 8 | 46.9 | g | 12.9 | 0.81 | -0.190 | -0.390 | +3.9 | +0.476 | -4.6 | -- | +0.0 |
| 9 | 47.9 | g | 11.8 | 0.64 | +0.973 | -0.292 | +2.8 | +0.378 | -3.5 | -- | +0.0 |
| 10 | 57.9 | g | 12.1 | 1.20 | -0.070 | -0.325 | +3.1 | +0.411 | -3.8 | -- | +0.0 |
| 11 | 58.0 | r | 9.0 | 1.13 | +0.019 | -0.325 | +3.1 | -- | +0.0 | +0.085 | -0.7 |
| 12 | 85.8 | g | 13.0 | 1.95 | -0.058 | -0.724 | +6.3 | +0.484 | -4.7 | -- | +0.0 |
| 13 | 86.8 | g | 11.8 | 1.20 | +0.987 | -0.619 | +5.1 | +0.379 | -3.5 | -- | +0.0 |
| 14 | 92.7 | g | 11.2 | 1.06 | +0.196 | -0.560 | +4.5 | +0.321 | -2.9 | -- | +0.0 |
| 15 | 99.8 | r | 6.7 | 0.68 | +0.106 | -0.489 | +3.8 | -- | +0.0 | -0.240 | +1.6 |
| 16 | 102.8 | g | 10.5 | 0.67 | +0.134 | -0.489 | +3.8 | +0.250 | -2.2 | -- | +0.0 |
| 17 | 117.7 | g | 8.6 | 0.71 | +0.241 | -0.133 | +1.0 | +0.031 | -0.2 | -- | +0.0 |
| 18 | 118.7 | g | 9.8 | 0.78 | -0.981 | -0.279 | +2.2 | +0.177 | -1.5 | -- | +0.0 |
| 19 | 118.8 | r | 7.6 | 0.88 | -0.091 | -0.279 | +2.2 | -- | +0.0 | -0.102 | +0.7 |
| 20 | 128.8 | r | 7.4 | 0.72 | +0.025 | -0.520 | +4.6 | -- | +0.0 | -0.121 | +0.9 |
| 21 | 128.8 | u | 8.3 | 1.10 | -0.000 | -- | +0.0 | +0.399 | -3.7 | -0.121 | +0.9 |
| 22 | 133.8 | g | 12.0 | 0.81 | -0.277 | -0.520 | +4.6 | +0.399 | -3.7 | -- | +0.0 |
| 23 | 137.9 | g | 12.9 | 1.31 | -0.401 | -0.601 | +5.5 | +0.480 | -4.6 | -- | +0.0 |
| 24 | 149.9 | g | 15.9 | 1.09 | -0.441 | -0.823 | +8.4 | +0.703 | -7.6 | -- | +0.0 |
| 25 | 155.8 | g | 14.1 | 0.76 | +0.519 | -0.694 | +6.7 | +0.573 | -5.8 | -- | +0.0 |
| 26 | 160.0 | g | 14.6 | 1.32 | -0.223 | -0.730 | +7.1 | +0.610 | -6.3 | -- | +0.0 |
| 27 | 183.9 | g | 11.0 | 0.74 | +0.277 | -0.428 | +3.6 | +0.307 | -2.7 | -- | +0.0 |
| 28 | 187.9 | g | 11.0 | 1.28 | +0.012 | -0.425 | +3.6 | +0.304 | -2.7 | -- | +0.0 |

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