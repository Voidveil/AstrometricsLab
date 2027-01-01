from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_analysis_workspace():
    lab = AppTest.from_file(str(APP), default_timeout=50)
    lab.query_params["analysis"]="1"
    lab.run()
    assert not lab.exception
    assert len(lab.tabs)==6
    old = lab.metric[1].value
    lab.sidebar.selectbox[1].select("Proxima Centauri")
    lab.slider[0].set_value(0.5)
    lab.radio[0].set_value("Solar System Only")
    next(s for s in lab.selectbox if s.label=="Select Compact Object:").select("HESS J1731-347")
    lab.run()
    assert not lab.exception
    assert lab.metric[1].value!=old
    assert "4.25" in lab.metric[1].value
    assert "0.77" in next(m for m in lab.metric if m.label=="Object Mass").value
    assert "Earth" in next(s for s in lab.selectbox if s.label=="Inspect Planet Dossier:").options
    assert len(lab.text_area[0].value)>0
    lab.text_input[0].set_value("no_such_object").run()
    assert "Earth" in next(s for s in lab.selectbox if s.label=="Inspect Planet Dossier:").options
    lab.text_input[1].set_value("Mars").run()
    lab.radio[0].set_value("Exoplanets Only").run()
    assert lab.text_input[1].value==""
    assert "TRAPPIST-1 e" in next(s for s in lab.selectbox if s.label=="Inspect Planet Dossier:").options
    assert not lab.exception


def test_update_ui():
    app=AppTest.from_file(str(APP),default_timeout=30)
    app.query_params["updates"]="1"
    app.run()
    assert not app.exception
    assert len(app.multiselect[0].options)==5
    app.multiselect[0].set_value([]).run()
    assert app.button[0].disabled
    assert app.button[1].label=="Sync all sources"
    assert not app.button[1].disabled
    assert app.toggle[0].label=="Sync on startup"
    assert any(b.label=="Install Fedcomp" for b in app.button) or any(
        "Fedcomp installed" in s.value for s in app.success
    )
