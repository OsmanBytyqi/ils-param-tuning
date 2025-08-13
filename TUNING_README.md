# ILS Parameter Tuning System

This repository now includes a comprehensive parameter tuning system for the Iterated Local Search (ILS) algorithm, similar to the reference repository's GDA tuning approach.

## Overview

The parameter tuning system allows you to automatically test multiple parameter combinations for the ILS algorithm and find the best configuration for each problem instance. It supports both fast and enhanced modes with parallel execution.

## Features

- **JSON-based Configuration**: Easy-to-modify parameter sets
- **Parallel Execution**: Multi-threaded parameter testing
- **Problem-Size Adaptive**: Automatic parameter adjustment based on instance size
- **Two Execution Modes**: Fast (16 combinations) and Enhanced (264 combinations)
- **Comprehensive Results**: Detailed JSON output with statistics
- **Validation Integration**: Automatic solution validation after tuning
- **Memory Management**: Efficient memory usage with garbage collection

## Files Structure

```
├── fast_ils_config.json          # Fast mode configuration
├── enhanced_ils_config.json      # Enhanced mode configuration  
├── ils_tuning.py                 # Main tuning script
├── test_tuning.py                # Test script
├── models/
│   ├── enhanced_solver.py        # Enhanced solver with tuning support
│   └── ...                       # Other model files
├── input/                        # Input problem files
├── output/                       # Generated solutions
│   └── jsontorun/               # Organized by folder_type/mode
└── result-jsons/                # Detailed tuning results
    └── {folder_type}/{mode}/    # Organized results
```

## Quick Start

### 1. Test the System

First, test the implementation with a small subset:

```bash
python3 test_tuning.py
```

This will:
- Validate configuration files
- Test parameter tuning on a single file
- Verify the system works correctly

### 2. Run Fast Mode Tuning

For quick parameter optimization (16 combinations, 3-8 minutes):

```bash
python3 ils_tuning.py --fast
```

### 3. Run Enhanced Mode Tuning

For comprehensive parameter optimization (264 combinations, 15-30 minutes):

```bash
python3 ils_tuning.py --enhanced
```

### 4. Analyze Features

To understand the differences between modes:

```bash
python3 ils_tuning.py --analyze
```

## Configuration Files

### Fast Mode Configuration (`fast_ils_config.json`)

Optimized for speed with 16 parameter combinations:

```json
{
  "fast_execution_mode": {
    "enabled": true,
    "time_reduction_factor": 0.7,
    "max_combinations": 16
  },
  "ils_parameters": [
    {
      "name": "fast_balanced",
      "time_limit": 180,
      "max_iterations": 700,
      "pool_size": 5,
      "max_stagnation": 35,
      "acceptance_probability": 0.2,
      "perturbation_weights": {
        "remove_insert": 0.5,
        "reorder": 0.3,
        "shuffle": 0.2
      }
    }
  ]
}
```

### Enhanced Mode Configuration (`enhanced_ils_config.json`)

Comprehensive configuration with 264 combinations and adaptive features:

```json
{
  "enhanced_features": {
    "adaptive_parameter_ranges": true,
    "problem_size_adaptive": true,
    "multi_phase_strategy": true
  },
  "problem_size_adaptive": {
    "small_instance": {
      "time_multiplier": 0.5,
      "pool_size_adjustment": 0.8
    }
  },
  "ils_parameters": [
    {
      "name": "balanced_config",
      "time_limit": 300,
      "max_iterations": 1000,
      "pool_size": 5
    }
  ]
}
```

## Parameter Descriptions

### Core ILS Parameters

- **time_limit**: Maximum execution time in seconds
- **max_iterations**: Maximum ILS iterations
- **pool_size**: Size of homebase pool for restarts
- **max_stagnation**: Maximum iterations without improvement before restart
- **max_local_search_time**: Time limit for local search phase
- **max_iterations_ls**: Maximum iterations for local search
- **acceptance_probability**: Base probability for accepting worse solutions

### Perturbation Weights

- **remove_insert**: Weight for remove-insert perturbation
- **reorder**: Weight for reorder perturbation  
- **shuffle**: Weight for shuffle perturbation

## Output Structure

### Results Directory

```
result-jsons/
├── small/
│   ├── fast/
│   │   ├── file1_fast_results.json
│   │   └── file2_fast_results.json
│   └── enhanced/
│       ├── file1_enhanced_results.json
│       └── file2_enhanced_results.json
├── medium/
│   └── ...
├── large/
│   └── ...
├── fast_ils_summary.json
└── enhanced_ils_summary.json
```

### Solution Directory

```
output/jsontorun/
├── small/
│   ├── fast/
│   │   ├── file1.txt
│   │   └── file2.txt
│   └── enhanced/
│       ├── file1.txt
│       └── file2.txt
├── medium/
│   └── ...
└── large/
    └── ...
```

### JSON Results Format

```json
{
  "metadata": {
    "input_file": "input/file1.txt",
    "mode": "fast",
    "problem_category": "small_instance",
    "total_combinations": 16,
    "threads_used": 8
  },
  "results": [
    {
      "combination_name": "fast_balanced_small_instance",
      "parameters": {...},
      "score": 12345,
      "execution_time": 45.2
    }
  ],
  "summary": {
    "best_score": 12345,
    "best_combination": "fast_balanced_small_instance",
    "average_score": 11500,
    "score_std": 850
  }
}
```

## Adaptive Features

### Problem Size Classification

- **Small Instance**: < 1000 books and < 100 libraries
- **Medium Instance**: < 10000 books and < 1000 libraries  
- **Large Instance**: ≥ 10000 books or ≥ 1000 libraries

### Automatic Adjustments

- **Time Multiplier**: Adjusts execution time based on problem size
- **Pool Size Adjustment**: Modifies homebase pool size
- **Stagnation Factor**: Adjusts stagnation detection sensitivity
- **Iteration Boost**: Scales iteration counts

### Thread Management

- **Small Instances**: Default thread configuration
- **Medium Instances**: 12 threads, 1.5x timeout
- **Large Instances**: 8 threads, 2.0x timeout
- **Massive Instances**: 4 threads, 3.0x timeout

## Validation

After parameter tuning, the system automatically validates all generated solutions:

```bash
# Validation is performed automatically, but you can also run manually:
python3 -c "from validator.multiple_validator import validate_all_solutions; validate_all_solutions('input', 'output/jsontorun/small/fast')"
```

## Customization

### Adding New Parameter Sets

1. Edit the configuration file (`fast_ils_config.json` or `enhanced_ils_config.json`)
2. Add new parameter sets to the `ils_parameters` array
3. Run the tuning script

### Modifying Problem Size Categories

1. Edit the `problem_size_adaptive` section in the configuration
2. Adjust the conditions and multipliers
3. The system will automatically apply these adjustments

### Adding New Perturbation Strategies

1. Implement the strategy in `models/enhanced_solver.py`
2. Add the strategy name to `perturbation_strategies` in the configuration
3. Update the `_perturb_solution_with_params` method

## Performance Tips

### For Fast Mode
- Use for initial parameter exploration
- Good for development and testing
- Suitable for small to medium instances

### For Enhanced Mode  
- Use for final optimization
- Better for large instances
- More comprehensive parameter space exploration

### Memory Management
- The system automatically manages memory
- Large instances use fewer threads to reduce memory usage
- Garbage collection is performed between files

## Troubleshooting

### Common Issues

1. **Configuration File Not Found**
   - Ensure `fast_ils_config.json` or `enhanced_ils_config.json` exists
   - Check file permissions

2. **Memory Issues**
   - Reduce `max_threads` in configuration
   - Use fast mode for large instances
   - Check available system memory

3. **No Results Generated**
   - Check input directory contains `.txt` files
   - Verify file format matches expected input format
   - Check for parsing errors in the logs

### Debug Mode

For debugging, you can modify the test script:

```python
# In test_tuning.py, add debug prints:
print(f"Debug: Processing {len(combinations)} combinations")
print(f"Debug: Using {max_threads} threads")
```

## Integration with Existing Code

The parameter tuning system is designed to work alongside your existing ILS implementation:

- **Backward Compatible**: Original `app.py` still works
- **Modular Design**: Can be used independently
- **Same Validation**: Uses existing validator
- **Same Output Format**: Solutions are compatible with existing tools

## Next Steps

1. **Run Test**: `python3 test_tuning.py`
2. **Fast Tuning**: `python3 ils_tuning.py --fast`
3. **Enhanced Tuning**: `python3 ils_tuning.py --enhanced`
4. **Analyze Results**: Check `result-jsons/` directory
5. **Validate Solutions**: Solutions are automatically validated
6. **Use Best Parameters**: Apply best parameters to your main solver

The system will help you find optimal parameters for your ILS algorithm and improve solution quality across different problem instances.
