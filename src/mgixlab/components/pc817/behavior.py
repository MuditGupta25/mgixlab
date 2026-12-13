def eval_component(comp, state):
    va = state.node_voltage("anode", default=0.0)
    vk = state.node_voltage("cathode", default=0.0)
    led_on = (va - vk) >= 1.1
    state.stamp_conductance("anode", "cathode", 0.02 if led_on else 1e-8)
    state.stamp_conductance("collector", "emitter", 0.05 if led_on else 1e-8)
