"""AquaWatch 水質感測器模擬器套件。

本套件可獨立執行（CLI），也可被 backend 透過 uv path dependency import。
不依賴 SQLAlchemy / FastAPI，保持架構書 §3.3 所要求的「獨立性」。
"""

from simulator.profiles import (
    SPECIES_OFFSETS,
    WaterQualityPoint,
    compute_water_quality,
    generate_low_oxygen_readings,
    generate_normal_readings,
)

__all__ = [
    "SPECIES_OFFSETS",
    "WaterQualityPoint",
    "compute_water_quality",
    "generate_low_oxygen_readings",
    "generate_normal_readings",
]
