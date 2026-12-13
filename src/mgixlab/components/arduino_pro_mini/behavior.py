from mgixlab.components.arduino_uno.behavior import eval_arduino_uno

def eval_mcu(comp, state):
    if comp.parameters is not None and 'logic_voltage' not in comp.parameters:
        comp.parameters['logic_voltage'] = 5.0
    return eval_arduino_uno(comp, state)
