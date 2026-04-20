from backend.main import as_jsonld, ActuatorCommand, RobotState, IEEE_CONTEXT

def test_as_jsonld_wraps_context():
    data = {"foo": "bar"}
    result = as_jsonld(data)
    assert "@context" in result
    assert result["foo"] == "bar"
    # El contexto debe coincidir con IEEE_CONTEXT
    for k, v in IEEE_CONTEXT["@context"].items():
        assert result["@context"][k] == v

def test_actuator_command_model():
    cmd = ActuatorCommand(commandType="move_forward", parameters={"speed": 50}, issuedBy="Tester")
    data = cmd.dict()
    assert data["commandType"] == "move_forward"
    assert data["parameters"]["speed"] == 50
    assert data["issuedBy"] == "Tester"
    assert "issuedAt" in data

def test_robot_state_model():
    state = RobotState(
        robotId="prudencio-001",
        pose={"x": 1.0, "y": 2.0, "theta": 0.5},
        batteryLevel=90,
        status="ready"
    )
    data = state.dict()
    assert data["robotId"] == "prudencio-001"
    assert data["pose"]["x"] == 1.0
    assert data["batteryLevel"] == 90
    assert data["status"] == "ready"
    assert "observedAt" in data