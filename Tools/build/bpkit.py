"""Tiny helper layer over VibeUE BlueprintService for building Blueprint graphs from Python.

Loaded inside the editor with:
    exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())   # WC_ROOT: see any 0*.py
"""
import unreal

BS = unreal.BlueprintService
EAL = unreal.EditorAssetLibrary

# Node spawner keys ("SPAWN K2Node_GetArrayItem|Get (a copy)") and node titles ("Executes On Server") carry the
# editor's display names: with the editor in another language (e.g. Turkish) they are not found. Build in English;
# this lasts for the editor session only and is not written to the editor preferences.
_IL = unreal.InternationalizationLibrary
if not _IL.get_current_language().startswith("en"):
    print("bpkit: editor language", _IL.get_current_language(), "-> en for this session:", _IL.set_current_language("en", False))

# never edit while the developer is play-testing: BlueprintService refuses, saves fail, create_asset can pop modal dialogs
if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
    raise RuntimeError("PIE is running - stop Play-In-Editor before running build scripts")


def ensure_bp(path, parent_class):
    """Create a Blueprint at `path` (package path) with the given parent UClass if it does not exist."""
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    folder, name = path.rsplit("/", 1)
    if parent_class == unreal.BlueprintFunctionLibrary:
        f = unreal.BlueprintFunctionLibraryFactory()   # plain BlueprintFactory pops a modal dialog for function libraries
    else:
        f = unreal.BlueprintFactory()
        f.set_editor_property("parent_class", parent_class)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Blueprint, f)


def var(bp, name, typ, default="", array=False, editable=False):
    if not BS.variable_exists(bp, name):
        assert BS.add_member_variable(bp, name, typ, default, array, "", editable), f"var {name}"
    elif default != "":
        BS.set_variable_default_value(bp, name, default)


def func(bp, name, inputs=(), outputs=(), locals_=(), pure=False):
    """inputs/outputs/locals: lists of (name, type). Recreates the function from scratch."""
    graphs = [g.graph_name for g in BS.list_graphs(bp)]
    if name in graphs:
        unreal.BlueprintEditorLibrary.remove_function_graph(unreal.load_asset(bp), name)
        graphs = [g.graph_name for g in BS.list_graphs(bp)]
        assert name not in graphs, f"could not remove old function {name}"
    assert BS.create_function_graph(bp, name, pure), f"create function {name}"
    for n, t in inputs:
        assert BS.add_function_parameter(bp, name, n, t, False), f"param {n}"
    for n, t in outputs:
        assert BS.add_function_parameter(bp, name, n, t, True), f"out {n}"
    for n, t in locals_:
        assert BS.add_function_local_variable(bp, name, n, t), f"local {n}"


def entry_result(bp, graph):
    nodes = BS.get_nodes_in_graph(bp, graph, 0, "", False)
    entry = next((n.node_id for n in nodes if n.node_type.endswith("FunctionEntry")), None)
    result = next((n.node_id for n in nodes if n.node_type.endswith("FunctionResult")), None)
    return entry, result


def compile_bp(bp):
    r = BS.compile_blueprint(bp)
    return r.success, list(r.errors), list(r.warnings)


class G:
    """Accumulates nodes/connections/defaults, then flushes with build_graph."""

    def __init__(self, bp, graph):
        self.bp, self.graph = bp, graph
        self.nodes, self.conns, self.defaults = [], [], []
        self.n = 0
        self.ids = {}

    def _ref(self, prefix):
        self.n += 1
        return f"{prefix}{self.n}"

    def _wire(self, ref, pins):
        for pin, v in pins.items():
            pin = "self" if pin == "target" else pin
            if isinstance(v, tuple):          # (node_ref_or_guid, pin)
                self.conns.append({"from_": f"{v[0]}.{v[1]}", "to": f"{ref}.{pin}"})
            elif isinstance(v, str) and v.startswith("@"):   # "@ref.pin" shorthand
                self.conns.append({"from_": v[1:], "to": f"{ref}.{pin}"})
            elif v is not None:
                self.defaults.append({"node_ref": ref, "pin_name": pin, "value": str(v)})

    def node(self, typ, params, pins=None, prefix="n"):
        ref = self._ref(prefix)
        self.nodes.append({"ref": ref, "type": typ, "params": params})
        self._wire(ref, pins or {})
        return ref

    # common node kinds -------------------------------------------------
    def call(self, cls, fn, **pins):
        return self.node("function_call", {"class": cls, "function": fn}, pins, "c")

    def key(self, spawner_key, **pins):
        return self.node("spawner_key", {"key": spawner_key}, pins, "k")

    def get(self, v):
        return self.node("variable_get", {"variable": v}, {}, "g")

    def set(self, v, value):
        return self.node("variable_set", {"variable": v}, {v: value}, "s")

    def branch(self, cond):
        return self.node("branch", {}, {"Condition": cond}, "b")

    def event(self, ev):
        return self.node("event", {"event": ev}, {}, "e")

    def input_action(self, path):
        return self.node("input_action", {"action": path}, {}, "ia")

    def spawn(self, spawner_key, x=0, y=0, **pins):
        """Create a node immediately via create_node_by_key (needed for SPAWN keys); returns its GUID."""
        gid = BS.create_node_by_key(self.bp, self.graph, spawner_key, x, y)
        assert gid, f"spawn {spawner_key}"
        self._wire(gid, pins)
        return gid

    def macro(self, name, x=0, y=0, **pins):
        gid = BS.add_macro_instance_node(self.bp, self.graph, name, x, y)
        assert gid, f"macro {name}"
        self._wire(gid, pins)
        return gid

    def exec_(self, *chain):
        """Wire exec: each item is 'ref' (uses then->execute) or (ref, out_pin) for the source side."""
        for a, b in zip(chain, chain[1:]):
            src = f"{a[0]}.{a[1]}" if isinstance(a, tuple) else f"{a}.then"
            dst = f"{b[0]}.{b[1]}" if isinstance(b, tuple) else f"{b}.execute"
            self.conns.append({"from_": src, "to": dst})

    def link(self, src, dst):
        """src/dst are (ref, pin) tuples."""
        self.conns.append({"from_": f"{src[0]}.{src[1]}", "to": f"{dst[0]}.{dst[1]}"})

    def flush(self, layout=True, compile_after=True):
        r = BS.build_graph(self.bp, self.graph, self.nodes, self.conns, self.defaults, layout, compile_after)
        print(f"[{self.graph}] nodes {r.nodes_created}/{r.nodes_created + r.nodes_failed} "
              f"conns {r.connections_made}/{r.connections_made + r.connections_failed} "
              f"defaults {r.defaults_set}/{r.defaults_set + r.defaults_failed} success={r.success}")
        for e in r.errors:
            print("  ERR", e)
        for w in r.warnings:
            print("  WARN", w)
        self.ids = dict(r.ref_to_node_id)
        return r


def R(ref, pin="ReturnValue"):
    return (ref, pin)


def clear_graph(bp, graph):
    for n in BS.get_nodes_in_graph(bp, graph, 0, "", False):
        if not n.node_type.endswith(("FunctionEntry", "FunctionResult")):
            BS.delete_node(bp, graph, n.node_id)


def pins(bp, graph, gid):
    return [(p.pin_name, p.pin_type, "in" if p.is_input else "out") for p in BS.get_node_pins(bp, graph, gid)]


def dt_row(g, table, row_pin):
    """Get Data Table Row node with its struct output split. Returns (guid, {field: pin}) — pins carry GUID suffixes
    (e.g. Price_4_B88B...), so look fields up by their authored name. Exec pins: execute / then / RowNotFound."""
    gid = g.spawn("SPAWN K2Node_GetDataTableRow|Get Data Table Row")
    assert BS.set_node_pin_value(g.bp, g.graph, gid, "DataTable", table), f"dt_row table {table}"
    assert BS.split_pin(g.bp, g.graph, gid, "ReturnValue"), "dt_row split"
    fields = {}
    for p in BS.get_node_pins(g.bp, g.graph, gid):
        if p.pin_name.startswith("ReturnValue_"):
            fields[p.pin_name[len("ReturnValue_"):].split("_")[0]] = p.pin_name
    g._wire(gid, {"RowName": row_pin})
    return gid, fields
