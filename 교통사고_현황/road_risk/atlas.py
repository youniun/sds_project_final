import streamlit as st

from analysis import ROOT

region_map = st.components.v2.component(
    "region_atlas",
    html="""
    <div class="tools"><label>지역 선택 <select aria-label="지역 선택"></select></label></div>
    <svg viewBox="0 0 555 520" role="group" aria-label="시도별 교통사고 지도">
      <path class="selected" aria-hidden="true"></path>
    </svg>
    <div class="scale"><span class="low"></span><span class="ramp"></span><span class="high"></span></div>""",
    css="""
    :host {display:block;color:#202b35;font-family:inherit}
    .tools{display:flex;align-items:center;font-size:14px}
    label{display:flex;align-items:center;gap:12px}select{background:#fff;color:#202b35;padding:6px 12px;border:1px solid #adc0c2;border-radius:3px;font:inherit}
    svg{display:block;width:100%;height:335px;background:#f1f4f2;margin-top:9px}
    path[data-name]{stroke:#fafbf9;stroke-width:1;cursor:pointer;fill-rule:evenodd;outline:none!important;-webkit-tap-highlight-color:transparent}
    path[data-name]:hover{stroke:#365465;stroke-width:1.8}
    path[data-name]:focus-visible{stroke:#112d3e;stroke-width:3;outline:none!important}
    .selected{fill:none;stroke:#192e38;stroke-width:2.3;pointer-events:none}
    .scale{display:flex;justify-content:center;gap:9px;align-items:center;font-size:12px;padding:6px;color:#47585f}
    .ramp{height:7px;width:85px}
    """,
    js=(ROOT / "atlas.js").read_text("utf-8"),
)
