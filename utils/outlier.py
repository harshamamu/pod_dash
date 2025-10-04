import pandas as pd
from typing import Tuple, Dict, Any

def detect_outliers(data: pd.Series, method: str) -> Tuple[pd.Index, Dict[str, Any]]:
    """
    Detects outliers using specified method and returns indices of valid data, 
    plus an information dictionary.
    """
    if len(data) < 2:
        return data.index, {
            'method': method,
            'outliers_count': 0,
            'total_count': len(data),
            'thresholds': 'N/A',
            'reliability': 'Insufficient data for outlier detection'
        }
    
    mask = pd.Series(True, index=data.index)
    
    if method == "Quartile-based (IQR)":
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        mask = (data >= lower_bound) & (data <= upper_bound)
        info = {'method': 'IQR (1.5x multiplier)', 'thresholds': f'{lower_bound:.2f}h - {upper_bound:.2f}h'}
        
    elif method == "Mean ± Standard Deviation":
        mean = data.mean()
        std = data.std()
        lower_bound = mean - 1.5 * std
        upper_bound = mean + 1.5 * std
        mask = (data >= lower_bound) & (data <= upper_bound)
        info = {'method': 'Standard Deviation (1.5x multiplier)', 'thresholds': f'{lower_bound:.2f}h - {upper_bound:.2f}h'}
        
    elif method == "Top Percentile Removal":
        percentile_95 = data.quantile(0.95)
        mask = data <= percentile_95
        info = {'method': 'Top 5% Removal', 'thresholds': f'≤ {percentile_95:.2f}h'}
            
    elif method == "Modified Z-Score":
        median = data.median()
        mad = (data - median).abs().median()
        threshold = 3.5 
        modified_z_scores = 0.6745 * (data - median) / mad if mad != 0 else 0
        mask = abs(modified_z_scores) <= threshold
        info = {'method': 'Modified Z-Score (threshold: 3.5)', 'thresholds': f'|Modified Z| ≤ {threshold}'}
            
    elif method == "Domain-Specific (Median Multiple)":
        median = data.median()
        upper_bound = median * 2.0
        mask = data <= upper_bound
        info = {'method': 'Domain Rule (2x median)', 'thresholds': f'≤ {upper_bound:.2f}h (2x {median:.2f}h)'}
    
    # Common info fields
    info['outliers_count'] = len(data) - mask.sum()
    info['total_count'] = len(data)
    
    # Add reliability assessment
    if len(data) < 5:
        info['reliability'] = 'Insufficient data - results unreliable'
    elif len(data) < 10:
        info['reliability'] = 'Limited data - use caution'
    else:
        info['reliability'] = '✓ Sufficient data for reliable detection'
        
    return data[mask].index, info
