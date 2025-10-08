"""
Script to populate vehicle data tables with Tesla Model Y specifications.
Data extracted from the 2022 Tesla Model Y owner's manual.
"""
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, init_db
from app.models.vehicle_data import (
    VehicleSpec, TireSpec, ChargingSpec, 
    MaintenanceSchedule, WarrantyInfo
)


def populate_vehicle_specs(db: Session):
    """Populate vehicle specifications."""
    spec = VehicleSpec(
        model="Tesla Model Y",
        year=2022,
        curb_weight_kg=2003,  # Approximate
        weight_capacity_kg=544,  # Max payload
        towing_capacity_kg=1600,  # Max towing capacity
        horsepower=384,  # Long Range AWD
        acceleration_0_100_sec=5.0,
        top_speed_kmh=217,
        battery_capacity_kwh=75,  # Long Range
        range_km=533,  # EPA estimate
        range_miles=331,
        length_mm=4751,
        width_mm=2129,  # With mirrors
        height_mm=1624,
        wheelbase_mm=2890,
        notes="Specifications for 2022 Tesla Model Y Long Range AWD"
    )
    db.add(spec)
    print("Added vehicle specifications")


def populate_tire_specs(db: Session):
    """Populate tire specifications."""
    tires = [
        TireSpec(
            model="Tesla Model Y",
            tire_size="255/45R19",
            diameter_inches=19,
            width_mm=255,
            aspect_ratio=45,
            recommended_pressure_front_psi=42,
            recommended_pressure_rear_psi=42,
            recommended_pressure_front_bar=2.9,
            recommended_pressure_rear_bar=2.9,
            position="all",
            notes="Standard 19-inch Gemini wheels"
        ),
        TireSpec(
            model="Tesla Model Y",
            tire_size="255/40R20",
            diameter_inches=20,
            width_mm=255,
            aspect_ratio=40,
            recommended_pressure_front_psi=42,
            recommended_pressure_rear_psi=42,
            recommended_pressure_front_bar=2.9,
            recommended_pressure_rear_bar=2.9,
            position="all",
            notes="Optional 20-inch Induction wheels"
        )
    ]
    db.add_all(tires)
    print(f"Added {len(tires)} tire specifications")


def populate_charging_specs(db: Session):
    """Populate charging specifications."""
    charging = [
        ChargingSpec(
            model="Tesla Model Y",
            charging_type="AC Level 2",
            connector_type="Type 2",
            max_power_kw=11,
            voltage=240,
            amperage=48,
            charging_time_0_100_minutes=480,  # ~8 hours
            range_added_per_hour_km=65,
            notes="Home charging with Wall Connector"
        ),
        ChargingSpec(
            model="Tesla Model Y",
            charging_type="DC Supercharger",
            connector_type="CCS",
            max_power_kw=250,
            charging_time_0_80_minutes=27,
            range_added_per_hour_km=270,
            notes="Tesla Supercharger V3"
        ),
        ChargingSpec(
            model="Tesla Model Y",
            charging_type="AC Standard",
            connector_type="Type 2",
            max_power_kw=3.7,
            voltage=240,
            amperage=16,
            charging_time_0_100_minutes=1440,  # ~24 hours
            range_added_per_hour_km=22,
            notes="Standard household outlet"
        )
    ]
    db.add_all(charging)
    print(f"Added {len(charging)} charging specifications")


def populate_maintenance_schedule(db: Session):
    """Populate maintenance schedule."""
    maintenance = [
        MaintenanceSchedule(
            model="Tesla Model Y",
            service_type="Tire Rotation",
            description="Rotate tires to ensure even wear",
            interval_km=10000,
            interval_months=None,
            notes="Every 10,000-12,000 km or when tread depth difference exceeds 2/32 inch"
        ),
        MaintenanceSchedule(
            model="Tesla Model Y",
            service_type="Cabin Air Filter Replacement",
            description="Replace cabin air filter",
            interval_km=None,
            interval_months=24,
            interval_years=2,
            notes="Every 2 years (3 years for HEPA filter)"
        ),
        MaintenanceSchedule(
            model="Tesla Model Y",
            service_type="Brake Fluid Test",
            description="Test brake fluid for contamination",
            interval_km=None,
            interval_months=24,
            interval_years=2,
            notes="Every 2 years, replace if necessary"
        ),
        MaintenanceSchedule(
            model="Tesla Model Y",
            service_type="A/C Desiccant Bag Replacement",
            description="Replace air conditioning desiccant bag",
            interval_km=None,
            interval_years=6,
            notes="Every 6 years in humid regions, 4 years in extreme humidity"
        ),
        MaintenanceSchedule(
            model="Tesla Model Y",
            service_type="Battery Coolant Check",
            description="Check battery coolant for proper level and condition",
            interval_km=None,
            interval_years=4,
            notes="Every 4 years"
        )
    ]
    db.add_all(maintenance)
    print(f"Added {len(maintenance)} maintenance items")


def populate_warranty_info(db: Session):
    """Populate warranty information."""
    warranties = [
        WarrantyInfo(
            model="Tesla Model Y",
            component="Basic Vehicle",
            duration_years=4,
            duration_km=80000,
            duration_miles=50000,
            coverage_details="Comprehensive warranty covering defects in materials and workmanship",
            notes="Whichever comes first"
        ),
        WarrantyInfo(
            model="Tesla Model Y",
            component="Battery and Drive Unit",
            duration_years=8,
            duration_km=192000,
            duration_miles=120000,
            coverage_details="Warranty with minimum 70% retention of Battery capacity over the warranty period",
            notes="For Long Range AWD. Whichever comes first"
        ),
        WarrantyInfo(
            model="Tesla Model Y",
            component="Restraint System",
            duration_years=5,
            duration_km=None,
            coverage_details="Covers supplemental restraint system components",
            notes="5 years, unlimited km/miles"
        ),
        WarrantyInfo(
            model="Tesla Model Y",
            component="Corrosion",
            duration_years=12,
            duration_km=None,
            coverage_details="Covers corrosion perforation of body panels",
            notes="12 years, unlimited km/miles"
        )
    ]
    db.add_all(warranties)
    print(f"Added {len(warranties)} warranty items")


def main():
    """Main function to populate all data."""
    print("Populating Tesla Model Y data...")
    
    # Initialize database tables first
    print("Creating tables...")
    init_db()
    print("Tables created!")
    
    db = SessionLocal()
    try:
        # Clear existing data (optional - be careful in production!)
        print("Clearing existing vehicle data...")
        db.query(WarrantyInfo).delete()
        db.query(MaintenanceSchedule).delete()
        db.query(ChargingSpec).delete()
        db.query(TireSpec).delete()
        db.query(VehicleSpec).delete()
        db.commit()
        
        # Populate new data
        populate_vehicle_specs(db)
        populate_tire_specs(db)
        populate_charging_specs(db)
        populate_maintenance_schedule(db)
        populate_warranty_info(db)
        
        db.commit()
        print("\nAll data populated successfully!")
        
    except Exception as e:
        print(f"\nError: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()

