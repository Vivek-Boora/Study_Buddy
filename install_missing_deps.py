#!/usr/bin/env python3
"""
Quick script to install missing dependencies that may be causing 500 errors.
"""

import subprocess
import sys

def install_package(package_name):
    """Install a package using pip."""
    try:
        print(f"📦 Installing {package_name}...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", package_name], 
                              capture_output=True, text=True, check=True)
        print(f"✅ {package_name} installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package_name}: {e}")
        print(f"Error output: {e.stderr}")
        return False

def main():
    """Install commonly missing dependencies."""
    print("🚀 Installing missing dependencies for Study Buddy...")
    print("=" * 50)
    
    # Core dependencies that often cause 500 errors
    dependencies = [
        "PyPDF2==3.0.1",
        "python-docx==1.1.0",
        "pdfplumber==0.10.3",
        "sentence-transformers==2.2.2",
        "torch>=1.9.0",
        "transformers>=4.21.0"
    ]
    
    failed_installs = []
    
    for dep in dependencies:
        success = install_package(dep)
        if not success:
            failed_installs.append(dep)
    
    print("\n" + "=" * 50)
    
    if failed_installs:
        print(f"❌ {len(failed_installs)} packages failed to install:")
        for pkg in failed_installs:
            print(f"   - {pkg}")
        print("\n💡 Try running manually:")
        print("   pip install -r requirements_mongodb.txt")
    else:
        print("🎉 All dependencies installed successfully!")
        print("🔄 Restart your backend now:")
        print("   cd backend && python api_chroma.py")

if __name__ == "__main__":
    main()
