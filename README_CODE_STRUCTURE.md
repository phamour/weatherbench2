# WeatherBench2 Code Structure Summary

## 📚 Documentation Files Created

I've created comprehensive documentation to help you understand and reuse the WeatherBench2 metrics:

1. **METRICS_CODE_GUIDE.md** - Detailed code structure guide
2. **QUICK_REFERENCE.md** - Quick lookup for metrics and line numbers  
3. **ARCHITECTURE_DIAGRAM.md** - Visual architecture and data flow
4. **examples_standalone_metrics.py** - Runnable code examples

## 🎯 Quick Navigation Guide

### If You Want To...

**Calculate a basic metric (MSE, RMSE, MAE)**
→ See: `metrics.py` lines 270-370
→ Example: `examples_standalone_metrics.py` Example 1

**Evaluate by region (tropics, land, etc.)**
→ See: `regions.py` full file (130 lines)
→ Example: `examples_standalone_metrics.py` Example 2

**Work with ensemble forecasts (CRPS)**
→ See: `metrics.py` lines 640-900
→ Example: `examples_standalone_metrics.py` Example 3

**Use anomaly correlation (ACC)**
→ See: `metrics.py` lines 390-450
→ Example: `examples_standalone_metrics.py` Example 4

**Calculate probabilistic metrics (Brier Score, RPS)**
→ See: `metrics.py` lines 1600-1900
→ Example: `examples_standalone_metrics.py` Example 5

**Create a custom metric**
→ See: `metrics.py` lines 100-150 (base class)
→ Example: `examples_standalone_metrics.py` Example 6

**Generate spatial maps (no averaging)**
→ See: `metrics.py` search for "Spatial" classes
→ Example: `examples_standalone_metrics.py` Example 7

**Understand the full evaluation pipeline**
→ See: `evaluation.py` lines 350-700
→ Tutorial: `docs/source/evaluation.ipynb`

## 📁 Core Files for Reuse

### Primary Files (Essential)

```
weatherbench2/metrics.py (2127 lines) ⭐⭐⭐
  ├── All metric implementations
  ├── Spatial weighting functions
  └── Base classes

weatherbench2/regions.py (130 lines) ⭐⭐
  └── Geographic region selection

weatherbench2/thresholds.py (180 lines) ⭐⭐
  └── Threshold definitions for probabilistic metrics
```

### Supporting Files (Optional but Useful)

```
weatherbench2/evaluation.py (700 lines) ⭐
  └── High-level orchestration

weatherbench2/utils.py
  └── Helper functions

weatherbench2/schema.py
  └── Mock data for testing

weatherbench2/config.py
  └── Configuration classes
```

## 🔍 Line-by-Line Location Map

### metrics.py - THE MAIN FILE

```
Lines 1-60:      Imports and constants
Lines 60-100:    Spatial operations (get_lat_weights, _spatial_average)
Lines 100-150:   Base Metric class
Lines 180-270:   Wind vector metrics
Lines 270-370:   Basic deterministic (MSE, MAE, Bias)
Lines 370-490:   ACC, SEEPS
Lines 490-640:   Helper functions for ensemble metrics
Lines 640-900:   CRPS and components
Lines 900-1000:  Energy Score
Lines 1000-1200: Ensemble mean/variance metrics
Lines 1200-1400: Gaussian distribution metrics
Lines 1400-1600: Helper functions for probabilistic metrics
Lines 1600-1750: Brier Score
Lines 1750-1850: Ignorance Score
Lines 1850-1950: RPS (Ranked Probability Score)
Lines 1950-2127: Rank Histogram and calibration metrics
```

### Searching for Specific Implementations

```bash
# Find a specific metric class
grep -n "^class MSE" weatherbench2/metrics.py
grep -n "^class CRPS" weatherbench2/metrics.py

# Find all ensemble metrics
grep -n "class.*Ensemble" weatherbench2/metrics.py

# Find spatial operations
grep -n "def.*spatial" weatherbench2/metrics.py

# Find all metric classes
grep -n "^class.*Metric" weatherbench2/metrics.py
```

## 💡 Reuse Patterns

### Pattern 1: Extract Single Metric

```python
# Minimal dependencies
from weatherbench2.metrics import MSE
import xarray as xr

# Your data
forecast = xr.open_dataset('my_forecast.nc')
truth = xr.open_dataset('my_truth.nc')

# Calculate
metric = MSE()
result = metric.compute(forecast, truth)
```

### Pattern 2: Build Your Own Pipeline

```python
from weatherbench2.metrics import MSE, CRPS, ACC
from weatherbench2.regions import SliceRegion

# Define metrics
metrics = {
    'mse': MSE(),
    'crps': CRPS(ensemble_dim='member'),
    'acc': ACC(climatology=my_climatology)
}

# Define regions
regions = {
    'global': SliceRegion(),
    'tropics': SliceRegion(lat_slice=slice(-20, 20))
}

# Calculate all combinations
results = {}
for metric_name, metric in metrics.items():
    for region_name, region in regions.items():
        key = f"{metric_name}_{region_name}"
        results[key] = metric.compute(forecast, truth, region=region)
```

### Pattern 3: Use Full Framework

```python
from weatherbench2.evaluation import evaluate_in_memory
from weatherbench2 import config

# Configure
data_config = config.Data(...)
eval_configs = {'deterministic': config.Eval(...)}

# Run
evaluate_in_memory(data_config, eval_configs)
```

## 🧪 Testing Your Integration

Use the test files as templates:

```python
# Look at actual usage in tests
weatherbench2/metrics_test.py        # Line-by-line metric tests
weatherbench2/evaluation_test.py     # End-to-end pipeline tests
weatherbench2/regions_test.py        # Region selection tests
```

## 📊 Metric Decision Tree

```
Do you have ensemble forecasts?
│
├─ No → Use deterministic metrics
│   ├─ Basic error: MSE, RMSE, MAE, Bias
│   ├─ Skill score: ACC (needs climatology)
│   └─ Precipitation: SEEPS
│
└─ Yes → Use ensemble metrics
    ├─ Overall skill: CRPS, Energy Score
    ├─ Ensemble stats: EnsembleMeanMSE, EnsembleVariance
    └─ Probabilistic events: Brier Score, RPS, Ignorance Score
        └─ (requires thresholds from climatology)
```

## 🎓 Learning Path

### Beginner
1. Read: `QUICK_REFERENCE.md`
2. Run: `examples_standalone_metrics.py` Example 1
3. Study: `metrics.py` lines 270-370 (MSE, MAE, Bias)

### Intermediate
4. Read: `ARCHITECTURE_DIAGRAM.md`
5. Run: `examples_standalone_metrics.py` Examples 2-3
6. Study: `metrics.py` lines 640-900 (CRPS)
7. Explore: `regions.py` and `thresholds.py`

### Advanced
8. Read: `METRICS_CODE_GUIDE.md` in full
9. Run: All examples in `examples_standalone_metrics.py`
10. Study: `evaluation.py` for pipeline patterns
11. Study: `metrics_test.py` for edge cases
12. Create: Your own custom metric

## 🔧 Installation for Reuse

```bash
# Option 1: Install from GitHub
pip install git+https://github.com/google-research/weatherbench2.git

# Option 2: Development installation
git clone https://github.com/google-research/weatherbench2.git
cd weatherbench2
pip install -e .

# Option 3: Copy only what you need
# Minimal: metrics.py, regions.py, thresholds.py, utils.py
```

## 📦 Dependencies

Core requirements:
- xarray (data structure)
- numpy (numerical operations)
- scipy (statistical functions)
- optional: apache_beam (distributed processing)

## 🎨 Customization Examples

### Add a New Deterministic Metric

```python
from weatherbench2.metrics import Metric, _spatial_average

class MyMetric(Metric):
    def compute_chunk(self, forecast, truth, region=None, skipna=False):
        # Your formula here
        error = forecast - truth
        custom_score = your_function(error)
        return _spatial_average(custom_score, region=region, skipna=skipna)
```

### Add a New Region Type

```python
from weatherbench2.regions import Region

class PolarRegion(Region):
    def apply(self, dataset, weights):
        # Select high latitudes
        is_polar = (abs(dataset.latitude) > 60)
        return dataset, weights * is_polar.astype(float)
```

### Add a New Threshold Type

```python
from weatherbench2.thresholds import Threshold

class AbsoluteThreshold(Threshold):
    def __init__(self, value):
        self.value = value
        
    def compute(self, truth):
        # Return constant threshold
        return xr.full_like(truth, self.value)
```

## 📈 Performance Tips

1. **Memory**: Use `compute_chunk()` instead of `compute()` for large data
2. **Speed**: Use `skipna=False` when possible (faster)
3. **Scale**: Use Apache Beam for datasets >10GB
4. **Cache**: Use `utils.dataset_safe_lru_cache` for repeated operations
5. **Parallel**: Process multiple metrics/regions in parallel

## 🐛 Common Issues

**Issue**: "KeyError: variable not found"
→ Check variable names match between forecast and truth

**Issue**: "Coordinates don't match"
→ Ensure lat/lon grids are identical (use regridding.py)

**Issue**: "Ensemble dimension not found"
→ Check ensemble_dim parameter matches your data

**Issue**: "Climatology time mismatch"
→ Climatology needs dayofyear and hour coordinates

## 📚 Additional Resources

- **Paper**: https://arxiv.org/abs/2308.15560
- **Data Guide**: https://weatherbench2.readthedocs.io/en/latest/data-guide.html
- **API Docs**: https://weatherbench2.readthedocs.io/en/latest/api.html
- **GitHub**: https://github.com/google-research/weatherbench2

## 🎯 Summary

**For quick reuse:**
1. Import from `weatherbench2.metrics`
2. Choose your metric class
3. Call `metric.compute(forecast, truth)`
4. Get xarray Dataset with results

**The code is:**
- ✅ Modular (each metric self-contained)
- ✅ Well-tested (1400+ lines of tests)
- ✅ Documented (extensive docstrings)
- ✅ Scalable (works from laptop to cloud)
- ✅ Extensible (easy to add custom metrics)

**Key insight:** 
Everything in `metrics.py` is designed to be reusable. The evaluation pipeline (`evaluation.py`) is optional - you can use metrics directly in your own code!

---

## 📝 Quick Command Reference

```bash
# View the main metric file
less weatherbench2/metrics.py

# Search for a specific metric
grep -n "class CRPS" weatherbench2/metrics.py

# Find all ensemble metrics
grep "class.*Ensemble" weatherbench2/metrics.py

# Run examples
python examples_standalone_metrics.py

# Run specific example
python -c "from examples_standalone_metrics import example_basic_mse; example_basic_mse()"

# Run tests
python -m pytest weatherbench2/metrics_test.py -v

# Generate documentation
cd docs && make html
```

## 🚀 Next Steps

1. **Skim** this file to understand the structure
2. **Read** QUICK_REFERENCE.md for specific line numbers
3. **Run** examples_standalone_metrics.py to see it in action
4. **Study** the specific metrics you need in metrics.py
5. **Adapt** the examples to your own data
6. **Extend** by creating custom metrics as needed

Good luck with your project! The WeatherBench2 codebase is well-structured and designed for reuse. Start with the simple metrics and work your way up to the complex ones.
