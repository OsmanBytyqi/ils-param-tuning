#!/usr/bin/env python3
"""
Iterated Local Search Parameter Tuning
======================================

Unified script supporting both fast and enhanced execution modes.

Usage:
    python3 ils_tuning.py --fast       # Fast mode (16 combinations, 3-8 minutes)
    python3 ils_tuning.py --enhanced   # Enhanced mode (264 combinations, 15-30 minutes)

University of Prishtina - Master's Course: Nature-Inspired Algorithms
Google HashCode 2020 Book Scanning Problem
"""

import argparse
import time
import os
import sys
import json
import gc
import psutil
from models import Parser
from models.enhanced_solver import EnhancedSolver
try:
    from validator.multiple_validator import validate_all_solutions
    VALIDATION_AVAILABLE = True
except ImportError:
    print("⚠️  Warning: Validation module not available (PyQt6 dependency missing)")
    VALIDATION_AVAILABLE = False

def _get_problem_category(num_books, num_libs):
    """Determine problem category based on size"""
    if num_books < 1000 and num_libs < 100:
        return "small_instance"
    elif num_books >= 10000 or num_libs >= 1000:
        return "large_instance"
    else:
        return "medium_instance"

def analyze_mode_features(mode):
    """
    Analyze and explain the features for the selected mode
    """
    if mode == "fast":
        print(f"📋 Fast Mode Optimizations:")
        print(f"=" * 40)
        
        optimizations = {
            "⚡ Execution Time Reduction": [
                "• Base execution time: 20-30 seconds (vs 60-80)",
                "• Large instance multiplier: 0.8x (vs 1.5x)",
                "• Time reduction factor: 70% less execution time",
                "• Early convergence with quality preservation"
            ],
            "🔀 Combination Optimization": [
                "• Limited to 16 most effective combinations",
                "• Prioritized proven strategies (remove_insert, reorder)",
                "• Reduced parameter variations",
                "• Focus on 4 best parameter sets"
            ],
            "🧵 Enhanced Threading": [
                "• Minimum threads: 8 (vs 4)",
                "• Scaling ratio: 1 thread per 4 tasks",
                "• Maximum threads: 32 (vs 16)",
                "• Better CPU utilization for small workloads"
            ],
            "📊 Parameter Efficiency": [
                "• Optimized parameter ranges",
                "• Faster adjustment frequencies",
                "• Reduced performance windows",
                "• Middle-value selection in fast mode"
            ]
        }
        
        for optimization_name, descriptions in optimizations.items():
            print(f"\n{optimization_name}:")
            for desc in descriptions:
                print(f"  {desc}")
    
    elif mode == "enhanced":
        print(f"📋 Enhanced ILS Features Analysis:")
        print(f"=" * 50)
        
        features = {
            "🔄 Adaptive Parameter Ranges": [
                "• Exploration phase: High pool sizes, aggressive perturbation",
                "• Intensification phase: Conservative parameters, focused search", 
                "• Diversification phase: Balanced parameters, broad exploration",
                "• Automatic parameter selection from predefined ranges"
            ],
            "📏 Problem-Size Adaptive": [
                "• Small instances: Reduced time, faster convergence",
                "• Medium instances: Standard parameters",
                "• Large instances: Extended time, robust search",
                "• Automatic scaling based on problem dimensions"
            ],
            "🎯 Multi-Phase Strategy": [
                "• Phase 1 (40%): Exploration-focused perturbation",
                "• Phase 2 (35%): Intensification with conservative moves",
                "• Phase 3 (25%): Diversification with balanced operators",
                "• Adaptive phase transitions based on performance"
            ],
            "⚡ Dynamic Parameter Adjustment": [
                "• Real-time parameter modification during execution",
                "• Performance window monitoring (50 iterations)",
                "• Automatic adjustment when stagnation detected",
                "• Adaptive acceptance criteria based on progress"
            ],
            "🔧 Enhanced Perturbation Strategies": [
                "• Multiple perturbation operators (remove_insert, reorder, shuffle)",
                "• Adaptive strategy selection based on stagnation",
                "• Weighted strategy combination",
                "• Problem-size specific adaptations"
            ]
        }
        
        for feature_name, descriptions in features.items():
            print(f"\n{feature_name}:")
            for desc in descriptions:
                print(f"  {desc}")

def get_input_files():
    """Get all input files organized by type"""
    input_dir = "input"
    all_files = []
    
    if not os.path.exists(input_dir):
        print(f"❌ Input directory '{input_dir}' not found!")
        return []
    
    # Get all .txt files
    txt_files = [f for f in os.listdir(input_dir) if f.endswith('.txt')]
    
    if not txt_files:
        print(f"❌ No .txt files found in '{input_dir}'!")
        return []
    
    # Organize files by size (simple categorization)
    for file in txt_files:
        file_path = os.path.join(input_dir, file)
        file_size = os.path.getsize(file_path)
        
        # Simple categorization based on filename patterns
        if any(keyword in file.lower() for keyword in ['small', 'test', 'sample']):
            folder_type = "small"
        elif any(keyword in file.lower() for keyword in ['large', 'big', 'massive']):
            folder_type = "large"
        else:
            folder_type = "medium"
            
        all_files.append((file_path, folder_type))
    
    return all_files

def main():
    parser = argparse.ArgumentParser(description="ILS Parameter Tuning")
    parser.add_argument('--fast', action='store_true', help='Fast mode (16 combinations)')
    parser.add_argument('--enhanced', action='store_true', help='Enhanced mode (264 combinations)')
    parser.add_argument('--analyze', action='store_true', help='Analyze mode features without running')
    
    args = parser.parse_args()
    
    if not args.fast and not args.enhanced and not args.analyze:
        print("❌ Please specify either --fast, --enhanced, or --analyze")
        print("Usage:")
        print("  python3 ils_tuning.py --fast       # Fast mode")
        print("  python3 ils_tuning.py --enhanced   # Enhanced mode")
        print("  python3 ils_tuning.py --analyze    # Analyze features")
        return
    
    if args.analyze:
        print("🔍 ILS Parameter Tuning Analysis")
        print("=" * 50)
        print("\nFast Mode Analysis:")
        analyze_mode_features("fast")
        print("\n" + "=" * 50)
        print("\nEnhanced Mode Analysis:")
        analyze_mode_features("enhanced")
        return
    
    # Determine mode
    mode = "fast" if args.fast else "enhanced"
    
    # Configuration file
    config_file = f"{mode}_ils_config.json"
    
    if not os.path.exists(config_file):
        print(f"❌ Configuration file '{config_file}' not found!")
        return
    
    # Load configuration
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    # Get input files
    all_files = get_input_files()
    
    if not all_files:
        return
    
    # Summary data for all files
    all_results_summary = []
    total_start_time = time.time()
    
    print(f"\n🚀 Starting {mode.title()} ILS Parameter Tuning for {len(all_files)} files...")
    print("=" * 80)
    
    for file_idx, (input_file, folder_type) in enumerate(all_files, 1):
        filename = os.path.basename(input_file)
        print(f"\n📖 Processing file {file_idx}/{len(all_files)}: {filename} ({folder_type})")
        
        # Add memory monitoring and cleanup
        if file_idx > 1:
            # Force garbage collection between files
            print(f"   🧹 Cleaning up memory (file {file_idx})...")
            gc.collect()
            
            # Monitor memory usage
            memory = psutil.virtual_memory()
            memory_usage = memory.percent
            if memory_usage > 80:
                print(f"   ⚠️  High memory usage: {memory_usage:.1f}% - forcing cleanup")
                gc.collect()
                time.sleep(2)  # Brief cooldown
        
        try:
            # Parse the input file
            parser = Parser(input_file)
            data = parser.parse()
            
            # Adaptive configuration based on instance size
            file_size_mb = os.path.getsize(input_file) / (1024 * 1024)
            books_count = data.num_books
            
            print(f"   • Books: {data.num_books:,}")
            print(f"   • Libraries: {data.num_libs:,}")
            print(f"   • Scan days: {data.num_days:,}")
            print(f"   • File size: {file_size_mb:.1f}MB")
            
            # Adaptive timeout and thread management
            if books_count > 500000:  # Massive instances (500k+ books)
                timeout_multiplier = 3.0
                max_threads_override = 4  # Reduce threads for huge instances
                print(f"   🚨 Massive instance detected - using {max_threads_override} threads, {timeout_multiplier}x timeout")
            elif books_count > 100000:  # Large instances (100k+ books)  
                timeout_multiplier = 2.0
                max_threads_override = 8
                print(f"   ⚡ Large instance detected - using {max_threads_override} threads, {timeout_multiplier}x timeout")
            elif books_count > 10000:   # Medium instances
                timeout_multiplier = 1.5
                max_threads_override = 12
                print(f"   📊 Medium instance detected - using {max_threads_override} threads, {timeout_multiplier}x timeout")
            else:  # Small instances
                timeout_multiplier = 1.0
                max_threads_override = None
                print(f"   📖 Small instance - using default configuration")
            
            # Generate organized output paths
            base_filename = os.path.splitext(filename)[0]
            results_dir = os.path.join("result-jsons", folder_type, mode)
            output_file = os.path.join(results_dir, f"{base_filename}_{mode}_results.json")
            
            solution_dir = os.path.join("output", "jsontorun", folder_type, mode)
            os.makedirs(solution_dir, exist_ok=True)
            solution_file = os.path.join(solution_dir, filename)
            
            os.makedirs(results_dir, exist_ok=True)
            
            print(f"   • Folder type: {folder_type}")
            print(f"   • Output JSON: {output_file}")
            
            file_start_time = time.time()
            
            # Create solver with adaptive configuration
            solver = EnhancedSolver()
            
            # Override configuration for large instances
            if max_threads_override:
                # Temporarily modify the config for this instance
                original_config = config.copy()
                config['parallel_execution']['max_threads'] = max_threads_override
            
            # Get combinations for solution saving
            combinations = solver._generate_parameter_combinations(config, mode, _get_problem_category(data.num_books, data.num_libs))
            
            results = solver.run_parallel_ils_from_json(
                config_file=config_file,
                data=data,
                output_file=output_file,
                input_file=input_file,
                mode=mode,
                folder_type=folder_type,
                max_threads_override=max_threads_override
            )
            
            # Restore original config
            if max_threads_override:
                config = original_config
            
            file_end_time = time.time()
            file_execution_time = file_end_time - file_start_time
            
            if results:
                # Extract summary information
                metadata = results.get('metadata', {})
                summary = results.get('summary', {})
                best_score = summary.get('best_score', 0)
                best_combination = summary.get('best_combination', 'N/A')
                
                # Store summary for this file
                file_summary = {
                    'filename': filename,
                    'folder_type': folder_type,
                    'mode': mode,
                    'best_score': best_score,
                    'best_combination': best_combination,
                    'execution_time': round(file_execution_time, 2),
                    'execution_time_formatted': f"{file_execution_time / 60:.1f} minutes",
                    'books': data.num_books,
                    'libraries': data.num_libs,
                    'days': data.num_days,
                    'file_size_mb': round(file_size_mb, 1),
                    'threads_used': max_threads_override or config.get('parallel_execution', {}).get('max_threads', 16),
                    'timeout_multiplier': timeout_multiplier,
                    'problem_category': _get_problem_category(data.num_books, data.num_libs)
                }
                
                all_results_summary.append(file_summary)
                
                # Save detailed results
                with open(output_file, 'w') as f:
                    json.dump(results, f, indent=2)
                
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
                    best_solution.export(solution_file)
                
                print(f"   ✅ Completed successfully!")
                print(f"   ⏱️  Execution time: {file_execution_time:.2f} seconds ({file_execution_time / 60:.1f} minutes)")
                print(f"   🏆 Best score: {best_score:,}")
                print(f"   🥇 Best combination: {best_combination}")
                print(f"   💾 Solution saved: {solution_file}")
                print("-" * 80)
                
                # Memory cleanup after successful processing
                del data, parser, solver, results
                gc.collect()
                
            else:
                print(f"   ❌ Failed to process {filename}")
                # Still add to summary with 0 score
                books_count = getattr(data, 'num_books', 0)
                libs_count = getattr(data, 'num_libs', 0)
                file_summary = {
                    'filename': filename,
                    'folder_type': folder_type,
                    'mode': mode,
                    'best_score': 0,
                    'best_combination': 'FAILED',
                    'execution_time': round(file_execution_time, 2),
                    'execution_time_formatted': f"{file_execution_time / 60:.1f} minutes",
                    'books': books_count,
                    'libraries': libs_count,
                    'days': getattr(data, 'num_days', 0),
                    'file_size_mb': round(file_size_mb, 1),
                    'threads_used': max_threads_override or config.get('parallel_execution', {}).get('max_threads', 16),
                    'timeout_multiplier': timeout_multiplier,
                    'problem_category': _get_problem_category(books_count, libs_count)
                }
                all_results_summary.append(file_summary)
                
        except Exception as e:
            print(f"   ❌ Error processing {filename}: {str(e)}")
            file_summary = {
                'filename': filename,
                'folder_type': folder_type,
                'mode': mode,
                'best_score': 0,
                'best_combination': 'ERROR',
                'execution_time': 0,
                'execution_time_formatted': "0.0 minutes",
                'books': 0,
                'libraries': 0,
                'days': 0,
                'file_size_mb': round(file_size_mb, 1),
                'threads_used': max_threads_override or config.get('parallel_execution', {}).get('max_threads', 16),
                'timeout_multiplier': timeout_multiplier,
                'problem_category': 'unknown',
                'error': str(e)
            }
            all_results_summary.append(file_summary)
    
    # Calculate total execution time
    total_execution_time = time.time() - total_start_time
    
    # Print final summary
    print(f"\n🎉 {mode.title()} ILS Parameter Tuning Completed!")
    print("=" * 80)
    print(f"⏱️  Total execution time: {total_execution_time:.2f} seconds ({total_execution_time / 60:.1f} minutes)")
    print(f"📊 Files processed: {len(all_results_summary)}")
    
    # Calculate statistics
    successful_results = [r for r in all_results_summary if r['best_score'] > 0]
    if successful_results:
        total_score = sum(r['best_score'] for r in successful_results)
        avg_score = total_score / len(successful_results)
        best_file = max(successful_results, key=lambda x: x['best_score'])
        
        print(f"🏆 Total score: {total_score:,}")
        print(f"📈 Average score: {avg_score:,.0f}")
        print(f"🥇 Best file: {best_file['filename']} ({best_file['best_score']:,})")
        print(f"✅ Successful runs: {len(successful_results)}/{len(all_results_summary)}")
    
    # Save comprehensive summary
    summary_file = os.path.join("result-jsons", f"{mode}_ils_summary.json")
    os.makedirs(os.path.dirname(summary_file), exist_ok=True)
    
    comprehensive_summary = {
        'metadata': {
            'mode': mode,
            'total_execution_time': total_execution_time,
            'total_execution_time_formatted': f"{total_execution_time / 60:.1f} minutes",
            'files_processed': len(all_results_summary),
            'successful_runs': len(successful_results) if successful_results else 0,
            'config_file': config_file
        },
        'results': all_results_summary,
        'statistics': {
            'total_score': sum(r['best_score'] for r in successful_results) if successful_results else 0,
            'average_score': sum(r['best_score'] for r in successful_results) / len(successful_results) if successful_results else 0,
            'best_file': best_file['filename'] if successful_results else 'N/A',
            'best_score': best_file['best_score'] if successful_results else 0
        }
    }
    
    with open(summary_file, 'w') as f:
        json.dump(comprehensive_summary, f, indent=2)
    
    print(f"💾 Comprehensive summary saved to: {summary_file}")
    
    # Validate solutions if requested
    if VALIDATION_AVAILABLE:
        print(f"\n🔍 Validating solutions...")
        for folder_type in set(r['folder_type'] for r in all_results_summary):
            solution_dir = os.path.join("output", "jsontorun", folder_type, mode)
            if os.path.exists(solution_dir):
                print(f"   Validating {folder_type} solutions...")
                validate_all_solutions(input_dir='input', output_dir=solution_dir)
    else:
        print(f"\n⚠️  Skipping validation (PyQt6 dependency missing)")
    
    print(f"\n🎯 {mode.title()} ILS Parameter Tuning completed successfully!")

if __name__ == "__main__":
    main()
