import math
from typing import List, Tuple

class Warehouse:
    """
    Represents a distribution center with a unique identifier and coordinate coordinates.
    """
    def __init__(self, warehouse_id: str, location: Tuple[float, float]):
        self.id = warehouse_id
        # Coordinate list [x, y]
        self.location = location

    def __repr__(self):
        return f"Warehouse(id={self.id}, location={self.location})"


class Package:
    """
    Represents a parcel that needs to be delivered from a warehouse to a destination coordinate.
    """
    def __init__(self, package_id: str, warehouse_id: str, destination: Tuple[float, float]):
        self.id = package_id
        self.warehouse_id = warehouse_id
        # Coordinate list [x, y]
        self.destination = destination
        # Delivery status
        self.is_delivered = False

    def __repr__(self):
        return f"Package(id={self.id}, warehouse={self.warehouse_id}, dest={self.destination})"


class Agent:
    """
    Represents a delivery driver/vehicle who picks up packages from warehouses and delivers them to destinations.
    """
    def __init__(self, agent_id: str, initial_location: Tuple[float, float]):
        self.id = agent_id
        # Initial starting coordinates
        self.initial_location = initial_location
        # Current location updates during simulation
        self.current_location = list(initial_location)
        # Packages assigned to this agent
        self.assigned_packages: List[Package] = []
        # Total distance traveled by this agent
        self.total_distance = 0.0

    def reset_state(self):
        """
        Resets agent simulation state back to initial configuration.
        """
        self.current_location = list(self.initial_location)
        self.total_distance = 0.0
        for pkg in self.assigned_packages:
            pkg.is_delivered = False

    @property
    def packages_delivered_count(self) -> int:
        return sum(1 for p in self.assigned_packages if p.is_delivered)

    @property
    def efficiency(self) -> float:
        """
        Returns the average distance traveled per delivered package.
        Lower values mean higher efficiency.
        """
        delivered = self.packages_delivered_count
        if delivered == 0:
            return 0.0
        return round(self.total_distance / delivered, 2)

    def calculate_distance_to(self, point: Tuple[float, float]) -> float:
        """
        Calculates the Euclidean distance from the agent's current position to a target point.
        """
        return math.sqrt(
            (self.current_location[0] - point[0])**2 + 
            (self.current_location[1] - point[1])**2
        )

    def __repr__(self):
        return (f"Agent(id={self.id}, start={self.initial_location}, "
                f"current={self.current_location}, pkgs={len(self.assigned_packages)}, "
                f"dist={self.total_distance:.2f}, eff={self.efficiency:.2f})")

