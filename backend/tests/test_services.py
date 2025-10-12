"""
Comprehensive tests for services
Tests pdf_service, sql_service, and related utilities
"""
import pytest
import io
from unittest.mock import Mock, patch, MagicMock
from pypdf import PdfReader

from app.services.pdf_service import PDFService
# from app.services.sql_service import SQLService  # Skipping SQL Service tests due to cache_service dependency
from app.models.vehicle_data import VehicleSpec, TireSpec
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_services.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class TestPDFService:
    """Test PDF service functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.pdf_service = PDFService()
    
    def test_extract_text_from_pdf_as_pages(self):
        """Test extracting text from PDF as pages"""
        # Create a mock PDF file
        mock_pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        
        with patch('app.services.pdf_service.PdfReader') as mock_reader:
            # Mock PDF with 2 pages
            mock_page1 = Mock()
            mock_page1.extract_text.return_value = "Page 1 content about Tesla charging"
            
            mock_page2 = Mock()
            mock_page2.extract_text.return_value = "Page 2 content about Tesla maintenance"
            
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page1, mock_page2]
            mock_reader.return_value = mock_pdf
            
            # Test extraction as pages
            result = self.pdf_service.extract_text_from_pdf(mock_pdf_content, as_pages=True)
            
            assert len(result) == 2
            assert result[0]["text"] == "Page 1 content about Tesla charging"
            assert result[0]["page"] == 1
            assert result[1]["text"] == "Page 2 content about Tesla maintenance"
            assert result[1]["page"] == 2
            
    def test_extract_text_from_pdf_as_single_string(self):
        """Test extracting text from PDF as single string"""
        mock_pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        
        with patch('app.services.pdf_service.PdfReader') as mock_reader:
            mock_page1 = Mock()
            mock_page1.extract_text.return_value = "Page 1 text"
            
            mock_page2 = Mock()
            mock_page2.extract_text.return_value = "Page 2 text"
            
            mock_pdf = Mock()
            mock_pdf.pages = [mock_page1, mock_page2]
            mock_reader.return_value = mock_pdf
            
            # Test extraction as single string
            result = self.pdf_service.extract_text_from_pdf(mock_pdf_content, as_pages=False)
            
            assert isinstance(result, str)
            assert "Page 1 text" in result
            assert "Page 2 text" in result
            
    def test_extract_text_from_pdf_empty(self):
        """Test extracting text from empty PDF"""
        mock_pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj"
        
        with patch('app.services.pdf_service.PdfReader') as mock_reader:
            mock_pdf = Mock()
            mock_pdf.pages = []
            mock_reader.return_value = mock_pdf
            
            result = self.pdf_service.extract_text_from_pdf(mock_pdf_content, as_pages=True)
            
            assert result == []
            
    def test_extract_text_from_pdf_error(self):
        """Test PDF extraction error handling"""
        mock_pdf_content = b"invalid pdf content"
        
        with patch('app.services.pdf_service.PdfReader') as mock_reader:
            mock_reader.side_effect = Exception("Invalid PDF")
            
            with pytest.raises(Exception):
                self.pdf_service.extract_text_from_pdf(mock_pdf_content)
                
    def test_chunk_text_basic(self):
        """Test basic text chunking"""
        text = "This is a test sentence. " * 100  # Long text
        
        chunks = self.pdf_service.chunk_text(text, chunk_size=200, overlap=50)
        
        assert len(chunks) > 1
        assert all(len(chunk) <= 250 for chunk in chunks)  # Allowing some buffer
        
    def test_chunk_text_small_text(self):
        """Test chunking small text"""
        text = "Small text"
        
        chunks = self.pdf_service.chunk_text(text, chunk_size=200, overlap=50)
        
        assert len(chunks) == 1
        assert chunks[0] == text
        
    def test_chunk_text_empty(self):
        """Test chunking empty text"""
        text = ""
        
        chunks = self.pdf_service.chunk_text(text, chunk_size=200, overlap=50)
        
        assert chunks == [""]
        
    def test_chunk_text_with_overlap(self):
        """Test chunking with overlap"""
        text = "A B C D E F G H I J K L M N O P Q R S T U V W X Y Z " * 10
        
        chunks = self.pdf_service.chunk_text(text, chunk_size=100, overlap=20)
        
        assert len(chunks) > 1
        # Check that chunks have overlap
        for i in range(len(chunks) - 1):
            # Some content should appear in consecutive chunks
            assert len(chunks[i]) > 0
            assert len(chunks[i+1]) > 0


@pytest.mark.skip(reason="SQL Service depends on cache_service which doesn't exist in V2")
class TestSQLService:
    """Test SQL service functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        self.sql_service = SQLService()
        
        # Add test data
        spec1 = VehicleSpec(
            model="Tesla Model Y",
            year=2022,
            range_miles=330,
            battery_capacity_kwh=75
        )
        spec2 = VehicleSpec(
            model="Tesla Model 3",
            year=2022,
            range_miles=350,
            battery_capacity_kwh=82
        )
        tire1 = TireSpec(
            model="Tesla Model Y",
            tire_size="255/45R19",
            recommended_pressure_front_psi=42
        )
        
        self.db.add_all([spec1, spec2, tire1])
        self.db.commit()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(VehicleSpec).delete()
        self.db.query(TireSpec).delete()
        self.db.commit()
        self.db.close()
        
    def test_validate_sql_safe_query(self):
        """Test SQL validation with safe query"""
        safe_query = "SELECT * FROM vehicle_specs WHERE model LIKE '%Tesla%' LIMIT 10"
        
        is_valid, error = self.sql_service.validate_sql(safe_query)
        
        assert is_valid is True
        assert error is None
        
    def test_validate_sql_multiple_statements(self):
        """Test SQL validation rejects multiple statements"""
        unsafe_query = "SELECT * FROM vehicle_specs; DROP TABLE vehicle_specs;"
        
        is_valid, error = self.sql_service.validate_sql(unsafe_query)
        
        assert is_valid is False
        assert "multiple statements" in error.lower()
        
    def test_validate_sql_ddl(self):
        """Test SQL validation rejects DDL statements"""
        ddl_queries = [
            "DROP TABLE vehicle_specs",
            "CREATE TABLE test (id INT)",
            "ALTER TABLE vehicle_specs ADD COLUMN test VARCHAR(100)",
            "TRUNCATE TABLE vehicle_specs"
        ]
        
        for query in ddl_queries:
            is_valid, error = self.sql_service.validate_sql(query)
            assert is_valid is False
            assert "not allowed" in error.lower()
            
    def test_validate_sql_dml(self):
        """Test SQL validation rejects DML statements"""
        dml_queries = [
            "INSERT INTO vehicle_specs VALUES (1, 'Test', 2022)",
            "UPDATE vehicle_specs SET range_miles = 400",
            "DELETE FROM vehicle_specs WHERE id = 1"
        ]
        
        for query in dml_queries:
            is_valid, error = self.sql_service.validate_sql(query)
            assert is_valid is False
            assert "not allowed" in error.lower()
            
    def test_validate_sql_no_limit(self):
        """Test SQL validation requires LIMIT"""
        query_without_limit = "SELECT * FROM vehicle_specs WHERE model LIKE '%Tesla%'"
        
        is_valid, error = self.sql_service.validate_sql(query_without_limit)
        
        assert is_valid is False
        assert "must include LIMIT" in error
        
    def test_validate_sql_invalid_table(self):
        """Test SQL validation rejects queries to invalid tables"""
        query = "SELECT * FROM users LIMIT 10"
        
        is_valid, error = self.sql_service.validate_sql(query)
        
        assert is_valid is False
        assert "not allowed" in error.lower()
        
    def test_execute_sql_success(self):
        """Test executing valid SQL query"""
        query = "SELECT * FROM vehicle_specs WHERE model LIKE '%Model Y%' LIMIT 10"
        
        results, error = self.sql_service.execute_sql(query, self.db)
        
        assert error is None
        assert len(results) >= 1
        assert results[0][0] == "Tesla Model Y"  # First column is model
        
    def test_execute_sql_with_filter(self):
        """Test executing SQL with filter"""
        query = "SELECT model, range_miles FROM vehicle_specs WHERE range_miles > 300 LIMIT 10"
        
        results, error = self.sql_service.execute_sql(query, self.db)
        
        assert error is None
        assert len(results) >= 2
        
    def test_execute_sql_invalid_query(self):
        """Test executing invalid SQL query"""
        query = "SELECT * FROM invalid_table LIMIT 10"
        
        results, error = self.sql_service.execute_sql(query, self.db)
        
        assert results is None
        assert error is not None
        
    def test_execute_sql_validation_error(self):
        """Test executing SQL that fails validation"""
        query = "DROP TABLE vehicle_specs"
        
        results, error = self.sql_service.execute_sql(query, self.db)
        
        assert results is None
        assert error is not None
        assert "not allowed" in error.lower()
        
    def test_format_results_to_text(self):
        """Test formatting SQL results to text"""
        results = [
            ("Tesla Model Y", 330, 75),
            ("Tesla Model 3", 350, 82)
        ]
        columns = ["model", "range_miles", "battery_kwh"]
        
        formatted = self.sql_service.format_results_to_text(results, columns)
        
        assert "Tesla Model Y" in formatted
        assert "330" in formatted
        assert "Tesla Model 3" in formatted
        assert "350" in formatted
        
    def test_format_results_empty(self):
        """Test formatting empty results"""
        results = []
        columns = ["model", "range_miles"]
        
        formatted = self.sql_service.format_results_to_text(results, columns)
        
        assert "No results found" in formatted or formatted == ""
        
    def test_get_schema_info(self):
        """Test getting database schema information"""
        schema_info = self.sql_service.get_schema_info(self.db)
        
        assert "vehicle_specs" in schema_info
        assert "tire_specs" in schema_info
        assert "charging_specs" in schema_info
        assert "maintenance_schedule" in schema_info
        assert "warranty_info" in schema_info
        
    def test_get_table_columns(self):
        """Test getting table columns"""
        columns = self.sql_service.get_table_columns("vehicle_specs", self.db)
        
        assert "model" in columns
        assert "year" in columns
        assert "range_miles" in columns
        assert "battery_capacity_kwh" in columns


@pytest.mark.skip(reason="SQL Service depends on cache_service which doesn't exist in V2")
class TestSQLServiceIntegration:
    """Integration tests for SQL service"""
    
    def setup_method(self):
        """Setup for each test"""
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        self.sql_service = SQLService()
        
    def teardown_method(self):
        """Cleanup after each test"""
        self.db.query(VehicleSpec).delete()
        self.db.query(TireSpec).delete()
        self.db.commit()
        self.db.close()
        
    def test_complete_query_workflow(self):
        """Test complete SQL query workflow"""
        # Add test data
        spec = VehicleSpec(
            model="Tesla Model Y",
            year=2022,
            range_miles=330,
            battery_capacity_kwh=75,
            horsepower=384
        )
        self.db.add(spec)
        self.db.commit()
        
        # Validate query
        query = "SELECT model, range_miles, horsepower FROM vehicle_specs WHERE model LIKE '%Tesla%' LIMIT 10"
        is_valid, error = self.sql_service.validate_sql(query)
        assert is_valid is True
        
        # Execute query
        results, error = self.sql_service.execute_sql(query, self.db)
        assert error is None
        assert len(results) >= 1
        
        # Format results
        columns = ["model", "range_miles", "horsepower"]
        formatted = self.sql_service.format_results_to_text(results, columns)
        assert "Tesla Model Y" in formatted
        assert "330" in formatted
        
    def test_complex_query_with_joins(self):
        """Test complex query with multiple conditions"""
        # Add test data
        spec1 = VehicleSpec(model="Tesla Model Y", year=2022, range_miles=330)
        spec2 = VehicleSpec(model="Tesla Model Y", year=2023, range_miles=350)
        spec3 = VehicleSpec(model="Tesla Model 3", year=2022, range_miles=350)
        self.db.add_all([spec1, spec2, spec3])
        self.db.commit()
        
        # Query with multiple conditions
        query = """
        SELECT model, year, range_miles 
        FROM vehicle_specs 
        WHERE model LIKE '%Model Y%' AND year >= 2022 
        LIMIT 10
        """
        
        results, error = self.sql_service.execute_sql(query, self.db)
        assert error is None
        assert len(results) == 2  # Should return both Model Y entries
        
    def test_error_recovery(self):
        """Test error recovery from bad queries"""
        # First query fails
        bad_query = "SELECT * FROM nonexistent_table LIMIT 10"
        results1, error1 = self.sql_service.execute_sql(bad_query, self.db)
        assert results1 is None
        assert error1 is not None
        
        # Second query should still work
        good_query = "SELECT * FROM vehicle_specs LIMIT 10"
        results2, error2 = self.sql_service.execute_sql(good_query, self.db)
        assert error2 is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
