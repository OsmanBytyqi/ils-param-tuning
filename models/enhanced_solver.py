import random
import time
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from models.solution import Solution
from models.initial_solution import InitialSolution
from models.local_search import LocalSearch

class EnhancedSolver:
    def __init__(self):
        self.results_cache = {}
        
    def run_parallel_ils_from_json(self, config_file, data, output_file, input_file, mode="fast", folder_type="standard", max_threads_override=None):
        """
        Run ILS parameter tuning using JSON configuration with parallel execution.
        
        Args:
            config_file: Path to JSON configuration file
            data: Problem data
            output_file: Output file path for results
            input_file: Input file path
            mode: "fast" or "enhanced"
            folder_type: Type of folder (for organization)
            max_threads_override: Override max threads for large instances
            
        Returns:
            Dictionary with tuning results
        """
        # Load configuration
        with open(config_file, 'r') as f:
            config = json.load(f)
            
        # Determine number of threads
        if max_threads_override:
            max_threads = max_threads_override
        else:
            max_threads = config.get('parallel_execution', {}).get('max_threads', 16)
            
        # Get problem category
        problem_category = self._get_problem_category(data.num_books, data.num_libs)
        
        # Generate parameter combinations
        combinations = self._generate_parameter_combinations(config, mode, problem_category)
        
        print(f"🔧 Testing {len(combinations)} parameter combinations with {max_threads} threads...")
        
        # Run parallel execution
        results = self._run_parallel_combinations(combinations, data, max_threads, mode)
        
        # Analyze results
        best_result = max(results, key=lambda x: x['score'])
        
        # Create output structure
        output_data = {
            'metadata': {
                'input_file': input_file,
                'mode': mode,
                'folder_type': folder_type,
                'problem_category': problem_category,
                'total_combinations': len(combinations),
                'threads_used': max_threads,
                'execution_time': time.time()
            },
            'results': results,
            'summary': {
                'best_score': best_result['score'],
                'best_combination': best_result['combination_name'],
                'best_parameters': best_result['parameters'],
                'average_score': sum(r['score'] for r in results) / len(results),
                'score_std': self._calculate_std([r['score'] for r in results])
            }
        }
        
        return output_data
        
    def _get_problem_category(self, num_books, num_libs):
        """Determine problem category based on size"""
        if num_books < 1000 and num_libs < 100:
            return "small_instance"
        elif num_books >= 10000 or num_libs >= 1000:
            return "large_instance"
        else:
            return "medium_instance"
            
    def _generate_parameter_combinations(self, config, mode, problem_category):
        """Generate parameter combinations based on mode and problem category"""
        combinations = []
        
        # Get base parameters
        base_params = config.get('ils_parameters', [])
        
        # Get perturbation strategies
        strategies = config.get('perturbation_strategies', ['remove_insert', 'reorder', 'shuffle'])
        
        # Apply problem size adaptations
        size_config = config.get('problem_size_adaptive', {}).get(problem_category, {})
        
        for param_set in base_params:
            # Apply size-based adjustments
            adjusted_params = self._adjust_parameters_for_size(param_set, size_config)
            
            # Create combination name
            combination_name = f"{adjusted_params['name']}_{problem_category}"
            
            combinations.append({
                'name': combination_name,
                'parameters': adjusted_params,
                'strategies': strategies
            })
            
        # Limit combinations based on mode
        if mode == "fast":
            max_combinations = config.get('fast_mode_settings', {}).get('max_combinations', 16)
            if len(combinations) > max_combinations:
                # Prioritize based on configuration
                priority_strategies = config.get('fast_mode_settings', {}).get('priority_strategies', [])
                combinations = self._prioritize_combinations(combinations, priority_strategies, max_combinations)
                
        return combinations
        
    def _adjust_parameters_for_size(self, params, size_config):
        """Adjust parameters based on problem size"""
        adjusted = params.copy()
        
        time_multiplier = size_config.get('time_multiplier', 1.0)
        pool_size_adjustment = size_config.get('pool_size_adjustment', 1.0)
        stagnation_factor = size_config.get('stagnation_factor', 1.0)
        iteration_boost = size_config.get('iteration_boost', 1.0)
        
        # Apply adjustments
        adjusted['time_limit'] = int(params['time_limit'] * time_multiplier)
        adjusted['pool_size'] = max(2, int(params['pool_size'] * pool_size_adjustment))
        adjusted['max_stagnation'] = int(params['max_stagnation'] * stagnation_factor)
        adjusted['max_iterations'] = int(params['max_iterations'] * iteration_boost)
        adjusted['max_iterations_ls'] = int(params['max_iterations_ls'] * iteration_boost)
        
        return adjusted
        
    def _prioritize_combinations(self, combinations, priority_strategies, max_combinations):
        """Prioritize combinations based on preferred strategies"""
        # Sort by priority (strategies that contain priority keywords get higher priority)
        def priority_score(combo):
            score = 0
            for strategy in priority_strategies:
                if strategy in combo['name'].lower():
                    score += 1
            return score
            
        combinations.sort(key=priority_score, reverse=True)
        return combinations[:max_combinations]
        
    def _run_parallel_combinations(self, combinations, data, max_threads, mode):
        """Run parameter combinations in parallel"""
        results = []
        
        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            # Submit all tasks
            future_to_combo = {
                executor.submit(self._run_single_combination, combo, data, mode): combo 
                for combo in combinations
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_combo):
                combo = future_to_combo[future]
                try:
                    result = future.result()
                    results.append(result)
                    print(f"✅ {combo['name']}: {result['score']:,}")
                except Exception as e:
                    print(f"❌ {combo['name']}: Error - {str(e)}")
                    results.append({
                        'combination_name': combo['name'],
                        'parameters': combo['parameters'],
                        'score': 0,
                        'execution_time': 0,
                        'error': str(e)
                    })
                    
        return results
        
    def _run_single_combination(self, combination, data, mode):
        """Run a single parameter combination"""
        start_time = time.time()
        
        try:
            # Run ILS with the given parameters
            solution = self.iterated_local_search_with_params(
                data, 
                combination['parameters'],
                combination['strategies']
            )
            
            execution_time = time.time() - start_time
            
            return {
                'combination_name': combination['name'],
                'parameters': combination['parameters'],
                'score': solution.fitness_score,
                'execution_time': execution_time,
                'solution': None  # Don't serialize the solution object
            }
            
        except Exception as e:
            raise e
            
    def iterated_local_search_with_params(self, data, params, strategies):
        """
        Perform ILS with specific parameters.
        
        Args:
            data: Problem data
            params: Dictionary of ILS parameters
            strategies: List of perturbation strategies to use
            
        Returns:
            Best solution found
        """
        # Extract parameters
        time_limit = params.get('time_limit', 300)
        max_iterations = params.get('max_iterations', 1000)
        pool_size = params.get('pool_size', 5)
        max_stagnation = params.get('max_stagnation', 50)
        max_local_search_time = params.get('max_local_search_time', 1.0)
        max_iterations_ls = params.get('max_iterations_ls', 1000)
        acceptance_probability = params.get('acceptance_probability', 0.2)
        perturbation_weights = params.get('perturbation_weights', {
            'remove_insert': 0.4,
            'reorder': 0.4,
            'shuffle': 0.2
        })
        
        # Detect instance size
        num_libraries = len(data.libs)
        num_books = len(data.scores)
        instance_size = num_libraries * num_books
        is_small_instance = instance_size < 100000
        
        # Initialize
        current_solution = InitialSolution.generate_initial_solution(data)
        start_time = time.time()
        best_solution = current_solution
        homebase_pool = []
        
        stagnation_counter = 0
        total_iterations = 0
        
        homebase_pool.append(current_solution)
        
        iteration = 0
        while time.time() - start_time < time_limit and iteration < max_iterations:
            remaining_time = time_limit - (time.time() - start_time)
            progress = iteration / max_iterations
            
            # Adjust local search time based on progress
            if is_small_instance:
                local_search_time = min(max_local_search_time, max(0.2, remaining_time * (1 - progress) / 60))
            else:
                local_search_time = min(max_local_search_time, max(0.1, remaining_time * (1 - progress) / 100))
            
            # Strategy selection based on stagnation
            if stagnation_counter > max_stagnation * 0.7:
                # When stagnating, use more disruptive perturbation
                weights = [perturbation_weights.get('remove_insert', 0.5), 
                          perturbation_weights.get('reorder', 0.3), 
                          perturbation_weights.get('shuffle', 0.2)]
            else:
                weights = [perturbation_weights.get('remove_insert', 0.4), 
                          perturbation_weights.get('reorder', 0.4), 
                          perturbation_weights.get('shuffle', 0.2)]
                
            # Normalize weights
            total_weight = sum(weights)
            if total_weight > 0:
                weights = [w/total_weight for w in weights]
                
            perturbation_strategy = random.choices(['remove_insert', 'reorder', 'shuffle'], weights=weights, k=1)[0]
            
            # Apply perturbation
            perturbed_solution = self._perturb_solution_with_params(
                current_solution, 
                data, 
                strategy=perturbation_strategy,
                stagnation_level=stagnation_counter/max_stagnation,
                is_small_instance=is_small_instance
            )
            
            # Local search
            improved_solution = LocalSearch.local_search(
                perturbed_solution, 
                data, 
                time_limit=local_search_time,
                max_iterations=max_iterations_ls
            )
            
            # Acceptance criterion
            accept = False
            if improved_solution.fitness_score > current_solution.fitness_score:
                accept = True
                stagnation_counter = 0
            else:
                quality_diff = (current_solution.fitness_score - improved_solution.fitness_score) / current_solution.fitness_score
                
                if is_small_instance:
                    accept_prob = acceptance_probability * 0.5 * (1 - quality_diff) * (1 + stagnation_counter/max_stagnation)
                else:
                    accept_prob = acceptance_probability * (1 - quality_diff)
                    
                if random.random() < accept_prob:
                    accept = True
                    
            if accept:
                current_solution = improved_solution
                if all(s.fitness_score != current_solution.fitness_score for s in homebase_pool):
                    homebase_pool.append(current_solution)
                    if len(homebase_pool) > pool_size:
                        homebase_pool.sort(key=lambda x: x.fitness_score)
                        homebase_pool.pop(0)
                if current_solution.fitness_score > best_solution.fitness_score:
                    best_solution = current_solution
                    
            stagnation_counter += 1
            if stagnation_counter >= max_stagnation:
                current_solution = random.choice(homebase_pool)
                stagnation_counter = 0
                
            iteration += 1
            total_iterations += 1
            
        return best_solution
        
    def _perturb_solution_with_params(self, solution, data, strategy='remove_insert', stagnation_level=0.0, is_small_instance=False):
        """Perturb solution using the specified strategy"""
        # This method reuses the existing perturbation logic from the original solver
        # For now, we'll use a simplified version - you can extend this as needed
        
        new_solution = self._clone_solution(solution)
        
        if strategy == 'remove_insert':
            return self._perturb_remove_insert_simple(new_solution, data, stagnation_level, is_small_instance)
        elif strategy == 'reorder':
            return self._perturb_reorder_simple(new_solution, data, stagnation_level, is_small_instance)
        elif strategy == 'shuffle':
            return self._perturb_shuffle_simple(new_solution, data, stagnation_level, is_small_instance)
        else:
            return self._perturb_remove_insert_simple(new_solution, data, stagnation_level, is_small_instance)
            
    def _clone_solution(self, solution):
        return Solution(
            solution.signed_libraries.copy(),
            solution.unsigned_libraries.copy(),
            solution.scanned_books_per_library.copy(),
            solution.scanned_books.copy()
        )
        
    def _perturb_remove_insert_simple(self, solution, data, stagnation_level=0.0, is_small_instance=False):
        """Simple remove-insert perturbation"""
        if len(solution.signed_libraries) < 2:
            return solution
            
        # Remove a random library
        remove_idx = random.randint(0, len(solution.signed_libraries) - 1)
        removed_lib = solution.signed_libraries.pop(remove_idx)
        
        # Insert it at a random position
        insert_idx = random.randint(0, len(solution.signed_libraries))
        solution.signed_libraries.insert(insert_idx, removed_lib)
        
        return self._rebuild_solution(solution, data)
        
    def _perturb_reorder_simple(self, solution, data, stagnation_level=0.0, is_small_instance=False):
        """Simple reorder perturbation"""
        if len(solution.signed_libraries) < 2:
            return solution
            
        # Select a random segment to reorder
        start_idx = random.randint(0, len(solution.signed_libraries) - 2)
        end_idx = random.randint(start_idx + 1, len(solution.signed_libraries))
        
        # Shuffle the segment
        segment = solution.signed_libraries[start_idx:end_idx]
        random.shuffle(segment)
        solution.signed_libraries[start_idx:end_idx] = segment
        
        return self._rebuild_solution(solution, data)
        
    def _perturb_shuffle_simple(self, solution, data, stagnation_level=0.0, is_small_instance=False):
        """Simple shuffle perturbation"""
        if len(solution.signed_libraries) < 2:
            return solution
            
        # Randomly shuffle the entire solution
        random.shuffle(solution.signed_libraries)
        
        return self._rebuild_solution(solution, data)
        
    def _rebuild_solution(self, solution, data):
        """Rebuild solution after perturbation"""
        curr_time = 0
        new_scanned_books = set()
        new_scanned_books_per_library = {}
        
        for lib_id in solution.signed_libraries:
            library = data.libs[lib_id]
            if curr_time + library.signup_days >= data.num_days:
                continue
            time_left = data.num_days - (curr_time + library.signup_days)
            max_books_scanned = time_left * library.books_per_day
            available_books = sorted(
                {book.id for book in library.books} - new_scanned_books,
                key=lambda b: -data.scores[b]
            )[:max_books_scanned]
            if available_books:
                new_scanned_books_per_library[lib_id] = available_books
                new_scanned_books.update(available_books)
                curr_time += library.signup_days
                
        solution.scanned_books_per_library = new_scanned_books_per_library
        solution.scanned_books = new_scanned_books
        solution.calculate_fitness_score(data.scores)
        return solution
        
    def _calculate_std(self, values):
        """Calculate standard deviation"""
        if len(values) < 2:
            return 0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
        return variance ** 0.5
