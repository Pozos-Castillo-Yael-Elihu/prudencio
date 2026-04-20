"""
Prudencio Robot - Version Information
=====================================

Central version management for the Prudencio robot project.
"""

__version__ = "2.0.0"
__version_info__ = (2, 0, 0)

# Release information
__title__ = "Prudencio Robot"
__description__ = "Sistema Robótico Avanzado con IA, Navegación Autónoma y Control Multimodal"
__author__ = "YoyobubuXD (Yael Elihu Pozos Castillo)"
__author_email__ = "yael.pozos@example.com"
__license__ = "MIT"
__copyright__ = "Copyright (c) 2025 Yael Elihu Pozos Castillo"

# URLs
__url__ = "https://github.com/Pozos-Castillo-Yael-Elihu/prudencio"
__download_url__ = "https://github.com/Pozos-Castillo-Yael-Elihu/prudencio/archive/main.zip"

# Build information
__build_date__ = "2025-08-10"
__build_number__ = "20250810"

# Supported versions
__python_requires__ = ">=3.8"
__platforms__ = ["Linux", "Windows", "macOS"]

# Feature flags
FEATURES = {
    "web_interface": True,
    "voice_control": True,
    "face_recognition": True,
    "autonomous_navigation": True,
    "slam_mapping": True,
    "iot_integration": True,
    "arduino_support": True,
    "simulation_mode": True,
    "docker_support": True,
    "api_rest": True,
    "websocket_realtime": True,
    "mqtt_messaging": True,
}

# Version checking
def get_version():
    """Get the current version string."""
    return __version__

def get_version_info():
    """Get the current version as a tuple."""
    return __version_info__

def check_python_version():
    """Check if the current Python version is supported."""
    import sys
    if sys.version_info < (3, 8):
        raise RuntimeError(f"Prudencio requires Python 3.8 or later, but you are using Python {sys.version}")
    return True

def get_build_info():
    """Get build information as a dictionary."""
    return {
        "version": __version__,
        "build_date": __build_date__,
        "build_number": __build_number__,
        "python_requires": __python_requires__,
        "platforms": __platforms__,
        "features": FEATURES,
    }

# Version banner
def print_version_banner():
    """Print a version banner with project information."""
    banner = f"""
╔══════════════════════════════════════════════════════════════╗
║                      PRUDENCIO ROBOT                         ║
║              Sistema Robótico Avanzado con IA                ║
╠══════════════════════════════════════════════════════════════╣
║ Versión: {__version__:<20} Build: {__build_number__:<15} ║
║ Autor:   {__author__:<48} ║
║ Python:  {__python_requires__:<20} Licencia: {__license__:<13} ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

if __name__ == "__main__":
    print_version_banner()
    print(f"\nInformación de build:")
    import json
    print(json.dumps(get_build_info(), indent=2, ensure_ascii=False))
