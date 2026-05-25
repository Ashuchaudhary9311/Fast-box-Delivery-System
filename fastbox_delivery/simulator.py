import math
import logging
from typing import Dict, List, Tuple
from fastbox_delivery.models import Agent, Warehouse, Package

logger = logging.getLogger("fastbox_simulator")

def calculate_euclidean_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """
    Utility function to calculate Euclidean distance between two 2D coordinates.
    """
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)


class SimulationEngine:
    """
    Handles the assignment of packages, sequential routing, and execution of the delivery simulation.
    """
    def __init__(self, warehouses: Dict[str, Warehouse], agents: Dict[str, Agent], packages: List[Package]):
        self.warehouses = warehouses
        self.agents = agents
        self.packages = packages
        # Simulation step logs
        self.delivery_logs = []

    def reset(self):
        """
        Resets the state of all agents and packages for a clean simulation run.
        """
        self.delivery_logs = []
        for agent in self.agents.values():
            agent.reset_state()
            agent.assigned_packages = []
        for pkg in self.packages:
            pkg.is_delivered = False

    def assign_packages_to_nearest_agents(self):
        """
        Task 2: Assigns each package to the nearest agent based on Euclidean distance
        from the agent's INITIAL position to the package's starting warehouse.
        Ties are resolved lexicographically by Agent ID.
        """
        # Clear any existing assignments first
        for agent in self.agents.values():
            agent.assigned_packages = []

        for pkg in self.packages:
            w_pos = self.warehouses[pkg.warehouse_id].location
            nearest_agent_id = None
            min_dist = float('inf')

            for agent_id, agent in self.agents.items():
                d = calculate_euclidean_distance(agent.initial_location, w_pos)
                
                # Tie-breaking logic: pick closest; if equal, pick smaller Agent ID
                if d < min_dist:
                    min_dist = d
                    nearest_agent_id = agent_id
                elif abs(d - min_dist) < 1e-9:
                    if nearest_agent_id is None or agent_id < nearest_agent_id:
                        nearest_agent_id = agent_id
            
            if nearest_agent_id:
                self.agents[nearest_agent_id].assigned_packages.append(pkg)
                logger.debug(f"Package {pkg.id} assigned to Agent {nearest_agent_id} (dist to warehouse = {min_dist:.2f})")

    def simulate_deliveries(self, random_delays: bool = False) -> Dict:
        """
        Task 3: Simulates the delivery process for each agent.
        Each agent processes their assigned packages using a greedy path-finding strategy:
        - From current location, find the closest package warehouse.
        - Travel to that warehouse (accumulate distance).
        - Travel to the package destination (accumulate distance and deliver package).
        - Update current location to destination and repeat.
        
        Optional: Simulate random delivery delays (in minutes/hours) for realistic logs.
        """
        import random
        self.delivery_logs = []
        
        # Ensure we have active assignments
        # If agent.assigned_packages is empty, make sure they are computed
        all_empty = all(len(agent.assigned_packages) == 0 for agent in self.agents.values())
        if all_empty and self.packages:
            self.assign_packages_to_nearest_agents()

        report = {}
        
        for agent_id, agent in self.agents.items():
            undelivered = list(agent.assigned_packages)
            
            if not undelivered:
                report[agent_id] = {
                    "packages_delivered": 0,
                    "total_distance": 0.0,
                    "efficiency": 0.0
                }
                continue

            agent_log = []
            agent_log.append(f"Agent {agent_id} starting at initial coordinates {agent.initial_location}")

            while undelivered:
                # Find package whose warehouse is closest to the agent's current location
                closest_pkg = None
                min_w_dist = float('inf')

                for pkg in undelivered:
                    w_pos = self.warehouses[pkg.warehouse_id].location
                    d = calculate_euclidean_distance(agent.current_location, w_pos)
                    if d < min_w_dist:
                        min_w_dist = d
                        closest_pkg = pkg
                    elif abs(d - min_w_dist) < 1e-9:
                        # Tie breaker by Package ID
                        if closest_pkg is None or pkg.id < closest_pkg.id:
                            closest_pkg = pkg

                # Execute delivery step
                w_id = closest_pkg.warehouse_id
                w_pos = self.warehouses[w_id].location
                dest_pos = closest_pkg.destination

                # Segment 1: Agent -> Warehouse
                d_to_warehouse = calculate_euclidean_distance(agent.current_location, w_pos)
                agent.total_distance += d_to_warehouse
                agent_log.append(f"  Travels from {agent.current_location} to Warehouse {w_id} at {w_pos} (dist: {d_to_warehouse:.2f})")
                agent.current_location = list(w_pos)

                # Pick up package
                agent_log.append(f"  Picks up package {closest_pkg.id} at Warehouse {w_id}")

                # Optional random delay simulation
                delay_str = ""
                if random_delays:
                    # Random delay between 5 and 30 minutes
                    delay_min = random.randint(5, 30)
                    delay_str = f" [Delayed by {delay_min} mins due to traffic]"

                # Segment 2: Warehouse -> Destination
                d_to_destination = calculate_euclidean_distance(agent.current_location, dest_pos)
                agent.total_distance += d_to_destination
                agent_log.append(f"  Travels to destination {dest_pos} (dist: {d_to_destination:.2f}){delay_str}")
                agent.current_location = list(dest_pos)

                # Complete delivery
                closest_pkg.is_delivered = True
                agent_log.append(f"  Delivered package {closest_pkg.id} at {dest_pos}")

                # Remove from undelivered list
                undelivered.remove(closest_pkg)

            # Round total distance to 2 decimal places
            agent.total_distance = round(agent.total_distance, 2)
            agent_log.append(f"Agent {agent_id} completed all deliveries. Total distance: {agent.total_distance:.2f}, Efficiency: {agent.efficiency:.2f}")
            self.delivery_logs.extend(agent_log)
            
            report[agent_id] = {
                "packages_delivered": agent.packages_delivered_count,
                "total_distance": agent.total_distance,
                "efficiency": agent.efficiency
            }

        # Determine the best agent
        # The best agent has the lowest efficiency score (distance traveled per package) and delivered >= 1 package
        best_agent = None
        min_efficiency = float('inf')
        
        for agent_id, stats in report.items():
            if stats["packages_delivered"] > 0:
                if stats["efficiency"] < min_efficiency:
                    min_efficiency = stats["efficiency"]
                    best_agent = agent_id
                elif abs(stats["efficiency"] - min_efficiency) < 1e-9:
                    # Tie break lexicographically by agent ID
                    if best_agent is None or agent_id < best_agent:
                        best_agent = agent_id

        report["best_agent"] = best_agent
        return report

    def handle_midday_agent_arrival(self, new_agent: Agent, delivery_percentage: float = 0.5) -> Dict:
        """
        Bonus: Handle new agent joining mid-day.
        - Delivers `delivery_percentage` (e.g. 50%) of packages first under original assignments.
        - Mid-way through, a new agent joins.
        - We re-assign the remaining undelivered packages based on current agent coordinates
          and the new agent's starting coordinate.
        - Complete the remaining deliveries.
        """
        # Reset and do initial assignments
        self.reset()
        self.assign_packages_to_nearest_agents()
        
        # Determine total packages
        total_pkgs = len(self.packages)
        num_initial_deliveries = int(total_pkgs * delivery_percentage)
        
        self.delivery_logs = [f"=== Simulation Start: Mid-Day Agent Event (Total packages: {total_pkgs}) ==="]
        
        # Sort packages in some sequential order to deliver the first half
        # Let's say we process them one by one across agents
        undelivered_packages = list(self.packages)
        delivered_count = 0
        
        # Deliver first half of packages
        self.delivery_logs.append(f"Processing first {num_initial_deliveries} deliveries before new agent joins:")
        
        # We simulate the delivery of packages one by one by picking the agent assigned to it
        # and letting that agent deliver it from their current position.
        while delivered_count < num_initial_deliveries and undelivered_packages:
            # Pick the next package in order
            pkg = undelivered_packages[0]
            
            # Find which agent is assigned to this package
            assigned_agent = None
            for agent in self.agents.values():
                if pkg in agent.assigned_packages:
                    assigned_agent = agent
                    break
            
            if assigned_agent:
                # Deliver this package
                w_pos = self.warehouses[pkg.warehouse_id].location
                dest_pos = pkg.destination
                
                d1 = calculate_euclidean_distance(assigned_agent.current_location, w_pos)
                d2 = calculate_euclidean_distance(w_pos, dest_pos)
                
                assigned_agent.total_distance += d1 + d2
                assigned_agent.current_location = list(dest_pos)
                pkg.is_delivered = True
                delivered_count += 1
                
                self.delivery_logs.append(f"  Agent {assigned_agent.id} delivered {pkg.id} (W:{pkg.warehouse_id} -> D:{dest_pos}). Agent now at {assigned_agent.current_location}")
                
            undelivered_packages.pop(0)

        # Introduce new agent mid-day!
        self.agents[new_agent.id] = new_agent
        self.delivery_logs.append(f"*** EVENT: Agent {new_agent.id} joins the operations at {new_agent.initial_location}! ***")
        self.delivery_logs.append("Re-assigning remaining undelivered packages based on current agent coordinates...")
        
        # Re-assign remaining packages
        # Proximity is computed from current location of active agents (and start location of new agent)
        # to the warehouse of the remaining packages.
        for pkg in undelivered_packages:
            w_pos = self.warehouses[pkg.warehouse_id].location
            nearest_agent_id = None
            min_dist = float('inf')
            
            for agent_id, agent in self.agents.items():
                # For currently active agents, we calculate from current_location.
                # Since new_agent has not moved yet, current_location is initial_location.
                d = calculate_euclidean_distance(agent.current_location, w_pos)
                if d < min_dist:
                    min_dist = d
                    nearest_agent_id = agent_id
                elif abs(d - min_dist) < 1e-9:
                    if nearest_agent_id is None or agent_id < nearest_agent_id:
                        nearest_agent_id = agent_id
            
            # Clear old assignment and update to new one
            for agent in self.agents.values():
                if pkg in agent.assigned_packages:
                    agent.assigned_packages.remove(pkg)
            
            self.agents[nearest_agent_id].assigned_packages.append(pkg)
            self.delivery_logs.append(f"  Re-assigned undelivered {pkg.id} to Agent {nearest_agent_id} (distance: {min_dist:.2f})")

        # Simulate the rest of the deliveries
        self.delivery_logs.append("Resuming remaining deliveries:")
        report = {}
        for agent_id, agent in self.agents.items():
            agent_rem_pkgs = [p for p in agent.assigned_packages if not p.is_delivered]
            
            # Keep delivering remaining
            while agent_rem_pkgs:
                # Find closest warehouse
                closest_pkg = None
                min_w_dist = float('inf')
                for pkg in agent_rem_pkgs:
                    w_pos = self.warehouses[pkg.warehouse_id].location
                    d = calculate_euclidean_distance(agent.current_location, w_pos)
                    if d < min_w_dist:
                        min_w_dist = d
                        closest_pkg = pkg
                
                w_pos = self.warehouses[closest_pkg.warehouse_id].location
                dest_pos = closest_pkg.destination
                
                d_w = calculate_euclidean_distance(agent.current_location, w_pos)
                d_d = calculate_euclidean_distance(w_pos, dest_pos)
                
                agent.total_distance += d_w + d_d
                agent.current_location = list(dest_pos)
                closest_pkg.is_delivered = True
                
                self.delivery_logs.append(f"  Agent {agent.id} delivered {closest_pkg.id} (W:{closest_pkg.warehouse_id} -> D:{dest_pos}). Agent now at {agent.current_location}")
                agent_rem_pkgs.remove(closest_pkg)
                
            agent.total_distance = round(agent.total_distance, 2)
            report[agent_id] = {
                "packages_delivered": agent.packages_delivered_count,
                "total_distance": agent.total_distance,
                "efficiency": agent.efficiency
            }
            
        # Find best agent
        best_agent = None
        min_efficiency = float('inf')
        for agent_id, stats in report.items():
            if stats["packages_delivered"] > 0:
                if stats["efficiency"] < min_efficiency:
                    min_efficiency = stats["efficiency"]
                    best_agent = agent_id
        
        report["best_agent"] = best_agent
        return report

