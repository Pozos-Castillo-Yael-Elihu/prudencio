#!/usr/bin/env python3
"""
Setup configuration for Prudencio Robot Project.

PRUDENCIO: Vehículo Autónomo con Robot Integrado Multimodal e Interactivo
==========================================================================

Sistema robótico avanzado que combina navegación autónoma, inteligencia artificial,
reconocimiento facial, control por voz, y una interfaz web accesible e intuitiva.

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0.0
LICENCIA: MIT
"""

import os
import sys
from setuptools import setup, find_packages

# Ensure Python 3.8+
if sys.version_info < (3, 8):
    raise RuntimeError("Prudencio requires Python 3.8 or later")

# Read version from version file
def get_version():
    """Extract version from __version__.py"""
    version_file = os.path.join(os.path.dirname(__file__), 'backend', '__version__.py')
    if os.path.exists(version_file):
        with open(version_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('__version__'):
                    return line.split('=')[1].strip().strip('"\'')
    return "2.0.0"

# Read long description from docs
def get_long_description():
    """Get long description from README"""
    readme_files = ['README.md', 'docs/README.md', 'docs_new/README.md']
    for readme in readme_files:
        if os.path.exists(readme):
            with open(readme, 'r', encoding='utf-8') as f:
                return f.read()
    return "Prudencio - Sistema Robótico Avanzado con IA Integrada"

# Read requirements from requirements files
def get_requirements(filename='requirements.txt'):
    """Parse requirements from requirements file"""
    req_file = os.path.join('requirements', filename)
    if not os.path.exists(req_file):
        req_file = filename
    
    if os.path.exists(req_file):
        with open(req_file, 'r', encoding='utf-8') as f:
            requirements = []
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('-'):
                    # Remove version constraints for basic setup
                    package = line.split('==')[0].split('>=')[0].split('<=')[0]
                    requirements.append(package)
            return requirements
    return []

# Core requirements (essential for basic functionality)
CORE_REQUIREMENTS = [
    'fastapi[all]>=0.95.0',
    'uvicorn[standard]>=0.22.0',
    'numpy>=1.24.0',
    'opencv-python>=4.8.0',
    'pydantic>=2.0.0',
    'requests>=2.28.0',
    'websockets>=11.0.0',
    'paho-mqtt>=1.6.0',
    'pyserial>=3.5',
]

# Optional requirements
EXTRA_REQUIREMENTS = {
    'ai': [
        'tensorflow>=2.13.0',
        'scikit-learn>=1.3.0',
        'mediapipe>=0.10.0',
        'face-recognition>=1.3.0',
    ],
    'audio': [
        'pyttsx3>=2.90',
        'SpeechRecognition>=3.10.0',
        'pygame>=2.5.0',
    ],
    'vision': [
        'Pillow>=10.0.0',
        'matplotlib>=3.8.0',
    ],
    'dev': [
        'pytest>=7.0.0',
        'pytest-asyncio>=0.21.0',
        'black>=23.0.0',
        'flake8>=6.0.0',
        'mypy>=1.0.0',
    ],
    'docs': [
        'mkdocs>=1.5.0',
        'mkdocs-material>=9.0.0',
        'sphinx>=7.0.0',
    ]
}

# All optional requirements combined
ALL_REQUIREMENTS = []
for req_list in EXTRA_REQUIREMENTS.values():
    ALL_REQUIREMENTS.extend(req_list)

EXTRA_REQUIREMENTS['all'] = ALL_REQUIREMENTS

setup(
    # Basic package information
    name="prudencio",
    version=get_version(),
    description="Sistema Robótico Avanzado con IA, Navegación Autónoma y Control Multimodal",
    long_description=get_long_description(),
    long_description_content_type="text/markdown",
    
    # Author information
    author="YoyobubuXD (Yael Elihu Pozos Castillo)",
    author_email="yael.pozos@example.com",  # Reemplaza con tu email real
    
    # Project URLs
    url="https://github.com/Pozos-Castillo-Yael-Elihu/prudencio",  # Reemplaza con tu repo
    project_urls={
        "Documentation": "https://prudencio.readthedocs.io/",
        "Source": "https://github.com/Pozos-Castillo-Yael-Elihu/prudencio",
        "Tracker": "https://github.com/Pozos-Castillo-Yael-Elihu/prudencio/issues",
    },
    
    # Package discovery
    packages=find_packages(
        include=['backend*', 'src*', 'frontend*'],
        exclude=['tests*', 'docs*', 'temp*', 'carla-ue5-dev*', 'mediapipe*', 'pyrobot-main*']
    ),
    
    # Include additional files
    include_package_data=True,
    package_data={
        'prudencio': [
            'config/*.json',
            'config/*.yaml',
            'config/*.yml',
            'static/*',
            'frontend/*',
            'arduino/*.ino',
            'arduino/*.h',
            'models/*',
            'data/*',
        ],
    },
    
    # Requirements
    python_requires='>=3.8',
    install_requires=CORE_REQUIREMENTS,
    extras_require=EXTRA_REQUIREMENTS,
    
    # Entry points
    entry_points={
        'console_scripts': [
            'prudencio=backend.main:main_entrypoint',
            'prudencio-setup=install.setup:main',
            'prudencio-check=tests.backend.check_dependencies:main',
        ],
    },
    
    # Classification
    classifiers=[
        # Development Status
        'Development Status :: 4 - Beta',
        
        # Intended Audience
        'Intended Audience :: Developers',
        'Intended Audience :: Education',
        'Intended Audience :: Science/Research',
        'Intended Audience :: Manufacturing',
        
        # Topic
        'Topic :: Scientific/Engineering :: Artificial Intelligence',
        'Topic :: Scientific/Engineering :: Human Machine Interfaces',
        'Topic :: System :: Hardware :: Hardware Drivers',
        'Topic :: Communications',
        'Topic :: Internet :: WWW/HTTP :: HTTP Servers',
        
        # License
        'License :: OSI Approved :: MIT License',
        
        # Programming Language
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        
        # Operating System
        'Operating System :: OS Independent',
        'Operating System :: POSIX :: Linux',
        'Operating System :: Microsoft :: Windows',
        'Operating System :: MacOS',
        
        # Framework
        'Framework :: FastAPI',
        'Framework :: AsyncIO',
        
        # Environment
        'Environment :: Web Environment',
        'Environment :: Console',
    ],
    
    # Keywords
    keywords=[
        'robot', 'robotics', 'autonomous', 'ai', 'artificial-intelligence',
        'computer-vision', 'navigation', 'slam', 'fastapi', 'iot',
        'automation', 'control-systems', 'face-recognition', 'voice-control',
        'websockets', 'mqtt', 'arduino', 'raspberry-pi'
    ],
    
    # Additional metadata
    license='MIT',
    platforms=['any'],
    zip_safe=False,
)
