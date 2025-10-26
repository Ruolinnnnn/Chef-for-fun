#!/usr/bin/env python3
"""
Smart Chef Assistant - One-click startup script
Handles environment setup and launches the Streamlit application
"""

import os
import sys
import subprocess
import time
import webbrowser
import threading
import queue
import socket
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

def is_port_in_use(port: int) -> bool:
    """Check if a port is already in use"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('localhost', port))
            return False
        except OSError:
            return True

def find_available_port(start_port: int, end_port: int) -> int:
    """Find an available port in the given range"""
    for port in range(start_port, end_port + 1):
        if not is_port_in_use(port):
            return port
    return None

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_environment():
    """Check and load environment variables"""
    env_file = Path(".env")
    
    if not env_file.exists():
        print("❌ .env file not found!")
        print("Please copy .env.example to .env and configure your API key")
        return False
    
    # Load environment variables
    load_dotenv()
    
    # Check required variables
    required_vars = ["OPENAI_API_KEY", "OPENAI_API_BASE"]
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        return False
    
    print("✅ Environment variables configured")
    return True

def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    # Check critical imports with better error handling
    critical_imports = [
        ("streamlit", "streamlit"),
        ("autogen", "autogen"), 
        ("openai", "openai"),
        ("pydantic", "pydantic"),
        ("PIL", "pillow"),
        ("loguru", "loguru"),
        ("dotenv", "python-dotenv")
    ]
    
    missing_packages = []
    
    for import_name, package_name in critical_imports:
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(package_name)
    
    # Special handling for opencv-python (cv2)
    try:
        import cv2
    except ImportError:
        missing_packages.append("opencv-python")
    
    if missing_packages:
        print(f"⚠️  Missing packages: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        
        try:
            # Install with numpy compatibility fix
            install_cmd = [sys.executable, "-m", "pip", "install"] + missing_packages
            if "opencv-python" in missing_packages:
                # Add numpy constraint for opencv compatibility
                install_cmd.extend(["numpy<2.0"])
            
            subprocess.check_call(install_cmd)
            print("✅ Dependencies installed successfully")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            return False
    else:
        print("✅ All dependencies are installed")
    
    return True

def create_directories():
    """Create necessary directories"""
    directories = [
        "data",
        "data/sessions", 
        "data/cache",
        "data/logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✅ Data directories created")
    return True

def test_system():
    """Run basic system tests"""
    print("🔍 Running system tests...")
    
    try:
        # Test core imports with warnings suppression
        import warnings
        warnings.filterwarnings("ignore", category=DeprecationWarning)
        warnings.filterwarnings("ignore", category=UserWarning)
        
        # Add app directory to path for testing
        import sys
        sys.path.insert(0, str(Path("app").absolute()))
        
        from core.state import PantryState
        print("  ✓ Core state module imported")
        
        # Test state creation
        state = PantryState(session_id="test")
        print("  ✓ State creation successful")
        
        # Test LLM client (without actual API call)
        from llm.client import LLMClient
        print("  ✓ LLM client module imported")
        
        # Test session management
        from utils.session import session_manager
        print("  ✓ Session manager imported")
        
        print("✅ System tests passed")
        return True
        
    except Exception as e:
        print(f"❌ System test failed: {e}")
        print("  Note: Some warnings about NumPy compatibility are expected")
        return False

def launch_streamlit():
    """Launch the Streamlit application with continuous monitoring"""
    print("🚀 Starting Smart Chef Assistant...")
    print("📱 Web interface will open at: http://localhost:8501")
    print("📊 Log monitoring will start after application launch")
    print("⏹️  Press Ctrl+C to stop the application and monitoring")
    print()
    
    # Check if app file exists
    app_file = Path("app/main_streamlit.py")
    
    if not app_file.exists():
        print("❌ Streamlit app file not found!")
        return False
    
    try:
        # Set environment variable for proper module resolution
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path("app").absolute())
        
        # Check if port is available
        port = 8501
        if is_port_in_use(port):
            print(f"⚠️  Port {port} is already in use. Trying to find available port...")
            port = find_available_port(8501, 8510)
            if not port:
                print("❌ No available ports found in range 8501-8510")
                return False
            print(f"✅ Using port {port}")
        
        # Launch Streamlit in background
        print("🔄 Starting Streamlit server...")
        streamlit_process = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", 
            str(app_file),
            "--server.port", str(port),
            "--server.address", "localhost",
            "--server.headless", "true"
        ], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, 
           universal_newlines=True, bufsize=1)
        
        # Wait a moment for Streamlit to start
        print("⏳ Waiting for Streamlit to initialize...")
        time.sleep(5)
        
        if streamlit_process.poll() is None:
            print("✅ Streamlit server started successfully")
            print(f"🌐 Web interface available at: http://localhost:{port}")
            
            # Try to open browser
            try:
                import webbrowser
                webbrowser.open(f"http://localhost:{port}")
                print("🌐 Browser opened automatically")
            except Exception as e:
                print(f"⚠️  Could not open browser automatically: {e}")
                print(f"📱 Please manually open: http://localhost:{port}")
            
            # Start log monitoring
            monitor_logs_and_process(streamlit_process)
        else:
            print("❌ Streamlit failed to start")
            # Try to get error output
            try:
                stdout, stderr = streamlit_process.communicate(timeout=1)
                if stdout:
                    print(f"STDOUT: {stdout}")
                if stderr:
                    print(f"STDERR: {stderr}")
            except:
                pass
            return False
        
    except KeyboardInterrupt:
        print("\n👋 Smart Chef Assistant stopped")
        return True
    except Exception as e:
        print(f"❌ Failed to start Streamlit: {e}")
        return False

def monitor_logs_and_process(streamlit_process):
    """Monitor application logs and process status"""
    print("\n" + "="*60)
    print("📊 SMART CHEF ASSISTANT - LOG MONITOR")
    print("="*60)
    print("🔍 Monitoring application logs and process status...")
    print("📝 Application logs will appear below:")
    print("⚠️  Press Ctrl+C to stop monitoring and shutdown")
    print("-"*60)
    
    # Create log directory if it doesn't exist
    log_dir = Path("data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Create log file with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"chef_assistant_{timestamp}.log"
    
    try:
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"Smart Chef Assistant Log - Started at {datetime.now()}\n")
            f.write("="*60 + "\n\n")
            
            print(f"📁 Logs are being saved to: {log_file}")
            print("-"*60)
            
            # Monitor both Streamlit output and application logs
            while streamlit_process.poll() is None:
                try:
                    # Check for Streamlit output
                    if streamlit_process.stdout:
                        line = streamlit_process.stdout.readline()
                        if line:
                            timestamp_str = datetime.now().strftime("%H:%M:%S")
                            formatted_line = f"[{timestamp_str}] STREAMLIT: {line.strip()}"
                            print(formatted_line)
                            f.write(formatted_line + "\n")
                            f.flush()
                    
                    # Monitor application log files
                    monitor_app_logs(f)
                    
                    # Brief pause to prevent excessive CPU usage
                    time.sleep(0.1)
                    
                except Exception as e:
                    error_msg = f"[{datetime.now().strftime('%H:%M:%S')}] LOG_MONITOR_ERROR: {e}"
                    print(error_msg)
                    f.write(error_msg + "\n")
                    f.flush()
            
            # Process has ended
            end_msg = f"[{datetime.now().strftime('%H:%M:%S')}] PROCESS_ENDED: Streamlit process terminated"
            print(end_msg)
            f.write(end_msg + "\n")
            
    except KeyboardInterrupt:
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] USER_INTERRUPT: Stopping monitoring...")
        
        # Terminate Streamlit process
        if streamlit_process.poll() is None:
            print("🛑 Shutting down Streamlit server...")
            streamlit_process.terminate()
            
            # Wait for graceful shutdown
            try:
                streamlit_process.wait(timeout=5)
                print("✅ Streamlit server stopped gracefully")
            except subprocess.TimeoutExpired:
                print("⚠️  Force killing Streamlit server...")
                streamlit_process.kill()
                streamlit_process.wait()
                print("✅ Streamlit server force stopped")
        
        print(f"📁 Complete logs saved to: {log_file}")
        print("👋 Monitoring stopped")
    
    except Exception as e:
        print(f"❌ Monitoring error: {e}")
    
    finally:
        # Ensure process is terminated
        if streamlit_process.poll() is None:
            streamlit_process.terminate()

def monitor_app_logs(log_file_handle):
    """Monitor application-specific log files"""
    try:
        # Monitor the latest application log file
        app_log_dir = Path("data/logs")
        if app_log_dir.exists():
            # Find the most recent log file
            log_files = list(app_log_dir.glob("*.log"))
            if log_files:
                latest_log = max(log_files, key=lambda x: x.stat().st_mtime)
                
                # Read new lines from the log file (simplified approach)
                # In a production system, you'd want to track file position
                try:
                    with open(latest_log, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        # Only show recent lines to avoid spam
                        for line in lines[-5:]:  # Show last 5 lines
                            if line.strip() and not line.startswith("Smart Chef Assistant Log"):
                                timestamp_str = datetime.now().strftime("%H:%M:%S")
                                formatted_line = f"[{timestamp_str}] APP_LOG: {line.strip()}"
                                print(formatted_line)
                                log_file_handle.write(formatted_line + "\n")
                                log_file_handle.flush()
                except:
                    pass  # Ignore file access errors
    except:
        pass  # Ignore monitoring errors

def print_monitoring_help():
    """Print help information for log monitoring"""
    print("\n" + "="*60)
    print("📖 LOG MONITORING HELP")
    print("="*60)
    print("🔍 Log Types:")
    print("  • STREAMLIT: Streamlit server messages")
    print("  • APP_LOG: Application-specific logs")
    print("  • SYSTEM: System status messages")
    print()
    print("🎯 Key Events to Watch:")
    print("  • User interactions (image uploads, recipe generation)")
    print("  • Agent communications (PantryAgent, RecipeAgent, etc.)")
    print("  • API calls and responses")
    print("  • Error messages and warnings")
    print()
    print("📁 Log Files:")
    print("  • Real-time logs: Console output")
    print("  • Persistent logs: data/logs/chef_assistant_*.log")
    print("  • Application logs: data/logs/*.log")
    print("="*60)

def main():
    """Main startup routine"""
    print("🍳 Smart Chef Assistant Startup")
    print("=" * 40)
    
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    # Run checks
    checks = [
        ("Python Version", check_python_version),
        ("Environment", check_environment), 
        ("Dependencies", check_dependencies),
        ("Directories", create_directories),
        ("System Tests", test_system)
    ]
    
    for check_name, check_func in checks:
        print(f"\n📋 {check_name}")
        print("-" * len(check_name))
        
        if callable(check_func):
            if not check_func():
                print(f"\n❌ {check_name} failed. Please fix the issues above.")
                return 1
        else:
            check_func()  # For functions that don't return boolean
    
    print("\n" + "=" * 40)
    print("✅ All checks passed!")
    print("=" * 40)
    
    # Show monitoring help before launch
    print_monitoring_help()
    
    # Launch application with monitoring
    success = launch_streamlit()
    return 0 if success else 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n👋 Startup cancelled")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
