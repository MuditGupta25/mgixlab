def eval_component(comp, state):
    vf = float((comp.parameters or {}).get("forward_voltage", 0.32))
    va = state.node_voltage("anode", default=0.0)
    vk = state.node_voltage("cathode", default=0.0)
    if (va - vk) >= vf:
        state.stamp_conductance("anode", "cathode", 0.5)
    else:
        state.stamp_conductance("anode", "cathode", 1e-8)
