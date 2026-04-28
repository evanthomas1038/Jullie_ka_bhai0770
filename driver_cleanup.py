"""
Windows-specific Chrome driver cleanup helper
Fixes WinError 6 handle issues on Python 3.14+
"""
import time
import sys

def safe_quit_driver(driver):
    """
    Safely quit Chrome driver on Windows without handle errors.
    """
    if not driver:
        return
    
    try:
        # Method 1: Terminate service process first
        if hasattr(driver, 'service') and hasattr(driver.service, 'process'):
            try:
                driver.service.process.terminate()
                driver.service.process.wait(timeout=3)
            except:
                pass
        
        # Method 2: Normal quit
        driver.quit()
        
    except Exception as e:
        print(f"[!] Cleanup warning: {e}")
        
        # Method 3: Force kill Chrome processes (last resort)
        if sys.platform == 'win32':
            try:
                import psutil
                current_pid = driver.service.process.pid if hasattr(driver, 'service') else None
                
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        # Kill Chrome processes related to this driver
                        if 'chrome' in proc.info['name'].lower():
                            if current_pid and proc.info['pid'] == current_pid:
                                proc.kill()
                            elif proc.info['cmdline'] and any('--test-type' in arg for arg in proc.info['cmdline']):
                                proc.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            except ImportError:
                print("[!] psutil not installed - cannot force cleanup")
    
    # Give Windows time to release handles
    time.sleep(1)
