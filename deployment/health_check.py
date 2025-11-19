#!/usr/bin/env python3
"""
Standalone health check script for LinkedIn Post Generator.
Can be used for monitoring and load balancer health checks.
"""

import os
import sys
import json
import logging
import requests
from datetime import datetime

def check_health(base_url="http://localhost:5000", timeout=10):
    """
    Perform a health check on the application.
    
    Args:
        base_url: Base URL of the application
        timeout: Request timeout in seconds
    
    Returns:
        dict: Health check results
    """
    results = {
        'timestamp': datetime.now().isoformat(),
        'status': 'unknown',
        'checks': {},
        'errors': []
    }
    
    try:
        # Check main health endpoint
        response = requests.get(f"{base_url}/health", timeout=timeout)
        
        if response.status_code == 200:
            health_data = response.json()
            results['checks']['health_endpoint'] = {
                'status': 'pass',
                'response_time': response.elapsed.total_seconds(),
                'data': health_data
            }
            
            # Check if the application reports itself as healthy
            if health_data.get('status') == 'healthy':
                results['status'] = 'healthy'
            else:
                results['status'] = 'unhealthy'
                results['errors'].append('Application reports unhealthy status')
        else:
            results['checks']['health_endpoint'] = {
                'status': 'fail',
                'error': f'HTTP {response.status_code}'
            }
            results['status'] = 'unhealthy'
            results['errors'].append(f'Health endpoint returned {response.status_code}')
            
    except requests.exceptions.Timeout:
        results['checks']['health_endpoint'] = {
            'status': 'fail',
            'error': 'Request timeout'
        }
        results['status'] = 'unhealthy'
        results['errors'].append('Health check request timed out')
        
    except requests.exceptions.ConnectionError:
        results['checks']['health_endpoint'] = {
            'status': 'fail',
            'error': 'Connection error'
        }
        results['status'] = 'unhealthy'
        results['errors'].append('Could not connect to application')
        
    except Exception as e:
        results['checks']['health_endpoint'] = {
            'status': 'fail',
            'error': str(e)
        }
        results['status'] = 'unhealthy'
        results['errors'].append(f'Health check failed: {str(e)}')
    
    return results

def main():
    """Main health check function."""
    # Get configuration from environment
    base_url = os.getenv('HEALTH_CHECK_URL', 'http://localhost:5000')
    timeout = int(os.getenv('HEALTH_CHECK_TIMEOUT', '10'))
    output_format = os.getenv('HEALTH_CHECK_FORMAT', 'json')  # json or text
    
    # Perform health check
    results = check_health(base_url, timeout)
    
    # Output results
    if output_format.lower() == 'text':
        print(f"Status: {results['status'].upper()}")
        print(f"Timestamp: {results['timestamp']}")
        
        if results['errors']:
            print("Errors:")
            for error in results['errors']:
                print(f"  - {error}")
        
        for check_name, check_result in results['checks'].items():
            status = check_result['status'].upper()
            print(f"{check_name}: {status}")
            if 'response_time' in check_result:
                print(f"  Response time: {check_result['response_time']:.3f}s")
            if 'error' in check_result:
                print(f"  Error: {check_result['error']}")
    else:
        print(json.dumps(results, indent=2))
    
    # Exit with appropriate code
    if results['status'] == 'healthy':
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()