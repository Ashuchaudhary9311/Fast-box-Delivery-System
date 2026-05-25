import json
import csv
import logging
from typing import Dict

logger = logging.getLogger("fastbox_reporter")

def save_report_to_json(report_data: Dict, output_path: str = "report.json"):
    """
    Task 5: Save the generated simulation report into report.json.
    """
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=4)
        logger.info(f"Report successfully saved to {output_path}")
    except IOError as e:
        logger.error(f"Failed to write JSON report to {output_path}: {e}")
        raise e


def export_top_performer_to_csv(report_data: Dict, output_path: str = "top_performer.csv"):
    """
    Bonus: Export the top-performing agent statistics into a CSV file.
    """
    best_agent_id = report_data.get("best_agent")
    if not best_agent_id or best_agent_id not in report_data:
        logger.warning("No best agent found in the report to export to CSV.")
        return

    agent_stats = report_data[best_agent_id]
    
    try:
        with open(output_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            # Write headers
            writer.writerow(["Metric", "Value"])
            # Write agent details
            writer.writerow(["Agent ID", best_agent_id])
            writer.writerow(["Packages Delivered", agent_stats["packages_delivered"]])
            writer.writerow(["Total Distance Traveled", agent_stats["total_distance"]])
            writer.writerow(["Efficiency (Dist/Pkg)", agent_stats["efficiency"]])
            
        logger.info(f"Top performer {best_agent_id} exported to CSV: {output_path}")
    except IOError as e:
        logger.error(f"Failed to write CSV export to {output_path}: {e}")
        raise e

