"""
Vehicle data models for storing Tesla specifications and technical data.
"""
from sqlalchemy import Column, Integer, String, Float, Text
from app.core.database import Base


class VehicleSpec(Base):
    """Technical specifications of the vehicle."""
    __tablename__ = "vehicle_specs"
    
    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(100), nullable=False)  # Tesla Model Y
    year = Column(Integer, nullable=False)  # 2022
    
    # Weight and Capacity
    curb_weight_kg = Column(Float, nullable=True)  # Curb weight
    weight_capacity_kg = Column(Float, nullable=True)  # Max load capacity
    towing_capacity_kg = Column(Float, nullable=True)  # Max towing capacity
    
    # Performance
    horsepower = Column(Float, nullable=True)
    torque_nm = Column(Float, nullable=True)
    acceleration_0_100_sec = Column(Float, nullable=True)
    top_speed_kmh = Column(Float, nullable=True)
    
    # Battery and Range
    battery_capacity_kwh = Column(Float, nullable=True)
    range_km = Column(Float, nullable=True)
    range_miles = Column(Float, nullable=True)
    
    # Dimensions
    length_mm = Column(Float, nullable=True)
    width_mm = Column(Float, nullable=True)
    height_mm = Column(Float, nullable=True)
    wheelbase_mm = Column(Float, nullable=True)
    
    notes = Column(Text, nullable=True)


class TireSpec(Base):
    """Tire specifications and recommendations."""
    __tablename__ = "tire_specs"
    
    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(100), nullable=False)
    
    # Tire Details
    tire_model = Column(String(100), nullable=True)  # Tire model name
    tire_size = Column(String(50), nullable=False)  # 255/45R19
    diameter_inches = Column(Float, nullable=True)  # 19
    width_mm = Column(Float, nullable=True)  # 255
    aspect_ratio = Column(Float, nullable=True)  # 45
    
    # Pressure
    recommended_pressure_front_psi = Column(Float, nullable=True)
    recommended_pressure_rear_psi = Column(Float, nullable=True)
    recommended_pressure_front_bar = Column(Float, nullable=True)
    recommended_pressure_rear_bar = Column(Float, nullable=True)
    
    # Position
    position = Column(String(20), nullable=True)  # front, rear, all
    
    notes = Column(Text, nullable=True)


class ChargingSpec(Base):
    """Charging specifications and capabilities."""
    __tablename__ = "charging_specs"
    
    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(100), nullable=False)
    
    # Charging Type
    charging_type = Column(String(50), nullable=False)  # AC, DC, Supercharger
    connector_type = Column(String(50), nullable=True)  # Type 2, CCS, etc.
    
    # Power Specs
    max_power_kw = Column(Float, nullable=True)
    voltage = Column(Float, nullable=True)
    amperage = Column(Float, nullable=True)
    
    # Charging Time
    charging_time_0_80_minutes = Column(Float, nullable=True)
    charging_time_0_100_minutes = Column(Float, nullable=True)
    
    # Range per Hour
    range_added_per_hour_km = Column(Float, nullable=True)
    
    notes = Column(Text, nullable=True)


class MaintenanceSchedule(Base):
    """Maintenance schedule and service intervals."""
    __tablename__ = "maintenance_schedule"
    
    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(100), nullable=False)
    
    # Service Details
    service_type = Column(String(100), nullable=False)  # Tire rotation, brake fluid, etc.
    description = Column(Text, nullable=True)
    
    # Intervals
    interval_km = Column(Integer, nullable=True)  # Every X km
    interval_months = Column(Integer, nullable=True)  # Every X months
    interval_years = Column(Integer, nullable=True)  # Every X years
    
    # Cost (optional)
    estimated_cost = Column(Float, nullable=True)
    
    notes = Column(Text, nullable=True)


class WarrantyInfo(Base):
    """Warranty information for different components."""
    __tablename__ = "warranty_info"
    
    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(100), nullable=False)
    
    # Component
    component = Column(String(100), nullable=False)  # Battery, Drivetrain, Vehicle, etc.
    
    # Duration
    duration_years = Column(Integer, nullable=True)
    duration_km = Column(Integer, nullable=True)
    duration_miles = Column(Integer, nullable=True)
    
    # Coverage
    coverage_details = Column(Text, nullable=True)
    exclusions = Column(Text, nullable=True)
    
    notes = Column(Text, nullable=True)

