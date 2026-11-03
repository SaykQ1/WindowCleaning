exec(open(r"C:/Dev/Unreal/WindowCleaning/Tools/build/bpkit.py", encoding="utf-8").read())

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

BS.set_property(bp, "bReplicates", "True")  # net-addressable so stroke RPCs can reference placed panels
print("net freq", BS.set_property(bp, "NetUpdateFrequency", "2.0"))  # CleanBytes catch-up only; strokes go via RPC

# --- variables ----------------------------------------------------------------
var(bp, "Width", "float", "300.0", editable=True)      # cm, along facade (local Y)
var(bp, "Height", "float", "250.0", editable=True)     # cm, vertical (local Z)
var(bp, "CellSize", "float", "5.0", editable=True)     # cm per cleaning cell
var(bp, "SectionId", "int", "0", editable=True)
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
g.exec_((entry, "then"), sc)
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
pos = g.call(KML, "MakeVector2D", X=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Percent_IntInt", A=i, B=R(g.get("GridX"), "GridX"))))),
             Y=R(g.call(KML, "Conv_IntToDouble", InInt=R(g.call(KML, "Divide_IntInt", A=i, B=R(g.get("GridX"), "GridX"))))))
draw = g.call("Canvas", "K2_DrawTexture", target=R(g.get("S_Cnv"), "S_Cnv"), ScreenPosition=R(pos),
              ScreenSize="(X=1.0,Y=1.0)", CoordinatePosition="(X=0.0,Y=0.0)", CoordinateSize="(X=1.0,Y=1.0)",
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
rt = g.call("KismetRenderingLibrary", "CreateRenderTarget2D", Width=R(sgx, "Output_Get"), Height=R(sgy, "Output_Get"),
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
g.exec_((entry, "then"), sgx, sgy, resize, rt, srt, mid, smid, tp, s0, (isauth, "execute"))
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
               ("New", "float"), ("Idx", "int"), ("Cnv", "UCanvas"), ("Ctx", "FDrawToRenderTargetContext")]:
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
nv = R(g.get("S_New"), "S_New")
col = g.call(KML, "MakeColor", R=nv, G=nv, B=nv, A=1.0)
pos = g.call(KML, "MakeVector2D", X=R(g.call(KML, "Conv_IntToDouble", InInt=(loopX, "Index"))),
             Y=R(g.call(KML, "Conv_IntToDouble", InInt=(loopY, "Index"))))
draw = g.call("Canvas", "K2_DrawTexture", target=R(g.get("S_Cnv"), "S_Cnv"), ScreenPosition=R(pos),
              ScreenSize="(X=1.0,Y=1.0)", CoordinatePosition="(X=0.0,Y=0.0)", CoordinateSize="(X=1.0,Y=1.0)",
              RenderColor=R(col), BlendMode="BLEND_Opaque")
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
g.exec_(sAcc, draw)
g.exec_((loopY, "Completed"), end, sSum, (result, "execute"))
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
