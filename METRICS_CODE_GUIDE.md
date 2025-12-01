# WeatherBench2 Metrics Code Structure Guide

This guide explains where to find and how to reuse the metric calculation logic from WeatherBench2 in your own projects.

## Project Structure Overview

```
weatherbench2/
├── weatherbench2/                  # Main Python package
│   ├── metrics.py                  # ⭐ Core metric implementations
│   ├── evaluation.py               # Evaluation workflow & pipeline
│   ├── regions.py                  # Regional masking/selection
│   ├── thresholds.py              # Threshold definitions for probabilistic metrics
│   ├── derived_variables.py       # Derived variable calculations
│   ├── utils.py                   # Utility functions
│   ├── config.py                  # Configuration classes
│   ├── schema.py                  # Data schema and conventions
│   ├── regridding.py              # Regridding utilities
│   └── *_test.py                  # Unit tests (great for usage examples!)
├── scripts/                        # Command-line evaluation scripts
│   └── evaluate.py                # Main evaluation script
└── docs/                          # Documentation
    └── source/
        └── evaluation.ipynb       # Tutorial notebook
```

## Core Components for Reuse

### 1. **metrics.py** - The Heart of the System ⭐

**Location**: `weatherbench2/metrics.py` (2127 lines)

This is the most important file containing all metric implementations. It's designed to be modular and reusable.

#### Key Classes and Their Location:

```python
# Line ~100-150: Base Infrastructure
class Metric:                                    # Base class for all metrics
    def compute_chunk(forecast, truth, region, skipna) -> xr.Dataset
    def compute(forecast, truth, region, skipna) -> xr.Dataset

# Line ~60-80: Spatial Weighting Functions
def get_lat_weights(ds: xr.Dataset) -> xr.DataArray
def _spatial_average(dataset, region, skipna) -> xr.Dataset
def _spatial_average_l2_norm(dataset, region, skipna) -> xr.Dataset

# DETERMINISTIC METRICS (Lines ~180-500)
class MSE(Metric):                               # Mean Squared Error
class RMSE(Metric):                              # Root Mean Squared Error  
class MAE(Metric):                               # Mean Absolute Error
class Bias(Metric):                              # Systematic bias
class ACC(Metric):                               # Anomaly Correlation Coefficient
class SEEPS(Metric):                             # Precipitation-specific metric
class WindVectorMSE(Metric):                     # Wind vector MSE

# ENSEMBLE METRICS (Lines ~500-1500)
class CRPS(EnsembleMetric):                      # Continuous Ranked Probability Score
class CRPSSpread(EnsembleMetric):               # CRPS spread component
class CRPSSkill(EnsembleMetric):                # CRPS skill component
class EnergyScore(EnsembleMetric):              # Multivariate CRPS
class EnergyScoreSpread(EnsembleMetric):
class EnergyScoreSkill(EnsembleMetric):
class EnsembleMeanMSE(EnsembleMetric):          # MSE of ensemble mean
class DebiasedEnsembleMeanMSE(EnsembleMetric):  # Bias-corrected version
class EnsembleVariance(EnsembleMetric):         # Ensemble spread measure
class EnsembleStddevSqrtBeforeTimeAvg(EnsembleMetric):

# PROBABILISTIC THRESHOLD METRICS (Lines ~1500-2000)
class EnsembleBrierScore(EnsembleMetric, ThresholdMetric):
class DebiasedEnsembleBrierScore(EnsembleMetric, ThresholdMetric):
class EnsembleIgnoranceScore(EnsembleMetric, ThresholdMetric):
class EnsembleRPS(EnsembleMetric, ThresholdMetric):  # Ranked Probability Score
class RankHistogram(EnsembleMetric):

# GAUSSIAN DISTRIBUTION METRICS (Lines ~1200-1400)
class GaussianCRPS(Metric):
class GaussianBrierScore(ThresholdMetric):
class GaussianIgnoranceScore(ThresholdMetric):
class GaussianRPS(ThresholdMetric):
class GaussianVariance(Metric):

# SPATIAL METRICS (without averaging, Lines scattered)
class SpatialMSE(Metric):
class SpatialMAE(Metric):
class SpatialBias(Metric):
class SpatialCRPS(EnsembleMetric):
class SpatialEnsembleMeanMSE(EnsembleMetric):
```

#### How to Reuse Individual Metrics:

**Example 1: Calculate MSE independently**
```python
from weatherbench2.metrics import MSE
import xarray as xr

# Load your data
forecast = xr.open_dataset('my_forecast.nc')
truth = xr.open_dataset('my_truth.nc')

# Calculate MSE
mse_metric = MSE()
result = mse_metric.compute(forecast, truth, skipna=False)

# Result is an xarray Dataset with MSE for each variable
print(result)
```

**Example 2: Calculate CRPS for ensemble forecast**
```python
from weatherbench2.metrics import CRPS

# forecast must have 'realization' dimension for ensembles
crps_metric = CRPS(ensemble_dim='realization')
result = crps_metric.compute(forecast, truth, skipna=False)
```

**Example 3: With regional masking**
```python
from weatherbench2.metrics import MSE
from weatherbench2.regions import SliceRegion

# Define a tropical region
tropics = SliceRegion(lat_slice=slice(-20, 20))

mse_metric = MSE()
result = mse_metric.compute(forecast, truth, region=tropics, skipna=False)
```

### 2. **regions.py** - Spatial Region Selection

**Location**: `weatherbench2/regions.py` (~130 lines)

Defines how to select geographic regions for evaluation.

```python
# Base class (Line ~20)
class Region:
    def apply(dataset, weights) -> tuple[xr.Dataset, xr.DataArray]

# Concrete implementations
class SliceRegion(Region):              # Lat-lon box selection
class ExtraTropicalRegion(Region):     # Exclude tropics (|lat| > 20°)
class LandRegion(Region):               # Land-only points
class CombinedRegion(Region):           # Combine multiple regions
```

**Reusage Example**:
```python
from weatherbench2.regions import SliceRegion, ExtraTropicalRegion, CombinedRegion

# North Atlantic
north_atlantic = SliceRegion(
    lat_slice=slice(20, 60),
    lon_slice=slice(-80, 0)
)

# Extra-tropical land only
from weatherbench2.regions import LandRegion
land_sea_mask = xr.open_dataarray('land_sea_mask.nc')
combined = CombinedRegion([
    ExtraTropicalRegion(),
    LandRegion(land_sea_mask, threshold=0.5)
])
```

### 3. **thresholds.py** - Threshold Definitions

**Location**: `weatherbench2/thresholds.py` (~180 lines)

For probabilistic metrics that need thresholds (Brier Score, RPS, etc.).

```python
# Base class
class Threshold:
    def compute(truth: xr.Dataset) -> xr.Dataset

# Implementations
class QuantileThreshold(Threshold):          # Use climatological quantiles
class GaussianQuantileThreshold(Threshold):  # Assume Gaussian distribution
```

**Reusage Example**:
```python
from weatherbench2.thresholds import QuantileThreshold
from weatherbench2.metrics import EnsembleBrierScore

# Load climatology with quantile information
climatology = xr.open_zarr('era5_climatology.zarr')

# Define thresholds at 33rd and 67th percentiles (terciles)
thresholds = [
    QuantileThreshold(climatology, quantile=0.33),
    QuantileThreshold(climatology, quantile=0.67),
]

# Calculate Brier Score for these thresholds
bs_metric = EnsembleBrierScore(
    ensemble_dim='realization',
    thresholds=thresholds
)
result = bs_metric.compute(forecast, truth)
```

### 4. **evaluation.py** - Evaluation Workflow

**Location**: `weatherbench2/evaluation.py` (~700 lines)

High-level evaluation orchestration. Two main evaluation functions:

```python
# Line ~500: In-memory evaluation (for smaller datasets)
def evaluate_in_memory(
    data_config: config.Data,
    eval_configs: dict[str, config.Eval],
    skipna: bool = False
) -> None

# Line ~700: Apache Beam pipeline (for large-scale evaluation)
def evaluate_with_beam(
    data_config: config.Data,
    eval_configs: dict[str, config.Eval],
    input_chunks: dict[str, int],
    runner: str,
    ...
) -> None

# Line ~350: Core metric computation loop
def _metric_and_region_loop(
    forecast: xr.Dataset,
    truth: xr.Dataset,
    eval_config: config.Eval,
    skipna: bool,
    compute_chunk: bool = False,
) -> xr.Dataset
```

**Reusage Example**:
```python
from weatherbench2.evaluation import evaluate_in_memory
from weatherbench2 import config
from weatherbench2.metrics import MSE, RMSE, ACC
from weatherbench2.regions import SliceRegion

# Configure data paths
paths = config.Paths(
    forecast='path/to/forecast.zarr',
    obs='path/to/truth.zarr',
    output_dir='./results/'
)

# Configure what to evaluate
selection = config.Selection(
    variables=['temperature', 'geopotential'],
    levels=[500, 700, 850],
    time_slice=slice('2020-01-01', '2020-12-31')
)

data_config = config.Data(paths=paths, selection=selection)

# Configure metrics and regions
climatology = xr.open_zarr('climatology.zarr')
eval_configs = {
    'deterministic': config.Eval(
        metrics={
            'mse': MSE(),
            'rmse': RMSE(),
            'acc': ACC(climatology=climatology)
        },
        regions={
            'global': SliceRegion(),
            'tropics': SliceRegion(lat_slice=slice(-20, 20))
        }
    )
}

# Run evaluation
evaluate_in_memory(data_config, eval_configs, skipna=False)
```

### 5. **Helper Utilities**

#### **utils.py** - Utility Functions
```python
def dataset_safe_lru_cache(maxsize=None)  # Cache for xarray operations
def make_probabilistic_climatology(...)   # Create probabilistic climatology
```

#### **schema.py** - Data Conventions
```python
def apply_time_conventions(forecast, by_init) -> xr.Dataset
def mock_truth_data(...)      # Create test data
def mock_forecast_data(...)   # Create test forecast
```

## Complete Minimal Example

Here's a complete standalone example showing how to use the core metrics:

```python
#!/usr/bin/env python3
"""Standalone example using WeatherBench2 metrics."""

import numpy as np
import xarray as xr
from weatherbench2.metrics import MSE, CRPS, ACC
from weatherbench2.regions import SliceRegion
from weatherbench2 import schema

# Create mock data for demonstration
truth = schema.mock_truth_data(
    variables_3d=['temperature'],
    levels=[500, 700],
    time_start='2020-01-01',
    time_stop='2020-01-03',
    spatial_resolution_in_degrees=10.0
)

forecast = schema.mock_forecast_data(
    variables_3d=['temperature'],
    levels=[500, 700],
    time_start='2020-01-01',
    time_stop='2020-01-03',
    lead_start='0 day',
    lead_stop='2 day',
    spatial_resolution_in_degrees=10.0,
    ensemble_size=10  # For CRPS
)

# Add some variation to make it realistic
truth = truth + np.random.randn(*truth['temperature'].shape) * 2
forecast = forecast + np.random.randn(*forecast['temperature'].shape) * 3

# Example 1: Calculate MSE globally
mse = MSE()
mse_result = mse.compute(forecast, truth)
print("MSE (global):", mse_result['temperature'].values)

# Example 2: Calculate MSE for tropics only
tropics = SliceRegion(lat_slice=slice(-20, 20))
mse_tropics = mse.compute(forecast, truth, region=tropics)
print("MSE (tropics):", mse_tropics['temperature'].values)

# Example 3: Calculate CRPS for ensemble
crps = CRPS(ensemble_dim='realization')
crps_result = crps.compute(forecast, truth)
print("CRPS:", crps_result['temperature'].values)

# Example 4: ACC requires climatology
climatology = schema.mock_hourly_climatology_data(
    variables_3d=['temperature'],
    levels=[500, 700],
    spatial_resolution_in_degrees=10.0
)
acc = ACC(climatology=climatology)
acc_result = acc.compute(forecast, truth)
print("ACC:", acc_result['temperature'].values)
```

## Testing and Validation

All metrics have comprehensive unit tests that serve as excellent usage examples:

- **`weatherbench2/metrics_test.py`**: 1441 lines of metric tests
- **`weatherbench2/evaluation_test.py`**: End-to-end evaluation tests
- **`weatherbench2/regions_test.py`**: Region selection tests

**Finding usage patterns**:
```bash
# Search for how a specific metric is used in tests
grep -n "CRPS" weatherbench2/metrics_test.py

# Look at test examples
python -m pytest weatherbench2/metrics_test.py::MetricsTest::test_crps -v
```

## Data Requirements

For metrics to work, your xarray Datasets must have:

**Forecast Dataset**:
- Dimensions: `time`, `latitude`, `longitude`, `level` (optional)
- For ensembles: add `realization` dimension
- For by-init forecasts: `init_time` and `lead_time` instead of `time`

**Truth Dataset**:
- Dimensions: `time`, `latitude`, `longitude`, `level` (optional)
- Must match forecast spatial coordinates

**Climatology Dataset** (for ACC, thresholds):
- Dimensions: `dayofyear`, `hour` (optional), `latitude`, `longitude`, `level` (optional)
- Variables: either same names as forecast, or with `_mean`, `_std`, `_quantile` suffixes

## Key Functions to Import

For a minimal metric calculation toolkit, import these:

```python
# Core metrics
from weatherbench2.metrics import (
    MSE, RMSE, MAE, Bias, ACC,           # Deterministic
    CRPS, EnergyScore,                   # Ensemble basic
    EnsembleMeanMSE, EnsembleVariance,   # Ensemble statistics
    EnsembleBrierScore, EnsembleRPS,     # Probabilistic
    get_lat_weights,                      # Spatial weighting
)

# Regions
from weatherbench2.regions import (
    SliceRegion, ExtraTropicalRegion, LandRegion, CombinedRegion
)

# Thresholds
from weatherbench2.thresholds import (
    QuantileThreshold, GaussianQuantileThreshold
)

# Utilities
from weatherbench2 import schema  # For creating test data
from weatherbench2 import utils    # Helper functions
```

## Installation for Reuse

To use these metrics in your own project:

```bash
# Option 1: Install from GitHub
pip install git+https://github.com/google-research/weatherbench2.git

# Option 2: Clone and install in development mode
git clone https://github.com/google-research/weatherbench2.git
cd weatherbench2
pip install -e .

# Option 3: Copy just the needed files
# Minimal set: metrics.py, regions.py, thresholds.py, utils.py
```

## Dependencies

The metrics rely on these core libraries:
- `xarray`: Dataset manipulation
- `numpy`: Numerical operations  
- `scipy`: Statistical functions (for CRPS, Gaussian metrics)
- `apache_beam`: For distributed evaluation (optional)

## Best Practices for Reuse

1. **Start with simple metrics**: Begin with `MSE`, `RMSE`, `Bias` before moving to complex ones
2. **Test with mock data**: Use `schema.mock_*_data()` functions for testing
3. **Check unit tests**: `metrics_test.py` has examples for every metric
4. **Understand chunking**: For large datasets, use `compute_chunk()` instead of `compute()`
5. **Spatial weighting matters**: Always use `get_lat_weights()` for proper global averaging
6. **Region flexibility**: Create custom regions by subclassing `Region`

## Customization

To create your own metric:

```python
from weatherbench2.metrics import Metric
import xarray as xr

class MyCustomMetric(Metric):
    def compute_chunk(self, forecast, truth, region=None, skipna=False):
        # Your metric logic here
        error = forecast - truth
        custom_score = (error ** 3).abs()  # Example: cubic error
        
        # Apply spatial averaging (from metrics.py)
        from weatherbench2.metrics import _spatial_average
        return _spatial_average(custom_score, region=region, skipna=skipna)

# Use it
my_metric = MyCustomMetric()
result = my_metric.compute(forecast, truth)
```

## Summary

**For reusing metrics in your project:**

1. **Primary file**: `weatherbench2/metrics.py` - Contains all metric implementations
2. **Supporting files**: `regions.py`, `thresholds.py`, `utils.py`
3. **High-level API**: `evaluation.py` for complete evaluation workflows
4. **Examples**: `metrics_test.py` and `docs/source/evaluation.ipynb`

The code is well-structured with clear class hierarchies, making it easy to:
- Use individual metrics standalone
- Extend with custom metrics
- Integrate into your own evaluation pipelines
- Scale from small to large datasets

Each metric is self-contained and follows the same interface (`compute()` and `compute_chunk()`), making them easy to understand and reuse.
