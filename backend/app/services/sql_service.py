"""
SQL service for querying structured data from the database.
Uses predefined query templates for safety and includes caching.
"""
import time
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.vehicle_data import (
    VehicleSpec, TireSpec, ChargingSpec,
    MaintenanceSchedule, WarrantyInfo
)
from app.services.cache_service import get_sql_cache

logger = logging.getLogger(__name__)


class SQLService:
    """Service for executing safe SQL queries on vehicle data."""
    
    def __init__(self):
        """Initialize SQL service with query templates."""
        self.query_templates = {
            # Vehicle Specs
            "get_vehicle_weight": {
                "description": "Get vehicle weight information",
                "query": VehicleSpec,
                "fields": ["curb_weight_kg", "weight_capacity_kg"],
                "keywords": ["weight", "how heavy", "mass"]
            },
            "get_towing_capacity": {
                "description": "Get maximum towing capacity",
                "query": VehicleSpec,
                "fields": ["towing_capacity_kg"],
                "keywords": ["towing", "tow", "trailer"]
            },
            "get_performance": {
                "description": "Get vehicle performance specs",
                "query": VehicleSpec,
                "fields": ["horsepower", "torque_nm", "acceleration_0_100_sec", "top_speed_kmh"],
                "keywords": ["horsepower", "performance", "acceleration", "speed", "power"]
            },
            "get_battery_range": {
                "description": "Get battery capacity and range",
                "query": VehicleSpec,
                "fields": ["battery_capacity_kwh", "range_km", "range_miles"],
                "keywords": ["battery", "range", "distance", "capacity"]
            },
            
            # Tire Specs
            "get_tire_pressure": {
                "description": "Get recommended tire pressure",
                "query": TireSpec,
                "fields": ["tire_size", "recommended_pressure_front_psi", "recommended_pressure_rear_psi"],
                "keywords": ["tire pressure", "psi", "inflation", "air pressure"]
            },
            "get_tire_specs": {
                "description": "Get tire specifications",
                "query": TireSpec,
                "fields": ["tire_size", "diameter_inches", "width_mm"],
                "keywords": ["tire size", "tire spec", "wheel", "diameter"]
            },
            
            # Charging
            "get_charging_power": {
                "description": "Get charging power specifications",
                "query": ChargingSpec,
                "fields": ["charging_type", "max_power_kw", "charging_time_0_80_minutes"],
                "keywords": ["charging power", "charge speed", "kw", "fast charge"]
            },
            "get_charging_time": {
                "description": "Get charging time information",
                "query": ChargingSpec,
                "fields": ["charging_type", "charging_time_0_80_minutes", "charging_time_0_100_minutes"],
                "keywords": ["charging time", "how long", "charge duration"]
            },
            
            # Maintenance
            "get_maintenance_schedule": {
                "description": "Get maintenance schedule",
                "query": MaintenanceSchedule,
                "fields": ["service_type", "interval_km", "interval_months", "description"],
                "keywords": ["maintenance", "service", "schedule", "when to"]
            },
            
            # Warranty
            "get_warranty": {
                "description": "Get warranty information",
                "query": WarrantyInfo,
                "fields": ["component", "duration_years", "duration_km", "coverage_details"],
                "keywords": ["warranty", "coverage", "guarantee"]
            }
        }
    
    def find_matching_template(self, query: str) -> Optional[str]:
        """
        Find the best matching query template based on keywords.
        
        Args:
            query: User's question
            
        Returns:
            Template name or None
        """
        query_lower = query.lower()
        
        # Score each template
        scores = {}
        for template_name, template in self.query_templates.items():
            score = 0
            for keyword in template["keywords"]:
                if keyword.lower() in query_lower:
                    score += 1
            if score > 0:
                scores[template_name] = score
        
        # Return best match
        if scores:
            best_match = max(scores.items(), key=lambda x: x[1])
            return best_match[0]
        
        return None
    
    def execute_query(self, template_name: str, db: Session) -> List[Dict[str, Any]]:
        """
        Execute a predefined query template.
        
        Args:
            template_name: Name of the query template
            db: Database session
            
        Returns:
            List of results as dictionaries
        """
        if template_name not in self.query_templates:
            return []
        
        template = self.query_templates[template_name]
        model = template["query"]
        fields = template["fields"]
        
        # Query the database
        results = db.query(model).all()
        
        # Format results
        formatted_results = []
        for result in results:
            row = {}
            for field in fields:
                value = getattr(result, field, None)
                row[field] = value
            formatted_results.append(row)
        
        return formatted_results
    
    def query(self, user_query: str, db: Session) -> Dict[str, Any]:
        """
        Process user query and return results with caching.
        
        Args:
            user_query: User's natural language question
            db: Database session
            
        Returns:
            Dictionary with query results and metadata
        """
        # Get cache service
        cache = get_sql_cache()
        
        # Check cache first
        cached_result = cache.get(user_query)
        if cached_result:
            logger.info(f"🚀 SQL Cache HIT! Query: {user_query[:50]}...")
            return cached_result
        
        # Cache miss - execute query
        logger.info(f"🔍 SQL Cache MISS - executing query: {user_query[:50]}...")
        query_start = time.time()
        
        # Find matching template
        template_name = self.find_matching_template(user_query)
        
        if not template_name:
            result = {
                "success": False,
                "message": "No matching data found for this query",
                "results": [],
                "query_time": 0
            }
            # Don't cache failed queries
            return result
        
        # Execute query
        results = self.execute_query(template_name, db)
        query_time = time.time() - query_start
        
        result = {
            "success": True,
            "template": template_name,
            "description": self.query_templates[template_name]["description"],
            "results": results,
            "count": len(results),
            "query_time": query_time
        }
        
        # Cache successful results
        cache.set(user_query, result)
        logger.info(f"💾 SQL result cached (took {query_time:.3f}s)")
        
        return result


# Global instance
_sql_service = None


def get_sql_service() -> SQLService:
    """Get or create the global SQL service instance."""
    global _sql_service
    if _sql_service is None:
        _sql_service = SQLService()
    return _sql_service

