from __future__ import annotations

import streamlit as st

from functions.functions_custom_inspections import (
    LEVEL_COLOR_MAP,
    LEVEL_OPTIONS,
    CustomInspectionTemplate,
    build_inspection_template,
)

st.set_page_config(page_title="Custom Inspections", layout="wide")

COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#5C5C57"
COLOR_ACCENT = "#F05A28"
COLOR_CARD_BG = "#FFFFFF"
COLOR_BORDER = "#DCDCD6"

st.markdown(
    f"""
    <style>
        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
        }}
        .ci-header {{
            font-size: 1.8rem;
            font-weight: 700;
            color: {COLOR_ACCENT};
            margin-bottom: 0.2rem;
        }}
        .ci-sub {{
            font-size: 0.95rem;
            color: {COLOR_MUTED};
            margin-bottom: 1.1rem;
        }}
        .ci-rect-card {{
            background: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 5px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }}
        .ci-rect-title {{
            font-size: 1.08rem;
            font-weight: 700;
            color: {COLOR_TEXT};
            margin: 0 0 4px 0;
        }}
        .ci-rect-meta {{
            font-size: 0.85rem;
            color: {COLOR_MUTED};
            margin: 0;
        }}
        .ci-runner-box {{
            background: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-radius: 8px;
            padding: 16px 18px;
            margin-bottom: 14px;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def _init_session_state() -> None:
    if "custom_inspections_list" not in st.session_state:
        # Starter examples in memory only (not saved anywhere)
        starter = [
            build_inspection_template(
                name="Brake & Suspension Health Check",
                description="Quick bay check for brake pads, discs, struts, and bushes.",
                raw_fields=[
                    {
                        "test_name": "Front Brake Pad Thickness",
                        "default_value": "",
                        "level": "Normal",
                        "reference": "Min 3.0 mm (New ~10–12 mm)",
                        "notes": "Measure inner and outer pad lining.",
                        "need_image": True,
                    },
                    {
                        "test_name": "Shock Absorber Leakage",
                        "default_value": "",
                        "level": "Caution",
                        "reference": "Dry strut body; no oil film",
                        "notes": "Check top mount and dust boot as well.",
                        "need_image": True,
                    },
                ],
            )
        ]
        st.session_state["custom_inspections_list"] = starter

    if "builder_draft_fields" not in st.session_state:
        st.session_state["builder_draft_fields"] = [
            {
                "test_name": "",
                "default_value": "",
                "level": "Normal",
                "reference": "",
                "notes": "",
                "need_image": False,
            }
        ]

    if "active_custom_inspection_id" not in st.session_state:
        st.session_state["active_custom_inspection_id"] = (
            st.session_state["custom_inspections_list"][0].inspection_id
            if st.session_state["custom_inspections_list"]
            else None
        )

    if "custom_inspection_entries" not in st.session_state:
        # keyed by inspection_id -> { field_id: {"value": ..., "level": ..., "notes": ...} }
        st.session_state["custom_inspection_entries"] = {}


def _level_badge_html(level: str) -> str:
    palette = LEVEL_COLOR_MAP.get(level, LEVEL_COLOR_MAP["Normal"])
    return (
        f"<span style='background:{palette['badge_bg']}; color:{palette['badge_text']}; "
        f"border:1px solid {palette['border']}; padding:2px 9px; border-radius:999px; "
        f"font-size:0.78rem; font-weight:600; display:inline-block;'>{level}</span>"
    )


def _render_inspection_viewer(insp: CustomInspectionTemplate) -> None:
    st.markdown('<div class="ci-runner-box">', unsafe_allow_html=True)
    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.markdown(f"### Inspection Viewer: {insp.name}")
        if insp.description:
            st.caption(insp.description)
        st.caption("Unsaved session workspace — data is held only during this browser session.")
    with top_r:
        if st.button("Clear Entered Values", key=f"clear_{insp.inspection_id}", use_container_width=True):
            st.session_state["custom_inspection_entries"][insp.inspection_id] = {}
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    if not insp.fields:
        st.warning("This custom inspection has no test fields yet. Add fields in the **Design Custom Inspection** tab.")
        return

    insp_entries = st.session_state["custom_inspection_entries"].setdefault(insp.inspection_id, {})

    for idx, f_spec in enumerate(insp.fields, start=1):
        entry = insp_entries.setdefault(
            f_spec.field_id,
            {
                "value": f_spec.default_value,
                "level": f_spec.level,
                "notes": f_spec.notes,
            },
        )
        lvl_palette = LEVEL_COLOR_MAP.get(entry["level"], LEVEL_COLOR_MAP["Normal"])

        with st.container(border=True):
            h_left, h_right = st.columns([4, 1])
            with h_left:
                st.markdown(f"**{idx}. {f_spec.test_name}**")
                if f_spec.reference:
                    st.caption(f"Reference: {f_spec.reference}")
            with h_right:
                st.markdown(
                    f"<div style='text-align:right;'>{_level_badge_html(entry['level'])}</div>",
                    unsafe_allow_html=True,
                )

            c_val, c_lvl, c_note = st.columns([1.3, 1.1, 1.6])
            with c_val:
                new_val = st.text_input(
                    "Value / Reading",
                    value=entry.get("value", ""),
                    placeholder="Enter measurement or observation",
                    key=f"run_val_{insp.inspection_id}_{f_spec.field_id}",
                )
                entry["value"] = new_val

            with c_lvl:
                cur_lvl_idx = (
                    LEVEL_OPTIONS.index(entry["level"])
                    if entry.get("level") in LEVEL_OPTIONS
                    else 0
                )
                new_lvl = st.selectbox(
                    "Level",
                    options=LEVEL_OPTIONS,
                    index=cur_lvl_idx,
                    key=f"run_lvl_{insp.inspection_id}_{f_spec.field_id}",
                )
                entry["level"] = new_lvl
                lvl_palette = LEVEL_COLOR_MAP.get(new_lvl, LEVEL_COLOR_MAP["Normal"])
                st.markdown(
                    f"<div style='height:6px; border-radius:4px; background:{lvl_palette['border']}; margin-top:4px;'></div>",
                    unsafe_allow_html=True,
                )

            with c_note:
                new_note = st.text_input(
                    "Notes",
                    value=entry.get("notes", ""),
                    placeholder="Add technician notes",
                    key=f"run_note_{insp.inspection_id}_{f_spec.field_id}",
                )
                entry["notes"] = new_note

            if f_spec.need_image:
                uploaded_img = st.file_uploader(
                    f"Upload Photo for: {f_spec.test_name}",
                    type=["png", "jpg", "jpeg", "webp"],
                    key=f"run_img_{insp.inspection_id}_{f_spec.field_id}",
                )
                if uploaded_img is not None:
                    st.image(uploaded_img, caption=uploaded_img.name, width=280)


_init_session_state()

st.markdown('<div class="ci-header">Custom Inspections</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="ci-sub">Browse built custom inspections, design new inspection templates, and enter test readings in the viewer.</div>',
    unsafe_allow_html=True,
)

tab_browse, tab_design = st.tabs([
    "1. Custom Inspections & Viewer",
    "2. Design Custom Inspection",
])

# ==============================================================================
# TAB 1: RECTANGULAR CLICKABLE CARDS + ACTIVE INSPECTION VIEWER
# ==============================================================================
with tab_browse:
    inspections: list[CustomInspectionTemplate] = st.session_state["custom_inspections_list"]

    st.subheader("All Custom Inspections")
    if not inspections:
        st.info("No custom inspections created yet. Go to **Design Custom Inspection** to build one.")
    else:
        grid_cols = st.columns(3, gap="medium")
        for idx, item in enumerate(inspections):
            col = grid_cols[idx % 3]
            with col:
                is_selected = item.inspection_id == st.session_state.get("active_custom_inspection_id")
                border_color = COLOR_ACCENT if is_selected else COLOR_BORDER
                st.markdown(
                    f"""
                    <div class="ci-rect-card" style="border-color:{border_color};">
                        <p class="ci-rect-title">{item.name}</p>
                        <p class="ci-rect-meta">{len(item.fields)} test field(s){" • Active" if is_selected else ""}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(
                    f"Open: {item.name}",
                    key=f"open_ci_{item.inspection_id}",
                    use_container_width=True,
                    type="primary" if is_selected else "secondary",
                ):
                    st.session_state["active_custom_inspection_id"] = item.inspection_id
                    st.rerun()

    st.divider()

    selected_insp = next(
        (x for x in inspections if x.inspection_id == st.session_state.get("active_custom_inspection_id")),
        inspections[0] if inspections else None,
    )
    if selected_insp is not None:
        _render_inspection_viewer(selected_insp)

# ==============================================================================
# TAB 2: BUILD / DESIGN ANY NUMBER OF CUSTOM INSPECTION FIELDS
# ==============================================================================
with tab_design:
    st.subheader("Build a Custom Inspection")
    st.caption("Configure the inspection name and add as many test fields as you need. Nothing is persisted to disk/DB yet.")

    insp_name = st.text_input(
        "Custom Inspection Name",
        placeholder="e.g., AC & Cooling System Inspection",
        key="ci_builder_name",
    )
    insp_desc = st.text_input(
        "Short Description (Optional)",
        placeholder="e.g., Compressor pressure, vent temperature, and condenser check",
        key="ci_builder_desc",
    )

    st.markdown("#### Test Fields")

    draft_fields: list[dict] = st.session_state["builder_draft_fields"]
    indices_to_remove: list[int] = []

    for f_idx, f_row in enumerate(draft_fields):
        with st.container(border=True):
            top_row_l, top_row_r = st.columns([5, 1])
            with top_row_l:
                st.markdown(f"**Field #{f_idx + 1}**")
            with top_row_r:
                if len(draft_fields) > 1 and st.button("Remove", key=f"rm_field_{f_idx}", use_container_width=True):
                    indices_to_remove.append(f_idx)

            r1_1, r1_2, r1_3 = st.columns([2, 1.5, 1.2])
            with r1_1:
                f_row["test_name"] = st.text_input(
                    "Test Name",
                    value=f_row.get("test_name", ""),
                    placeholder="e.g., Battery Voltage Under Load",
                    key=f"df_tname_{f_idx}",
                )
            with r1_2:
                f_row["default_value"] = st.text_input(
                    "Value / Default Value",
                    value=f_row.get("default_value", ""),
                    placeholder="Optional default value",
                    key=f"df_val_{f_idx}",
                )
            with r1_3:
                cur_idx = (
                    LEVEL_OPTIONS.index(f_row.get("level", "Normal"))
                    if f_row.get("level") in LEVEL_OPTIONS
                    else 0
                )
                f_row["level"] = st.selectbox(
                    "Level (Color Coded)",
                    options=LEVEL_OPTIONS,
                    index=cur_idx,
                    key=f"df_lvl_{f_idx}",
                )

            st.markdown(_level_badge_html(f_row["level"]), unsafe_allow_html=True)

            r2_1, r2_2, r2_3 = st.columns([2, 2, 1])
            with r2_1:
                f_row["reference"] = st.text_input(
                    "Reference",
                    value=f_row.get("reference", ""),
                    placeholder="e.g., 12.4V–12.7V engine off",
                    key=f"df_ref_{f_idx}",
                )
            with r2_2:
                f_row["notes"] = st.text_input(
                    "Notes",
                    value=f_row.get("notes", ""),
                    placeholder="e.g., Clean terminals if corroded",
                    key=f"df_notes_{f_idx}",
                )
            with r2_3:
                st.write("")
                st.write("")
                f_row["need_image"] = st.checkbox(
                    "Need Image",
                    value=bool(f_row.get("need_image", False)),
                    key=f"df_img_{f_idx}",
                )

    if indices_to_remove:
        for rem_i in sorted(indices_to_remove, reverse=True):
            draft_fields.pop(rem_i)
        st.rerun()

    act_1, act_2 = st.columns([1, 2])
    with act_1:
        if st.button("+ Add Another Field", key="btn_add_ci_field", use_container_width=True):
            draft_fields.append(
                {
                    "test_name": "",
                    "default_value": "",
                    "level": "Normal",
                    "reference": "",
                    "notes": "",
                    "need_image": False,
                }
            )
            st.rerun()

    with act_2:
        if st.button("Build Custom Inspection", type="primary", key="btn_build_ci", use_container_width=True):
            valid_fields = [d for d in draft_fields if str(d.get("test_name", "")).strip()]
            if not insp_name.strip():
                st.error("Please enter a name for the custom inspection.")
            elif not valid_fields:
                st.error("Please enter at least one **Test Name**.")
            else:
                built = build_inspection_template(
                    name=insp_name,
                    raw_fields=draft_fields,
                    description=insp_desc,
                )
                st.session_state["custom_inspections_list"].append(built)
                st.session_state["active_custom_inspection_id"] = built.inspection_id
                st.session_state["builder_draft_fields"] = [
                    {
                        "test_name": "",
                        "default_value": "",
                        "level": "Normal",
                        "reference": "",
                        "notes": "",
                        "need_image": False,
                    }
                ]
                st.success(f"Built **{built.name}** with {len(built.fields)} test field(s). Open it in Tab 1 to fill values.")
                st.rerun()