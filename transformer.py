"""
Transformer module: Cleans, validates, and enriches raw data.
Handles data quality checks, type conversions, and business rule validation.
"""

import pandas as pd
import logging
from typing import Tuple, List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class DataTransformer:
    """Transform and validate raw data"""
    
    def __init__(self, 
                 required_columns: List[str],
                 min_price: float = 0.01,
                 max_volume: int = 10_000_000_000):
        """
        Initialize transformer with validation rules
        
        Args:
            required_columns: List of columns that must exist
            min_price: Minimum valid stock price
            max_volume: Maximum valid trading volume
        """
        self.required_columns = required_columns
        self.min_price = min_price
        self.max_volume = max_volume
        
        self.records_valid = 0
        self.records_invalid = 0
        self.errors = []
    
    def transform(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Execute full transformation pipeline
        
        Args:
            df: Raw DataFrame
            
        Returns:
            Tuple of (cleaned_DataFrame, error_list)
        """
        logger.info(f"Starting transformation of {len(df)} records...")
        
        # Step 1: Validate columns
        df = self._validate_columns(df)
        
        # Step 2: Standardize data types
        df = self._standardize_types(df)
        
        # Step 3: Clean data
        df = self._clean_data(df)
        
        # Step 4: Validate business rules
        df, invalid_records = self._validate_business_rules(df)
        
        # Step 5: Remove duplicates
        df = self._remove_duplicates(df)
        
        logger.info(f"Transformation complete: {len(df)} valid records, "
                   f"{len(invalid_records)} invalid records")
        
        return df, invalid_records
    
    def _validate_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Verify all required columns exist"""
        missing_cols = [col for col in self.required_columns if col not in df.columns]
        
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        
        # Keep only required columns
        df = df[self.required_columns]
        logger.debug(f"Column validation passed")
        
        return df
    
    def _standardize_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convert columns to correct data types"""
        
        # Date conversion
        try:
            df['date'] = pd.to_datetime(df['date'])
            logger.debug("Converted 'date' to datetime")
        except Exception as e:
            logger.error(f"Date conversion failed: {e}")
            df['date'] = pd.NaT
        
        # Ticker to uppercase
        df['ticker'] = df['ticker'].astype(str).str.upper()
        logger.debug("Converted 'ticker' to uppercase string")
        
        # Numeric columns
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_cols:
            try:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            except Exception as e:
                logger.warning(f"Failed to convert {col}: {e}")
        
        logger.debug("Standardized all data types")
        return df
    
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove null values and whitespace"""
        
        # Remove rows with null values in critical columns
        critical_cols = ['date', 'ticker', 'close', 'volume']
        initial_rows = len(df)
        
        df = df.dropna(subset=critical_cols, how='any')
        
        removed = initial_rows - len(df)
        if removed > 0:
            logger.warning(f"Removed {removed} rows with null values in critical columns")
        
        # Trim whitespace from ticker
        df['ticker'] = df['ticker'].str.strip()
        
        logger.debug(f"Data cleaning complete: {len(df)} rows remaining")
        return df
    
    def _validate_business_rules(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Apply financial data business rules
        
        Returns:
            Tuple of (valid_records_df, invalid_records_list)
        """
        invalid_records = []
        
        # Rule 1: Prices must be positive
        price_cols = ['open', 'high', 'low', 'close']
        for col in price_cols:
            invalid_mask = (df[col] <= 0) | (df[col].isna())
            invalid_count = invalid_mask.sum()
            
            if invalid_count > 0:
                invalid_rows = df[invalid_mask].to_dict('records')
                for row in invalid_rows:
                    invalid_records.append({
                        'row': row,
                        'reason': f'{col} must be positive'
                    })
                logger.warning(f"Found {invalid_count} records with invalid {col}")
        
        # Rule 2: Volume must be non-negative
        invalid_mask = (df['volume'] < 0) | (df['volume'] > self.max_volume)
        invalid_count = invalid_mask.sum()
        
        if invalid_count > 0:
            invalid_rows = df[invalid_mask].to_dict('records')
            for row in invalid_rows:
                invalid_records.append({
                    'row': row,
                    'reason': f'volume outside valid range [0, {self.max_volume}]'
                })
            logger.warning(f"Found {invalid_count} records with invalid volume")
        
        # Rule 3: High >= Low
        invalid_mask = df['high'] < df['low']
        invalid_count = invalid_mask.sum()
        
        if invalid_count > 0:
            invalid_rows = df[invalid_mask].to_dict('records')
            for row in invalid_rows:
                invalid_records.append({
                    'row': row,
                    'reason': 'high price < low price (invalid)'
                })
            logger.warning(f"Found {invalid_count} records where high < low")
        
        # Rule 4: Close should be between High and Low (with tolerance for rounding)
        invalid_mask = ((df['close'] > df['high'] * 1.001) | 
                       (df['close'] < df['low'] * 0.999))
        invalid_count = invalid_mask.sum()
        
        if invalid_count > 0:
            logger.warning(f"Found {invalid_count} records where close is outside [low, high]")
        
        # Remove invalid records from main dataframe
        valid_records_mask = ~pd.Series([row in [r['row'] for r in invalid_records] 
                                        for row in df.to_dict('records')])
        
        # Simpler approach: keep only records that pass all checks
        df_clean = df[
            (df['open'] > 0) &
            (df['high'] > 0) &
            (df['low'] > 0) &
            (df['close'] > 0) &
            (df['volume'] >= 0) &
            (df['volume'] <= self.max_volume) &
            (df['high'] >= df['low']) &
            (df['close'].notna())
        ].copy()
        
        self.records_valid = len(df_clean)
        self.records_invalid = len(df) - len(df_clean)
        
        logger.info(f"Business rule validation: {self.records_valid} valid, "
                   f"{self.records_invalid} invalid")
        
        return df_clean, invalid_records
    
    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate records based on date and ticker"""
        
        initial_rows = len(df)
        
        # Keep first occurrence (most recent upload) of duplicate date-ticker combinations
        df = df.drop_duplicates(subset=['date', 'ticker'], keep='last')
        
        removed = initial_rows - len(df)
        if removed > 0:
            logger.info(f"Removed {removed} duplicate records")
        
        return df
    
    def get_transformation_summary(self) -> Dict:
        """Get summary of transformation statistics"""
        return {
            'records_valid': self.records_valid,
            'records_invalid': self.records_invalid,
            'total_processed': self.records_valid + self.records_invalid,
            'error_count': len(self.errors)
        }
