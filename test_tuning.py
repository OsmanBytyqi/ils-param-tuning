#!/usr/bin/env python3
"""
Test script for ILS Parameter Tuning
====================================

This script tests the parameter tuning implementation with a small subset of files.
"""

import os
import json
from models import Parser
from models.enhanced_solver import EnhancedSolver

def test_single_file():
    """Test parameter tuning on a single small file"""
    print("🧪 Testing ILS Parameter Tuning...")
    
    # Find a small test file
    input_dir = "input"
    test_files = [f for f in os.listdir(input_dir) if f.endswith('.txt')]
    
    if not test_files:
        print("❌ No test files found!")
        return
    
    # Use the first file for testing
    test_file = test_files[0]
    input_path = os.path.join(input_dir, test_file)
    
    print(f"📖 Testing with file: {test_file}")
    
    # Check if config files exist
    fast_config = "fast_ils_config.json"
    if not os.path.exists(fast_config):
        print(f"❌ Configuration file '{fast_config}' not found!")
        return
    
    try:
        # Parse the test file
        parser = Parser(input_path)
        data = parser.parse()
        
        print(f"   • Books: {data.num_books:,}")
        print(f"   • Libraries: {data.num_libs:,}")
        print(f"   • Scan days: {data.num_days:,}")
        
        # Create solver
        solver = EnhancedSolver()
        
        # Create output directory
        os.makedirs("test_output", exist_ok=True)
        output_file = os.path.join("test_output", f"{test_file}_test_results.json")
        
        # Load configuration to get combinations
        with open(fast_config, 'r') as f:
            config = json.load(f)
        
        # Get combinations for solution saving
        combinations = solver._generate_parameter_combinations(config, "fast", solver._get_problem_category(data.num_books, data.num_libs))
        
        # Run fast mode tuning
        print("🔧 Running fast mode parameter tuning...")
        results = solver.run_parallel_ils_from_json(
            config_file=fast_config,
            data=data,
            output_file=output_file,
            input_file=input_path,
            mode="fast",
            folder_type="test",
            max_threads_override=4  # Use fewer threads for testing
        )
        
        if results:
            # Extract results
            summary = results.get('summary', {})
            best_score = summary.get('best_score', 0)
            best_combination = summary.get('best_combination', 'N/A')
            
            print(f"✅ Test completed successfully!")
            print(f"🏆 Best score: {best_score:,}")
            print(f"🥇 Best combination: {best_combination}")
            print(f"📊 Results saved to: {output_file}")
            
            # Save best solution - we need to run the best combination again to get the solution
            best_result = max(results['results'], key=lambda x: x['score'])
            best_combination_name = best_result['combination_name']
            
            # Find the best combination and run it again to get the solution
            best_combination = None
            for combo in combinations:
                if combo['name'] == best_combination_name:
                    best_combination = combo
                    break
            
            if best_combination:
                best_solution = solver.iterated_local_search_with_params(
                    data, 
                    best_combination['parameters'],
                    best_combination['strategies']
                )
                solution_file = os.path.join("test_output", test_file)
                best_solution.export(solution_file)
                print(f"💾 Best solution saved to: {solution_file}")
                
        else:
            print("❌ Test failed - no results returned")
            
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

def test_config_loading():
    """Test configuration file loading"""
    print("🔧 Testing configuration loading...")
    
    config_files = ["fast_ils_config.json", "enhanced_ils_config.json"]
    
    for config_file in config_files:
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                
                # Check required sections
                required_sections = ['ils_parameters', 'perturbation_strategies', 'parallel_execution']
                missing_sections = [section for section in required_sections if section not in config]
                
                if missing_sections:
                    print(f"⚠️  {config_file}: Missing sections: {missing_sections}")
                else:
                    print(f"✅ {config_file}: Configuration loaded successfully")
                    print(f"   • Parameter sets: {len(config['ils_parameters'])}")
                    print(f"   • Strategies: {len(config['perturbation_strategies'])}")
                    print(f"   • Max threads: {config['parallel_execution'].get('max_threads', 'N/A')}")
                    
            except Exception as e:
                print(f"❌ {config_file}: Error loading - {str(e)}")
        else:
            print(f"❌ {config_file}: File not found")

if __name__ == "__main__":
    print("🚀 ILS Parameter Tuning Test Suite")
    print("=" * 50)
    
    # Test configuration loading
    test_config_loading()
    print()
    
    # Test single file processing
    test_single_file()
    
    print("\n🎯 Test suite completed!")
