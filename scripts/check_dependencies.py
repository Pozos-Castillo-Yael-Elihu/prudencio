#!/usr/bin/env python3
import pkg_resources

def check_dependencies(requirements_file="../requirements/requirements.txt"):
    with open(requirements_file) as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    missing = []
    for req in requirements:
        try:
            pkg_resources.require(req)
        except pkg_resources.DistributionNotFound:
            missing.append(req)
        except pkg_resources.VersionConflict as e:
            print(f"Conflicto de versión: {e}")
    if missing:
        print("Faltan los siguientes paquetes:")
        for m in missing:
            print(f"  - {m}")
    else:
        print("¡Todas las dependencias están instaladas!")

if __name__ == "__main__":
    check_dependencies()