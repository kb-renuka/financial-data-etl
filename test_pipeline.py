"""
Unit tests for ETL pipeline components
Run: pytest tests/test_pipeline.py -v
"""

import pytest
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.extractor import DataExtractor
from src.transformer import DataTransformer


class TestDataExtractor:
    """Test extraction functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.extractor = DataExtractor()
    
    def test_extract_from_csv_valid_file(self):
        """Test extraction from valid CSV"""
        csv_path = 'data/raw/trading_data.csv'
        
        if Path(csv_path).exists():
            df, count = self.extractor.extract_from_csv(csv_path)
            
            assert count > 0, "Should extract records"
            assert len(df) == count, "Record count should match DataFrame length"
            assert 'date' in df.columns, "Should have date column"
            assert 'ticker' in df.columns, "Should have ticker column"
    
    def test_extract_from_csv_missing_file(self):
        """Test extraction from non-existent file"""
        with pytest.raises(FileNotFoundError):
            self.extractor.extract_from_csv('nonexistent.csv')


class TestDataTransformer:
    """Test transformation functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.transformer = DataTransformer(
            required_columns=['date', 'ticker', 'open', 'high', 'low', 'close', 'volume'],
            min_price=0.01,
            max_volume=10_000_000_000
        )
    
    def test_transform_valid_data(self):
        """Test transformation with valid data"""
        # Create sample data
        df = pd.DataFrame({
            'date': ['2024-01-01', '2024-01-02'],
            'ticker': ['AAPL', 'MSFT'],
            'open': [150.0, 310.0],
            'high': [152.0, 312.0],
            'low': [149.0, 309.0],
            'close': [151.0, 311.0],
            'volume': [1000000, 800000]
        })
        
        df_clean, errors = self.transformer.transform(df)
        
        assert len(df_clean) == 2, "Should keep valid records"
        assert len(errors) == 0, "Should have no errors"
    
    def test_transform_invalid_prices(self):
        """Test transformation with negative prices"""
        df = pd.DataFrame({
            'date': ['2024-01-01', '2024-01-02'],
            'ticker': ['AAPL', 'MSFT'],
            'open': [150.0, -310.0],  # Invalid: negative
            'high': [152.0, 312.0],
            'low': [149.0, 309.0],
            'close': [151.0, 311.0],
            'volume': [1000000, 800000]
        })
        
        df_clean, errors = self.transformer.transform(df)
        
        assert len(df_clean) == 1, "Should remove record with negative price"
    
    def test_transform_invalid_volume(self):
        """Test transformation with excessive volume"""
        df = pd.DataFrame({
            'date': ['2024-01-01'],
            'ticker': ['AAPL'],
            'open': [150.0],
            'high': [152.0],
            'low': [149.0],
            'close': [151.0],
            'volume': [999_999_999_999]  # Exceeds max_volume
        })
        
        df_clean, errors = self.transformer.transform(df)
        
        assert len(df_clean) == 0, "Should remove record with excessive volume"
    
    def test_transform_high_low_constraint(self):
        """Test transformation where high < low"""
        df = pd.DataFrame({
            'date': ['2024-01-01'],
            'ticker': ['AAPL'],
            'open': [150.0],
            'high': [149.0],  # Invalid: high < low
            'low': [151.0],
            'close': [150.0],
            'volume': [1000000]
        })
        
        df_clean, errors = self.transformer.transform(df)
        
        assert len(df_clean) == 0, "Should remove record where high < low"
    
    def test_transform_missing_columns(self):
        """Test transformation with missing columns"""
        df = pd.DataFrame({
            'date': ['2024-01-01'],
            'ticker': ['AAPL'],
            # Missing: open, high, low, close, volume
        })
        
        with pytest.raises(ValueError):
            self.transformer.transform(df)
    
    def test_transformation_summary(self):
        """Test getting transformation summary"""
        summary = self.transformer.get_transformation_summary()
        
        assert 'records_valid' in summary
        assert 'records_invalid' in summary
        assert 'total_processed' in summary


class TestDataIntegration:
    """Integration tests"""
    
    def test_extract_and_transform(self):
        """Test full extract → transform flow"""
        csv_path = 'data/raw/trading_data.csv'
        
        if Path(csv_path).exists():
            # Extract
            extractor = DataExtractor()
            df_raw, extract_count = extractor.extract_from_csv(csv_path)
            
            # Transform
            transformer = DataTransformer(
                required_columns=['date', 'ticker', 'open', 'high', 'low', 'close', 'volume'],
                min_price=0.01,
                max_volume=10_000_000_000
            )
            df_clean, errors = transformer.transform(df_raw)
            
            # Verify
            assert extract_count > 0, "Should extract data"
            assert len(df_clean) <= extract_count, "Transformed data should not exceed extracted"
            assert len(df_clean) > 0, "Should have valid records after transformation"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
