# WeatherBench2 Architecture Diagram

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                               │
├─────────────────────────────────────────────────────────────────────┤
│  Command Line              Python API              Jupyter Notebook  │
│  scripts/evaluate.py       evaluation.py           evaluation.ipynb  │
└────────────┬───────────────────┬─────────────────────┬──────────────┘
             │                   │                     │
             └───────────────────┴─────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   EVALUATION PIPELINE   │
                    │   evaluation.py         │
                    └────────────┬────────────┘
                                 │
              ┏━━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━━┓
              ▼                                      ▼
    ┌─────────────────────┐              ┌─────────────────────┐
    │  Data Loading       │              │  Configuration      │
    │  - open_source...   │              │  config.py          │
    │  - schema.py        │              │  - Data             │
    │  - regridding.py    │              │  - Eval             │
    └──────────┬──────────┘              │  - Selection        │
               │                         └──────────┬──────────┘
               │                                    │
               └────────────┬───────────────────────┘
                            │
              ┌─────────────▼─────────────┐
              │  _metric_and_region_loop  │
              │  (Core orchestration)     │
              └─────────────┬─────────────┘
                            │
          ┏━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━┓
          ▼                                    ▼
┌───────────────────┐              ┌───────────────────┐
│  METRICS ENGINE   │              │  REGION ENGINE    │
│  metrics.py       │              │  regions.py       │
│  (2127 lines)     │              │  (130 lines)      │
└─────────┬─────────┘              └─────────┬─────────┘
          │                                  │
          │                                  │
    ┌─────┴─────┐                      ┌─────┴─────┐
    ▼           ▼                      ▼           ▼
┌────────┐  ┌────────┐          ┌──────────┐ ┌──────────┐
│Det.    │  │Prob.   │          │Slice     │ │Combined  │
│Metrics │  │Metrics │          │Region    │ │Region    │
└────────┘  └────────┘          └──────────┘ └──────────┘
    │           │                      │           │
    │           └──────────┬───────────┘           │
    │                      ▼                       │
    │            ┌──────────────────┐              │
    │            │  THRESHOLDS      │              │
    │            │  thresholds.py   │              │
    │            │  (180 lines)     │              │
    │            └──────────────────┘              │
    │                                              │
    └──────────────────┬───────────────────────────┘
                       │
         ┌─────────────▼─────────────┐
         │  SPATIAL OPERATIONS       │
         │  - get_lat_weights()      │
         │  - _spatial_average()     │
         │  - _spatial_average_l2... │
         └───────────────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │  xarray output │
              │  (NetCDF/Zarr) │
              └────────────────┘
```

## Metric Calculation Flow

```
┌────────────────────────────────────────────────────────────┐
│                     Forecast & Truth                        │
│                      xr.Dataset                             │
└─────────────────────────┬──────────────────────────────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  Data Preprocessing   │
              │  - Align grids        │
              │  - Select time/space  │
              │  - Compute derived    │
              └───────────┬───────────┘
                          │
        ┏━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━┓
        ▼                                    ▼
┌───────────────┐                   ┌────────────────┐
│ For each      │                   │ For each       │
│ METRIC        │                   │ REGION         │
└───────┬───────┘                   └────────┬───────┘
        │                                    │
        └────────────┬───────────────────────┘
                     │
                     ▼
        ┌────────────────────────┐
        │  metric.compute_chunk  │
        │  (one time slice)      │
        └────────────┬───────────┘
                     │
        ┌────────────▼────────────┐
        │   Point-wise Error      │
        │   forecast - truth      │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   Apply Metric Formula  │
        │   (MSE: square)         │
        │   (MAE: abs)            │
        │   (CRPS: ensemble calc) │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   Apply Region Mask     │
        │   region.apply()        │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   Spatial Average       │
        │   weighted by latitude  │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │   Time Average          │
        │   mean over all chunks  │
        └────────────┬────────────┘
                     │
                     ▼
        ┌────────────────────────┐
        │   Final Result         │
        │   xr.Dataset with dims:│
        │   (metric, region,     │
        │    lead_time, level)   │
        └────────────────────────┘
```

## Class Hierarchy

```
metrics.py: Metric Classes
══════════════════════════════════════════════

                    ┌─────────┐
                    │ Metric  │ (Base Class)
                    │ ABC     │
                    └────┬────┘
                         │
         ┏━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━━━━━━━━━━┓
         ▼                                           ▼
┌────────────────┐                        ┌─────────────────┐
│ Deterministic  │                        │ EnsembleMetric  │
│ Metrics        │                        │ (has ensemble_  │
│                │                        │  dim attr)      │
└────────┬───────┘                        └────────┬────────┘
         │                                         │
    ┌────┴────┐                          ┌─────────┴────────┐
    ▼         ▼                          ▼                  ▼
┌──────┐  ┌──────┐                ┌──────────┐      ┌──────────────┐
│ MSE  │  │ MAE  │                │ CRPS     │      │ EnsembleMean │
│ RMSE │  │ Bias │                │ Energy   │      │ MSE          │
│ ACC  │  │ SEEPS│                │ Score    │      │ Variance     │
└──────┘  └──────┘                └──────────┘      └──────────────┘
                                        │
                                        ▼
                              ┌───────────────────┐
                              │ ThresholdMetric   │
                              │ (mixin)           │
                              └─────────┬─────────┘
                                        │
                        ┏━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━┓
                        ▼                               ▼
                ┌──────────────┐              ┌────────────────┐
                │ BrierScore   │              │ RPS            │
                │ Ignorance    │              │ RankHistogram  │
                └──────────────┘              └────────────────┘

regions.py: Region Classes
══════════════════════════════════════════════

                    ┌────────┐
                    │ Region │ (Base Class)
                    │ ABC    │
                    └────┬───┘
                         │
         ┏━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━┓
         ▼                               ▼
┌─────────────────┐           ┌──────────────────┐
│ SliceRegion     │           │ ExtraTropical    │
│ (lat/lon box)   │           │ Region           │
└─────────────────┘           └──────────────────┘
         │                               │
         ▼                               ▼
┌─────────────────┐           ┌──────────────────┐
│ LandRegion      │           │ CombinedRegion   │
│ (land mask)     │           │ (multi-region)   │
└─────────────────┘           └──────────────────┘

thresholds.py: Threshold Classes
══════════════════════════════════════════════

                 ┌───────────┐
                 │ Threshold │ (Base Class)
                 │ ABC       │
                 └─────┬─────┘
                       │
         ┏━━━━━━━━━━━━━┻━━━━━━━━━━━━━┓
         ▼                           ▼
┌──────────────────┐      ┌─────────────────────┐
│ QuantileThreshold│      │ GaussianQuantile    │
│ (use quantiles)  │      │ Threshold           │
│                  │      │ (use mean+std)      │
└──────────────────┘      └─────────────────────┘
```

## Data Flow for Different Metric Types

### 1. Deterministic Metric (MSE) Flow

```
Input: forecast[time, lat, lon, level], truth[time, lat, lon, level]

Step 1: Point-wise calculation
  error = forecast - truth
  squared_error = error ** 2

Step 2: Spatial averaging (weighted by cos(latitude))
  weights = cos(latitude) / mean(cos(latitude))
  mse_spatial = weighted_mean(squared_error, weights, dims=[lat, lon])
  → shape: [time, level]

Step 3: Time averaging
  mse = mean(mse_spatial, dim=time)
  → shape: [level]

Output: MSE for each level
```

### 2. Ensemble Metric (CRPS) Flow

```
Input: 
  forecast[time, realization, lat, lon, level]
  truth[time, lat, lon, level]

Step 1: Calculate skill (E|X - Y|)
  skill = mean(abs(forecast - truth), dim=realization)
  → shape: [time, lat, lon, level]

Step 2: Calculate spread (E|X - X'|) using PWM method
  sorted_forecast = sort(forecast, dim=realization)
  ranks = rank(forecast, dim=realization)
  spread = weighted_combination_of_sorted_values
  → shape: [time, lat, lon, level]

Step 3: Combine
  crps = skill - 0.5 * spread

Step 4: Spatial averaging
  crps_spatial = weighted_mean(crps, weights, dims=[lat, lon])

Step 5: Time averaging
  crps_final = mean(crps_spatial, dim=time)

Output: CRPS for each level
```

### 3. Threshold Metric (Brier Score) Flow

```
Input:
  forecast[time, realization, lat, lon, level]
  truth[time, lat, lon, level]
  climatology[dayofyear, hour, quantile, lat, lon, level]

Step 1: Compute threshold from climatology
  threshold = climatology.sel(
    dayofyear=truth.time.dt.dayofyear,
    hour=truth.time.dt.hour,
    quantile=0.67
  )
  → shape: [time, lat, lon, level]

Step 2: Binarize truth
  truth_binary = (truth > threshold).astype(float)
  → shape: [time, lat, lon, level]

Step 3: Calculate ensemble probability
  forecast_prob = mean((forecast > threshold), dim=realization)
  → shape: [time, lat, lon, level]

Step 4: Calculate Brier Score
  bs = (forecast_prob - truth_binary) ** 2
  → shape: [time, lat, lon, level]

Step 5: Spatial averaging
  bs_spatial = weighted_mean(bs, weights, dims=[lat, lon])

Step 6: Time averaging
  bs_final = mean(bs_spatial, dim=time)

Output: Brier Score for each level and quantile
```

## File Dependencies

```
evaluation.py
    ├── requires: config.py, schema.py, utils.py
    └── calls: metrics.py, regions.py
                    │
metrics.py ─────────┤
    ├── requires: numpy, scipy, xarray
    ├── uses: thresholds.py (for threshold metrics)
    ├── uses: regions.py (indirectly via evaluation)
    └── imports: utils.py (caching decorator)

regions.py
    └── requires: numpy, xarray

thresholds.py
    └── requires: scipy, xarray

scripts/evaluate.py
    └── requires: evaluation.py + all of the above
```

## Typical Import Pattern for Reuse

```python
# Minimal imports for basic metric calculation
from weatherbench2.metrics import MSE, RMSE, MAE
import xarray as xr

# For ensemble metrics
from weatherbench2.metrics import CRPS, EnergyScore, EnsembleMeanMSE

# For regional evaluation
from weatherbench2.regions import SliceRegion, ExtraTropicalRegion

# For probabilistic metrics
from weatherbench2.metrics import EnsembleBrierScore, EnsembleRPS
from weatherbench2.thresholds import QuantileThreshold

# For full evaluation pipeline
from weatherbench2.evaluation import evaluate_in_memory
from weatherbench2 import config

# For creating test data
from weatherbench2 import schema
```

## Performance Considerations

```
┌───────────────────────────────────────────────┐
│            Data Size                          │
├───────────────────────────────────────────────┤
│ Small (<1GB):   evaluate_in_memory()          │
│ Medium (1-10GB): evaluate_with_beam()         │
│                  + DirectRunner               │
│ Large (>10GB):   evaluate_with_beam()         │
│                  + DataflowRunner (GCP)       │
└───────────────────────────────────────────────┘

Memory optimization techniques:
- Chunking: Process time slices separately
- Dask: Lazy evaluation for large arrays
- Beam: Distributed processing across workers
- Spatial metrics: Skip spatial averaging to reduce memory
```

## Key Design Principles

1. **Modularity**: Each metric is self-contained
2. **Composability**: Metrics can be combined via mixins (e.g., ThresholdMetric)
3. **Scalability**: Same code works for small and large datasets (via chunking)
4. **Extensibility**: Easy to add new metrics by subclassing `Metric`
5. **Consistency**: All metrics follow same `compute()` / `compute_chunk()` interface

## Where to Start for Reuse

1. **Simple deterministic**: Start with `MSE`, `MAE` (lines 270-370 in metrics.py)
2. **Understanding spatial ops**: Study `get_lat_weights()`, `_spatial_average()` (lines 60-150)
3. **Ensemble basics**: Read `CRPS` implementation (lines 640-750)
4. **Custom metrics**: Follow the `Metric` base class pattern (lines 100-150)
5. **Full pipeline**: Check `evaluation.py` for orchestration patterns

Each component is designed to work independently, making it easy to extract and reuse just the parts you need!
