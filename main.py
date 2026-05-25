import os
import sys
import logging
from tabulate import tabulate
from colorama import init, Fore, Style

# ── Bootstrap logging BEFORE any other fastbox import so every module's
# logger writes to both the console and the rotating log file.
from fastbox_delivery.logging_config import setup_logging
setup_logging()          # creates fastbox.log in the working directory

# Initialize colorama for cross-platform coloured output
init(autoreset=True)

from fastbox_delivery.parser import parse_json_manually
from fastbox_delivery.models import Agent, Warehouse, Package
from fastbox_delivery.simulator import SimulationEngine
from fastbox_delivery.reporter import save_report_to_json, export_top_performer_to_csv
from fastbox_delivery.database import DeliveryHistoryDB
from fastbox_delivery.visualizer import ASCIIVisualizer

# Module-level logger for main.py itself
logger = logging.getLogger("fastbox_main")

# Constants for default file paths
BASE_DATA_PATH = os.path.join("fastbox_delivery", "data", "data.json")
TEST_CASES_DIR = "Python Assignment(Delivery System Test Cases)"
DB_PATH = "delivery_history.db"

# Local cache for the last generated report
_last_generated_report = None


def load_simulation_data(file_path: str):
    """
    Helper function to load raw JSON config and instantiate core python models.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input configuration file not found at: {file_path}")

    # Step 1: Parse JSON manually
    raw_data = parse_json_manually(file_path)

    # Validate structure
    if "warehouses" not in raw_data or "agents" not in raw_data or "packages" not in raw_data:
        raise KeyError("Invalid JSON structure: Must contain 'warehouses', 'agents', and 'packages' sections.")

    # Step 2: Instantiate models
    warehouses = {}
    for w_id, w_coords in raw_data["warehouses"].items():
        warehouses[w_id] = Warehouse(w_id, tuple(w_coords))

    agents = {}
    for a_id, a_coords in raw_data["agents"].items():
        agents[a_id] = Agent(a_id, tuple(a_coords))

    packages = []
    for pkg_data in raw_data["packages"]:
        packages.append(
            Package(pkg_data["id"], pkg_data["warehouse"], tuple(pkg_data["destination"]))
        )

    return warehouses, agents, packages


def display_report_table(report_data: dict):
    """
    Helper function to format and print the simulation report in a clean table.
    """
    table_rows = []
    best_agent = report_data.get("best_agent", "N/A")

    for key, val in report_data.items():
        if key == "best_agent":
            continue
        
        # Check if this agent is the top performer to highlight them
        is_best = (key == best_agent)
        star = " *" if is_best else ""
        color = Fore.GREEN if is_best else ""
        
        table_rows.append([
            f"{color}{key}{star}{Style.RESET_ALL}",
            val["packages_delivered"],
            f"{val['total_distance']:.2f}",
            f"{val['efficiency']:.2f}"
        ])

    headers = ["Agent ID", "Packages Delivered", "Total Distance", "Efficiency (Dist/Pkg)"]
    print(tabulate(table_rows, headers=headers, tablefmt="fancy_grid"))
    print(f"\n{Fore.CYAN}Most Efficient Agent (Best Performer): {Fore.YELLOW}{best_agent}{Style.RESET_ALL}\n")


def option_run_base_case():
    """
    Option 1: Run simulation on the default data.json file.
    """
    global _last_generated_report
    print(f"\n{Fore.BLUE}=== Running Base Case Simulation ({BASE_DATA_PATH}) ==={Style.RESET_ALL}")
    
    try:
        warehouses, agents, packages = load_simulation_data(BASE_DATA_PATH)
        engine = SimulationEngine(warehouses, agents, packages)
        
        # Run standard assignments
        engine.assign_packages_to_nearest_agents()
        
        # Run simulation (with optional delay logs prompt)
        ans = input("Enable random delivery delays (traffic, etc.)? (y/N): ").strip().lower()
        random_delays = (ans == 'y')
        
        report = engine.simulate_deliveries(random_delays=random_delays)
        _last_generated_report = report
        
        # Print delivery sequence logs
        print(f"\n{Fore.MAGENTA}--- Simulation Delivery Logs ---{Style.RESET_ALL}")
        for log in engine.delivery_logs:
            print(log)
            
        print(f"\n{Fore.GREEN}--- Final Summary Report ---{Style.RESET_ALL}")
        display_report_table(report)
        
        # Save output files
        save_report_to_json(report, "report.json")
        export_top_performer_to_csv(report, "top_performer.csv")
        
        # Log to Database
        db = DeliveryHistoryDB(DB_PATH)
        db.log_run(BASE_DATA_PATH, len(agents), len(packages), report)
        print(f"{Fore.GREEN}Simulation results logged to history database successfully.{Style.RESET_ALL}\n")
        
    except Exception as e:
        print(f"{Fore.RED}Error running base case simulation: {e}{Style.RESET_ALL}\n")


def option_run_test_cases():
    """
    Option 2: Let the user pick from one of the 10 provided test case JSON files.
    """
    global _last_generated_report
    print(f"\n{Fore.BLUE}=== Select a Test Case to Simulate ==={Style.RESET_ALL}")
    
    if not os.path.exists(TEST_CASES_DIR):
        print(f"{Fore.RED}Test cases directory '{TEST_CASES_DIR}' not found.{Style.RESET_ALL}")
        return
        
    # List test case files
    test_files = [f for f in os.listdir(TEST_CASES_DIR) if f.endswith(".json")]
    test_files.sort(key=lambda x: int(x.split("_")[-1].split(".")[0]) if "_" in x else 0)
    
    if not test_files:
        print(f"{Fore.YELLOW}No JSON test case files found in {TEST_CASES_DIR}.{Style.RESET_ALL}")
        return
        
    for idx, f_name in enumerate(test_files, 1):
        print(f" {idx:2d}. {f_name}")
        
    try:
        choice = int(input("\nEnter the test case number (1-10): ").strip())
        if choice < 1 or choice > len(test_files):
            print(f"{Fore.RED}Invalid selection. Must be between 1 and {len(test_files)}.{Style.RESET_ALL}\n")
            return
            
        file_name = test_files[choice - 1]
        file_path = os.path.join(TEST_CASES_DIR, file_name)
        
        print(f"\n{Fore.BLUE}--- Loading and Simulating {file_name} ---{Style.RESET_ALL}")
        warehouses, agents, packages = load_simulation_data(file_path)
        engine = SimulationEngine(warehouses, agents, packages)
        
        # Run assignments and simulate
        engine.assign_packages_to_nearest_agents()
        report = engine.simulate_deliveries()
        _last_generated_report = report
        
        # Display logs and report
        print(f"\n{Fore.MAGENTA}--- Simulation Delivery Logs ---{Style.RESET_ALL}")
        for log in engine.delivery_logs:
            print(log)
            
        print(f"\n{Fore.GREEN}--- Final Summary Report ---{Style.RESET_ALL}")
        display_report_table(report)
        
        # Save output files
        save_report_to_json(report, "report.json")
        export_top_performer_to_csv(report, "top_performer.csv")
        
        # Log to Database
        db = DeliveryHistoryDB(DB_PATH)
        db.log_run(file_path, len(agents), len(packages), report)
        print(f"{Fore.GREEN}Simulation results logged to history database successfully.{Style.RESET_ALL}\n")
        
    except ValueError:
        print(f"{Fore.RED}Please enter a valid numeric value.{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"{Fore.RED}Error running test case: {e}{Style.RESET_ALL}\n")


def option_visualize_ascii():
    """
    Option 3: Draw the warehouses, agents, and package coordinates on an ASCII grid map.
    """
    print(f"\n{Fore.BLUE}=== Route & Spatial Map Visualizer ==={Style.RESET_ALL}")
    print("Which dataset would you like to visualize?")
    print(" 1. Base Case (data.json)")
    print(" 2. A specific Test Case (1-10)")
    
    try:
        choice = input("Enter choice (1-2): ").strip()
        if choice == '1':
            file_path = BASE_DATA_PATH
        elif choice == '2':
            tc_num = input("Enter Test Case number (1-10): ").strip()
            file_path = os.path.join(TEST_CASES_DIR, f"test_case_{tc_num}.json")
        else:
            print(f"{Fore.RED}Invalid option chosen.{Style.RESET_ALL}\n")
            return
            
        warehouses, agents, packages = load_simulation_data(file_path)
        map_ascii = ASCIIVisualizer.render_map(warehouses, agents, packages)
        print(map_ascii)
        print()
        
    except Exception as e:
        print(f"{Fore.RED}Failed to visualize coordinates: {e}{Style.RESET_ALL}\n")


def option_midday_event():
    """
    Option 4: Simulate a dynamic event where a new agent joins mid-day,
    triggering a re-route calculation for undelivered packages.
    """
    print(f"\n{Fore.BLUE}=== Dynamic Event Simulator: New Agent Mid-Day ==={Style.RESET_ALL}")
    
    try:
        warehouses, agents, packages = load_simulation_data(BASE_DATA_PATH)
        engine = SimulationEngine(warehouses, agents, packages)
        
        # Ask parameters
        new_agent_id = input("Enter new Agent ID (e.g. A4): ").strip()
        if not new_agent_id:
            new_agent_id = "A4"
            
        x_coord = float(input("Enter new Agent starting X coordinate (e.g. 10.0): ").strip())
        y_coord = float(input("Enter new Agent starting Y coordinate (e.g. 10.0): ").strip())
        new_agent = Agent(new_agent_id, (x_coord, y_coord))
        
        pct_input = input("Percentage of day completed when agent joins (default 50%)? (0-100): ").strip()
        pct = float(pct_input) / 100.0 if pct_input else 0.5
        
        # Execute special event simulation
        report = engine.handle_midday_agent_arrival(new_agent, delivery_percentage=pct)
        
        # Show outputs
        print(f"\n{Fore.MAGENTA}--- Simulation Execution Logs ---{Style.RESET_ALL}")
        for log in engine.delivery_logs:
            print(log)
            
        print(f"\n{Fore.GREEN}--- Updated Final Summary Report ---{Style.RESET_ALL}")
        display_report_table(report)
        
    except ValueError:
        print(f"{Fore.RED}Please provide numeric values for coordinates and percentages.{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"{Fore.RED}Error running mid-day event: {e}{Style.RESET_ALL}\n")


def option_view_history():
    """
    Option 5: Query and display simulation execution history from SQLite DB.
    """
    print(f"\n{Fore.BLUE}=== Execution History Database Logs ==={Style.RESET_ALL}")
    db = DeliveryHistoryDB(DB_PATH)
    runs = db.get_runs_history()
    
    if not runs:
        print(f"{Fore.YELLOW}No past simulation runs found in database.{Style.RESET_ALL}\n")
        return
        
    # Print runs summary
    runs_headers = ["Run ID", "Timestamp", "Configuration", "Total Agents", "Total Packages", "Best Agent"]
    print(tabulate(runs, headers=runs_headers, tablefmt="grid"))
    
    try:
        details_input = input("\nEnter a Run ID to view detailed Agent Performance (or press Enter to skip): ").strip()
        if not details_input:
            return
            
        run_id = int(details_input)
        stats = db.get_agent_performances(run_id)
        
        if not stats:
            print(f"{Fore.RED}No detailed stats found for Run ID {run_id}.{Style.RESET_ALL}\n")
            return
            
        print(f"\n{Fore.GREEN}--- Detailed Agent Stats for Run ID {run_id} ---{Style.RESET_ALL}")
        stats_headers = ["Agent ID", "Packages Delivered", "Total Distance", "Efficiency (Dist/Pkg)"]
        print(tabulate(stats, headers=stats_headers, tablefmt="fancy_grid"))
        print()
        
    except ValueError:
        print(f"{Fore.RED}Please enter a valid Run ID integer.{Style.RESET_ALL}\n")


def option_export_csv():
    """
    Option 6: Export the last generated report to CSV.
    """
    global _last_generated_report
    if not _last_generated_report:
        print(f"{Fore.YELLOW}No report available. Please run a simulation first!{Style.RESET_ALL}\n")
        return
        
    print(f"\n{Fore.BLUE}=== Exporting Last Performer Report to CSV ==={Style.RESET_ALL}")
    try:
        export_top_performer_to_csv(_last_generated_report, "top_performer.csv")
        print(f"{Fore.GREEN}Top performer exported successfully to top_performer.csv.{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"{Fore.RED}Failed to export to CSV: {e}{Style.RESET_ALL}\n")


def main_menu():
    """
    Main loop containing CLI operations.
    """
    while True:
        print(f"{Fore.CYAN}==================================================")
        print(f"{Fore.YELLOW}       FASTBOX LOGISTICS SIMULATION CLI")
        print(f"{Fore.CYAN}==================================================")
        print(" 1. Run Simulation on Base Case (data.json)")
        print(" 2. Run Simulation on a Test Case (1 to 10)")
        print(" 3. Visualize Coordinates in ASCII Grid Map")
        print(" 4. Simulate Dynamic Event (Agent Joins Mid-Day)")
        print(" 5. View Persistent Simulation History (SQLite DB)")
        print(" 6. Export Last Best Agent Statistics to CSV")
        print(" 7. Exit Program")
        print(f"{Fore.CYAN}--------------------------------------------------")
        
        try:
            choice = input(f"{Fore.GREEN}Select an option (1-7): {Style.RESET_ALL}").strip()
            
            if choice == '1':
                option_run_base_case()
            elif choice == '2':
                option_run_test_cases()
            elif choice == '3':
                option_visualize_ascii()
            elif choice == '4':
                option_midday_event()
            elif choice == '5':
                option_view_history()
            elif choice == '6':
                option_export_csv()
            elif choice == '7':
                print(f"\n{Fore.YELLOW}Thank you for using the FastBox Simulator! Goodbye.{Style.RESET_ALL}")
                sys.exit(0)
            else:
                print(f"{Fore.RED}Invalid choice. Please select an option between 1 and 7.{Style.RESET_ALL}\n")
                
        except (KeyboardInterrupt, SystemExit):
            print(f"\n\n{Fore.YELLOW}Exiting program...{Style.RESET_ALL}")
            break


if __name__ == "__main__":
    main_menu()

