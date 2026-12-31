// Adapted from the Embind glue in vosk-browser 0.0.8. Use closures for the
// three generated function types so the worker works without 'unsafe-eval'.
function createNamedFunction(name, body) {
  return function (...args) { return body.apply(this, args); };
}

function craftInvokerFunction(name, types, owner, invoke, target) {
  const first = types[1] !== null && owner !== null ? 1 : 2;
  const stack = types.slice(first).some(t => t.destructorFunction === undefined);
  return function (...args) {
    if (args.length !== types.length - 2) throwBindingError("Incorrect arity for " + name);
    const cleanup = stack ? [] : null;
    const values = [];
    for (let i = first; i < types.length; i++) {
      values.push(types[i].toWireType(cleanup, i === 1 ? this : args[i - 2]));
    }
    const result = invoke(target, ...values);
    if (cleanup) runDestructors(cleanup);
    else values.forEach((value, i) => types[first + i].destructorFunction?.(value));
    if (types[0].name !== "void") return types[0].fromWireType(result);
  };
}

function __emval_get_method_caller(count, pointer) {
  const [result, ...types] = __emval_lookupTypes(count, pointer);
  return __emval_addMethodCaller((handle, key, cleanup, address) => {
    const values = types.map(type => {
      const arg = type.readValueFromPointer(address);
      address += type.argPackAdvance;
      return arg;
    });
    const output = handle[key](...values);
    values.forEach((value, i) => types[i].deleteObject?.(value));
    if (!result.isVoid) return result.toWireType(cleanup, output);
  });
}
