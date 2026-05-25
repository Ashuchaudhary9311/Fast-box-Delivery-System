import os
import json
import traceback
from fastbox_delivery.parser import parse_json_manually
from fastbox_delivery.models import Agent, Warehouse, Package
from fastbox_delivery.simulator import SimulationEngine, calculate_euclidean_distance
from fastbox_delivery.reporter import save_report_to_json, export_top_performer_to_csv

TEST_CASES_DIR = "Python Assignment(Delivery System Test Cases)"
OUTPUT_REPORTS_DIR = "Python Assignment(Delivery System Test Cases)_Reports"

def main():
    print("==================================================")
    print("       FASTBOX LOGISTICS SIMULATION TEST SUITE")
    print("==================================================")
    
    if not os.path.exists(TEST_CASES_DIR):
        print(f"[-] ERROR: Test cases folder '{TEST_CASES_DIR}' not found!")
        return
        
    os.makedirs(OUTPUT_REPORTS_DIR, exist_ok=True)
    
    test_files = [f for f in os.listdir(TEST_CASES_DIR) if f.endswith(".json")]
    test_files.sort(key=lambda x: int(x.split("_")[-1].split(".")[0]) if "_" in x else 0)
    
    if not test_files:
        print("[-] ERROR: No JSON files found inside test cases directory.")
        return
        
    print(f"[+] Found {len(test_files)} test case files.")
    print("Running validation checklist on all test cases:\n")
    
    success_count = 0
    
    for idx, f_name in enumerate(test_files, 1):
        file_path = os.path.join(TEST_CASES_DIR, f_name)
        print(f"[{idx:2d}/10] Testing {f_name}...")
        
        try:
            # 1. Parse JSON manually
            raw_data = parse_json_manually(file_path)
            
            # 2. Extract models
            warehouses = {}
            for w_id, w_coords in raw_data["warehouses"].items():
                warehouses[w_id] = Warehouse(w_id, tuple(w_coords))
                
            agents = {}
            for a_id, a_coords in raw_data["agents"].items():
                agents[a_id] = Agent(a_id, tuple(a_coords))
                
            packages = []
            for p_dict in raw_data["packages"]:
                packages.append(Package(p_dict["id"], p_dict["warehouse"], tuple(p_dict["destination"])))
                
            total_packages = len(packages)
            
            # 3. Create simulation engine
            engine = SimulationEngine(warehouses, agents, packages)
            
            # 4. Perform nearest agent assignment
            engine.assign_packages_to_nearest_agents()
            
            # 5. Simulate deliveries
            report = engine.simulate_deliveries()
            
            # 6. Validate business logic rules
            # Assertions:
            # - Total packages delivered matches the package count
            total_delivered = sum(stats["packages_delivered"] for k, stats in report.items() if k != "best_agent")
            assert total_delivered == total_packages, f"Delivery mismatch! Expected {total_packages}, delivered {total_delivered}"
            
            # - A best agent is determined
            best_agent = report.get("best_agent")
            assert best_agent is not None, "Best agent was not determined!"
            
            # - If multiple agents delivered, verify efficiency calculations
            for k, stats in report.items():
                if k == "best_agent":
                    continue
                delivered_count = stats["packages_delivered"]
                tot_dist = stats["total_distance"]
                eff = stats["efficiency"]
                if delivered_count > 0:
                    calculated_eff = round(tot_dist / delivered_count, 2)
                    assert abs(eff - calculated_eff) < 1e-9, f"Efficiency math error! Expected {calculated_eff}, got {eff}"
                    
            # 7. Write output files
            report_name = f"report_test_case_{idx}.json"
            save_report_to_json(report, os.path.join(OUTPUT_REPORTS_DIR, report_name))
            
            print(f"    -> [PASS] Verified successfully. Delivered {total_delivered}/{total_packages} packages. Best Agent: {best_agent}")
            success_count += 1
            
        except AssertionError as ae:
            print(f"    -> [FAIL] Logic error: {ae}")
        except Exception as e:
            print(f"    -> [FAIL] Error running simulation: {e}")
            traceback.print_exc()
            
    print("\n==================================================")
    print(f"Test Summary: {success_count}/{len(test_files)} files PASSED.")
    print("==================================================")

if __name__ == "__main__":
    main()

