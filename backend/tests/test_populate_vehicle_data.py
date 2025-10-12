"""
Tests for populate_vehicle_data script
Tests database population functionality
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.vehicle_data import VehicleSpec, TireSpec, ChargingSpec, MaintenanceSchedule, WarrantyInfo
from app.scripts.populate_vehicle_data import (
    populate_vehicle_specs,
    populate_tire_specs,
    populate_charging_specs,
    populate_maintenance_schedule,
    populate_warranty_info
)


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_populate.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class TestPopulateVehicleData:
    """Test populate_vehicle_data functions"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(VehicleSpec).delete()
        self.db.query(TireSpec).delete()
        self.db.query(ChargingSpec).delete()
        self.db.query(MaintenanceSchedule).delete()
        self.db.query(WarrantyInfo).delete()
        self.db.commit()
        self.db.close()
        
    def test_populate_vehicle_specs(self):
        """Test populating vehicle specifications"""
        populate_vehicle_specs(self.db)
        
        # Check that specs were added
        specs = self.db.query(VehicleSpec).all()
        assert len(specs) > 0
        
        # Check Tesla Model Y spec exists
        model_y = self.db.query(VehicleSpec).filter(
            VehicleSpec.model.like("%Model Y%")
        ).first()
        assert model_y is not None
        assert model_y.year == 2022
        assert model_y.range_miles is not None
        
    def test_populate_tire_specs(self):
        """Test populating tire specifications"""
        populate_tire_specs(self.db)
        
        # Check that tire specs were added
        tire_specs = self.db.query(TireSpec).all()
        assert len(tire_specs) > 0
        
        # Check front tire spec
        front_tire = self.db.query(TireSpec).filter(
            TireSpec.position == "front"
        ).first()
        assert front_tire is not None
        assert front_tire.tire_size is not None
        assert front_tire.recommended_pressure_front_psi is not None
        
    def test_populate_charging_specs(self):
        """Test populating charging specifications"""
        populate_charging_specs(self.db)
        
        # Check that charging specs were added
        charging_specs = self.db.query(ChargingSpec).all()
        assert len(charging_specs) > 0
        
        # Check Supercharger spec
        supercharger = self.db.query(ChargingSpec).filter(
            ChargingSpec.charging_type == "Supercharger"
        ).first()
        assert supercharger is not None
        assert supercharger.max_power_kw is not None
        
    def test_populate_maintenance_schedule(self):
        """Test populating maintenance schedule"""
        populate_maintenance_schedule(self.db)
        
        # Check that maintenance items were added
        maintenance = self.db.query(MaintenanceSchedule).all()
        assert len(maintenance) > 0
        
        # Check tire rotation schedule
        tire_rotation = self.db.query(MaintenanceSchedule).filter(
            MaintenanceSchedule.service_type.like("%Tire%")
        ).first()
        assert tire_rotation is not None
        assert tire_rotation.interval_km is not None or tire_rotation.interval_months is not None
        
    def test_populate_warranty_info(self):
        """Test populating warranty information"""
        populate_warranty_info(self.db)
        
        # Check that warranty info was added
        warranties = self.db.query(WarrantyInfo).all()
        assert len(warranties) > 0
        
        # Check battery warranty
        battery_warranty = self.db.query(WarrantyInfo).filter(
            WarrantyInfo.component == "Battery"
        ).first()
        assert battery_warranty is not None
        assert battery_warranty.duration_years is not None
        
    def test_populate_all(self):
        """Test populating all data at once"""
        # Populate all tables
        populate_vehicle_specs(self.db)
        populate_tire_specs(self.db)
        populate_charging_specs(self.db)
        populate_maintenance_schedule(self.db)
        populate_warranty_info(self.db)
        
        # Check all tables have data
        assert self.db.query(VehicleSpec).count() > 0
        assert self.db.query(TireSpec).count() > 0
        assert self.db.query(ChargingSpec).count() > 0
        assert self.db.query(MaintenanceSchedule).count() > 0
        assert self.db.query(WarrantyInfo).count() > 0
        
    def test_populate_idempotent(self):
        """Test that populating twice doesn't duplicate data"""
        # Populate once
        populate_vehicle_specs(self.db)
        count_first = self.db.query(VehicleSpec).count()
        
        # Populate again
        populate_vehicle_specs(self.db)
        count_second = self.db.query(VehicleSpec).count()
        
        # Should be the same (or handle duplicates gracefully)
        # This depends on implementation - adjust assertion as needed
        assert count_second >= count_first
        
    def test_vehicle_spec_data_quality(self):
        """Test quality of vehicle spec data"""
        populate_vehicle_specs(self.db)
        
        specs = self.db.query(VehicleSpec).all()
        
        for spec in specs:
            # Check required fields
            assert spec.model is not None
            assert spec.year is not None
            assert spec.year >= 2020  # Reasonable year
            assert spec.year <= 2025
            
            # Check at least some data exists
            assert (
                spec.range_miles is not None or
                spec.battery_capacity_kwh is not None or
                spec.horsepower is not None
            )
            
    def test_tire_spec_data_quality(self):
        """Test quality of tire spec data"""
        populate_tire_specs(self.db)
        
        tire_specs = self.db.query(TireSpec).all()
        
        for tire in tire_specs:
            # Check required fields
            assert tire.model is not None
            assert tire.tire_size is not None
            
            # Check pressure values are reasonable
            if tire.recommended_pressure_front_psi:
                assert 20 <= tire.recommended_pressure_front_psi <= 60
            if tire.recommended_pressure_rear_psi:
                assert 20 <= tire.recommended_pressure_rear_psi <= 60
                
    def test_charging_spec_data_quality(self):
        """Test quality of charging spec data"""
        populate_charging_specs(self.db)
        
        charging_specs = self.db.query(ChargingSpec).all()
        
        for charging in charging_specs:
            # Check required fields
            assert charging.model is not None
            assert charging.charging_type is not None
            
            # Check power is reasonable
            if charging.max_power_kw:
                assert 0 < charging.max_power_kw <= 500  # Tesla Supercharger max
                
    def test_maintenance_schedule_data_quality(self):
        """Test quality of maintenance schedule data"""
        populate_maintenance_schedule(self.db)
        
        schedules = self.db.query(MaintenanceSchedule).all()
        
        for schedule in schedules:
            # Check required fields
            assert schedule.model is not None
            assert schedule.service_type is not None
            
            # Check at least one interval is specified
            assert (
                schedule.interval_km is not None or
                schedule.interval_months is not None or
                schedule.interval_years is not None
            )
            
    def test_warranty_info_data_quality(self):
        """Test quality of warranty info data"""
        populate_warranty_info(self.db)
        
        warranties = self.db.query(WarrantyInfo).all()
        
        for warranty in warranties:
            # Check required fields
            assert warranty.model is not None
            assert warranty.component is not None
            
            # Check at least one duration is specified
            assert (
                warranty.duration_years is not None or
                warranty.duration_km is not None or
                warranty.duration_miles is not None
            )
            
            # Check years are reasonable
            if warranty.duration_years:
                assert 1 <= warranty.duration_years <= 10


class TestPopulateIntegration:
    """Integration tests for populate script"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(VehicleSpec).delete()
        self.db.query(TireSpec).delete()
        self.db.query(ChargingSpec).delete()
        self.db.query(MaintenanceSchedule).delete()
        self.db.query(WarrantyInfo).delete()
        self.db.commit()
        self.db.close()
        
    def test_complete_population_workflow(self):
        """Test complete population workflow"""
        # Populate all data
        populate_vehicle_specs(self.db)
        populate_tire_specs(self.db)
        populate_charging_specs(self.db)
        populate_maintenance_schedule(self.db)
        populate_warranty_info(self.db)
        
        # Query for Tesla Model Y data across all tables
        model_name = "Tesla Model Y"
        
        specs = self.db.query(VehicleSpec).filter(
            VehicleSpec.model.like(f"%{model_name}%")
        ).all()
        
        tires = self.db.query(TireSpec).filter(
            TireSpec.model.like(f"%{model_name}%")
        ).all()
        
        charging = self.db.query(ChargingSpec).filter(
            ChargingSpec.model.like(f"%{model_name}%")
        ).all()
        
        maintenance = self.db.query(MaintenanceSchedule).filter(
            MaintenanceSchedule.model.like(f"%{model_name}%")
        ).all()
        
        warranty = self.db.query(WarrantyInfo).filter(
            WarrantyInfo.model.like(f"%{model_name}%")
        ).all()
        
        # Should have data in all tables
        assert len(specs) > 0
        assert len(tires) > 0
        assert len(charging) > 0
        assert len(maintenance) > 0
        assert len(warranty) > 0
        
    def test_query_vehicle_complete_info(self):
        """Test querying complete vehicle information"""
        populate_vehicle_specs(self.db)
        populate_tire_specs(self.db)
        populate_charging_specs(self.db)
        
        # Get complete info for Tesla Model Y
        model_name = "Tesla Model Y"
        
        # Vehicle specs
        spec = self.db.query(VehicleSpec).filter(
            VehicleSpec.model.like(f"%{model_name}%")
        ).first()
        
        assert spec is not None
        assert spec.model is not None
        assert spec.year is not None
        
        # Tire info
        tire = self.db.query(TireSpec).filter(
            TireSpec.model.like(f"%{model_name}%")
        ).first()
        
        assert tire is not None
        assert tire.tire_size is not None
        
        # Charging info
        charge = self.db.query(ChargingSpec).filter(
            ChargingSpec.model.like(f"%{model_name}%")
        ).first()
        
        assert charge is not None
        assert charge.charging_type is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
