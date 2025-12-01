#!/usr/bin/env python3
"""
Standalone Examples: Using WeatherBench2 Metrics in Your Own Project

This file shows practical examples of extracting and using specific
metric calculation functions from WeatherBench2 in your own projects.

Each example is self-contained and shows:
1. What to import
2. How to prepare data
3. How to call the metric
4. What output to expect
"""

import numpy as np
import xarray as xr

# ==============================================================================
# EXAMPLE 1: Basic MSE Calculation (Most Common Use Case)
# ==============================================================================

def example_basic_mse():
    """Calculate MSE between forecast and truth."""
    print("=" * 70)
    print("EXAMPLE 1: Basic MSE Calculation")
    print("=" * 70)
    
    # Import from WeatherBench2
    from weatherbench2.metrics import MSE
    from weatherbench2 import schema
    
    # Create sample data (replace with your actual data loading)
    forecast = schema.mock_forecast_data(
        variables_3d=['temperature', 'geopotential'],
        variables_2d=[],
        levels=[500, 700, 850],
        time_start='2020-01-01',
        time_stop='2020-01-05',
        lead_stop='2 days',
        spatial_resolution_in_degrees=10.0
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['temperature', 'geopotential'],
        variables_2d=[],
        levels=[500, 700, 850],
        time_start='2020-01-01',
        time_stop='2020-01-05',
        spatial_resolution_in_degrees=10.0
    )
    
    # Add realistic noise
    forecast = forecast + np.random.randn(*forecast['temperature'].shape).clip(-5, 5)
    truth = truth + np.random.randn(*truth['temperature'].shape).clip(-2, 2)
    
    # Calculate MSE
    mse_metric = MSE()
    result = mse_metric.compute(forecast, truth, skipna=False)
    
    print(f"\nInput shapes:")
    print(f"  Forecast: {forecast['temperature'].shape}")
    print(f"  Truth: {truth['temperature'].shape}")
    print(f"\nOutput dimensions: {dict(result.dims)}")
    print(f"\nMSE Results:")
    print(f"  Temperature MSE: {float(result['temperature'].mean()):.4f}")
    print(f"  Geopotential MSE: {float(result['geopotential'].mean()):.4f}")
    
    # Calculate RMSE (sqrt after time averaging)
    rmse = np.sqrt(result)
    print(f"\nRMSE Results:")
    print(f"  Temperature RMSE: {float(rmse['temperature'].mean()):.4f}")
    print(f"  Geopotential RMSE: {float(rmse['geopotential'].mean()):.4f}")
    
    return result


# ==============================================================================
# EXAMPLE 2: Regional Evaluation (Tropics vs Extra-tropics)
# ==============================================================================

def example_regional_evaluation():
    """Calculate metrics for different geographic regions."""
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Regional Evaluation")
    print("=" * 70)
    
    from weatherbench2.metrics import MSE, MAE
    from weatherbench2.regions import SliceRegion, ExtraTropicalRegion
    from weatherbench2 import schema
    
    # Create data
    forecast = schema.mock_forecast_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[500],
        time_start='2020-01-01',
        time_stop='2020-02-01',
        lead_stop='1 day',
        spatial_resolution_in_degrees=5.0
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[500],
        time_start='2020-01-01',
        time_stop='2020-02-01',
        spatial_resolution_in_degrees=5.0
    )
    
    forecast = forecast + np.random.randn(*forecast['temperature'].shape)
    truth = truth + np.random.randn(*truth['temperature'].shape) * 0.5
    
    # Define regions
    regions = {
        'global': SliceRegion(),
        'tropics': SliceRegion(lat_slice=slice(-20, 20)),
        'northern_mid_latitudes': SliceRegion(lat_slice=slice(30, 60)),
        'southern_mid_latitudes': SliceRegion(lat_slice=slice(-60, -30)),
        'extra_tropics': ExtraTropicalRegion(),
    }
    
    # Calculate MSE for each region
    mse_metric = MSE()
    print("\nMSE by Region:")
    for region_name, region in regions.items():
        result = mse_metric.compute(forecast, truth, region=region)
        mse_value = float(result['temperature'].mean())
        print(f"  {region_name:25s}: {mse_value:.4f}")
    
    # Calculate MAE for comparison
    mae_metric = MAE()
    print("\nMAE by Region:")
    for region_name, region in regions.items():
        result = mae_metric.compute(forecast, truth, region=region)
        mae_value = float(result['temperature'].mean())
        print(f"  {region_name:25s}: {mae_value:.4f}")


# ==============================================================================
# EXAMPLE 3: Ensemble Forecast Evaluation (CRPS)
# ==============================================================================

def example_ensemble_crps():
    """Calculate CRPS for ensemble forecasts."""
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Ensemble Forecast Evaluation (CRPS)")
    print("=" * 70)
    
    from weatherbench2.metrics import CRPS, CRPSSpread, CRPSSkill
    from weatherbench2 import schema
    
    # Create ensemble forecast (10 members)
    ensemble_size = 10
    forecast = schema.mock_forecast_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[500, 850],
        time_start='2020-01-01',
        time_stop='2020-01-10',
        lead_stop='5 days',
        spatial_resolution_in_degrees=15.0,
        ensemble_size=ensemble_size
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[500, 850],
        time_start='2020-01-01',
        time_stop='2020-01-10',
        spatial_resolution_in_degrees=15.0
    )
    
    # Add ensemble spread (each member slightly different)
    for i in range(ensemble_size):
        forecast['temperature'][{'realization': i}] = (
            forecast['temperature'][{'realization': i}] + 
            np.random.randn(*truth['temperature'].shape) * (i + 1) * 0.3
        )
    
    print(f"\nEnsemble setup:")
    print(f"  Number of members: {ensemble_size}")
    print(f"  Forecast shape: {forecast['temperature'].shape}")
    print(f"  Truth shape: {truth['temperature'].shape}")
    
    # Calculate CRPS components
    crps = CRPS(ensemble_dim='realization')
    crps_spread = CRPSSpread(ensemble_dim='realization')
    crps_skill = CRPSSkill(ensemble_dim='realization')
    
    result_crps = crps.compute(forecast, truth)
    result_spread = crps_spread.compute(forecast, truth)
    result_skill = crps_skill.compute(forecast, truth)
    
    print(f"\nCRPS Results:")
    print(f"  CRPS: {float(result_crps['temperature'].mean()):.4f}")
    print(f"  Spread: {float(result_spread['temperature'].mean()):.4f}")
    print(f"  Skill: {float(result_skill['temperature'].mean()):.4f}")
    print(f"\nSpread/Skill Ratio: {float(result_spread['temperature'].mean() / result_skill['temperature'].mean()):.4f}")
    print(f"  (Ideal ratio is ~2.0 for well-calibrated ensembles)")
    
    # Show how CRPS varies with lead time
    print(f"\nCRPS by lead time:")
    for lead in result_crps.lead_time.values[:3]:
        crps_val = float(result_crps['temperature'].sel(lead_time=lead).mean())
        print(f"  Lead {lead}: {crps_val:.4f}")
    
    return result_crps


# ==============================================================================
# EXAMPLE 4: Anomaly Correlation Coefficient (ACC)
# ==============================================================================

def example_acc():
    """Calculate ACC using climatology."""
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Anomaly Correlation Coefficient (ACC)")
    print("=" * 70)
    
    from weatherbench2.metrics import ACC
    from weatherbench2 import schema
    
    # Create climatology
    climatology = schema.mock_hourly_climatology_data(
        variables_3d=['geopotential'],
        variables_2d=[],
        levels=[500],
        spatial_resolution_in_degrees=20.0,
        hour_interval=6
    )
    
    # Create forecast and truth
    forecast = schema.mock_forecast_data(
        variables_3d=['geopotential'],
        variables_2d=[],
        levels=[500],
        time_start='2020-06-01',
        time_stop='2020-06-10',
        lead_stop='7 days',
        spatial_resolution_in_degrees=20.0
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['geopotential'],
        variables_2d=[],
        levels=[500],
        time_start='2020-06-01',
        time_stop='2020-06-10',
        spatial_resolution_in_degrees=20.0
    )
    
    # Add correlated noise to create realistic anomalies
    base_anomaly = np.random.randn(*truth['geopotential'].shape) * 100
    forecast['geopotential'] = forecast['geopotential'] + base_anomaly * 0.8
    truth['geopotential'] = truth['geopotential'] + base_anomaly
    
    print(f"\nData setup:")
    print(f"  Climatology shape: {climatology['geopotential'].shape}")
    print(f"  Forecast shape: {forecast['geopotential'].shape}")
    print(f"  Truth shape: {truth['geopotential'].shape}")
    
    # Calculate ACC
    acc_metric = ACC(climatology=climatology)
    result = acc_metric.compute(forecast, truth)
    
    print(f"\nACC Results:")
    print(f"  Mean ACC: {float(result['geopotential'].mean()):.4f}")
    print(f"  (Range: -1 to 1, higher is better)")
    
    # Show ACC by lead time
    print(f"\nACC by lead time:")
    for lead in result.lead_time.values[:5]:
        acc_val = float(result['geopotential'].sel(lead_time=lead).mean())
        print(f"  Lead {lead}: {acc_val:.4f}")
    
    return result


# ==============================================================================
# EXAMPLE 5: Probabilistic Threshold Metrics (Brier Score)
# ==============================================================================

def example_brier_score():
    """Calculate Brier Score for binary events."""
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Probabilistic Threshold Metrics (Brier Score)")
    print("=" * 70)
    
    from weatherbench2.metrics import EnsembleBrierScore
    from weatherbench2.thresholds import QuantileThreshold
    from weatherbench2 import schema
    
    # Create climatology with quantiles
    climatology = xr.Dataset({
        'temperature_quantile': xr.DataArray(
            np.random.randn(366, 4, 3, 13, 25) * 10 + 273,
            dims=['dayofyear', 'hour', 'quantile', 'latitude', 'longitude'],
            coords={
                'dayofyear': np.arange(1, 367),
                'hour': [0, 6, 12, 18],
                'quantile': [0.33, 0.5, 0.67],
                'latitude': np.linspace(-90, 90, 13),
                'longitude': np.linspace(0, 360, 25, endpoint=False)
            }
        )
    })
    
    # Create ensemble forecast
    forecast = schema.mock_forecast_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[850],
        time_start='2020-03-01',
        time_stop='2020-03-05',
        lead_stop='3 days',
        spatial_resolution_in_degrees=15.0,
        ensemble_size=20
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[850],
        time_start='2020-03-01',
        time_stop='2020-03-05',
        spatial_resolution_in_degrees=15.0
    )
    
    # Add realistic ensemble spread
    for i in range(20):
        forecast['temperature'][{'realization': i}] += np.random.randn(*truth['temperature'].shape) * 2
    
    print(f"\nSetup:")
    print(f"  Ensemble members: 20")
    print(f"  Evaluating at quantiles: [0.33, 0.67] (terciles)")
    
    # Define thresholds at terciles
    thresholds = [
        QuantileThreshold(climatology, quantile=0.33),
        QuantileThreshold(climatology, quantile=0.67),
    ]
    
    # Calculate Brier Score
    bs_metric = EnsembleBrierScore(
        ensemble_dim='realization',
        thresholds=thresholds
    )
    result = bs_metric.compute(forecast, truth)
    
    print(f"\nBrier Score Results:")
    for q in result.quantile.values:
        bs_val = float(result['temperature'].sel(quantile=q).mean())
        print(f"  Quantile {q}: {bs_val:.4f}")
        print(f"    (Lower is better, range 0-1)")
    
    return result


# ==============================================================================
# EXAMPLE 6: Custom Metric Implementation
# ==============================================================================

def example_custom_metric():
    """Create and use a custom metric."""
    print("\n" + "=" * 70)
    print("EXAMPLE 6: Custom Metric Implementation")
    print("=" * 70)
    
    from weatherbench2.metrics import Metric, _spatial_average
    from weatherbench2 import schema
    
    # Define custom metric: Logarithmic Error
    class LogarithmicError(Metric):
        """Custom metric: log(1 + squared error)."""
        
        def compute_chunk(self, forecast, truth, region=None, skipna=False):
            squared_error = (forecast - truth) ** 2
            log_error = np.log1p(squared_error)  # log(1 + x)
            return _spatial_average(log_error, region=region, skipna=skipna)
    
    # Create data
    forecast = schema.mock_forecast_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[500],
        time_start='2020-01-01',
        time_stop='2020-01-05',
        lead_stop='2 days',
        spatial_resolution_in_degrees=20.0
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[500],
        time_start='2020-01-01',
        time_stop='2020-01-05',
        spatial_resolution_in_degrees=20.0
    )
    
    forecast = forecast + np.random.randn(*forecast['temperature'].shape) * 3
    truth = truth + np.random.randn(*truth['temperature'].shape)
    
    print("\nCustom Metric: Logarithmic Error")
    print("  Formula: log(1 + (forecast - truth)²)")
    print("  Purpose: Less sensitive to large errors than MSE")
    
    # Use custom metric
    log_error_metric = LogarithmicError()
    result = log_error_metric.compute(forecast, truth)
    
    print(f"\nResult: {float(result['temperature'].mean()):.4f}")
    
    # Compare with standard MSE
    from weatherbench2.metrics import MSE
    mse_result = MSE().compute(forecast, truth)
    print(f"MSE for comparison: {float(mse_result['temperature'].mean()):.4f}")
    
    return result


# ==============================================================================
# EXAMPLE 7: Spatial Maps (No Averaging)
# ==============================================================================

def example_spatial_maps():
    """Calculate metrics without spatial averaging to create maps."""
    print("\n" + "=" * 70)
    print("EXAMPLE 7: Spatial Maps (No Averaging)")
    print("=" * 70)
    
    from weatherbench2.metrics import SpatialMSE, SpatialBias
    from weatherbench2 import schema
    
    # Create data with coarse resolution for easier visualization
    forecast = schema.mock_forecast_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[850],
        time_start='2020-07-01',
        time_stop='2020-07-03',
        lead_stop='1 day',
        spatial_resolution_in_degrees=30.0
    )
    
    truth = schema.mock_truth_data(
        variables_3d=['temperature'],
        variables_2d=[],
        levels=[850],
        time_start='2020-07-01',
        time_stop='2020-07-03',
        spatial_resolution_in_degrees=30.0
    )
    
    # Add latitude-dependent bias
    lat_factor = np.cos(np.deg2rad(truth.latitude))
    forecast['temperature'] = forecast['temperature'] + lat_factor * 2
    truth['temperature'] = truth['temperature'] + np.random.randn(*truth['temperature'].shape)
    
    print("\nCalculating spatial maps (retain lat/lon dimensions)")
    
    # Calculate spatial MSE (no averaging)
    spatial_mse = SpatialMSE()
    mse_map = spatial_mse.compute(forecast, truth)
    
    # Calculate spatial bias
    spatial_bias = SpatialBias()
    bias_map = spatial_bias.compute(forecast, truth)
    
    print(f"\nMSE Map dimensions: {dict(mse_map['temperature'].dims)}")
    print(f"  Retains: latitude x longitude")
    print(f"  Mean MSE: {float(mse_map['temperature'].mean()):.4f}")
    print(f"  Max MSE: {float(mse_map['temperature'].max()):.4f}")
    print(f"  Min MSE: {float(mse_map['temperature'].min()):.4f}")
    
    print(f"\nBias Map dimensions: {dict(bias_map['temperature'].dims)}")
    print(f"  Mean bias: {float(bias_map['temperature'].mean()):.4f}")
    print(f"  Max bias: {float(bias_map['temperature'].max()):.4f}")
    print(f"  Min bias: {float(bias_map['temperature'].min()):.4f}")
    
    print("\nThese maps can be plotted to show geographic error patterns")
    
    return mse_map, bias_map


# ==============================================================================
# MAIN: Run All Examples
# ==============================================================================

def main():
    """Run all examples."""
    print("\n" + "=" * 70)
    print("WEATHERBENCH2 METRICS: PRACTICAL EXAMPLES")
    print("=" * 70)
    print("\nThis script demonstrates how to extract and use specific")
    print("metric calculations from WeatherBench2 in your own projects.")
    print("\nNote: Using mock data for demonstration. Replace with your actual data.")
    
    # Run examples
    try:
        example_basic_mse()
        example_regional_evaluation()
        example_ensemble_crps()
        example_acc()
        example_brier_score()
        example_custom_metric()
        example_spatial_maps()
        
        print("\n" + "=" * 70)
        print("ALL EXAMPLES COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print("\nKey Files to Study:")
        print("  - weatherbench2/metrics.py      (all metric implementations)")
        print("  - weatherbench2/regions.py      (region definitions)")
        print("  - weatherbench2/thresholds.py   (threshold definitions)")
        print("  - weatherbench2/metrics_test.py (extensive usage examples)")
        print("\nFor more details, see METRICS_CODE_GUIDE.md")
        
    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
