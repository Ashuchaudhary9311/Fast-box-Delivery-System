import math
from typing import Dict, List, Tuple
from fastbox_delivery.models import Agent, Warehouse, Package

class ASCIIVisualizer:
    """
    Renders an ASCII text-based map representing agents, warehouses, 
    and package destinations, scaled down to fit standard terminals.
    """
    @staticmethod
    def render_map(warehouses: Dict[str, Warehouse], agents: Dict[str, Agent], packages: List[Package]) -> str:
        # Define grid size
        GRID_ROWS = 15
        GRID_COLS = 60
        
        # 1. Collect all points to find the boundary box
        all_x = [0]
        all_y = [0]
        
        for w in warehouses.values():
            all_x.append(w.location[0])
            all_y.append(w.location[1])
        for a in agents.values():
            all_x.append(a.initial_location[0])
            all_y.append(a.initial_location[1])
        for p in packages:
            all_x.append(p.destination[0])
            all_y.append(p.destination[1])
            
        min_x, max_x = min(all_x), max(all_x)
        min_y, max_y = min(all_y), max(all_y)
        
        # Ensure a small margin
        max_x = max(max_x + 5, 10)
        max_y = max(max_y + 5, 10)
        
        # 2. Scale mapping helper
        def get_grid_pos(coords: Tuple[float, float]) -> Tuple[int, int]:
            x, y = coords
            # Map X to column (0 to GRID_COLS-1)
            col = int((x - min_x) / (max_x - min_x) * (GRID_COLS - 1)) if max_x > min_x else 0
            # Map Y to row (GRID_ROWS-1 is bottom, 0 is top)
            row = (GRID_ROWS - 1) - int((y - min_y) / (max_y - min_y) * (GRID_ROWS - 1)) if max_y > min_y else 0
            
            # Bound check
            col = max(0, min(col, GRID_COLS - 1))
            row = max(0, min(row, GRID_ROWS - 1))
            return row, col

        # Initialize empty character grid
        grid = [[" . " for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
        
        # A dictionary to track coordinates and what label resides there (for overlap handling)
        cell_details = {}

        # 3. Register Warehouses (W1, W2, ...)
        for w_id, w in warehouses.items():
            r, c = get_grid_pos(w.location)
            grid[r][c] = f"[{w_id}]"
            cell_details[(r, c)] = f"Warehouse {w_id} ({w.location})"

        # 4. Register Agents (A1, A2, ...)
        for a_id, a in agents.items():
            r, c = get_grid_pos(a.initial_location)
            # If a warehouse is already there, merge it or overlay
            if grid[r][c] == " . ":
                grid[r][c] = f" {a_id} "
            else:
                grid[r][c] = f"*{a_id}"  # Star indicates overlap
            cell_details[(r, c)] = cell_details.get((r, c), "") + f" | Agent {a_id} start ({a.initial_location})"

        # 5. Register Package Destinations (D1, D2, ...)
        for p in packages:
            r, c = get_grid_pos(p.destination)
            d_id = f"D{p.id[1:]}" if p.id.startswith('P') else p.id[:2]
            if grid[r][c] == " . ":
                grid[r][c] = f" {d_id} "
            else:
                if not grid[r][c].startswith('*'):
                    grid[r][c] = f"*{d_id}"  # Overlap marker
            cell_details[(r, c)] = cell_details.get((r, c), "") + f" | Package {p.id} Dest ({p.destination})"

        # 6. Build the output canvas string
        output = []
        border = "    +" + "-" * (GRID_COLS * 3) + "+"
        output.append(f"Grid boundaries: X from {min_x} to {max_x}, Y from {min_y} to {max_y}")
        output.append("Y-Axis")
        output.append(border)
        
        for r in range(GRID_ROWS):
            # Calculate corresponding approximate Y coordinate for the row
            row_y = max_y - (r / (GRID_ROWS - 1)) * (max_y - min_y) if GRID_ROWS > 1 else max_y
            row_str = "".join(grid[r])
            output.append(f"{int(row_y):3d} |{row_str}|")
            
        output.append(border)
        
        # Print X-axis labels
        x_label_row = "      "
        x_intervals = 5
        col_step = (GRID_COLS - 1) / x_intervals
        
        x_ticks = [" "] * GRID_COLS
        for i in range(x_intervals + 1):
            col_idx = int(i * col_step)
            tick_val = int(min_x + (col_idx / (GRID_COLS - 1)) * (max_x - min_x))
            tick_str = str(tick_val)
            # Insert label characters
            for idx, char in enumerate(tick_str):
                if col_idx + idx < GRID_COLS:
                    # Distribute tick label
                    pass
            x_ticks[col_idx] = "^"
            
        output.append("     " + "  ".join(x_ticks))
        
        # Build axis legend line
        axis_legend = "     "
        for i in range(x_intervals + 1):
            col_idx = int(i * col_step)
            tick_val = int(min_x + (col_idx / (GRID_COLS - 1)) * (max_x - min_x))
            axis_legend += f"{tick_val:<{int(col_step * 3)}}"
        output.append(axis_legend + "X-Axis")

        output.append("\nLegend:")
        output.append("  [W1] = Warehouse 1  |  A1  = Agent 1 Start  |  D1  = Package 1 Destination")
        output.append("  *xx  = Multiple items overlap in this grid cell")
        
        return "\n".join(output)

