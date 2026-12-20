import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())

if EAL.does_asset_exist("/Game/WindowCleaning/Blueprints/BP_Probe"):
    EAL.delete_asset("/Game/WindowCleaning/Blueprints/BP_Probe")

bp = "/Game/WindowCleaning/Blueprints/BP_GlassPanel"
ensure_bp(bp, unreal.Actor)

# --- components -------------------------------------------------------------
# unscaled root first: ApplyStroke maps world -> local with the actor transform, so the actor must not carry the mesh scale
if not BS.component_exists(bp, "Root"):
    BS.add_component(bp, "SceneComponent", "Root")
if not BS.component_exists(bp, "Mesh"):
    BS.add_component(bp, "StaticMeshComponent", "Mesh", "Root")
BS.set_component_property(bp, "Mesh", "StaticMesh", "/Engine/BasicShapes/Cube.Cube")
BS.set_component_property(bp, "Mesh", "OverrideMaterials", '("/Game/WindowCleaning/Materials/M_Glass.M_Glass")')
BS.set_component_property(bp, "Mesh", "RelativeScale3D", "(X=0.04,Y=3.0,Z=2.5)")
# curtain-wall frame (OpenSCAD SM_GlassFrame, sized for the 320 x 270 pane pitch); visual only
if not BS.component_exists(bp, "Frame"):
    BS.add_component(bp, "StaticMeshComponent", "Frame", "Root")
assert BS.set_component_property(bp, "Frame", "StaticMesh", "/Game/WindowCleaning/Environment/Meshes/SM_GlassFrame.SM_GlassFrame"), "frame mesh (run 02b first)"
assert "SM_GlassFrame" in str(BS.get_component_property(bp, "Frame", "StaticMesh")), "frame mesh not set"
BS.set_component_property(bp, "Frame", "OverrideMaterials", '("/Game/WindowCleaning/Materials/M_Mullion.M_Mullion")')
BS.set_collision_settings(bp, "Frame", "NoCollision", "", "NoCollision", {})

BS.set_property(bp, "bReplicates", "True")  # net-addressable so stroke RPCs can reference placed panels
print("net freq", BS.set_property(bp, "NetUpdateFrequency", "2.0"))  # CleanBytes catch-up only; strokes go via RPC
BS.set_property(bp, "bAlwaysRelevant", "True")   # streamed panels near the gondola: everyone must have them

# --- variables ----------------------------------------------------------------
var(bp, "Width", "float", "300.0", editable=True)      # cm, along facade (local Y)
var(bp, "Height", "float", "250.0", editable=True)     # cm, vertical (local Z)
var(bp, "CellSize", "float", "5.0", editable=True)     # cm per cleaning cell
var(bp, "VisScale", "int", "4")                         # clean-mask pixels per cell (visual detail; gameplay stays per cell)
var(bp, "SectionId", "int", "0", editable=True)
var(bp, "PanelIndex", "int", "-1")                    # row * Cols * 4 + face * Cols + col (BP_GlassManager)
var(bp, "GridX", "int", "0")
var(bp, "GridY", "int", "0")
var(bp, "Clean", "float", "", array=True)             # 0 = dirty, 1 = clean, row-major (row 0 = top)
var(bp, "CleanSum", "float", "0.0")
var(bp, "bCompleted", "bool", "false")
var(bp, "MaskRT", "UTextureRenderTarget2D")
var(bp, "MID", "UMaterialInstanceDynamic")
var(bp, "CleanBytes", "byte", "", array=True)        # server-written 0..255 copy of Clean; replicated for late join / lost strokes
var(bp, "S_Tx", "int", "0")
unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(bp), "CleanBytes", unreal.BlueprintVariableReplication.REP_NOTIFY)
# PanelIndex replicates (once, at spawn) so clients know which pane this is: the mystery drawing (3.3) depends on it
unreal.BlueprintEditorLibrary.set_blueprint_variable_replication(unreal.load_asset(bp), "PanelIndex", unreal.BlueprintVariableReplication.REP_NOTIFY)
print("compile vars", compile_bp(bp))

KML = "KismetMathLibrary"

# --- Construction script: scale the cube to Width x Height ------------------------
cs = "UserConstructionScript"
clear_graph(bp, cs)
entry, _ = entry_result(bp, cs)
g = G(bp, cs)
w = g.call(KML, "Divide_DoubleDouble", A=R(g.get("Width"), "Width"), B=100.0)
h = g.call(KML, "Divide_DoubleDouble", A=R(g.get("Height"), "Height"), B=100.0)
mv = g.call(KML, "MakeVector", X=0.04, Y=R(w), Z=R(h))
sc = g.call("SceneComponent", "SetRelativeScale3D", target=R(g.get("Mesh"), "Mesh"), NewScale3D=R(mv))
fmv = g.call(KML, "MakeVector", X=1.0,
             Y=R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Width"), "Width"), B=20.0)), B=320.0)),
             Z=R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("Height"), "Height"), B=20.0)), B=270.0)))
fsc = g.call("SceneComponent", "SetRelativeScale3D", target=R(g.get("Frame"), "Frame"), NewScale3D=R(fmv))
g.exec_((entry, "then"), sc, fsc)
g.flush()

# --- SyncFromServer: merge replicated CleanBytes into the local grid (max, cleaning only goes up) -----
func(bp, "SyncFromServer")
entry, _ = entry_result(bp, "SyncFromServer")
g = G(bp, "SyncFromServer")
n = g.call(KML, "Multiply_IntInt", A=R(g.get("GridX"), "GridX"), B=R(g.get("GridY"), "GridY"))
ready = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call(KML, "Greater_IntInt", A=R(n), B=0)),
                          B=R(g.call(KML, "EqualEqual_IntInt", A=R(g.call("KismetArrayLibrary", "Array_Length", TargetArray=R(g.get("CleanBytes"), "CleanBytes"))), B=R(n))))))
begin = g.call("KismetRenderingLibrary", "BeginDrawCanvasToRenderTarget", TextureRenderTarget=R(g.get("MaskRT"), "MaskRT"))
sC = g.set("S_Cnv", (begin, "Canvas"))
sX = g.set("S_Ctx", (begin, "Context"))
last = g.call(KML, "Subtract_IntInt", A=R(n), B=1)
loop = g.macro("ForLoop", FirstIndex=0, LastIndex=R(last))
i = (loop, "Index")
gb = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link(R(g.get("CleanBytes"), "CleanBytes"), (gb, "Array"))
g.link(i, (gb, "Dimension 1"))
sN = g.set("S_New", R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Conv_ByteToDouble", InByte=(gb, "Output"))), B=255.0)))
go = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link(R(g.get("Clean"), "Clean"), (go, "Array"))
g.link(i, (go, "Dimension 1"))
sO = g.set("S_Old", (go, "Output"))
up = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=R(g.get("S_New"), "S_New"),
                       B=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("S_Old"), "S_Old"), B=0.002)))))
aset = g.call("KismetArrayLibrary", "Array_Set", TargetArray=R(g.get("Clean"), "Clean"), Index=i, Item=R(g.get("S_New"), "S_New"), bSizeToFit="false")
sSum = g.set("CleanSum", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("CleanSum"), "CleanSum"),
                                  B=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.get("S_New"), "S_New"), B=R(g.get("S_Old"), "S_Old"))))))
nv = R(g.get("S_New"), "S_New")
col = g.call(KML, "MakeColor", R=nv, G=nv, B=nv, A=1.0)
vsd = lambda: R(g.call(KML, "Conv_IntToDouble", InInt=R(g.get("VisScale"), "VisScale")))
pos = g.call(KML, "MakeVector2D",
             X=R(g.call(KML, "Multiply_DoubleDouble", A=vsd(), B=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Percent_IntInt", A=i, B=R(g.get("GridX"), "GridX"))))))),
             Y=R(g.call(KML, "Multiply_DoubleDouble", A=vsd(), B=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Divide_IntInt", A=i, B=R(g.get("GridX"), "GridX"))))))))
draw = g.call("Canvas", "K2_DrawTexture", target=R(g.get("S_Cnv"), "S_Cnv"), ScreenPosition=R(pos),
              ScreenSize=R(g.call(KML, "MakeVector2D", X=vsd(), Y=vsd())), CoordinatePosition="(X=0.0,Y=0.0)", CoordinateSize="(X=1.0,Y=1.0)",
              RenderColor=R(col), BlendMode="BLEND_Opaque")
end = g.call("KismetRenderingLibrary", "EndDrawCanvasToRenderTarget", Context=R(g.get("S_Ctx"), "S_Ctx"))
g.exec_((entry, "then"), (ready, "execute"))
g.exec_((ready, "then"), begin, sC, sX, (loop, "execute"))
g.exec_((loop, "LoopBody"), sN, sO, (up, "execute"))
g.exec_((up, "then"), aset, sSum, draw)
g.exec_((loop, "Completed"), end)
g.flush()

# OnRep_CleanBytes -> SyncFromServer
entry, _ = entry_result(bp, "OnRep_CleanBytes")
clear_graph(bp, "OnRep_CleanBytes")
g = G(bp, "OnRep_CleanBytes")
g.exec_((entry, "then"), g.key("FUNC BP_GlassPanel_C::SyncFromServer"))
g.flush()

# --- ApplyMystery: this pane's dust drawing from DT_Mystery (roadmap 3.3) -----------------
# Runs from InitPanel (MID made), OnRep_PanelIndex (client learns its index) and BP_GlassManager.SpawnRow (server sets
# the index after the spawn); whichever comes last finds both the MID and the index. 7 rows: a short loop, once a pane.
DT_MYSTERY = "/Game/WindowCleaning/Data/DT_Mystery.DT_Mystery"
func(bp, "ApplyMystery")
entry, _ = entry_result(bp, "ApplyMystery")
g = G(bp, "ApplyMystery")
ready = g.branch(R(g.call(KML, "BooleanAND", A=R(g.call("KismetSystemLibrary", "IsValid", Object=R(g.get("MID"), "MID"))),
                          B=R(g.call(KML, "GreaterEqual_IntInt", A=R(g.get("PanelIndex"), "PanelIndex"), B=0)))))
names = g.call("DataTableFunctionLibrary", "GetDataTableRowNames", Table=DT_MYSTERY)
loop = g.macro("ForEachLoop")
g.link((names, "OutRowNames"), (loop, "Array"))
row, f = dt_row(g, DT_MYSTERY, (loop, "Array Element"))
mine = g.branch(R(g.call(KML, "EqualEqual_IntInt", A=(row, f["PanelIndex"]), B=R(g.get("PanelIndex"), "PanelIndex"))))
setp = g.call("MaterialInstanceDynamic", "SetScalarParameterValue", target=R(g.get("MID"), "MID"), ParameterName="MysteryIdx",
              Value=R(g.call(KML, "Conv_IntToDouble", InInt=(row, f["Image"]))))
g.exec_((entry, "then"), (ready, "execute"))
g.exec_((ready, "then"), names, (loop, "execute"))
g.exec_((loop, "LoopBody"), (row, "execute"))
g.exec_((row, "then"), (mine, "execute"))
g.exec_((mine, "then"), setp)
g.flush()
compile_bp(bp)
entry, _ = entry_result(bp, "OnRep_PanelIndex")
clear_graph(bp, "OnRep_PanelIndex")
g = G(bp, "OnRep_PanelIndex")
g.exec_((entry, "then"), g.key("FUNC BP_GlassPanel_C::ApplyMystery"))
g.flush()

# --- InitPanel: grid, mask render target, dynamic material -------------------------
func(bp, "InitPanel")
entry, _ = entry_result(bp, "InitPanel")
g = G(bp, "InitPanel")
gx = g.call(KML, "Round", A=R(g.call(KML, "Divide_DoubleDouble", A=R(g.get("Width"), "Width"), B=R(g.get("CellSize"), "CellSize"))))
gy = g.call(KML, "Round", A=R(g.call(KML, "Divide_DoubleDouble", A=R(g.get("Height"), "Height"), B=R(g.get("CellSize"), "CellSize"))))
sgx = g.set("GridX", R(gx))
sgy = g.set("GridY", R(gy))
size = g.call(KML, "Multiply_IntInt", A=R(sgx, "Output_Get"), B=R(sgy, "Output_Get"))
resize = g.call("KismetArrayLibrary", "Array_Resize", TargetArray=R(g.get("Clean"), "Clean"), Size=R(size))
rt = g.call("KismetRenderingLibrary", "CreateRenderTarget2D",
            Width=R(g.call(KML, "Multiply_IntInt", A=R(sgx, "Output_Get"), B=R(g.get("VisScale"), "VisScale"))),
            Height=R(g.call(KML, "Multiply_IntInt", A=R(sgy, "Output_Get"), B=R(g.get("VisScale"), "VisScale"))),
            Format="RTF_R8", ClearColor="(R=0.0,G=0.0,B=0.0,A=1.0)", bAutoGenerateMipMaps="false")
srt = g.set("MaskRT", R(rt))
mid = g.call("PrimitiveComponent", "CreateDynamicMaterialInstance", target=R(g.get("Mesh"), "Mesh"), ElementIndex=0,
             SourceMaterial="/Game/WindowCleaning/Materials/M_Glass.M_Glass")
smid = g.set("MID", R(mid))
tp = g.call("MaterialInstanceDynamic", "SetTextureParameterValue", target=R(smid, "Output_Get"), ParameterName="CleanMask",
            Value=R(srt, "Output_Get"))
s0 = g.set("CleanSum", 0.0)
isauth = g.branch(R(g.call("Actor", "HasAuthority")))
rsb = g.call("KismetArrayLibrary", "Array_Resize", TargetArray=R(g.get("CleanBytes"), "CleanBytes"), Size=R(size))
sync = g.key("FUNC BP_GlassPanel_C::SyncFromServer")
am = g.key("FUNC BP_GlassPanel_C::ApplyMystery")
g.exec_((entry, "then"), sgx, sgy, resize, rt, srt, mid, smid, tp, am, s0, (isauth, "execute"))
g.exec_((isauth, "then"), rsb)
g.exec_((isauth, "else"), sync)
g.flush()

# --- GetCleanFraction (pure) -----------------------------------------------------
func(bp, "GetCleanFraction", outputs=[("Fraction", "float")], pure=True)
entry, result = entry_result(bp, "GetCleanFraction")
g = G(bp, "GetCleanFraction")
cells = g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Multiply_IntInt", A=R(g.get("GridX"), "GridX"), B=R(g.get("GridY"), "GridY"))))
safe = g.call(KML, "FMax", A=R(cells), B=1.0)
fr = g.call(KML, "Divide_DoubleDouble", A=R(g.get("CleanSum"), "CleanSum"), B=R(safe))
g.exec_((entry, "then"), (result, "execute"))
g.link(R(fr), (result, "Fraction"))
g.flush()

# --- ApplyStroke(From, To, Radius, HalfWidth, Amount) -> Cleaned ----------------------
# Swept stamp: every cell whose centre is within the tool shape of the From->To segment gains Amount.
# Tool shape = horizontal stadium: Radius = half thickness (or circle radius), HalfWidth = extra half blade length
# along the panel's horizontal axis (0 = round tool). Caller scales Amount by how far the tool moved.
func(bp, "ApplyStroke",
     inputs=[("From", "FVector"), ("To", "FVector"), ("Radius", "float"), ("HalfWidth", "float"), ("Amount", "float")],
     outputs=[("Cleaned", "float")])
for _n, _t in [("U", "float"), ("V", "float"), ("U1", "float"), ("V1", "float"), ("DX", "float"), ("DY", "float"), ("L2", "float"),
               ("Rc", "float"), ("Hc", "float"), ("Acc", "float"), ("Old", "float"),
               ("New", "float"), ("Idx", "int"), ("Cnv", "UCanvas"), ("Ctx", "FDrawToRenderTargetContext"),
               ("N", "int"), ("Sp", "float"), ("SI", "float")]:
    var(bp, "S_" + _n, _t)   # scratch state for ApplyStroke (build_graph cannot bind function locals)
compile_bp(bp)
F = "ApplyStroke"
entry, result = entry_result(bp, F)
g = G(bp, F)
cell = lambda: R(g.get("CellSize"), "CellSize")


def to_cell(pin):
    brk = g.call(KML, "BreakVector", InVec=R(g.call(KML, "InverseTransformLocation", T=R(g.call("Actor", "GetTransform")), Location=pin)))
    u = g.call(KML, "Divide_DoubleDouble",
               A=R(g.call(KML, "Add_DoubleDouble", A=(brk, "Y"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Width"), "Width"), B=0.5)))),
               B=cell())
    v = g.call(KML, "Divide_DoubleDouble",
               A=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("Height"), "Height"), B=0.5)), B=(brk, "Z"))),
               B=cell())
    return R(u), R(v)


gv = lambda n: R(g.get(n), n)
u0, v0 = to_cell((entry, "From"))
u1, v1 = to_cell((entry, "To"))
sets = [g.set("S_U", u0), g.set("S_V", v0), g.set("S_U1", u1), g.set("S_V1", v1)]
sets.append(g.set("S_DX", R(g.call(KML, "Subtract_DoubleDouble", A=gv("S_U1"), B=gv("S_U")))))
sets.append(g.set("S_DY", R(g.call(KML, "Subtract_DoubleDouble", A=gv("S_V1"), B=gv("S_V")))))
sets.append(g.set("S_L2", R(g.call(KML, "FMax", B=0.000001, A=R(g.call(KML, "Add_DoubleDouble",
                     A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_DX"), B=gv("S_DX"))),
                     B=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_DY"), B=gv("S_DY")))))))))
sets.append(g.set("S_Rc", R(g.call(KML, "Divide_DoubleDouble", A=(entry, "Radius"), B=cell()))))
sets.append(g.set("S_Hc", R(g.call(KML, "Divide_DoubleDouble", A=(entry, "HalfWidth"), B=cell()))))
sets.append(g.set("S_Acc", 0.0))
begin = g.call("KismetRenderingLibrary", "BeginDrawCanvasToRenderTarget", TextureRenderTarget=R(g.get("MaskRT"), "MaskRT"))
sC = g.set("S_Cnv", (begin, "Canvas"))
sX = g.set("S_Ctx", (begin, "Context"))


def idx_range(a, b, pad, max_var):
    hi = g.call(KML, "Subtract_IntInt", A=R(g.get(max_var), max_var), B=1)
    lo_v = g.call(KML, "Clamp", Value=R(g.call(KML, "FFloor", A=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "FMin", A=gv(a), B=gv(b))), B=pad)))),
                  Min=0, Max=R(hi))
    hi_v = g.call(KML, "Clamp", Value=R(g.call(KML, "FCeil", A=R(g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "FMax", A=gv(a), B=gv(b))), B=pad)))),
                  Min=0, Max=R(hi))
    return lo_v, hi_v


y0, y1 = idx_range("S_V", "S_V1", gv("S_Rc"), "GridY")
x0, x1 = idx_range("S_U", "S_U1", R(g.call(KML, "Add_DoubleDouble", A=gv("S_Rc"), B=gv("S_Hc"))), "GridX")
loopY = g.macro("ForLoop", FirstIndex=R(y0), LastIndex=R(y1))
loopX = g.macro("ForLoop", FirstIndex=R(x0), LastIndex=R(x1))
cx = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Conv_IntToDouble", InInt=(loopX, "Index"))), B=0.5)
cy = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Conv_IntToDouble", InInt=(loopY, "Index"))), B=0.5)
# closest point on the segment
proj = g.call(KML, "Add_DoubleDouble",
              A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Subtract_DoubleDouble", A=R(cx), B=gv("S_U"))), B=gv("S_DX"))),
              B=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.call(KML, "Subtract_DoubleDouble", A=R(cy), B=gv("S_V"))), B=gv("S_DY"))))
t = g.call(KML, "FClamp", Value=R(g.call(KML, "Divide_DoubleDouble", A=R(proj), B=gv("S_L2"))), Min=0.0, Max=1.0)
dx = g.call(KML, "Subtract_DoubleDouble", A=R(cx), B=R(g.call(KML, "Add_DoubleDouble", A=gv("S_U"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(t), B=gv("S_DX"))))))
dy = g.call(KML, "Subtract_DoubleDouble", A=R(cy), B=R(g.call(KML, "Add_DoubleDouble", A=gv("S_V"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(t), B=gv("S_DY"))))))
dxs = g.call(KML, "FMax", A=R(g.call(KML, "Subtract_DoubleDouble", A=R(g.call(KML, "Abs", A=R(dx))), B=gv("S_Hc"))), B=0.0)
d2 = g.call(KML, "Add_DoubleDouble", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(dxs), B=R(dxs))),
            B=R(g.call(KML, "Multiply_DoubleDouble", A=R(dy), B=R(dy))))
inside = g.branch(R(g.call(KML, "LessEqual_DoubleDouble", A=R(d2), B=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_Rc"), B=gv("S_Rc"))))))
idx = g.call(KML, "Add_IntInt", A=R(g.call(KML, "Multiply_IntInt", A=(loopY, "Index"), B=R(g.get("GridX"), "GridX"))), B=(loopX, "Index"))
sI = g.set("S_Idx", R(idx))
getold = g.spawn("SPAWN K2Node_GetArrayItem|Get (a copy)")
g.link(R(g.get("Clean"), "Clean"), (getold, "Array"))
g.link((sI, "Output_Get"), (getold, "Dimension 1"))
sO = g.set("S_Old", (getold, "Output"))
dirty = g.branch(R(g.call(KML, "Less_DoubleDouble", A=(sO, "Output_Get"), B=0.999)))
newv = g.call(KML, "FMin", A=R(g.call(KML, "Add_DoubleDouble", A=R(g.get("S_Old"), "S_Old"), B=(entry, "Amount"))), B=1.0)
sN = g.set("S_New", R(newv))
aset = g.call("KismetArrayLibrary", "Array_Set", TargetArray=R(g.get("Clean"), "Clean"), Index=R(g.get("S_Idx"), "S_Idx"),
              Item=(sN, "Output_Get"), bSizeToFit="false")
gain = g.call(KML, "Subtract_DoubleDouble", A=R(g.get("S_New"), "S_New"), B=R(g.get("S_Old"), "S_Old"))
sAcc = g.set("S_Acc", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("S_Acc"), "S_Acc"), B=R(gain))))
# visual pass: soft stamps every half radius along From->To, additive, ~Amount total per pass (VisScale px per cell)
sSp = g.set("S_Sp", R(g.call(KML, "FMax", A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_Rc"), B=0.5)), B=0.25)))
sNk = g.set("S_N", R(g.call(KML, "Clamp", Min=0, Max=64,
                            Value=R(g.call(KML, "FCeil", A=R(g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Sqrt", A=gv("S_L2"))), B=gv("S_Sp"))))))))
sSI = g.set("S_SI", R(g.call(KML, "Multiply_DoubleDouble", A=(entry, "Amount"),
                             B=R(g.call(KML, "FMin", A=1.0, B=R(g.call(KML, "Divide_DoubleDouble", A=gv("S_Sp"),
                                                                          B=R(g.call(KML, "FMax", A=R(g.call(KML, "Multiply_DoubleDouble", A=gv("S_Rc"), B=2.0)), B=0.01)))))))))
loopK = g.macro("ForLoop", FirstIndex=0, LastIndex=R(g.get("S_N"), "S_N"))
tk = g.call(KML, "Divide_DoubleDouble", A=R(g.call(KML, "Conv_IntToDouble", InInt=(loopK, "Index"))),
            B=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Max", A=R(g.get("S_N"), "S_N"), B=1)))))
vs = lambda: R(g.call(KML, "Conv_IntToDouble", InInt=R(g.get("VisScale"), "VisScale")))
pcx = g.call(KML, "Multiply_DoubleDouble", A=vs(), B=R(g.call(KML, "Add_DoubleDouble", A=gv("S_U"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(tk), B=gv("S_DX"))))))
pcy = g.call(KML, "Multiply_DoubleDouble", A=vs(), B=R(g.call(KML, "Add_DoubleDouble", A=gv("S_V"), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(tk), B=gv("S_DY"))))))
ssx = g.call(KML, "Multiply_DoubleDouble", A=vs(), B=R(g.call(KML, "Multiply_DoubleDouble", A=2.3, B=R(g.call(KML, "Add_DoubleDouble", A=gv("S_Rc"), B=gv("S_Hc"))))))
ssy = g.call(KML, "Multiply_DoubleDouble", A=vs(), B=R(g.call(KML, "Multiply_DoubleDouble", A=2.6, B=gv("S_Rc"))))
spos = lambda: R(g.call(KML, "MakeVector2D", X=R(g.call(KML, "Subtract_DoubleDouble", A=R(pcx), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(ssx), B=0.5)))),
                        Y=R(g.call(KML, "Subtract_DoubleDouble", A=R(pcy), B=R(g.call(KML, "Multiply_DoubleDouble", A=R(ssy), B=0.5))))))
ssize = lambda: R(g.call(KML, "MakeVector2D", X=R(ssx), Y=R(ssy)))
scol = lambda: R(g.call(KML, "MakeColor", R=gv("S_SI"), G=gv("S_SI"), B=gv("S_SI"), A=1.0))
blade = g.branch(R(g.call(KML, "Greater_DoubleDouble", A=gv("S_Hc"), B=0.0)))
TXD = "/Game/WindowCleaning/Textures"
drawB = g.call("Canvas", "K2_DrawTexture", target=R(g.get("S_Cnv"), "S_Cnv"), RenderTexture=f"{TXD}/T_BrushBlade.T_BrushBlade",
               ScreenPosition=spos(), ScreenSize=ssize(), CoordinatePosition="(X=0.0,Y=0.0)", CoordinateSize="(X=1.0,Y=1.0)",
               RenderColor=scol(), BlendMode="BLEND_Additive")
drawR = g.call("Canvas", "K2_DrawTexture", target=R(g.get("S_Cnv"), "S_Cnv"), RenderTexture=f"{TXD}/T_BrushRound.T_BrushRound",
               ScreenPosition=spos(), ScreenSize=ssize(), CoordinatePosition="(X=0.0,Y=0.0)", CoordinateSize="(X=1.0,Y=1.0)",
               RenderColor=scol(), BlendMode="BLEND_Additive")
end = g.call("KismetRenderingLibrary", "EndDrawCanvasToRenderTarget", Context=R(g.get("S_Ctx"), "S_Ctx"))
sSum = g.set("CleanSum", R(g.call(KML, "Add_DoubleDouble", A=R(g.get("CleanSum"), "CleanSum"), B=R(g.get("S_Acc"), "S_Acc"))))
g.exec_((entry, "then"), *sets, begin, sC, sX, (loopY, "execute"))
g.exec_((loopY, "LoopBody"), (loopX, "execute"))
g.exec_((loopX, "LoopBody"), (inside, "execute"))
g.exec_((inside, "then"), sI, sO, (dirty, "execute"))
srvB = g.branch(R(g.call("Actor", "HasAuthority")))
bset = g.call("KismetArrayLibrary", "Array_Set", TargetArray=R(g.get("CleanBytes"), "CleanBytes"), Index=R(g.get("S_Idx"), "S_Idx"),
              Item=R(g.call(KML, "Conv_IntToByte", InInt=R(g.call(KML, "Round", A=R(g.call(KML, "Multiply_DoubleDouble", A=R(g.get("S_New"), "S_New"), B=255.0)))))),
              bSizeToFit="false")
g.exec_((dirty, "then"), sN, aset, (srvB, "execute"))
g.exec_((srvB, "then"), bset, sAcc)
g.exec_((srvB, "else"), sAcc)
g.exec_((loopY, "Completed"), sSp, sNk, sSI, (loopK, "execute"))
g.exec_((loopK, "LoopBody"), (blade, "execute"))
g.exec_((blade, "then"), drawB)
g.exec_((blade, "else"), drawR)
g.exec_((loopK, "Completed"), end, sSum, (result, "execute"))
g.link(R(g.get("S_Acc"), "S_Acc"), (result, "Cleaned"))
g.flush()

# --- BeginPlay -> InitPanel ------------------------------------------------------
clear_graph(bp, "EventGraph")
g = G(bp, "EventGraph")
bpl = g.event("ReceiveBeginPlay")
ini = g.key("FUNC BP_GlassPanel_C::InitPanel")
g.exec_(bpl, ini)
g.flush()

print("final compile", compile_bp(bp))
EAL.save_asset(bp)
