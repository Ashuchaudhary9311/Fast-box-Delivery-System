import sqlite3
import datetime
import os
from typing import Dict

class DeliveryHistoryDB:
    """
    Manages historical logging of simulation results in an SQLite database.
    This provides a persistent record of all simulation runs and details.
    """
    def __init__(self, db_path: str = "delivery_history.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """
        Creates the database tables if they do not already exist.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 1. Create table for overall simulation runs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS simulation_runs (
                run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                input_file TEXT NOT NULL,
                total_agents INTEGER NOT NULL,
                total_packages INTEGER NOT NULL,
                best_agent TEXT
            )
        """)
        
        # 2. Create table for individual agent results within each run
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_performances (
                performance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER,
                agent_id TEXT NOT NULL,
                packages_delivered INTEGER NOT NULL,
                total_distance REAL NOT NULL,
                efficiency REAL NOT NULL,
                FOREIGN KEY (run_id) REFERENCES simulation_runs (run_id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        conn.close()

    def log_run(self, input_file: str, total_agents: int, total_packages: int, report_data: Dict) -> int:
        """
        Logs a completed simulation run and its agent metrics into the database.
        Returns the database ID of the created run.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        best_agent = report_data.get("best_agent", "N/A")
        
        # Insert summary run data
        cursor.execute("""
            INSERT INTO simulation_runs (timestamp, input_file, total_agents, total_packages, best_agent)
            VALUES (?, ?, ?, ?, ?)
        """, (now, os.path.basename(input_file), total_agents, total_packages, best_agent))
        
        run_id = cursor.lastrowid
        
        # Insert individual agent metrics
        for agent_id, stats in report_data.items():
            if agent_id == "best_agent":
                continue
            cursor.execute("""
                INSERT INTO agent_performances (run_id, agent_id, packages_delivered, total_distance, efficiency)
                VALUES (?, ?, ?, ?, ?)
            """, (run_id, agent_id, stats["packages_delivered"], stats["total_distance"], stats["efficiency"]))
            
        conn.commit()
        conn.close()
        return run_id

    def get_runs_history(self) -> list:
        """
        Fetches all registered simulation runs for reporting.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT run_id, timestamp, input_file, total_agents, total_packages, best_agent 
            FROM simulation_runs 
            ORDER BY run_id DESC
        """)
        runs = cursor.fetchall()
        conn.close()
        return runs

    def get_agent_performances(self, run_id: int) -> list:
        """
        Fetches individual agent performance records for a specific run ID.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT agent_id, packages_delivered, total_distance, efficiency 
            FROM agent_performances 
            WHERE run_id = ?
        """, (run_id,))
        stats = cursor.fetchall()
        conn.close()
        return stats

