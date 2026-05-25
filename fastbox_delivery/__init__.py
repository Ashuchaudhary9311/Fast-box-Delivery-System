"""
fastbox_delivery
================
Logistics simulation package for the FastBox Delivery System.

Public API
----------
    from fastbox_delivery.models     import Warehouse, Agent, Package
    from fastbox_delivery.parser     import parse_json_manually
    from fastbox_delivery.simulator  import SimulationEngine
    from fastbox_delivery.reporter   import save_report_to_json, export_top_performer_to_csv
    from fastbox_delivery.database   import DeliveryHistoryDB
    from fastbox_delivery.visualizer import ASCIIVisualizer
"""

# Package version – bump this when making significant changes
__version__ = "1.0.0"
__author__ = "FastBox Logistics Team"
