# WeatherBench2 Metrics Quick Reference

## 📂 File Location Map

```
weatherbench2/metrics.py (2127 lines) - THE MAIN FILE ⭐
│
├── Lines 60-100: Spatial Weighting & Averaging
│   ├── get_lat_weights()              → Calculate latitude weights
│   ├── _spatial_average()             → Weighted spatial mean
│   └── _spatial_average_l2_norm()     → Weighted L2 norm
│
├── Lines 100-150: Base Classes
│   └── Metric                         → Base class for all metrics
│       ├── compute_chunk()            → Process one time chunk
│       └── compute()                  → Full evaluation with time averaging
│
├── Lines 180-500: Deterministic Metrics
│   ├── MSE                           → Mean Squared Error
│   ├── RMSE                          → Root MSE (sqrt before time avg)
│   ├── MAE                           → Mean Absolute Error
│   ├── Bias                          → Systematic error
│   ├── ACC                           → Anomaly Correlation Coefficient
│   ├── SEEPS                         → Precipitation metric
│   ├── WindVectorMSE                 → Wind vector error
│   ├── SpatialMSE                    → MSE without spatial averaging
│   ├── SpatialMAE                    → MAE without spatial averaging
│   └── SpatialBias                   → Bias without spatial averaging
│
├── Lines 500-1200: Ensemble Metrics (Base)
│   ├── EnsembleMetric                → Base class for ensemble metrics
│   ├── CRPS                          → Continuous Ranked Probability Score
│   │   ├── CRPSSpread                → E|X - X'|
│   │   └── CRPSSkill                 → E|X - Y|
│   ├── EnergyScore                   → Multivariate CRPS
│   │   ├── EnergyScoreSpread         → E‖X - X'‖
│   │   └── EnergyScoreSkill          → E‖X - Y‖
│   ├── EnsembleMeanMSE               → MSE of ensemble mean
│   ├── DebiasedEnsembleMeanMSE       → Unbiased version
│   ├── EnsembleVariance              → Ensemble spread
│   ├── EnsembleStddev...             → Standard deviation
│   └── Spatial versions of above     → Without spatial averaging
│
├── Lines 1200-1500: Gaussian Distribution Metrics
│   ├── GaussianCRPS                  → CRPS for Gaussian forecasts
│   ├── GaussianBrierScore            → Brier score for Gaussian
│   ├── GaussianIgnoranceScore        → Ignorance score for Gaussian
│   ├── GaussianRPS                   → RPS for Gaussian
│   └── GaussianVariance              → Variance of Gaussian forecast
│
├── Lines 1500-2000: Probabilistic Threshold Metrics
│   ├── ThresholdMetric               → Base for threshold-based metrics
│   ├── EnsembleBrierScore            → Binary event probability
│   ├── DebiasedEnsembleBrierScore    → Unbiased version
│   ├── EnsembleIgnoranceScore        → Logarithmic score
│   ├── EnsembleRPS                   → Ranked probability score
│   └── Spatial versions              → Without spatial averaging
│
└── Lines 2000-2127: Calibration Metrics
    ├── RankHistogram                  → Ensemble rank distribution
    └── central_reliability()          → Reliability diagram
```

## 📊 Metric Formula Quick Reference

### Deterministic Metrics

| Metric | Formula | Lines | Import |
|--------|---------|-------|--------|
| **MSE** | `spatial_avg[(forecast - truth)²]` | ~270 | `from weatherbench2.metrics import MSE` |
| **RMSE** | `√(time_avg(MSE))` | ~240 | `from weatherbench2.metrics import RMSESqrtBeforeTimeAvg` |
| **MAE** | `spatial_avg[|forecast - truth|]` | ~330 | `from weatherbench2.metrics import MAE` |
| **Bias** | `spatial_avg[forecast - truth]` | ~360 | `from weatherbench2.metrics import Bias` |
| **ACC** | `cov(anom_fcst, anom_truth) / (σ_fcst × σ_truth)` | ~390 | `from weatherbench2.metrics import ACC` |

### Ensemble Metrics

| Metric | Formula | Lines | Import |
|--------|---------|-------|--------|
| **CRPS** | `E|X-Y| - 0.5×E|X-X'|` | ~640 | `from weatherbench2.metrics import CRPS` |
| **Energy Score** | `E‖X-Y‖ - 0.5×E‖X-X'‖` | ~1000 | `from weatherbench2.metrics import EnergyScore` |
| **Ens Mean MSE** | `spatial_avg[(truth - mean(ens))²]` | ~980 | `from weatherbench2.metrics import EnsembleMeanMSE` |
| **Ens Variance** | `spatial_avg[var(ensemble)]` | ~950 | `from weatherbench2.metrics import EnsembleVariance` |

### Probabilistic Metrics

| Metric | Formula | Lines | Import |
|--------|---------|-------|--------|
| **Brier Score** | `(P_forecast - P_observed)²` | ~1600 | `from weatherbench2.metrics import EnsembleBrierScore` |
| **RPS** | `Σ(CDF_fcst - CDF_obs)²` | ~1850 | `from weatherbench2.metrics import EnsembleRPS` |
| **Ignorance** | `-log(realized_probability)` | ~1750 | `from weatherbench2.metrics import EnsembleIgnoranceScore` |

## 🎯 Common Usage Patterns

### Pattern 1: Simple Deterministic Metric
```python
from weatherbench2.metrics import MSE

forecast = xr.open_dataset('forecast.nc')
truth = xr.open_dataset('truth.nc')

metric = MSE()
result = metric.compute(forecast, truth, skipna=False)
# Returns: xr.Dataset with MSE for each variable, averaged over time and space
```

### Pattern 2: With Regional Masking
```python
from weatherbench2.metrics import RMSE
from weatherbench2.regions import SliceRegion

tropics = SliceRegion(lat_slice=slice(-20, 20))
metric = RMSE()
result = metric.compute(forecast, truth, region=tropics)
# Returns: RMSE for tropical region only
```

### Pattern 3: Ensemble Metric
```python
from weatherbench2.metrics import CRPS

# forecast must have 'realization' dimension
metric = CRPS(ensemble_dim='realization')
result = metric.compute(forecast, truth)
# Returns: CRPS averaged over ensemble, space, and time
```

### Pattern 4: Probabilistic with Thresholds
```python
from weatherbench2.metrics import EnsembleBrierScore
from weatherbench2.thresholds import QuantileThreshold

climatology = xr.open_zarr('climatology.zarr')
thresholds = [
    QuantileThreshold(climatology, quantile=0.33),
    QuantileThreshold(climatology, quantile=0.67),
]

metric = EnsembleBrierScore(
    ensemble_dim='realization',
    thresholds=thresholds
)
result = metric.compute(forecast, truth)
# Returns: Brier scores for each threshold (adds 'quantile' dimension)
```

### Pattern 5: Chunk-wise Processing (Large Data)
```python
from weatherbench2.metrics import MSE

metric = MSE()

# For each time chunk:
chunk_result = metric.compute_chunk(forecast_chunk, truth_chunk)

# Aggregate all chunks:
final_result = xr.concat(chunk_results, dim='time').mean('time')
```

## 🗺️ Related Files

| File | Purpose | Key Contents |
|------|---------|--------------|
| **regions.py** (130 lines) | Spatial regions | `SliceRegion`, `ExtraTropicalRegion`, `LandRegion`, `CombinedRegion` |
| **thresholds.py** (180 lines) | Threshold definitions | `QuantileThreshold`, `GaussianQuantileThreshold` |
| **evaluation.py** (700 lines) | Orchestration | `evaluate_in_memory()`, `evaluate_with_beam()`, `_metric_and_region_loop()` |
| **config.py** | Configuration classes | `Data`, `Eval`, `Selection`, `Paths` |
| **utils.py** | Utilities | `random_like()`, `make_probabilistic_climatology()` |
| **schema.py** | Data conventions | `mock_truth_data()`, `mock_forecast_data()`, `apply_time_conventions()` |

## 🧪 Testing & Examples

| File | Purpose | Location |
|------|---------|----------|
| **metrics_test.py** | Unit tests (1441 lines) | `weatherbench2/metrics_test.py` |
| **evaluation.ipynb** | Tutorial notebook | `docs/source/evaluation.ipynb` |
| **evaluate.py** | CLI script | `scripts/evaluate.py` |

## 🔍 Finding Specific Code

### Search by Metric Type
```bash
# Find all CRPS-related code
grep -n "class.*CRPS" weatherbench2/metrics.py

# Find ensemble metrics
grep -n "class.*Ensemble" weatherbench2/metrics.py

# Find Gaussian metrics
grep -n "class.*Gaussian" weatherbench2/metrics.py
```

### Find by Functionality
```bash
# Spatial averaging
grep -n "_spatial_average" weatherbench2/metrics.py

# Latitude weighting
grep -n "get_lat_weights" weatherbench2/metrics.py

# Threshold computation
grep -n "def compute" weatherbench2/thresholds.py
```

## 💡 Design Patterns

### 1. Base Class Pattern
All metrics inherit from `Metric` base class:
```python
class Metric:
    def compute_chunk(forecast, truth, region, skipna) -> xr.Dataset
    def compute(forecast, truth, region, skipna) -> xr.Dataset
```

### 2. Ensemble Metrics Pattern
Ensemble metrics inherit from `EnsembleMetric`:
```python
class EnsembleMetric(Metric):
    ensemble_dim: str = "realization"
    
    def _ensemble_slice(ds, slice_obj) -> xr.Dataset
```

### 3. Threshold Metrics Pattern
Use mixin with `ThresholdMetric`:
```python
class EnsembleBrierScore(EnsembleMetric, ThresholdMetric):
    thresholds: Sequence[Threshold]
    
    def _map_over_thresholds(...)
```

### 4. Region Application Pattern
```python
class Region:
    def apply(dataset, weights) -> tuple[xr.Dataset, xr.DataArray]
```

## 🎓 Learning Path

1. **Start here**: `docs/source/evaluation.ipynb` - Basic tutorial
2. **Simple metrics**: Look at `MSE`, `MAE`, `Bias` (~lines 270-370)
3. **Spatial operations**: Study `get_lat_weights()`, `_spatial_average()` (~lines 60-150)
4. **Ensemble basics**: Read `CRPS`, `EnergyScore` (~lines 640-750)
5. **Advanced**: `EnsembleBrierScore`, `RankHistogram` (~lines 1600+)
6. **Full pipeline**: Study `evaluation.py` and `evaluate.py` script

## 📦 Minimal Import Set

For basic metric calculation:
```python
from weatherbench2.metrics import (
    MSE, MAE, Bias,              # Basic deterministic
    CRPS, EnsembleMeanMSE,       # Basic ensemble
    get_lat_weights,              # Spatial weighting
)
from weatherbench2.regions import SliceRegion
from weatherbench2 import schema  # For testing
```

## 🚀 Quick Start Template

```python
#!/usr/bin/env python3
import xarray as xr
from weatherbench2.metrics import MSE
from weatherbench2 import schema

# Load or create data
forecast = xr.open_dataset('my_forecast.nc')  # or use schema.mock_forecast_data()
truth = xr.open_dataset('my_truth.nc')        # or use schema.mock_truth_data()

# Calculate metric
metric = MSE()
result = metric.compute(forecast, truth, skipna=False)

# Save or analyze
result.to_netcdf('results.nc')
print(result)
```

---

**Key Takeaway**: The entire metric calculation logic is primarily in `weatherbench2/metrics.py`. Start there, then branch out to `regions.py` and `thresholds.py` as needed. Everything follows the same `Metric` base class interface, making it highly reusable!
