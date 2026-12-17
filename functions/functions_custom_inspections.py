from __future__ import annotations

from dataclasses import dataclass, field
import uuid
from typing import Any

LEVEL_COLOR_MAP: dict[str, dict[str, str]] = {
    "Normal": {
        "badge_bg": "#DCFCE7",
        "badge_text": "#166534",
        "border": "#22C55E",
    },
    "Caution": {
        "badge_bg": "#FEF3C7",
        "badge_text": "#92400E",
        "border": "#F59E0B",
    },
    "Critical": {
        "badge_bg": "#FEE2E2",
        "badge_text": "#991B1B",
        "border": "#EF4444",
    },
    "Info": {
        "badge_bg": "#E0F2FE",
        "badge_text": "#075985",
        "border": "#0EA5E9",
    },
}

LEVEL_OPTIONS = list(LEVEL_COLOR_MAP.keys())


@dataclass
class InspectionFieldSpec:
    field_id: str
    test_name: str
    default_value: str = ""
    level: str = "Normal"
    reference: str = ""
    notes: str = ""
    need_image: bool = False


@dataclass
class CustomInspectionTemplate:
    inspection_id: str
    name: str
    description: str = ""
    fields: list[InspectionFieldSpec] = field(default_factory=list)


def new_field_spec(
    test_name: str = "",
    default_value: str = "",
    level: str = "Normal",
    reference: str = "",
    notes: str = "",
    need_image: bool = False,
) -> InspectionFieldSpec:
    return InspectionFieldSpec(
        field_id=str(uuid.uuid4())[:8],
        test_name=test_name.strip(),
        default_value=default_value,
        level=level if level in LEVEL_COLOR_MAP else "Normal",
        reference=reference.strip(),
        notes=notes.strip(),
        need_image=bool(need_image),
    )


def build_inspection_template(
    name: str,
    raw_fields: list[dict[str, Any]],
    description: str = "",
    existing_id: str | None = None,
) -> CustomInspectionTemplate:
    clean_name = name.strip() or "Untitled Custom Inspection"
    specs: list[InspectionFieldSpec] = []
    for item in raw_fields:
        t_name = str(item.get("test_name", "")).strip()
        if not t_name:
            continue
        specs.append(
            new_field_spec(
                test_name=t_name,
                default_value=str(item.get("default_value", "")),
                level=str(item.get("level", "Normal")),
                reference=str(item.get("reference", "")),
                notes=str(item.get("notes", "")),
                need_image=bool(item.get("need_image", False)),
            )
        )
    return CustomInspectionTemplate(
        inspection_id=existing_id or str(uuid.uuid4())[:8],
        name=clean_name,
        description=description.strip(),
        fields=specs,
    )